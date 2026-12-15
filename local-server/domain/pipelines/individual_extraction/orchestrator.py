"""
The shared base of the individual extraction implementations.

IndividualExtractionOrchestrator is not registered itself: single_call (the
type's default) and find_then_type subclass it and say how a pasted text
(``_extract_text``) and a source's chunks (``_extract_by_chunk``) are
extracted. The base holds what every implementation does the same way.

A source (input with ``source_id``, ``page_starts``, ``headings`` or
``pages``) is extracted chunk by chunk: the chunks are the run's items, and
the triples found in each are merged over the whole source (see
chunk_merge.py). Unless ``skip_boilerplate``
is false, a source's warranty, safety, legal and contact sections and its
copies in other languages are left out of the chunks (see
domain/extraction/section_filter.py); the result's ``skipped_sections`` and
``skipped_sections_by_reason`` say what was skipped. A run on a source
(``source_id``) ends in one change proposal of the merged triples when a
proposer is wired (see domain/pipelines/source_proposals.py); the run's
``proposal_id`` names it.

An extraction that fails (for one, an LLM response that stays incomplete) is
never read as "found nothing". Pasted text fails the run. A source carries on
with its other chunks: the result's ``failed_chunks`` lists the chunks that
failed, a warning and the proposal's rationale (or ``no_proposal_reason``) say
so, the run's proposal supersedes no other proposal of the source, and it fails
only when every chunk did. The exception is a failure every later chunk would
meet too (the provider refuses the model's requests: a rejected key, an unknown
model, a rate limit that turned every attempt away): the run stops there and
fails, saying so, with no later chunk tried. A provider failure that outlasts
its retries without being one of those (a server error, a timeout) fails its
chunk only. The error of a run that fails on its
extractions, or on proposing what they found, carries what its model calls cost
(``llm_metadata``). An ontology that doesn't exist is an input error.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any

from domain.extraction.chunking import Chunk, Heading, chunk_text
from domain.extraction.exceptions import InvalidInputError
from domain.extraction.llm_calls import USAGE_KEYS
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
from domain.pipelines.entities import PipelineRunStatus
from domain.pipelines.exceptions import (
    ExtractionFailedError,
    PipelineExecutionError,
    PipelineInputError,
)
from domain.pipelines.orchestration.base import (
    PipelineOrchestrator,
    PipelineState,
    llm_parameters,
)
from domain.pipelines.ports import ExtractionPort, LLMProvider, PipelineRunStatusWriter

if TYPE_CHECKING:
    from domain.pipelines.source_proposals import SourceProposer

_logger = logging.getLogger(__name__)

# Input keys that mark the text as a source to extract chunk by chunk
_SOURCE_KEYS = ("source_id", "page_starts", "headings", "pages")


@dataclass
class IndividualExtractionState(PipelineState):
    """
    State for individual extraction pipeline execution.

    Extends PipelineState with fields specific to text extraction.
    """

    source_text: str = ""
    source_text_hash: str = ""
    ontology_id: str = ""
    model: str = ""
    temperature: float = 0.0
    # The most output tokens one model call may produce; None leaves each stage its own limit
    max_tokens: int | None = None
    extracted_triples: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class IndividualExtractionOrchestrator(PipelineOrchestrator):
    """
    The shared base of the individual extraction implementations.

    Execution:
    - Validate inputs (text, ontology_id, model, and a source's chunking inputs)
    - Pasted text: ``_extract_text``
    - A source: chunk it (leaving out boilerplate sections), then
      ``_extract_by_chunk``, and propose what it found
    - Populate PipelineRun.output_summary with triples, warnings and metadata
    - A failed extraction fails the run or is reported in ``failed_chunks``,
      as the implementation says

    A subclass supplies ``_extract_text``, ``_extract_by_chunk`` and its
    ``STAGE_PROMPTS`` (its LLM stages and their default prompts, owned by the
    extraction context; a configuration's ``stage_prompts`` override them).
    """

    # It reads a source chunk by chunk and proposes what it finds
    EXTRACTS_SOURCES = True

    def __init__(
        self,
        llm_provider: LLMProvider,
        extraction_service: ExtractionPort,
        run_id: str | None = None,
        status_writer: PipelineRunStatusWriter | None = None,
        config: dict[str, Any] | None = None,
        proposer: "SourceProposer | None" = None,
        configuration_ref: str | None = None,
    ) -> None:
        """
        Initialize the orchestrator.

        Args:
            llm_provider: Port implementation for LLM completions
            extraction_service: Port implementation for extraction logic
            run_id: Pipeline run ID for writing RUNNING status
            status_writer: Optional port for writing run status to persistence
            config: The run's configuration; its ``stage_prompts`` override the
                default stage prompts
            proposer: Proposes a run on a source as one change proposal; without
                one, a source run proposes nothing
            configuration_ref: The reference of that configuration, recorded
                with each extraction
        """
        super().__init__(llm_provider, run_id, status_writer)
        self._extraction_service = extraction_service
        self._config = config or {}
        self._configuration_ref = configuration_ref
        self._stage_prompts = self._config.get("stage_prompts")
        self._proposer = proposer

    async def execute(self, state: PipelineState) -> PipelineState:
        """
        Execute the individual extraction pipeline.

        Args:
            state: IndividualExtractionState with input_data containing:
                - text: Source text to extract from
                - ontology_id: Target ontology identifier
                - model: LLM model name
                - temperature: Sampling temperature (0.0–2.0)
                - max_tokens: The most output tokens one model call may produce
                  (model, temperature and max_tokens are the run's
                  configuration's unless the caller names its own; see
                  domain/pipelines/selection.py)
                - dataset_id: Optional dataset recognition is scoped to
                - source_id, page_starts, headings, pages: Optional; any of
                  them extracts the text chunk by chunk (see the registry's
                  input contract)
                - skip_boilerplate: Optional, true by default; false extracts a
                  source's boilerplate sections and other-language copies too

        Returns:
            Updated IndividualExtractionState with extracted triples and metadata

        Raises:
            PipelineInputError: If required input fields are missing or invalid,
                or no ontology has ontology_id
            ExtractionFailedError: If the extraction failed (pasted text, or
                every chunk of a source) because an LLM response stayed
                incomplete or the provider did not answer, or a source's run
                stopped at a chunk the provider refused as it would every later
                one; the message is the reason
            PipelineExecutionError: If it failed for another reason, or
                anything else fails. The llm_metadata of a failed extraction's
                or a failed proposal's error is what the run's model calls cost
        """
        self._write_running_status()

        # Cast to subclass for type checking
        if not isinstance(state, IndividualExtractionState):
            state = IndividualExtractionState(
                run_id=state.run_id,
                pipeline_type=state.pipeline_type,
                input_data=state.input_data,
                current_status=state.current_status,
                llm_provider=state.llm_provider,
                result=state.result,
            )

        # Extract input parameters
        text = state.input_data.get("text", "")
        ontology_id = state.input_data.get("ontology_id", "")

        # Validate required inputs
        if not text or not text.strip():
            exc = PipelineInputError("text is required and cannot be empty")
            state = replace(
                state,
                current_status=PipelineRunStatus.FAILED,
                result={"error": str(exc)},
            )
            raise exc
        if not ontology_id:
            exc = PipelineInputError("ontology_id is required")
            state = replace(
                state,
                current_status=PipelineRunStatus.FAILED,
                result={"error": str(exc)},
            )
            raise exc
        try:
            # The run's model, temperature and output limit; no limit named
            # leaves each stage of the extraction its own
            parameters = llm_parameters(state.input_data, self._config)
        except PipelineInputError as exc:
            state = replace(
                state,
                current_status=PipelineRunStatus.FAILED,
                result={"error": str(exc)},
            )
            raise

        is_source = any(state.input_data.get(key) is not None for key in _SOURCE_KEYS)
        page_starts: list[int] = []
        chunks: list[Chunk] = []
        skipped: list[SkippedSection] = []
        if is_source:
            page_starts = _page_starts(state.input_data.get("page_starts"))
            headings = _headings(state.input_data.get("headings"))
            pages = _pages(state.input_data.get("pages"))
            try:
                if _skip_boilerplate(state.input_data):
                    skipped = skipped_sections(
                        text, page_starts=page_starts, headings=headings, pages=pages
                    )
                chunks = chunk_text(
                    text,
                    page_starts=page_starts,
                    headings=headings,
                    pages=pages,
                    skip=[(s.start, s.end) for s in skipped],
                )
            except ValueError as error:
                raise PipelineInputError(str(error)) from error
            if not chunks:
                raise PipelineInputError(
                    NOTHING_LEFT if skipped else "The selected pages hold no text"
                )

        # Update state with input data
        state = replace(
            state,
            source_text=text,
            source_text_hash=hashlib.sha256(text.encode()).hexdigest(),
            ontology_id=ontology_id,
            model=parameters["model"],
            temperature=parameters["temperature"],
            max_tokens=parameters["max_tokens"],
            current_status=PipelineRunStatus.RUNNING,
        )

        try:
            outcome_keys: dict[str, Any] = {}
            if is_source:
                triples, warnings, metadata, unread = await self._extract_by_chunk(
                    state, chunks, page_starts
                )
                if unread:
                    warnings = [unread, *warnings]
                    outcome_keys = {
                        "failed_chunks": [c for c in metadata["chunks"] if c["failure_reason"]]
                    }
                if skipped:
                    warnings = [skip_note(skipped), *warnings]
                    outcome_keys = {**outcome_keys, **skip_summary(skipped, text, page_starts)}
                unseen = (
                    unsupported_language_note(text) or sections_unseen_note(text, len(headings))
                    if _skip_boilerplate(state.input_data)
                    else None
                )
                if unseen:
                    _logger.warning(f"Run {state.run_id}: {unseen}")
                    warnings = [*warnings, unseen]
                if self._proposer is not None and state.input_data.get("source_id"):
                    try:
                        outcome = self._proposer.propose_individuals(
                            state.run_id, state.input_data, triples, unread
                        )
                    except Exception as exc:
                        raise PipelineExecutionError(
                            f"Proposing the extracted candidates failed: {exc}",
                            llm_metadata={k: metadata[k] for k in _SPENT_KEYS},
                        ) from exc
                    warnings = [*warnings, *outcome.warnings]
                    outcome_keys = {**outcome_keys, **outcome.to_json()}
            else:
                triples, warnings, metadata = await self._extract_text(state)

            # Populate result state
            state = replace(
                state,
                extracted_triples=triples,
                warnings=warnings,
                metadata=metadata,
                llm_metadata={k: metadata[k] for k in _SPENT_KEYS if k in metadata},
                result={
                    "triples": triples,
                    "warnings": warnings,
                    "metadata": metadata,
                    **outcome_keys,
                },
                current_status=PipelineRunStatus.COMPLETED,
            )

        except PipelineInputError:
            state = replace(state, current_status=PipelineRunStatus.FAILED)
            raise
        except InvalidInputError as exc:
            state = replace(state, current_status=PipelineRunStatus.FAILED)
            raise PipelineInputError(str(exc)) from exc
        except PipelineExecutionError:
            state = replace(state, current_status=PipelineRunStatus.FAILED)
            raise
        except Exception as exc:
            _logger.error(f"Unexpected error during individual extraction: {exc}", exc_info=True)
            state = replace(
                state,
                current_status=PipelineRunStatus.FAILED,
                result={"error": "Individual extraction encountered an unexpected error"},
            )
            raise PipelineExecutionError(
                "Individual extraction encountered an unexpected error"
            ) from exc

        return state

    async def _extract_text(
        self, state: IndividualExtractionState
    ) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
        """
        Extract a pasted text.

        Returns:
            (triples, warnings, metadata)

        Raises:
            ExtractionFailedError: If the extraction failed because an LLM
                response stayed incomplete or the provider did not answer
            PipelineExecutionError: If it failed for another reason
        """
        raise NotImplementedError

    async def _extract_by_chunk(
        self, state: IndividualExtractionState, chunks: list[Chunk], page_starts: list[int]
    ) -> tuple[list[dict[str, Any]], list[str], dict[str, Any], str | None]:
        """
        Extract a source's chunks and merge their triples over the whole text,
        reporting progress as it goes.

        Returns:
            (merged triples, warnings, metadata, a sentence saying which chunks
            failed or None when none did)

        Raises:
            ExtractionFailedError: If the extraction failed because an LLM
                response stayed incomplete or the provider did not answer
            PipelineExecutionError: If it failed for another reason
        """
        raise NotImplementedError


def _failure(
    failed: list[Any], message: str, model: str, results: list[Any]
) -> PipelineExecutionError:
    """
    The error for failed extractions: one whose message its caller is told when
    the reason of every one of them was written for the caller, since any other
    reason may quote an internal error. It carries what the run's extractions
    (``results``: the failed ones and any that were read) cost.
    """
    told = all(_reason_is_for_caller(result) for result in failed)
    error = ExtractionFailedError if told else PipelineExecutionError
    return error(message, llm_metadata=_spent(model, results))


def _reason_is_for_caller(result: Any) -> bool:
    """
    Whether a failed extraction's reason was written for the run's caller: an
    LLM response that stayed incomplete, or an LLM provider that did not answer
    (whether or not it would answer for another text). Any other reason may
    quote an internal error.
    """
    return bool(result.incomplete_response or result.provider_failed or result.provider_refused)


# The keys of a run's metadata that say what its model calls cost
_SPENT_KEYS = ("model", *USAGE_KEYS, "duration_ms")


def _spent(model: str, results: list[Any]) -> dict[str, Any]:
    """What the extractions' model calls cost, those of failed extractions too."""
    return {
        "model": model,
        **{key: sum(int(r.metadata.get(key) or 0) for r in results) for key in USAGE_KEYS},
        "duration_ms": sum(int(r.metadata.get("duration_ms") or 0) for r in results),
    }


def _page_starts(value: Any) -> list[int]:
    """Validate ``page_starts``: offsets at which each page starts."""
    if value is None:
        return []
    if not isinstance(value, list) or not all(
        isinstance(start, int) and not isinstance(start, bool) and start >= 0 for start in value
    ):
        raise PipelineInputError("page_starts must be a list of non-negative character offsets")
    if any(later < earlier for earlier, later in zip(value, value[1:])):
        raise PipelineInputError("page_starts must never decrease")
    return value


def _headings(value: Any) -> list[Heading]:
    """Validate ``headings``: ``[{start, title, level?}]``."""
    if value is None:
        return []
    if not isinstance(value, list):
        raise PipelineInputError("headings must be a list of {start, title, level}")
    headings: list[Heading] = []
    for item in value:
        start = item.get("start") if isinstance(item, dict) else None
        if not isinstance(start, int) or isinstance(start, bool) or start < 0:
            raise PipelineInputError("each heading needs a non-negative start offset")
        level = item.get("level")
        headings.append(
            Heading(
                start=start,
                title=str(item.get("title") or ""),
                level=level if isinstance(level, int) else 1,
            )
        )
    return headings


def _skip_boilerplate(input_data: dict[str, Any]) -> bool:
    """Validate ``skip_boilerplate``: true unless given as false."""
    value = input_data.get(SKIP_INPUT)
    if value is None:
        return True
    if not isinstance(value, bool):
        raise PipelineInputError(f"{SKIP_INPUT} must be true or false")
    return value


def _pages(value: Any) -> str | None:
    """Validate ``pages``: a page selection such as "12-30"."""
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    if not isinstance(value, str):
        raise PipelineInputError('pages must be a page range such as "12-30"')
    return value
