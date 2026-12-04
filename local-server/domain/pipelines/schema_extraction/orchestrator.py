"""
Schema Extraction pipeline orchestrator.

Analyzes text to extract schema structure: candidate Classes and PropertyDefinitions
with provenance, confidence scores, and disambiguation rationale.

Execution flow (8 stages):
1. Text ingestion — normalize, chunk if needed
2. Candidate concept identification — extract noun phrases/technical terms (per chunk, merged)
3. Classification — match against existing schema or mark as new
4. Definition synthesis — generate definitions in one batched LLM call
5. Placement — put each candidate under an existing class or another candidate
   (`proposed_parent`), or make it an attribute of a class (#1570)
6. Connection proposal — suggest relationships and properties; a `subclass_of`
   connection gives a class that placement left without a parent its parent
7. Disambiguation — handle multi-sense terms with separate candidates
8. Confidence scoring — clamp confidence to [0, 1]

The run's taxonomy is its `ontology_id`, else its `scope` (source and review
runs pass the taxonomy as `scope`). Classification and placement read its
classes; without a taxonomy (or repo) placement still runs, with no existing
classes.

A run on a source (#1552) may name `pages` (with the source's `page_starts`):
only text on those pages is read, and provenance is found only there (offsets
still index the whole text). Unless `skip_boilerplate` is false, the source's
warranty, safety, legal and contact sections and its copies in other
languages are left unread the same way (see domain/extraction/section_filter.py);
the result's `skipped_sections` and `skipped_sections_by_reason` say what was
skipped. It ends in one change proposal of its class and
property candidates when a proposer is wired (see
domain/pipelines/source_proposals.py); the run's `proposal_id` names it.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, cast

from domain.extraction.chunking import MAX_CHUNK_CHARS, Heading, chunk_text
from domain.extraction.section_filter import (
    NOTHING_LEFT,
    SKIP_INPUT,
    SkippedSection,
    skip_note,
    skip_summary,
    sections_unseen_note,
    unsupported_language_note,
    skipped_sections,
)
from domain.extraction.span_resolution import find_all_spans, resolve_span
from domain.extraction.value_objects import SourceSpan
from domain.pipelines.entities import PipelineRunStatus, StageProgress
from domain.pipelines.exceptions import PipelineExecutionError, PipelineInputError
from domain.pipelines.llm_json import extract_json
from domain.pipelines.orchestration.base import (
    MODEL_REQUIRED,
    PipelineOrchestrator,
    PipelineState,
    llm_parameters,
)
from domain.pipelines.ports import LLMProvider, PipelineRunStatusWriter
from domain.pipelines.schema_extraction.apply_service import (
    ATTRIBUTE_DATATYPES,
    class_title_key,
    slugify,
    taxonomy_classes,
)
from domain.pipelines.schema_extraction.prompts import SCHEMA_EXTRACTION_STAGES
from domain.pipelines.stage_prompts import render, resolve_stage_prompts

if TYPE_CHECKING:
    from domain.ontology.entities import Class
    from domain.pipelines.source_proposals import SourceProposer

_logger = logging.getLogger(__name__)

# Input keys that mark the documents as a source, whose boilerplate is skipped
_SOURCE_KEYS = ("source_id", "page_starts", "headings", "pages")

# The value types placement may give an attribute
ATTRIBUTE_VALUE_TYPES = ATTRIBUTE_DATATYPES
# Words the LLM uses for a value type, mapped to one of ATTRIBUTE_VALUE_TYPES
_VALUE_TYPE_ALIASES = {
    "float": "number",
    "decimal": "number",
    "double": "number",
    "numeric": "number",
    "int": "integer",
    "text": "string",
    "str": "string",
    "bool": "boolean",
    "datetime": "date",
}
# Existing classes the placement prompt lists: the first ones with a one-line
# description, the rest by title only, up to a cap
MAX_DESCRIBED_CLASSES = 100
MAX_LISTED_CLASSES = 400
_MAX_DESCRIPTION_CHARS = 120
# Connection predicates (slugified) that make their subject a kind of their object
_SUBCLASS_PREDICATES = frozenset({"subclass_of", "is_a"})


def run_taxonomy_id(input_data: dict[str, Any]) -> str | None:
    """
    The run's taxonomy: its ontology_id, else its taxonomy_id (chat and MCP
    runs), else its scope when that is a single id (source and review runs pass
    the taxonomy there; a chat run's scope is entity ids or a layer instead).
    """
    for key in ("ontology_id", "taxonomy_id"):
        if input_data.get(key):
            return str(input_data[key])
    scope = input_data.get("scope")
    return scope if isinstance(scope, str) and scope else None


def _serialize_provenance(spans: list[SourceSpan]) -> list[dict[str, Any]]:
    """
    Serialize SourceSpan objects to dict format with quote, start, and end fields.

    Preserves both fully-resolved spans (with character offsets) and quote-only spans
    (where start/end are None represent fuzzy-matched or unresolved provenance). All
    spans with a quote are included in the serialization.

    Args:
        spans: List of SourceSpan objects

    Returns:
        List of dicts with quote, start, and end fields
    """
    provenance_dicts: list[dict[str, Any]] = []
    for span in spans:
        # Include all spans that have a quote, whether or not they have offsets
        if span.quote is not None:
            provenance_dicts.append(
                {
                    "quote": span.quote,
                    "start": span.start,
                    "end": span.end,
                }
            )
    return provenance_dicts


_MAX_QUALIFIER_WORDS = 3


def _in_text_senses(
    raw_senses: Any, term: str, source_text: str
) -> list[tuple[str, str | None, SourceSpan]]:
    """
    The senses of ``term`` a disambiguation reply shows the text using, as
    ``(qualifier, definition, quote span)``.

    A sense needs evidence: its ``quote`` is found in the source text (exactly
    or once whitespace, case and typography are folded; see ``resolve_span``),
    names the term, and is not a passage an earlier kept sense quoted (their
    spans overlap). A sense without one (a plain string, no quote, a paraphrase,
    a dictionary meaning the text never uses) is dropped, so a model that
    over-reports senses cannot split a term the text uses in one sense. The span
    is the source text the quote matched.

    Qualifiers are capped at three words so a definition can never become a
    label; a longer or missing qualifier falls back to "sense N", numbered among
    the kept senses. Duplicate qualifiers are dropped.
    """
    senses: list[tuple[str, str | None, SourceSpan]] = []
    places: list[tuple[int, int]] = []
    seen: set[str] = set()
    for sense in raw_senses if isinstance(raw_senses, list) else []:
        if not isinstance(sense, dict):
            continue
        quote = str(sense.get("quote") or "").strip()
        found = resolve_span(quote or None, None, None, source_text)
        if found.start is None or found.end is None:
            continue
        start, end = found.start, found.end
        if not find_all_spans(term, source_text[start:end]):
            continue
        if any(start < other_end and other_start < end for other_start, other_end in places):
            continue
        qualifier = str(sense.get("qualifier") or "").strip()
        definition = str(sense.get("definition") or "").strip() or None
        if not qualifier or len(qualifier.split()) > _MAX_QUALIFIER_WORDS:
            qualifier = f"sense {len(senses) + 1}"
        if qualifier.lower() in seen:
            continue
        seen.add(qualifier.lower())
        places.append((start, end))
        quote_span = SourceSpan(quote=source_text[start:end], start=start, end=end)
        senses.append((qualifier, definition, quote_span))
    return senses


def _text_or_none(value: Any) -> str | None:
    """A reply's text value stripped; None for a missing, empty or "null" one."""
    if value is None or isinstance(value, (dict, list)):
        return None
    text = str(value).strip()
    return None if text.lower() in {"", "null", "none"} else text


def _value_type(value: Any) -> str:
    """A reply's value type as one of ATTRIBUTE_VALUE_TYPES; "string" when unknown."""
    text = str(value or "").strip().lower()
    text = _VALUE_TYPE_ALIASES.get(text, text)
    return text if text in ATTRIBUTE_VALUE_TYPES else "string"


def _existing_classes_text(classes: list[Class]) -> str:
    """The placement prompt's list of the taxonomy's classes (see MAX_LISTED_CLASSES)."""
    lines: list[str] = []
    for n, cls in enumerate(classes[:MAX_LISTED_CLASSES]):
        description = " ".join((cls.description or "").split()) if n < MAX_DESCRIBED_CLASSES else ""
        if len(description) > _MAX_DESCRIPTION_CHARS:
            description = description[: _MAX_DESCRIPTION_CHARS - 3].rstrip() + "..."
        lines.append(f"- {cls.title}: {description}" if description else f"- {cls.title}")
    if len(classes) > MAX_LISTED_CLASSES:
        lines.append(f"- ... and {len(classes) - MAX_LISTED_CLASSES} more")
    return "\n".join(lines) or "(none)"


def _class_names(classes: list[CandidateClass], existing: dict[str, str]) -> dict[str, str]:
    """Title key -> title of every class a placement may name: existing ones win."""
    names = dict(existing)
    for candidate in classes:
        names.setdefault(class_title_key(candidate.label), candidate.label)
    return names


def _resolve_class(name: str | None, own_label: str, names: dict[str, str]) -> str | None:
    """The title a placement's class name resolves to; None for itself or an unknown name."""
    key = class_title_key(name)
    if not key or key == class_title_key(own_label):
        return None
    return names.get(key)


def _break_parent_cycles(
    classes: list[CandidateClass], existing: dict[str, str]
) -> tuple[list[CandidateClass], list[str]]:
    """
    The classes with every cycle of parents among the candidates cut: the
    candidate whose parent closes a cycle is left top-level. A parent that is an
    existing class ends a chain. Returns the classes and a note per cut.
    """
    classes = list(classes)
    index = {class_title_key(c.label): i for i, c in enumerate(classes)}
    problems: list[str] = []

    def parent_of(i: int) -> int | None:
        key = class_title_key(classes[i].proposed_parent)
        return index.get(key) if key and key not in existing else None

    done: set[int] = set()
    for start in range(len(classes)):
        path: list[int] = []
        current: int | None = start
        while current is not None and current not in done:
            if current in path:
                last = path[-1]
                problems.append(
                    f"Parent {classes[last].proposed_parent!r} of {classes[last].label!r}"
                    " makes a cycle"
                )
                classes[last] = replace(classes[last], proposed_parent=None)
                break
            path.append(current)
            current = parent_of(current)
        done.update(path)
    return classes, problems


def join_documents(documents: Any) -> str:
    """
    Concatenate schema-extraction input documents into the single source text.

    Provenance span offsets index into this text, so it is also the text
    persisted on the run for reopened reviews.
    """
    if not isinstance(documents, list):
        return ""
    return " ".join(doc for doc in documents if isinstance(doc, str))


def _readable_text(text: str, input_data: dict[str, Any]) -> tuple[str, list[SkippedSection]]:
    """
    The text with everything off the selected `pages`, and a source's skipped
    sections (unless `skip_boilerplate` is false), blanked out as spaces, so
    offsets still index the whole text and nothing blanked is read or found;
    with the sections skipped. The text itself when nothing is left out.

    Raises:
        PipelineInputError: If the selection, page_starts or skip_boilerplate
            is malformed, or nothing on the selected pages is left to read
    """
    pages = input_data.get("pages")
    pages = None if pages is None or pages == "" else str(pages)
    skip = input_data.get(SKIP_INPUT, True)
    if not isinstance(skip, bool):
        raise PipelineInputError(f"{SKIP_INPUT} must be true or false")
    skip = skip and any(input_data.get(key) is not None for key in _SOURCE_KEYS)
    if pages is None and not skip:
        return text, []
    page_starts = input_data.get("page_starts") or None
    headings = [
        Heading(start=h["start"], title=str(h.get("title") or ""))
        for h in input_data.get("headings") or []
        if isinstance(h, dict) and isinstance(h.get("start"), int)
    ]
    try:
        skipped = (
            skipped_sections(text, page_starts=page_starts, headings=headings, pages=pages)
            if skip
            else []
        )
        chunks = chunk_text(
            text,
            page_starts=page_starts,
            pages=pages,
            skip=[(s.start, s.end) for s in skipped],
        )
    except (TypeError, ValueError) as error:
        raise PipelineInputError(str(error)) from error
    if not chunks:
        raise PipelineInputError(NOTHING_LEFT if skipped else "The selected pages hold no text")
    if pages is None and not skipped:
        return text, []
    parts: list[str] = []
    position = 0
    for chunk in chunks:
        parts += [" " * (chunk.start - position), text[chunk.start : chunk.end]]
        position = chunk.end
    parts.append(" " * (len(text) - position))
    return "".join(parts), skipped


def _sections_unseen(text: str, input_data: dict[str, Any]) -> str | None:
    """
    The warning that the skip doesn't support a source's language or can't
    see its sections, when one applies.
    """
    if input_data.get(SKIP_INPUT, True) is not True:
        return None
    if not any(input_data.get(key) is not None for key in _SOURCE_KEYS):
        return None
    headings = [h for h in input_data.get("headings") or [] if isinstance(h, dict)]
    return unsupported_language_note(text) or sections_unseen_note(text, len(headings))


@dataclass
class CandidateClass:
    """
    A candidate class extracted from text.

    Attributes:
        proposed_parent: The title of the class it is a kind of: an existing
            class of the run's taxonomy or another class candidate; None for a
            top-level class
    """

    label: str
    proposed_definition: str | None = None
    confidence: float = 0.5
    provenance: list[SourceSpan] = field(default_factory=list)
    disambiguation_rationale: str | None = None
    proposed_parent: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "kind": "class",
            "label": self.label,
            "proposed_definition": self.proposed_definition,
            "proposed_parent": self.proposed_parent,
            "confidence": self.confidence,
            "provenance": _serialize_provenance(self.provenance),
            "disambiguation_rationale": self.disambiguation_rationale,
        }


@dataclass
class CandidateAttribute:
    """
    A candidate attribute: a measurement or other value that describes the
    instances of a class (placement made it one instead of a class).

    Attributes:
        of_class: The title of the class it describes: an existing class of the
            run's taxonomy or a class candidate; None when the reply named no
            class that resolves (then it is not proposed)
        value_type: One of ATTRIBUTE_VALUE_TYPES
        unit: Its unit ("V", "%"), if any
    """

    label: str
    of_class: str | None = None
    value_type: str = "string"
    unit: str | None = None
    proposed_definition: str | None = None
    confidence: float = 0.5
    provenance: list[SourceSpan] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "kind": "attribute",
            "label": self.label,
            "proposed_definition": self.proposed_definition,
            "of": self.of_class,
            "value_type": self.value_type,
            "unit": self.unit,
            "confidence": self.confidence,
            "provenance": _serialize_provenance(self.provenance),
        }


@dataclass
class CandidatePropertyDefinition:
    """A candidate property definition."""

    label: str
    proposed_definition: str | None = None
    proposed_domain: str | None = None
    proposed_range: str | None = None
    confidence: float = 0.5
    provenance: list[SourceSpan] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "kind": "property_definition",
            "label": self.label,
            "proposed_definition": self.proposed_definition,
            "proposed_domain": self.proposed_domain,
            "proposed_range": self.proposed_range,
            "confidence": self.confidence,
            "provenance": _serialize_provenance(self.provenance),
        }


@dataclass
class CandidateConnection:
    """A proposed connection between candidates."""

    subject_ref: str
    predicate: str
    object_ref: str
    confidence: float = 0.5
    provenance: list[SourceSpan] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "subject_ref": self.subject_ref,
            "predicate": self.predicate,
            "object_ref": self.object_ref,
            "confidence": self.confidence,
            "provenance": _serialize_provenance(self.provenance),
        }


@dataclass
class SchemaExtractionState(PipelineState):
    """State for schema extraction pipeline execution."""

    source_text: str = ""
    normalized_text: str = ""
    text_chunks: list[str] = field(default_factory=list)
    candidate_concepts: list[str] = field(default_factory=list)
    classified_concepts: dict[str, bool] = field(default_factory=dict)
    candidate_classes: list[CandidateClass] = field(default_factory=list)
    candidate_attributes: list[CandidateAttribute] = field(default_factory=list)
    # Title key (class_title_key) -> title of each class in the run's taxonomy
    existing_classes: dict[str, str] = field(default_factory=dict)
    candidate_properties: list[CandidatePropertyDefinition] = field(default_factory=list)
    proposed_connections: list[CandidateConnection] = field(default_factory=list)
    steps_completed: list[str] = field(default_factory=list)
    # skipped_sections and skipped_sections_by_reason, when sections were skipped
    skipped: dict[str, Any] = field(default_factory=dict)


class SchemaExtractionOrchestrator(PipelineOrchestrator):
    """
    Orchestrator for schema extraction using an 8-stage execution flow.

    Each stage processes the state sequentially and produces candidates or connections.
    Transitions are deterministic (no branching on LLM output).
    """

    # The LLM stages and their default prompts; a configuration's
    # ``stage_prompts`` override them.
    STAGE_PROMPTS = SCHEMA_EXTRACTION_STAGES

    # It reads a source's text and proposes its candidates to the taxonomy
    EXTRACTS_SOURCES = True

    def __init__(
        self,
        llm_provider: LLMProvider,
        ontology_repo=None,
        run_id: str | None = None,
        status_writer: PipelineRunStatusWriter | None = None,
        config: dict[str, Any] | None = None,
        proposer: "SourceProposer | None" = None,
    ) -> None:
        """
        Initialize orchestrator with LLM provider and optional ontology repo.

        Args:
            llm_provider: LLM provider for completions
            ontology_repo: Optional OntologyRepository for existing-schema classification
            run_id: Pipeline run ID for writing RUNNING status
            status_writer: Optional port for writing run status to persistence
            config: The run's configuration; its ``stage_prompts`` override the
                default stage prompts
            proposer: Proposes a run on a source (input `source_id`) as one
                change proposal; without one, it proposes nothing
        """
        super().__init__(llm_provider, run_id, status_writer)
        self._ontology_repo = ontology_repo
        self._config = config or {}
        self._prompts = resolve_stage_prompts(self.STAGE_PROMPTS, self._config.get("stage_prompts"))
        self._proposer = proposer

    async def execute(self, state: PipelineState) -> PipelineState:
        """
        Execute the schema extraction pipeline.

        Args:
            state: SchemaExtractionState with input_data

        Returns:
            Updated state with candidates, connections, and confidence scores

        Raises:
            PipelineInputError: If required inputs are missing or invalid
            PipelineExecutionError: If pipeline execution fails
        """
        self._write_running_status()

        schema_state = cast(SchemaExtractionState, state)

        # Extract documents from input
        documents = schema_state.input_data.get("documents", [])
        if not documents or not any(doc.strip() for doc in documents if isinstance(doc, str)):
            exc = PipelineInputError(
                "documents is required and must contain at least one non-empty document"
            )
            schema_state = replace(
                schema_state,
                current_status=PipelineRunStatus.FAILED,
                result={"error": str(exc)},
            )
            raise exc

        if not (schema_state.input_data.get("model") or self._config.get("model")):
            exc = PipelineInputError(MODEL_REQUIRED)
            schema_state = replace(
                schema_state,
                current_status=PipelineRunStatus.FAILED,
                result={"error": str(exc)},
            )
            raise exc

        whole_text = join_documents(documents)
        source_text, skipped = _readable_text(whole_text, schema_state.input_data)
        proposer = self._proposer if schema_state.input_data.get("source_id") else None
        proposing = proposer is not None
        if proposer is not None:
            # Before any model call: a mirrored taxonomy's client proposes its schema changes
            proposer.check_may_propose(
                str(schema_state.input_data.get("scope") or ""), schema_state.input_data
            )

        page_starts = schema_state.input_data.get("page_starts") or []
        unseen = _sections_unseen(whole_text, schema_state.input_data)
        if unseen:
            _logger.warning(f"Run {schema_state.run_id}: {unseen}")
        schema_state = replace(
            schema_state,
            source_text=source_text,
            skipped=skip_summary(skipped, whole_text, page_starts) if skipped else {},
            parse_warnings=[
                *schema_state.parse_warnings,
                *([{"stage": "text_ingestion", "error": skip_note(skipped)}] if skipped else []),
                *([{"stage": "text_ingestion", "error": unseen}] if unseen else []),
            ],
            current_status=PipelineRunStatus.RUNNING,
        )

        try:
            # Stage 1: Text ingestion
            schema_state = await self._stage_text_ingestion(schema_state)

            # Stage 2: Candidate concept identification
            schema_state = await self._stage_candidate_identification(schema_state)

            # Stage 3: Classification
            schema_state = await self._stage_classification(schema_state)

            # Stage 4: Definition synthesis
            schema_state = await self._stage_definition_synthesis(schema_state)

            # Stage 5: Placement, before connections so measurements made
            # attributes are not offered as relationship ends
            schema_state = await self._stage_placement(schema_state)

            # Stage 6: Connection proposal; subclass_of connections fill parents
            # placement left empty
            schema_state = await self._stage_connection_proposal(schema_state)
            schema_state = self._parents_from_connections(schema_state)

            # Stage 7: Disambiguation
            schema_state = await self._stage_disambiguation(schema_state)

            # Stage 8: Confidence scoring
            schema_state = await self._stage_confidence_scoring(schema_state)

            # Finalize
            schema_state = await self._stage_finalize(schema_state)

            # A run on a source ends in one proposal of its candidates
            if proposing:
                schema_state = self._propose(schema_state)

        except PipelineInputError:
            schema_state = replace(schema_state, current_status=PipelineRunStatus.FAILED)
            raise
        except PipelineExecutionError as exc:
            schema_state = replace(schema_state, current_status=PipelineRunStatus.FAILED)
            # What the calls made before the failure cost is recorded with it
            exc.llm_metadata = exc.llm_metadata or self.spent_metadata()
            raise
        except Exception as exc:
            _logger.error(f"Unexpected error during schema extraction: {exc}", exc_info=True)
            schema_state = replace(
                schema_state,
                current_status=PipelineRunStatus.FAILED,
                result={"error": "Schema extraction encountered an unexpected error"},
            )
            raise PipelineExecutionError(
                "Schema extraction encountered an unexpected error",
                llm_metadata=self.spent_metadata(),
            ) from exc

        return replace(schema_state, llm_metadata=self.spent_metadata())

    def _propose(self, state: SchemaExtractionState) -> SchemaExtractionState:
        """Propose the run's candidates; the result gains the proposal's id and counts."""
        assert self._proposer is not None
        result = dict(state.result or {})
        try:
            outcome = self._proposer.propose_schema(
                state.run_id, state.input_data, result.get("candidates") or []
            )
        except Exception as exc:
            raise PipelineExecutionError(
                f"Proposing the extracted candidates failed: {exc}"
            ) from exc
        warnings = [{"stage": "propose", "error": warning} for warning in outcome.warnings]
        return replace(
            state,
            result={**result, **outcome.to_json()},
            parse_warnings=[*state.parse_warnings, *warnings],
        )

    # ------------------------------------------------------------------
    # Stage helpers
    # ------------------------------------------------------------------

    def _report_stage(
        self, state: SchemaExtractionState, stage: str, done: int, total: int
    ) -> None:
        """
        Record the stage the run is in and how far through it (``stage`` is a key
        of STAGE_PROMPTS). Candidate identification reads the chunks, so its items
        are the chunks read so far; the stages after it are one model call each,
        so the run's items stay at all the chunks while they work.
        """
        chunks = len(state.text_chunks)
        items_done = done if stage == "candidate_identification" else chunks
        self._report_progress(items_done, chunks, StageProgress(stage, done, total))

    def _chunk_text(self, text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
        """
        Split text into chunks of at most max_chars on sentence boundaries.

        Args:
            text: Text to split
            max_chars: Maximum characters per chunk

        Returns:
            List of text chunks; always at least one element
        """
        chunks = chunk_text(text, max_chars=max_chars)
        return [text[chunk.start : chunk.end] for chunk in chunks] or [text]

    def _has_concrete_provenance(self, spans: list[SourceSpan]) -> bool:
        """
        Check if provenance has at least one concrete (resolved) span.

        Concrete spans have both start and end positions. Quote-only spans
        (start=None, end=None) are not considered concrete.

        Args:
            spans: List of SourceSpan objects

        Returns:
            True if at least one span has concrete positions, False otherwise
        """
        return any(span.start is not None and span.end is not None for span in spans)

    def _compute_confidence(
        self, label: str, source_text: str, provenance_spans: list[SourceSpan] | None = None
    ) -> float:
        """
        Compute evidence-based confidence for a candidate label.

        Factors: provenance presence (0.4) + term frequency capped at 0.4 + base 0.2.

        Args:
            label: Candidate label to score
            source_text: Original source text
            provenance_spans: Pre-computed provenance spans. If None, will call _find_provenance.

        Returns:
            Confidence in [0.2, 1.0]
        """
        if provenance_spans is None:
            provenance_spans = self._find_provenance(label, source_text)
        provenance_found = self._has_concrete_provenance(provenance_spans)
        term_freq = len(re.findall(re.escape(label), source_text, re.IGNORECASE))
        return min(
            1.0,
            0.2 + (0.4 if provenance_found else 0.0) + min(0.4, term_freq * 0.1),
        )

    # ------------------------------------------------------------------
    # Stages
    # ------------------------------------------------------------------

    async def _stage_text_ingestion(self, state: SchemaExtractionState) -> SchemaExtractionState:
        """
        Stage 1: Normalize text and chunk if needed.

        Removes extra whitespace; splits into max-8000-char chunks on sentence boundaries.
        """
        normalized = re.sub(r"\s+", " ", state.source_text).strip()
        chunks = self._chunk_text(normalized)

        return replace(
            state,
            normalized_text=normalized,
            text_chunks=chunks,
            steps_completed=state.steps_completed + ["text_ingestion"],
        )

    async def _stage_candidate_identification(
        self, state: SchemaExtractionState
    ) -> SchemaExtractionState:
        """
        Stage 2: Identify candidate concepts per chunk; merge and deduplicate results.

        Calls LLM once per chunk; deduplicates case-insensitively across chunks.
        Falls back to regex extraction on JSON parse failure. Progress is
        reported per chunk (items_done of items_total chunks).
        """
        if not state.text_chunks:
            return replace(
                state,
                steps_completed=state.steps_completed + ["candidate_identification"],
            )

        prompt = self._prompts["candidate_identification"]

        seen: set[str] = set()
        all_candidates: list[str] = []
        total = len(state.text_chunks)
        self._report_stage(state, "candidate_identification", 0, total)

        for done, chunk in enumerate(state.text_chunks, start=1):
            user_prompt = render(prompt.user, {"chunk": chunk})

            # No response_format="json" here: providers map it to JSON-object mode,
            # which forbids the top-level array this stage asks for.
            response = await self._call_llm(
                system_prompt=prompt.system,
                user_prompt=user_prompt,
                **llm_parameters(state.input_data, self._config, 2000),
            )

            chunk_candidates: list[str] = []
            try:
                parsed = extract_json(response.content)
                if isinstance(parsed, list):
                    chunk_candidates = [s for c in parsed if (s := str(c).strip())]
            except json.JSONDecodeError as e:
                warning = {
                    "stage": "candidate_identification",
                    "error": f"JSON parse error: {str(e)}",
                    "response_preview": response.content[:200],
                    "fallback_action": "regex extraction",
                }
                state = replace(state, parse_warnings=state.parse_warnings + [warning])
                chunk_candidates = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", chunk)

            # Merge with global dedup (case-insensitive, keep first occurrence)
            for candidate in chunk_candidates:
                key = candidate.lower()
                if key not in seen:
                    seen.add(key)
                    all_candidates.append(candidate)
            self._report_stage(state, "candidate_identification", done, total)

        return replace(
            state,
            candidate_concepts=all_candidates,
            steps_completed=state.steps_completed + ["candidate_identification"],
        )

    async def _stage_classification(self, state: SchemaExtractionState) -> SchemaExtractionState:
        """
        Stage 3: Classify each candidate as existing (True) or new (False).

        If the run has a taxonomy (see ``run_taxonomy_id``) and an ontology_repo is
        wired in, marks candidates whose title (by ``class_title_key``) a class in
        that taxonomy has, the rule apply dedups by. Otherwise marks all as new.
        """
        existing_titles = {class_title_key(cls.title) for cls in self._taxonomy_classes(state)}

        classified = {
            concept: class_title_key(concept) in existing_titles
            for concept in state.candidate_concepts
        }

        return replace(
            state,
            classified_concepts=classified,
            steps_completed=state.steps_completed + ["classification"],
        )

    async def _stage_definition_synthesis(
        self, state: SchemaExtractionState
    ) -> SchemaExtractionState:
        """
        Stage 4: Generate definitions for all candidates in a single batched LLM call.

        Confidence is evidence-based: provenance presence + term frequency rather than
        a hardcoded constant.
        """
        if not state.candidate_concepts:
            return replace(state, steps_completed=state.steps_completed + ["definition_synthesis"])

        labels = state.candidate_concepts
        label_list = ", ".join(f'"{label}"' for label in labels)
        example = ", ".join(f'"{label}": "definition..."' for label in labels[:2])

        prompt = self._prompts["definition_synthesis"]
        system_prompt = prompt.system
        user_prompt = render(
            prompt.user,
            {"labels": label_list, "context": state.normalized_text[:3000], "example": example},
        )

        self._report_stage(state, "definition_synthesis", 0, 1)
        response = await self._call_llm(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            **llm_parameters(state.input_data, self._config, 3000),
            response_format="json",
        )
        self._report_stage(state, "definition_synthesis", 1, 1)

        definitions_dict: dict[str, str] = {}
        try:
            parsed = extract_json(response.content)
            if isinstance(parsed, dict):
                definitions_dict = {k: str(v) for k, v in parsed.items()}
            else:
                raise ValueError(f"Expected dict, got {type(parsed).__name__}")
        except (json.JSONDecodeError, ValueError) as e:
            warning = {
                "stage": "definition_synthesis",
                "error": f"JSON parse error: {str(e)}",
                "response_preview": response.content[:200],
                "fallback_action": "generic definition per candidate",
            }
            state = replace(state, parse_warnings=state.parse_warnings + [warning])

        missing_keys = [c for c in labels if c not in definitions_dict]
        if missing_keys:
            state = replace(
                state,
                parse_warnings=state.parse_warnings
                + [
                    {
                        "stage": "definition_synthesis",
                        "error": f"LLM response missing {len(missing_keys)} label(s)",
                        "missing_labels": missing_keys,
                        "fallback_action": "generic definition per missing candidate",
                    }
                ],
            )

        candidates: list[CandidateClass] = []
        for concept in labels:
            definition = definitions_dict.get(concept) or f"{concept}: a domain concept."
            provenance = self._find_provenance(concept, state.source_text)
            confidence = self._compute_confidence(concept, state.source_text, provenance)

            # Warn if provenance is empty or contains only quote-only (unresolved) spans
            if not self._has_concrete_provenance(provenance):
                warning = {
                    "stage": "definition_synthesis",
                    "error": f"Candidate class '{concept}' has no provenance in source text",
                    "fallback_action": "use candidate without concrete provenance",
                }
                state = replace(state, parse_warnings=state.parse_warnings + [warning])

            candidates.append(
                CandidateClass(
                    label=concept,
                    proposed_definition=definition,
                    confidence=confidence,
                    provenance=provenance,
                )
            )

        return replace(
            state,
            candidate_classes=candidates,
            steps_completed=state.steps_completed + ["definition_synthesis"],
        )

    def _taxonomy_classes(self, state: SchemaExtractionState) -> list[Class]:
        """The classes of the run's taxonomy; none without a taxonomy or repo."""
        taxonomy_id = run_taxonomy_id(state.input_data)
        if not taxonomy_id or self._ontology_repo is None:
            return []
        return taxonomy_classes(self._ontology_repo, taxonomy_id)

    async def _stage_placement(self, state: SchemaExtractionState) -> SchemaExtractionState:
        """
        Placement (after definition synthesis): place each candidate in the
        taxonomy's hierarchy, in one LLM call.

        The reply gives each candidate a role. A class gets ``proposed_parent``:
        an existing class or another class candidate it is a kind of. An
        attribute (a measurement or other value) leaves the class candidates and
        becomes a CandidateAttribute of the class it describes, with a value
        type and unit. Names are matched by ``class_title_key``; a parent that
        names nothing known is dropped, a cycle among candidate parents is cut,
        and an attribute whose class names nothing known keeps ``of_class``
        None. A reply that can't be read leaves every candidate a top-level
        class, with a warning.
        """
        steps = state.steps_completed + ["placement"]
        if not state.candidate_classes:
            return replace(state, steps_completed=steps)

        classes = self._taxonomy_classes(state)
        existing = {class_title_key(cls.title): cls.title for cls in classes}
        prompt = self._prompts["placement"]
        user_prompt = render(
            prompt.user,
            {
                "existing_classes": _existing_classes_text(classes),
                "candidates": "\n".join(
                    (
                        f"- {c.label}: {c.proposed_definition}"
                        if c.proposed_definition
                        else f"- {c.label}"
                    )
                    for c in state.candidate_classes
                ),
                "value_types": ", ".join(ATTRIBUTE_VALUE_TYPES),
            },
        )
        self._report_stage(state, "placement", 0, 1)
        response = await self._call_llm(
            system_prompt=prompt.system,
            user_prompt=user_prompt,
            **llm_parameters(state.input_data, self._config, 4000),
            response_format="json",
        )
        self._report_stage(state, "placement", 1, 1)
        state = replace(state, existing_classes=existing)

        entries: dict[str, dict[str, Any]] = {}
        try:
            parsed = extract_json(response.content)
            placements = parsed.get("placements") if isinstance(parsed, dict) else None
            if not isinstance(placements, list):
                raise ValueError(f"Expected a placements list, got {type(parsed).__name__}")
            for entry in placements:
                if isinstance(entry, dict):
                    entries.setdefault(class_title_key(str(entry.get("label") or "")), entry)
        except (json.JSONDecodeError, ValueError) as e:
            warning = {
                "stage": "placement",
                "error": f"JSON parse error: {str(e)}",
                "response_preview": response.content[:200],
                "fallback_action": "every candidate stays a top-level class",
            }
            return replace(
                state, parse_warnings=state.parse_warnings + [warning], steps_completed=steps
            )

        kept: list[CandidateClass] = []
        attributes: list[CandidateAttribute] = []
        for candidate in state.candidate_classes:
            entry = entries.get(class_title_key(candidate.label)) or {}
            if str(entry.get("role") or "").strip().lower() == "attribute":
                attributes.append(
                    CandidateAttribute(
                        label=candidate.label,
                        of_class=_text_or_none(entry.get("of")),
                        value_type=_value_type(entry.get("value_type")),
                        unit=_text_or_none(entry.get("unit")),
                        proposed_definition=candidate.proposed_definition,
                        confidence=candidate.confidence,
                        provenance=candidate.provenance,
                    )
                )
            else:
                kept.append(replace(candidate, proposed_parent=_text_or_none(entry.get("parent"))))

        problems: list[str] = []
        names = _class_names(kept, existing)
        placed: list[CandidateClass] = []
        for candidate in kept:
            parent = _resolve_class(candidate.proposed_parent, candidate.label, names)
            if candidate.proposed_parent and parent is None:
                problems.append(
                    f"Parent {candidate.proposed_parent!r} of {candidate.label!r} is not a class"
                    " or candidate"
                )
            placed.append(replace(candidate, proposed_parent=parent))
        resolved_attributes: list[CandidateAttribute] = []
        for attribute in attributes:
            of_class = _resolve_class(attribute.of_class, attribute.label, names)
            if of_class is None:
                problems.append(
                    f"Attribute {attribute.label!r} describes {attribute.of_class!r}, which is"
                    " not a class or candidate"
                )
            resolved_attributes.append(replace(attribute, of_class=of_class))
        placed, cut = _break_parent_cycles(placed, existing)
        problems += cut

        warnings = [
            {"stage": "placement", "error": problem, "fallback_action": "left unplaced"}
            for problem in problems
        ]
        return replace(
            state,
            candidate_classes=placed,
            candidate_attributes=resolved_attributes,
            parse_warnings=state.parse_warnings + warnings,
            steps_completed=steps,
        )

    def _parents_from_connections(self, state: SchemaExtractionState) -> SchemaExtractionState:
        """
        A class candidate that placement left without a parent takes one from a
        ``subclass_of`` (or ``is_a``) connection whose subject it is, when its
        object is an existing class or another class candidate.
        """
        names = _class_names(state.candidate_classes, state.existing_classes)
        parents: dict[str, str] = {}
        for conn in state.proposed_connections:
            if slugify(conn.predicate) not in _SUBCLASS_PREDICATES:
                continue
            parent = _resolve_class(conn.object_ref, conn.subject_ref, names)
            if parent is not None:
                parents.setdefault(class_title_key(conn.subject_ref), parent)
        if not parents:
            return state
        classes = [
            (
                c
                if c.proposed_parent
                else replace(c, proposed_parent=parents.get(class_title_key(c.label)))
            )
            for c in state.candidate_classes
        ]
        classes, cut = _break_parent_cycles(classes, state.existing_classes)
        warnings = [
            {"stage": "connection_proposal", "error": problem, "fallback_action": "left unplaced"}
            for problem in cut
        ]
        return replace(
            state, candidate_classes=classes, parse_warnings=state.parse_warnings + warnings
        )

    async def _stage_connection_proposal(
        self, state: SchemaExtractionState
    ) -> SchemaExtractionState:
        """
        Stage 5: Propose connections between candidates.

        Connection provenance is assembled from subject and object provenance separately,
        not from the predicate string.
        """
        if not state.candidate_classes:
            return replace(state, steps_completed=state.steps_completed + ["connection_proposal"])

        connections: list[CandidateConnection] = []
        properties: list[CandidatePropertyDefinition] = []

        labels = [c.label for c in state.candidate_classes]
        prompt = self._prompts["connection_proposal"]
        system_prompt = prompt.system
        user_prompt = render(
            prompt.user,
            {"classes": ", ".join(labels), "context": state.normalized_text[:3000]},
        )

        self._report_stage(state, "connection_proposal", 0, 1)
        response = await self._call_llm(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            **llm_parameters(state.input_data, self._config, 4000),
            response_format="json",
        )
        self._report_stage(state, "connection_proposal", 1, 1)
        if response.finish_reason == "length":
            warning = {
                "stage": "connection_proposal",
                "error": "LLM reply was cut off at max_tokens",
                "response_preview": response.content[-200:],
                "fallback_action": "connections and properties may be incomplete",
            }
            state = replace(state, parse_warnings=state.parse_warnings + [warning])

        try:
            parsed = extract_json(response.content)
            if isinstance(parsed, dict):
                for rel in parsed.get("relationships", []):
                    subject = rel.get("subject", "")
                    obj = rel.get("object", "")
                    if not subject or not obj:
                        continue
                    # Compose provenance from subject + object, not from the predicate string
                    subject_provenance = self._find_provenance(subject, state.source_text)
                    object_provenance = self._find_provenance(obj, state.source_text)
                    provenance = subject_provenance + object_provenance

                    # Warn if provenance has no concrete (resolved) spans
                    if not self._has_concrete_provenance(provenance):
                        warning = {
                            "stage": "connection_proposal",
                            "error": (
                                f"Connection '{subject}' -> '{obj}' "
                                "has no provenance in source text"
                            ),
                            "fallback_action": "use connection without concrete provenance",
                        }
                        state = replace(state, parse_warnings=state.parse_warnings + [warning])

                    conn = CandidateConnection(
                        subject_ref=subject,
                        predicate=rel.get("predicate", ""),
                        object_ref=obj,
                        confidence=rel.get("confidence", 0.5),
                        provenance=provenance,
                    )
                    connections.append(conn)

                for prop in parsed.get("properties", []):
                    prop_name = prop.get("name", "")
                    provenance = self._find_provenance(prop_name, state.source_text)

                    # Warn if provenance has no concrete (resolved) spans
                    if not self._has_concrete_provenance(provenance):
                        warning = {
                            "stage": "connection_proposal",
                            "error": f"Property '{prop_name}' has no provenance in source text",
                            "fallback_action": "use property without concrete provenance",
                        }
                        state = replace(state, parse_warnings=state.parse_warnings + [warning])

                    prop_def = CandidatePropertyDefinition(
                        label=prop_name,
                        proposed_domain=prop.get("domain"),
                        proposed_range=prop.get("range"),
                        confidence=prop.get("confidence", 0.5),
                        provenance=provenance,
                    )
                    properties.append(prop_def)
            else:
                warning = {
                    "stage": "connection_proposal",
                    "error": f"Expected dict in JSON response, got {type(parsed).__name__}",
                    "response_preview": response.content[:200],
                    "fallback_action": "no connections extracted",
                }
                state = replace(state, parse_warnings=state.parse_warnings + [warning])
        except json.JSONDecodeError as e:
            warning = {
                "stage": "connection_proposal",
                "error": f"JSON parse error: {str(e)}",
                "response_preview": response.content[:200],
                "fallback_action": "no connections extracted",
            }
            state = replace(state, parse_warnings=state.parse_warnings + [warning])

        return replace(
            state,
            proposed_connections=connections,
            candidate_properties=properties,
            steps_completed=state.steps_completed + ["connection_proposal"],
        )

    async def _stage_disambiguation(self, state: SchemaExtractionState) -> SchemaExtractionState:
        """
        Stage 6: Add sense candidates for a term only when the text itself uses
        it in more than one sense. The original term is kept.

        The model reports senses with a verbatim quote each, and only senses
        whose quotes are found in the source text, name the term and sit at
        different places in it count (see ``_in_text_senses``): a term is split
        only when two or more do, so senses the text does not use (dictionary
        meanings such as "Python (a snake)" in a programming text, or a
        category the model infers) leave it as one candidate. When a term is
        split, each sense's definition goes into ``proposed_definition``, its
        quote is the sense's provenance, and the label stays the term plus a
        short qualifier (at most three words), never the definition.
        """
        if not state.candidate_classes:
            return replace(state, steps_completed=state.steps_completed + ["disambiguation"])

        labels = [c.label for c in state.candidate_classes]
        prompt = self._prompts["disambiguation"]
        system_prompt = prompt.system
        user_prompt = render(
            prompt.user,
            {"terms": ", ".join(labels), "context": state.normalized_text[:3000]},
        )

        self._report_stage(state, "disambiguation", 0, 1)
        response = await self._call_llm(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            **llm_parameters(state.input_data, self._config, 2000),
            response_format="json",
        )
        self._report_stage(state, "disambiguation", 1, 1)

        disambiguated = list(state.candidate_classes)
        try:
            parsed = extract_json(response.content)
            if isinstance(parsed, dict):
                for ambig in parsed.get("ambiguous_terms", []) or []:
                    if not isinstance(ambig, dict):
                        continue
                    term = str(ambig.get("term") or "").strip()
                    rationale = ambig.get("rationale", "") or ""

                    original_idx = next(
                        (
                            i
                            for i, c in enumerate(disambiguated)
                            if c.label.strip().lower() == term.lower()
                        ),
                        -1,
                    )
                    if original_idx < 0:
                        continue
                    original = disambiguated[original_idx]
                    senses = _in_text_senses(
                        ambig.get("senses", []), original.label, state.source_text
                    )
                    if len(senses) < 2:
                        continue

                    # Keep the original term: connection proposal (stage 5) ran
                    # before this stage and refers to it by label, so removing it
                    # would leave those connections pointing at no class and apply
                    # would silently drop them. The senses follow it as narrower
                    # candidates the reviewer can accept or reject, placed under it
                    # (placement ran before this stage, so they have no parent yet).
                    split = [original] + [
                        CandidateClass(
                            label=f"{original.label} ({qualifier})",
                            proposed_definition=definition or original.proposed_definition,
                            confidence=max(0.0, original.confidence - 0.1),
                            provenance=[quote_span],
                            disambiguation_rationale=f"Sense {i + 1}: {rationale}",
                            proposed_parent=original.label,
                        )
                        for i, (qualifier, definition, quote_span) in enumerate(senses)
                    ]
                    disambiguated = (
                        disambiguated[:original_idx] + split + disambiguated[original_idx + 1 :]
                    )
            else:
                warning = {
                    "stage": "disambiguation",
                    "error": f"Expected dict in JSON response, got {type(parsed).__name__}",
                    "response_preview": response.content[:200],
                    "fallback_action": "skipping disambiguation",
                }
                state = replace(state, parse_warnings=state.parse_warnings + [warning])
        except json.JSONDecodeError as e:
            warning = {
                "stage": "disambiguation",
                "error": f"JSON parse error: {str(e)}",
                "response_preview": response.content[:200],
                "fallback_action": "skipping disambiguation",
            }
            state = replace(state, parse_warnings=state.parse_warnings + [warning])

        return replace(
            state,
            candidate_classes=disambiguated,
            steps_completed=state.steps_completed + ["disambiguation"],
        )

    async def _stage_confidence_scoring(
        self, state: SchemaExtractionState
    ) -> SchemaExtractionState:
        """
        Stage 7: Clamp all confidence scores to [0, 1].
        """
        normalized_classes = [
            replace(candidate, confidence=max(0.0, min(1.0, candidate.confidence)))
            for candidate in state.candidate_classes
        ]
        normalized_properties = [
            replace(prop, confidence=max(0.0, min(1.0, prop.confidence)))
            for prop in state.candidate_properties
        ]
        normalized_connections = [
            replace(conn, confidence=max(0.0, min(1.0, conn.confidence)))
            for conn in state.proposed_connections
        ]
        normalized_attributes = [
            replace(attribute, confidence=max(0.0, min(1.0, attribute.confidence)))
            for attribute in state.candidate_attributes
        ]

        return replace(
            state,
            candidate_classes=normalized_classes,
            candidate_properties=normalized_properties,
            proposed_connections=normalized_connections,
            candidate_attributes=normalized_attributes,
            steps_completed=state.steps_completed + ["confidence_scoring"],
        )

    async def _stage_finalize(self, state: SchemaExtractionState) -> SchemaExtractionState:
        """
        Stage 8: Finalize and prepare output.
        """
        candidates = []
        candidates.extend([c.to_dict() for c in state.candidate_classes])
        candidates.extend([p.to_dict() for p in state.candidate_properties])
        candidates.extend([a.to_dict() for a in state.candidate_attributes])

        connections = [c.to_dict() for c in state.proposed_connections]

        result = {
            "candidates": candidates,
            "connections": connections,
            "candidate_count": len(state.candidate_classes),
            "property_count": len(state.candidate_properties),
            "attribute_count": len(state.candidate_attributes),
            "connection_count": len(state.proposed_connections),
            "warnings": state.parse_warnings,
        }
        result.update(state.skipped)

        return replace(
            state,
            result=result,
            current_status=PipelineRunStatus.COMPLETED,
            steps_completed=state.steps_completed + ["finalize"],
        )

    def _find_provenance(self, text: str, source: str) -> list[SourceSpan]:
        """
        Find all occurrences of a term in source text using span resolution.

        Delegates to find_all_spans() which uses exact and normalized matching
        to locate all occurrences of the term in the source text.

        Args:
            text: Text to find
            source: Source text to search in

        Returns:
            List of SourceSpan objects representing each occurrence.
            Returns empty list if term is not found.
        """
        return find_all_spans(text, source)
