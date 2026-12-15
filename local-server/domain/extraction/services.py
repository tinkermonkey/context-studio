"""
Business logic service for the Knowledge Extraction bounded context.

ExtractionService orchestrates four extraction layers sequentially, deduplicates
results, and emits domain events. It depends on port interfaces for repositories,
embedding services, LLM providers, NLP processors, and reference sources.
"""

from __future__ import annotations

import json
import logging
import re
import time
from datetime import datetime, timezone
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Callable, Mapping, Sequence
from uuid import uuid4

from domain.extraction.triples import (
    _normalize_predicate_label,
    class_reference_aliases,
    is_below_confidence,
    is_typing_triple,
)
from domain.ontology.attribute_values import attributes_of_classes
from domain.ontology.ports import (
    EmbeddingService,
    IndividualVectorIndex,
    OntologyRepository,
)
from domain.pipelines.candidate_ids import mention_key
from domain.pipelines.ports import LLMProvider
from domain.pipelines.stage_prompts import StagePrompt, render, resolve_stage_prompts
from domain.ports import EventPublisher

if TYPE_CHECKING:
    from domain.extraction.ports import IndividualRecognizer

from . import attribute_values, find_then_type, layers, pre_review, single_call
from .entities import (
    ExtractedEntity,
    ExtractionResult,
    FoundIndividualsResult,
    Mention,
    MentionsResult,
    RecognitionPreviewHit,
    RecognitionPreviewResult,
    TripleExtractionResult,
    TypingPrompt,
    TypingResult,
)
from .events import ExtractionCompleted
from .exceptions import ExtractionError, IncompleteLLMResponseError, InvalidInputError
from .llm_calls import TokenTally as _TokenTally
from .llm_calls import complete_parsed, failure_fields
from .ports import (
    ExtractionRepository,
    ExtractionRunRepository,
    NLPProcessor,
    ReferenceSource,
)
from .prompts import (
    FILL_ATTRIBUTES_STAGE,
    PRE_REVIEW_STAGE,
    DERIVE_RELATIONSHIPS,
    DERIVE_RELATIONSHIPS_STAGE,
    FIND_INDIVIDUALS,
    FIND_MENTIONS,
    FIND_THEN_TYPE_STAGES,
    SINGLE_CALL_STAGES,
    TYPE_MENTION,
)
from .span_resolution import resolve_span
from .value_objects import ExtractionLayerResult, LayerInput, LayerOutput, SourceSpan

_logger = logging.getLogger(__name__)

# The relate stage's default prompt, used when no configuration overrides it.
_DEFAULT_PROMPTS = resolve_stage_prompts((DERIVE_RELATIONSHIPS_STAGE,), None)


def _serialize_triple_provenance(triple: dict) -> dict:
    """
    Serialize SourceSpan objects in triple provenance to dict format.

    Converts a triple with a SourceSpan provenance object to a dict with
    serialized provenance (quote, start, end keys). Preserves both fully-resolved
    spans (with character offsets) and quote-only spans (where start/end are None).
    Leaves the triple unchanged if provenance is already a dict or None.

    Args:
        triple: Triple dict potentially containing a SourceSpan provenance object

    Returns:
        Triple dict with provenance serialized to dict format
    """
    provenance = triple.get("provenance")
    if isinstance(provenance, SourceSpan):
        # Serialize SourceSpan with quote, start, end fields
        serialized = {
            "quote": provenance.quote,
            "start": provenance.start,
            "end": provenance.end,
        }
        return {**triple, "provenance": serialized}
    return triple


# The most output tokens one relate call (and the other calls that take this
# default) may produce when the caller names no limit. A run's configuration
# names its own (max_tokens): a model that thinks before it answers needs more
# than its answer takes.
_MAX_OUTPUT_TOKENS = 8000

# Upper bound on the number of ontology-permitted predicates injected into the
# relate stage's prompt. The finite predicate vocabulary the relate stage
# clamps to stays a bounded fraction of the prompt for large taxonomies; the
# imported DR spec defines ~66 distinct canonical predicates, comfortably under it.
_MAX_VOCABULARY_PREDICATES = 200

# Recognition near misses (#1552): an unresolved mention's candidates that
# scored within this much below the recognition bar are offered to a reviewer
# as "use existing" choices. They never change the recognition decision.
_RECOG_NEAR_BAND = 0.10

# Choosing among a taxonomy's relationship types that share a predicate: how an
# end that leaves its class open, or doesn't fit, ranks next to an exact class
# (0) or an ancestor n levels up (n). Any real hierarchy is far shallower.
_OPEN_END = 10_000
_NO_FIT = _OPEN_END + 1


def _canonical_class_ref(cls) -> str:
    """
    The class's canonical external reference, or its machine identifier.

    DR-imported classes carry their spec node id (e.g. "technology.node") as the
    first ``external_references`` entry; that dotted id is the vocabulary the
    source ontology — and the graded ground truth — use for a class. Falls back
    to the class ``identifier`` when no external reference is present.
    """
    for reference in getattr(cls, "external_references", None) or []:
        identifier = getattr(reference, "identifier", None)
        if identifier:
            return identifier
    return getattr(cls, "identifier", "") or ""


class ExtractionService:
    """
    Service implementing knowledge extraction orchestration.

    This service:
    1. Coordinates four extraction layers (KG context, LLM, NLP, reference)
    2. Passes forward-output between layers for context
    3. Recovers from individual layer failures
    4. Deduplicates entities across layers
    5. Emits domain events on completion
    """

    # Deduplication priority: higher source_layer values deprioritized
    # Priority order: 1 > 0 > 2 > 3
    DEDUP_PRIORITY = {1: 0, 0: 1, 2: 2, 3: 3}

    def __init__(
        self,
        ontology_repo: OntologyRepository,
        embedding_service: EmbeddingService,
        llm: LLMProvider,
        nlp: NLPProcessor,
        reference_sources: list[ReferenceSource],
        event_publisher: EventPublisher,
        extraction_repo: ExtractionRepository,
        extraction_run_repo: ExtractionRunRepository,
        similarity_threshold: float = 0.85,
        individual_index: IndividualVectorIndex | None = None,
        individual_recognizer: "IndividualRecognizer | None" = None,
        recog_threshold: float = 0.90,
        recog_margin: float = 0.05,
        recog_min_len: int = 4,
        recog_acronym_threshold: float = 0.95,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """
        Initialize the service with port dependencies.

        Args:
            ontology_repo: Port for querying the knowledge graph
            embedding_service: Port for semantic embeddings
            llm: Port for LLM completions
            nlp: Port for NLP processing
            reference_sources: List of reference source ports
            event_publisher: Port for publishing domain events
            extraction_repo: Port for persisting extraction results
            extraction_run_repo: Port for persisting extraction runs
            similarity_threshold: Threshold for entity label similarity matching (0.0–1.0).
                Defaults to 0.85. Entities with normalized label similarity >= this value
                are considered duplicates.
            individual_recognizer: Optional port for resolving extracted individual
                mentions to existing graph nodes. When provided, enables the
                preview_recognition() method for recognition preview queries.
            sleep: Waits the given seconds before an LLM call is made again
                after a provider failure that may pass
        """
        if not 0.0 <= similarity_threshold <= 1.0:
            raise ValueError(
                f"similarity_threshold must be between 0.0 and 1.0, got {similarity_threshold}"
            )
        self._ontology_repo = ontology_repo
        self._embedding_service = embedding_service
        self._llm = llm
        self._nlp = nlp
        self._reference_sources = reference_sources
        self._event_publisher = event_publisher
        self._extraction_repo = extraction_repo
        self._extraction_run_repo = extraction_run_repo
        self._similarity_threshold = similarity_threshold
        # Recognition (issue #1142). When individual_index is None, recognition is
        # a no-op and behavior is unchanged. The thresholds are precision-first —
        # a false merge corrupts the graph, a missed merge is a recoverable
        # duplicate — so acceptance is conservative and biased toward "new node".
        self._individual_index = individual_index
        self._individual_recognizer = individual_recognizer
        self._recog_threshold = recog_threshold
        self._recog_margin = recog_margin
        self._recog_min_len = recog_min_len
        self._recog_acronym_threshold = recog_acronym_threshold
        self._sleep = sleep

    def extract(self, text: str) -> ExtractionResult:
        """
        Extract entities from text through four coordinated layers.

        This is the main use case that orchestrates the full extraction pipeline.
        Layers execute sequentially:
        - Layer 0: Knowledge graph context (uses embedding similarity)
        - Layer 1: LLM extraction (structured JSON output)
        - Layer 2: NLP gap-filling (catches missed entities)
        - Layer 3: Reference source enrichment (adds URIs and metadata)

        If a single layer fails, its error is recorded but subsequent layers
        continue executing. Empty results are valid and do not raise an error;
        they indicate the text contains no entities.

        Args:
            text: Source text to extract entities from

        Returns:
            ExtractionResult containing deduplicated entities and layer metadata
            (may be empty if text contains no entities)

        Raises:
            ExtractionError: If text validation fails
        """
        if not text or not text.strip():
            raise ExtractionError("Text cannot be empty")

        result_id = str(uuid4())
        start_time = time.time()
        layers_executed: list[ExtractionLayerResult] = []
        all_entities: list[ExtractedEntity] = []

        # Layer 0: Knowledge graph context
        layer_0_output = self._execute_layer(
            layer_num=0,
            layer_name="Knowledge Graph Context",
            layer_fn=lambda: layers.kg_context.execute(
                text=text,
                ontology_repo=self._ontology_repo,
                embedding_service=self._embedding_service,
            ),
            layers_executed=layers_executed,
        )
        all_entities.extend(layer_0_output.entities)

        # Layer 1: LLM extraction
        layer_1_input = LayerInput(
            text=text,
            existing_entities=tuple(all_entities.copy()),
        )
        layer_1_output = self._execute_layer(
            layer_num=1,
            layer_name="LLM Extraction",
            layer_fn=lambda: layers.llm_extract.execute(
                input=layer_1_input,
                llm=self._llm,
            ),
            layers_executed=layers_executed,
        )
        all_entities.extend(layer_1_output.entities)

        # Layer 2: NLP gap-filling
        layer_2_input = LayerInput(
            text=text,
            existing_entities=tuple(all_entities.copy()),
        )
        layer_2_output = self._execute_layer(
            layer_num=2,
            layer_name="NLP Gap-Filling",
            layer_fn=lambda: layers.nlp_gap.execute(
                input=layer_2_input,
                nlp=self._nlp,
            ),
            layers_executed=layers_executed,
        )
        all_entities.extend(layer_2_output.entities)

        # Layer 3: Reference source enrichment
        layer_3_input = LayerInput(
            text=text,
            existing_entities=tuple(all_entities.copy()),
        )
        layer_3_output = self._execute_layer(
            layer_num=3,
            layer_name="Reference Source Enrichment",
            layer_fn=lambda: layers.reference.execute(
                input=layer_3_input,
                sources=self._reference_sources,
            ),
            layers_executed=layers_executed,
        )
        all_entities.extend(layer_3_output.entities)

        # Deduplicate entities across layers
        deduplicated = self._deduplicate(all_entities)

        # Empty results are valid—text may legitimately contain no entities
        # Build and return result (with or without entities)
        return self._build_result(
            result_id=result_id,
            text=text,
            deduplicated=deduplicated,
            layers_executed=layers_executed,
            start_time=start_time,
        )

    def analyze_text(self, text: str) -> ExtractionResult:
        """
        Analyze text for linguistic features and named entities.

        This use case focuses on NLP-based analysis including tokenization,
        entity recognition, language detection, and linguistic features.
        It may also provide context from the knowledge graph.

        Args:
            text: Source text to analyze

        Returns:
            ExtractionResult containing analyzed entities and linguistic metadata

        Raises:
            ExtractionError: If text validation fails
        """
        if not text or not text.strip():
            raise ExtractionError("Text cannot be empty")

        result_id = str(uuid4())
        start_time = time.time()
        layers_executed: list[ExtractionLayerResult] = []
        all_entities: list[ExtractedEntity] = []

        # Layer 0: Knowledge graph context
        layer_0_output = self._execute_layer(
            layer_num=0,
            layer_name="Knowledge Graph Context",
            layer_fn=lambda: layers.kg_context.execute(
                text=text,
                ontology_repo=self._ontology_repo,
                embedding_service=self._embedding_service,
            ),
            layers_executed=layers_executed,
        )
        all_entities.extend(layer_0_output.entities)

        # Layer 2: NLP gap-filling (primary for text analysis)
        layer_2_input = LayerInput(
            text=text,
            existing_entities=tuple(all_entities.copy()),
        )
        layer_2_output = self._execute_layer(
            layer_num=2,
            layer_name="NLP Gap-Filling",
            layer_fn=lambda: layers.nlp_gap.execute(
                input=layer_2_input,
                nlp=self._nlp,
            ),
            layers_executed=layers_executed,
        )
        all_entities.extend(layer_2_output.entities)

        # Deduplicate entities
        deduplicated = self._deduplicate(all_entities)

        # Build and return result
        return self._build_result(
            result_id=result_id,
            text=text,
            deduplicated=deduplicated,
            layers_executed=layers_executed,
            start_time=start_time,
        )

    def enrich_from_references(
        self, text: str, extracted_entities: list[ExtractedEntity]
    ) -> ExtractionResult:
        """
        Enrich extracted entities with external reference knowledge.

        This use case takes already-extracted entities and enriches them with
        URIs, metadata, and relationships from external knowledge sources like
        ConceptNet, DBpedia, Wikidata, and schema.org.

        Args:
            text: Original source text
            extracted_entities: Entities to enrich

        Returns:
            ExtractionResult with enriched entities and reference metadata

        Raises:
            ExtractionError: If text validation fails
        """
        if not text or not text.strip():
            raise ExtractionError("Text cannot be empty")

        result_id = str(uuid4())
        start_time = time.time()
        layers_executed: list[ExtractionLayerResult] = []
        all_entities = extracted_entities.copy()

        # Layer 3: Reference source enrichment
        layer_3_input = LayerInput(
            text=text,
            existing_entities=tuple(all_entities.copy()),
            kg_context=None,
        )
        layer_3_output = self._execute_layer(
            layer_num=3,
            layer_name="Reference Source Enrichment",
            layer_fn=lambda: layers.reference.execute(
                input=layer_3_input,
                sources=self._reference_sources,
            ),
            layers_executed=layers_executed,
        )
        all_entities.extend(layer_3_output.entities)

        # Deduplicate entities
        deduplicated = self._deduplicate(all_entities)

        # Build and return result
        return self._build_result(
            result_id=result_id,
            text=text,
            deduplicated=deduplicated,
            layers_executed=layers_executed,
            start_time=start_time,
        )

    # Individual extraction (domain/extraction/find_then_type.py and
    # single_call.py): the calls the orchestrators make. None of them keeps an
    # ExtractionRun: the pipeline run carries what the calls cost.

    def find_mentions(
        self,
        text: str,
        ontology_id: str,
        model: str,
        temperature: float,
        stage_prompts: Mapping[str, Any] | None = None,
        max_tokens: int | None = None,
    ) -> MentionsResult:
        """
        List what a text mentions, typing nothing (the find stage): one LLM call.

        Args:
            text: The text (a chunk of a source, or a pasted text)
            ontology_id: ID of the target ontology
            stage_prompts: A configuration's prompt overrides for the
                find-then-type stages; None uses the defaults

        Returns:
            The mentions with their passages; a failure_reason when the text
            could not be read (it then lists no mentions)

        Raises:
            ExtractionError: If the text is empty
            InvalidInputError: If no ontology has ontology_id
            ValueError: If temperature is out of range
        """
        if not text or not text.strip():
            raise ExtractionError("Text cannot be empty")
        if not 0.0 <= temperature <= 2.0:
            raise ValueError(f"temperature must be 0.0–2.0, got {temperature}")
        ontology = self._taxonomy(ontology_id)
        prompts = resolve_stage_prompts(FIND_THEN_TYPE_STAGES, stage_prompts)
        kinds = [
            (scheme.title, scheme.description or "")
            for scheme in self._ontology_repo.list_concept_schemes(
                taxonomy_id=str(ontology.id), limit=None
            )
        ]
        return find_then_type.find_mentions(
            self._llm,
            self._sleep,
            text,
            find_then_type.kinds_grounding(ontology.title, kinds),
            model,
            temperature,
            prompts[FIND_MENTIONS],
            max_tokens,
        )

    def typing_prompt(
        self, ontology_id: str, stage_prompts: Mapping[str, Any] | None = None
    ) -> TypingPrompt:
        """
        The prompt that types a run's mentions: the ontology's whole class
        catalog with definitions, read once per run.

        Raises:
            InvalidInputError: If no ontology has ontology_id
        """
        ontology = self._taxonomy(ontology_id)
        prompts = resolve_stage_prompts(FIND_THEN_TYPE_STAGES, stage_prompts)
        return find_then_type.build_typing_prompt(
            ontology.title, self._catalog_classes(ontology), prompts[TYPE_MENTION]
        )

    def _catalog_classes(self, ontology) -> list[find_then_type.CatalogClass]:
        """
        Every class of the ontology an individual may be typed with, with its
        kind (its concept scheme's title) and whole definition: the derived
        ones left out, each reference once.
        """
        classes: dict[str, find_then_type.CatalogClass] = {}
        for scheme in self._ontology_repo.list_concept_schemes(
            taxonomy_id=str(ontology.id), limit=None
        ):
            for cls in self._ontology_repo.list_classes(concept_scheme_id=scheme.id, limit=None):
                if cls.derived:
                    continue  # computed by its client, never an extraction target
                reference = _canonical_class_ref(cls)
                if reference and reference not in classes:
                    classes[reference] = find_then_type.CatalogClass(
                        reference, cls.title or reference, scheme.title, cls.description or ""
                    )
        return list(classes.values())

    # Single-call extraction (domain/extraction/single_call.py): the call
    # SingleCallOrchestrator makes in place of the find and type stages.

    def find_individuals(
        self,
        text: str,
        ontology_id: str,
        model: str,
        temperature: float,
        stage_prompts: Mapping[str, Any] | None = None,
        max_tokens: int | None = None,
        effort: str | None = None,
    ) -> FoundIndividualsResult:
        """
        Find and type every individual of a text in one LLM call, against the
        ontology's whole class catalog with full definitions.

        Args:
            text: The text (a source, a section of one, or a pasted text)
            ontology_id: ID of the target ontology
            stage_prompts: A configuration's prompt overrides for the
                single-call stages; None uses the defaults
            max_tokens: The most output tokens the call may produce; the
                stage's own when None
            effort: How much the model thinks; its default when None

        Returns:
            The individuals with their classes and passages; a failure_reason
            when the text could not be read (it then lists none)

        Raises:
            ExtractionError: If the text is empty
            InvalidInputError: If no ontology has ontology_id
            ValueError: If temperature is out of range
        """
        if not text or not text.strip():
            raise ExtractionError("Text cannot be empty")
        if not 0.0 <= temperature <= 2.0:
            raise ValueError(f"temperature must be 0.0–2.0, got {temperature}")
        ontology = self._taxonomy(ontology_id)
        prompts = resolve_stage_prompts(SINGLE_CALL_STAGES, stage_prompts)
        catalog, class_refs = single_call.build_catalog(
            ontology.title, self._catalog_classes(ontology)
        )
        return single_call.find_individuals(
            self._llm,
            self._sleep,
            text,
            catalog,
            class_refs,
            model,
            temperature,
            prompts[FIND_INDIVIDUALS],
            max_tokens,
            effort,
        )

    def review_individuals(
        self,
        text: str,
        individuals: Any,
        ontology_id: str,
        model: str,
        temperature: float,
        max_tokens: int | None = None,
        effort: str | None = None,
    ) -> pre_review.PreReviewResult:
        """
        Review a text's extracted individuals in one LLM call (the pre_review
        stage), against the same class catalog find_individuals offers.

        Args:
            text: The text the individuals were found in (a section of a source)
            individuals: The FoundIndividuals, in the order they are numbered
            ontology_id: ID of the target ontology
            max_tokens: The most output tokens the call may produce; the
                stage's own when None
            effort: How much the model thinks; its default when None

        Returns:
            The verdicts by index of the individuals it split, retyped or was
            unsure about; a failure_reason when nothing was reviewed

        Raises:
            InvalidInputError: If no ontology has ontology_id
            ValueError: If temperature is out of range
        """
        if not 0.0 <= temperature <= 2.0:
            raise ValueError(f"temperature must be 0.0–2.0, got {temperature}")
        ontology = self._taxonomy(ontology_id)
        catalog, class_refs = single_call.build_catalog(
            ontology.title, self._catalog_classes(ontology)
        )
        return pre_review.review_individuals(
            self._llm,
            self._sleep,
            text,
            list(individuals),
            catalog,
            class_refs,
            model,
            temperature,
            PRE_REVIEW_STAGE.default,
            max_tokens,
            effort,
        )

    def fill_attributes(
        self,
        targets: Sequence[attribute_values.AttributeTarget],
        ontology_id: str,
        model: str,
        temperature: float,
        max_tokens: int | None = None,
        effort: str | None = None,
    ) -> attribute_values.AttributeValuesResult:
        """
        Set the attribute values the passages of typed individuals state (the
        fill_attributes stage): one LLM call per batch of individuals whose
        class has attributes (its own or its parents'), none when no class does.

        Args:
            targets: The typed individuals; each names its class by id,
                identifier, external reference or title
            ontology_id: ID of the target ontology
            max_tokens: The most output tokens a call may produce; the stage's
                own when None
            effort: How much the model thinks; its default when None

        Returns:
            The values by target index; a warning for a batch that could not
            be read, which leaves its individuals without values

        Raises:
            InvalidInputError: If no ontology has ontology_id
            ValueError: If temperature is out of range
        """
        if not 0.0 <= temperature <= 2.0:
            raise ValueError(f"temperature must be 0.0–2.0, got {temperature}")
        ontology = self._taxonomy(ontology_id)
        classes: dict[str, Any] = {}
        for scheme in self._ontology_repo.list_concept_schemes(
            taxonomy_id=str(ontology.id), limit=None
        ):
            for cls in self._ontology_repo.list_classes(concept_scheme_id=scheme.id, limit=None):
                if cls.derived:
                    continue  # computed by its client, never an extraction target
                for alias in class_reference_aliases(cls):
                    classes.setdefault(alias.strip().lower(), cls)
        attributes: dict[str, Any] = {}
        for class_ref in {target.class_ref for target in targets}:
            named = classes.get(class_ref.strip().lower())
            found = attributes_of_classes(self._ontology_repo, [named.id]) if named else {}
            if found:
                attributes[class_ref] = found
        return attribute_values.fill_attribute_values(
            self._llm,
            self._sleep,
            targets,
            attributes,
            model,
            temperature,
            FILL_ATTRIBUTES_STAGE.default,
            max_tokens,
            effort,
        )

    def type_mention(
        self,
        prompt: TypingPrompt,
        context: str,
        mention: Mention,
        model: str,
        temperature: float,
        max_tokens: int | None = None,
    ) -> TypingResult:
        """
        Type one mention against the run's class catalog (the type stage): one
        LLM call. It reads no repository, so calls can be made side by side.

        Args:
            prompt: The run's typing prompt (typing_prompt)
            context: The text around the mention

        Returns:
            The class reference, or None when the mention is not something to
            record; a failure_reason when it could not be typed
        """
        return find_then_type.type_mention(
            self._llm, self._sleep, prompt, context, mention, model, temperature, max_tokens
        )

    def relate(
        self,
        text: str,
        typing_triples: list[dict],
        ontology_id: str,
        model: str,
        temperature: float,
        stage_prompts: Mapping[str, Any] | None = None,
        max_tokens: int | None = None,
    ) -> TripleExtractionResult:
        """
        State the relationships a text asserts between typed individuals (the
        relate stage): one LLM call, none with fewer than two individuals.

        Only relationships between two of the given individuals are kept. The
        relate stage may name a new concept as a relationship's object and type it by the
        relationship's range; here the type stage is the one way an individual
        gets its class, so such a relationship is left out.

        Args:
            text: The text the individuals were found in
            typing_triples: The individuals' typing triples (find_then_type.typing_triple)

        Returns:
            The relationship triples, each with its relationship type where the
            ontology has one; a failure_reason when the text could not be read

        Raises:
            InvalidInputError: If no ontology has ontology_id
        """
        ontology = self._taxonomy(ontology_id)
        prompts = resolve_stage_prompts(FIND_THEN_TYPE_STAGES, stage_prompts)
        spent = _TokenTally()
        started = time.time()
        triples: list[dict] = []
        warnings: list[str] = []
        failed: dict[str, Any] = {}
        try:
            individuals = self._identified_individuals(typing_triples)
            relationships, derive_warnings = self._derive_relationships(
                text,
                ontology,
                individuals,
                ontology_id,
                model,
                temperature,
                spent,
                prompts,
                max_tokens or _MAX_OUTPUT_TOKENS,
            )
            stamped, stamp_warnings = self._type_concept_objects(
                relationships, typing_triples, ontology
            )
            known = {label.lower() for label, _ in individuals}
            triples = [
                triple
                for triple in stamped
                if not self._is_typing_triple(triple)
                and all(
                    str((triple.get(end) or {}).get("label", "")).strip().lower() in known
                    for end in ("subject", "object")
                )
            ]
            warnings = derive_warnings + stamp_warnings
        except Exception as exc:
            _logger.error(f"Relationship extraction failed: {exc}", exc_info=exc)
            failed = failure_fields(exc)
            warnings = [f"Extraction failed: {failed['failure_reason']}"]
        return TripleExtractionResult(
            triples=[_serialize_triple_provenance(triple) for triple in triples],
            warnings=warnings,
            metadata={
                "model": model,
                **spent.usage(),
                "duration_ms": int((time.time() - started) * 1000),
            },
            **failed,
        )

    def recognize(
        self, triples: list[dict], ontology_id: str, dataset_id: str | None = None
    ) -> list[dict]:
        """
        Resolve the individuals of a run's triples to existing graph nodes
        (`_recognize_individuals`), inside the run's dataset. The triples are
        returned in the order given.

        Raises:
            InvalidInputError: If no ontology has ontology_id
        """
        return self._recognize_individuals(triples, self._taxonomy(ontology_id), dataset_id)

    def _taxonomy(self, ontology_id: str):
        """The ontology a run extracts against."""
        ontology = self._ontology_repo.get_taxonomy(ontology_id)
        if not ontology:
            raise InvalidInputError(f"Ontology {ontology_id} not found")
        return ontology

    def _derive_relationships(
        self,
        text,
        ontology,
        individuals,
        ontology_id,
        model,
        temperature,
        spent,
        prompts=None,
        max_tokens: int = _MAX_OUTPUT_TOKENS,
    ) -> tuple[list[dict], list[str]]:
        """
        Derive relationships over already-identified individuals (the relate stage).

        Used by both extraction modes: the LLM is offered the identified
        individuals and, per subject class, only the predicates the ontology
        permits from that class (`_build_relationship_extraction_prompt`, which
        clamps to domain/range). Any typing triple the model re-emits is dropped
        so the identification pass stays the single source of typing. Skipped when
        fewer than two individuals were identified. Returns (relationship triples,
        warnings); ``spent`` counts the tokens of every response received.
        """
        if len(individuals) < 2:
            return [], []
        relationship_system, relationship_user = self._build_relationship_extraction_prompt(
            text, ontology, individuals, (prompts or {}).get(DERIVE_RELATIONSHIPS)
        )
        relationship_triples, rel_warnings = self._complete_triples(
            DERIVE_RELATIONSHIPS,
            relationship_system,
            relationship_user,
            model,
            temperature,
            text,
            ontology_id,
            spent,
            max_tokens,
        )
        relationship_triples = [
            triple for triple in relationship_triples if not self._is_typing_triple(triple)
        ]
        return relationship_triples, rel_warnings

    def _complete_triples(
        self,
        stage: str,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float,
        text: str,
        ontology_id: str,
        spent: _TokenTally,
        max_tokens: int = _MAX_OUTPUT_TOKENS,
    ) -> tuple[list[dict], list[str]]:
        """
        Ask the LLM for a stage's triples, asking again when it got no whole
        answer: the response was incomplete, or the provider failed in a way
        that may pass.

        A response is the whole answer when it parses into the JSON asked for
        (an object with a ``triples`` list), whatever its finish_reason: an
        object cut short cannot parse. Any other response says nothing about
        the text, so it is never read as "no triples": the provider is told to
        forget it, so it is never served again from a response cache, and the
        same call is made again. A complete first response is used as is.

        A provider failure that may pass (LLMTransientError: a rate limit, a
        server error, a timeout) is asked again after a short wait. One that
        cannot pass (a rejected key, an unknown model) or whose kind is not
        known is raised at once.

        Both kinds of attempt count toward the same _MAX_LLM_ATTEMPTS.

        Args:
            stage: The stage key (derive_relationships),
                named in the failure
            spent: Counts the tokens of every response received, used or not
            max_tokens: The most output tokens the response may hold; a model
                that thinks first spends part of it before it answers

        Returns:
            Tuple of (parsed triples, parse warnings).

        Raises:
            IncompleteLLMResponseError: If the last attempt's response was incomplete
            LLMTransientError: If the last attempt met a provider failure that
                may pass; an LLMRateLimitError only when every attempt met the
                rate limit
        """
        request = {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "response_format": "json",
        }
        return complete_parsed(
            self._llm,
            self._sleep,
            stage,
            request,
            lambda content: self._parse_triple_extraction_response(content, text, ontology_id),
            spent,
        )

    def _type_concept_objects(
        self,
        relationship_triples: list[dict],
        individual_triples: list[dict],
        ontology,
    ) -> tuple[list[dict], list[str]]:
        """
        Type the relate stage's concept-objects via PropertyDefinition range inference.

        The relate stage may emit concept-objects: relationship triple objects
        with kind=="individual", no id, and labels not seen among the typed
        individuals (e.g., "readability", "loose coupling"). These are
        untyped and invisible to recognition.

        This step emits synthetic is_a triples that ground each concept-object
        in the ontology via the relationship's PropertyDefinition.range_class_id,
        making them visible to downstream recognition and materialization.

        Additionally, this step stamps property_definition_id on all relationship
        triples (not just those introducing concept-objects) by resolving their
        predicates to PropertyDefinition entities. This is a prerequisite for
        the apply service guard in IndividualExtractionApplyService.apply()
        (which requires property_definition_id to be truthy for relationship creation).

        Args:
            relationship_triples: Pass-2 output (relationship triples only)
            individual_triples: Pass-1 output (typing triples)
            ontology: Target ontology

        Returns:
            Tuple of (synthetic is_a triples for concept-objects +
            relationship_triples with property_definition_id stamped, warnings list)
        """
        warnings: list[str] = []

        if not relationship_triples:
            return relationship_triples, warnings

        taxonomy_id = getattr(ontology, "id", None)
        if not taxonomy_id:
            warning_msg = (
                "Cannot type concept-objects or stamp property_definition_id: "
                "ontology.id is falsy (None or empty). "
                "Relationship triples will be returned without property_definition_id "
                "and will be silently dropped during apply (apply service requires "
                "property_definition_id to be truthy)."
            )
            _logger.error(warning_msg)
            warnings.append(warning_msg)
            return relationship_triples, warnings

        pass_1_individual_labels = self._pass_1_individual_labels(individual_triples)

        try:
            by_alias, by_id = self._class_index(ontology)
            prop_index = self._property_definition_index(str(taxonomy_id), by_id)
        except Exception as exc:
            error_type = type(exc).__name__
            error_msg = (
                f"Concept-object typing step failed ({error_type}): {exc}. "
                f"Cannot type concept-objects or stamp property_definition_id. "
                f"This is a critical error — relationship triples require property_definition_id "
                f"to be applied. Data will be lost if extraction continues. "
                f"Verify database connectivity, schema integrity, and repository state."
            )
            _logger.error(error_msg, exc_info=True)
            raise ExtractionError(error_msg) from exc

        synthetic_triples: list[dict] = []
        concept_object_labels_typed: set[str] = set()
        classes_of = self._typed_class_ids(individual_triples, by_alias)

        for triple in relationship_triples:
            predicate_label = str(triple.get("predicate", {}).get("label", "")).strip()
            normalized_label = _normalize_predicate_label(predicate_label)

            prop_def = None
            candidates = prop_index.get(normalized_label)
            if candidates:
                prop_def = self._pick_property_definition(
                    candidates,
                    self._node_class_ids(triple.get("subject", {}), classes_of),
                    self._node_class_ids(triple.get("object", {}), classes_of),
                    by_id,
                )
            if prop_def:
                triple["predicate"]["property_definition_id"] = str(prop_def.id)
            else:
                _logger.info(
                    f"PropertyDefinition not found for predicate '{predicate_label}'; "
                    f"relationship will be dropped during apply"
                )

            obj = triple.get("object", {})
            obj_kind = obj.get("kind", "")
            obj_label = str(obj.get("label", "")).strip()
            obj_id = obj.get("id")

            if self._is_concept_object(obj_kind, obj_id, obj_label, pass_1_individual_labels):
                if prop_def and prop_def.range_class_id:
                    range_class = by_id.get(str(prop_def.range_class_id))
                    # A derived range class is computed by its client: never type to it.
                    if range_class and not range_class.derived:
                        obj_label_lower = obj_label.lower()
                        if obj_label_lower not in concept_object_labels_typed:
                            concept_object_labels_typed.add(obj_label_lower)
                            synthetic_triple = self._make_concept_object_typing_triple(
                                obj_label, range_class, triple
                            )
                            synthetic_triples.append(synthetic_triple)
                        obj["class_ids"] = [str(prop_def.range_class_id)]
                    else:
                        _logger.info(
                            f"Concept-object '{obj_label}': PropertyDefinition "
                            f"'{predicate_label}' has range_class_id="
                            f"{prop_def.range_class_id}, but class not found in ontology"
                        )
                elif prop_def:
                    _logger.info(
                        f"Concept-object '{obj_label}': PropertyDefinition "
                        f"'{predicate_label}' declares no range_class_id"
                    )
                else:
                    _logger.info(
                        f"Concept-object '{obj_label}': PropertyDefinition not found "
                        f"for predicate '{predicate_label}'"
                    )

        return synthetic_triples + relationship_triples, warnings

    def _pass_1_individual_labels(self, individual_triples: list[dict]) -> set[str]:
        """
        Extract the typed individuals' labels (lowercased) from typing triples.

        Reads individual labels from the subjects of is_a typing triples.
        """
        labels: set[str] = set()
        for triple in individual_triples:
            if self._is_typing_triple(triple):
                label = str(triple.get("subject", {}).get("label", "")).strip()
                if label:
                    labels.add(label.lower())
        return labels

    def _typed_class_ids(
        self, individual_triples: list[dict], by_alias: dict
    ) -> dict[str, list[str]]:
        """Each typed individual's label (lowercased) -> ids of the classes it was typed with."""
        classes_of: dict[str, list[str]] = {}
        for triple in individual_triples:
            if not self._is_typing_triple(triple):
                continue
            label = str(triple.get("subject", {}).get("label", "")).strip().lower()
            cls = by_alias.get(str(triple.get("object", {}).get("label", "")).strip().lower())
            if label and cls is not None:
                class_ids = classes_of.setdefault(label, [])
                if str(cls.id) not in class_ids:
                    class_ids.append(str(cls.id))
        return classes_of

    @staticmethod
    def _node_class_ids(node: dict, classes_of: dict[str, list[str]]) -> list[str]:
        """A triple end's classes: those it carries, else those its label was typed with."""
        carried = [str(c) for c in node.get("class_ids") or [] if c]
        return carried or classes_of.get(str(node.get("label", "")).strip().lower(), [])

    def _taxonomy_property_definitions(
        self, taxonomy_id: str, class_ids: Mapping[str, Any]
    ) -> list[Any]:
        """
        The taxonomy's relationship types: those whose predicate is in its
        catalog, or whose domain or range class is one of its classes
        (`class_ids`), and those tied to no taxonomy at all (no predicate,
        domain or range). Another taxonomy's type is never one of them.
        """
        in_catalog = {
            str(prop.id)
            for prop in self._ontology_repo.list_property_definitions(
                taxonomy_id=taxonomy_id, limit=None
            )
        }
        return [
            prop
            for prop in self._ontology_repo.list_property_definitions(limit=None)
            if str(prop.id) in in_catalog
            or str(prop.domain_class_id) in class_ids
            or str(prop.range_class_id) in class_ids
            or not (prop.predicate_id or prop.domain_class_id or prop.range_class_id)
        ]

    def _property_definition_index(self, taxonomy_id: str, by_id: dict) -> dict[str, list[Any]]:
        """
        Build a normalized_predicate_label -> [PropertyDefinition] index of the
        taxonomy's relationship types (`by_id`: its classes by id).

        Only the run's taxonomy is indexed: another taxonomy's type sharing a
        predicate name must never be stamped on this run's triples. Several types
        of one taxonomy may share a predicate (one per domain/range pair);
        `_pick_property_definition` chooses among them per triple. Built within
        the method, not cached.
        """
        index: dict[str, list[Any]] = {}
        for prop_def in self._taxonomy_property_definitions(taxonomy_id, by_id):
            if prop_def.derived:
                continue  # computed by its client, never an extraction target
            predicate = (prop_def.canonical_predicate or prop_def.title or "").strip()
            if predicate:
                index.setdefault(_normalize_predicate_label(predicate), []).append(prop_def)
        return index

    def _pick_property_definition(
        self,
        candidates: list[Any],
        subject_class_ids: list[str],
        object_class_ids: list[str],
        by_id: dict,
    ) -> Any:
        """
        The relationship type a triple's predicate names, among the taxonomy's
        types sharing that predicate: the most specific fit.

        An end fits when the type names one of the classes, or an ancestor of
        one, or leaves the end open; unknown classes fit nothing. Types whose
        domain and range both fit come first, then those with one end fitting.
        Among them, the domain decides, then the range: the class itself beats
        a nearer ancestor, which beats a farther one, which beats an open end.
        Only a true tie falls back to list order.
        """

        def rank(end_class_id: Any, class_ids: list[str]) -> int | None:
            """0 for the class itself, n for an ancestor n levels up, _OPEN_END; None: no fit."""
            if not class_ids:
                return None
            if not end_class_id:
                return _OPEN_END
            distances = [
                d
                for cid in class_ids
                if (d := self._ancestor_distance(cid, str(end_class_id), by_id)) is not None
            ]
            return min(distances, default=None)

        def key(prop: Any) -> tuple[int, ...]:
            ranks = [
                rank(prop.domain_class_id, subject_class_ids),
                rank(prop.range_class_id, object_class_ids),
            ]
            fitting = sum(r is not None for r in ranks)
            return (-fitting, *(_NO_FIT if r is None else r for r in ranks))

        return min(candidates, key=key)

    @staticmethod
    def _ancestor_distance(class_id: str, ancestor_id: str, by_id: dict) -> int | None:
        """How many levels up from a class its ancestor is (0: itself); None when it isn't one."""
        current, seen, distance = class_id, set(), 0
        while current and current not in seen:
            if current == ancestor_id:
                return distance
            seen.add(current)
            parent = getattr(by_id.get(current), "parent_class_id", None)
            current, distance = (str(parent) if parent else ""), distance + 1
        return None

    def _is_concept_object(
        self,
        obj_kind: str,
        obj_id: Any,
        obj_label: str,
        pass_1_individual_labels: set[str],
    ) -> bool:
        """
        Check if an object is a concept-object the relate stage named.

        A concept-object has:
        - kind == "individual"
        - no id
        - non-empty label (lowercased) not among the typed individuals' labels
        """
        obj_label_stripped = str(obj_label).strip()
        return (
            obj_kind == "individual"
            and not obj_id
            and bool(obj_label_stripped)
            and obj_label_stripped.lower() not in pass_1_individual_labels
        )

    def _make_concept_object_typing_triple(
        self, obj_label: str, range_class, originating_triple: dict
    ) -> dict:
        """
        Create a synthetic is_a triple for a concept-object.

        The subject is the concept-object itself, the object is the range class,
        and the confidence/provenance are inherited from the originating
        relationship triple.
        """
        range_class_id = str(range_class.id)
        range_class_ref = _canonical_class_ref(range_class)
        if not range_class_ref:
            fallback_title = getattr(range_class, "title", None)
            range_class_ref = fallback_title or range_class_id
        return {
            "subject": {
                "kind": "individual",
                "id": None,
                "label": obj_label,
                "class_ids": [range_class_id],
            },
            "predicate": {"property_definition_id": None, "label": "is_a"},
            "object": {
                "kind": "class",
                "id": range_class_id,
                "label": range_class_ref,
            },
            "confidence": originating_triple.get("confidence"),
            "provenance": originating_triple.get("provenance"),
        }

    def _recognize_individuals(
        self, triples: list[dict], ontology, dataset_id: str | None = None
    ) -> list[dict]:
        """
        Recognition step — resolve extracted individuals to existing graph nodes (#1142).

        Individuals are instances of ontology terms. Extraction identifies them
        from text; *recognition* answers "does this individual already exist?" and
        resolves each typed mention to an existing graph individual when one is
        found — so the same real-world entity is not re-created as duplicate nodes
        across documents, and its canonical label comes from the resolved node.

        For each distinct typed mention (subject of an ``is_a`` triple; its
        grounded class taken from the triple's object), resolve against the
        existing individuals of that class via `_resolve_mention` (exact-label,
        then a conservative vector match). A resolution rewrites every triple that
        references the mention as a subject/object individual — never a class — to
        the resolved node's canonical title, and stamps ``id`` so apply reuses the
        node instead of creating a duplicate. Resolution is precision-first: it
        maps a mention to at most one existing node, never fuses two existing
        nodes, and biases toward "new node" on any doubt.

        No-op when no individual index is wired (the caller passes
        ``individual_index=None`` for the plain single-document path). Unresolved
        mentions (no existing node found) keep the surface label extraction
        produced — recognition is the only source of label normalization for
        individuals.
        """
        if self._individual_index is None:
            return triples

        by_alias, _ = self._class_index(ontology)

        # Distinct typed mentions in first-appearance order -> grounded class id.
        mention_class: dict[str, tuple[str, str | None]] = {}
        for triple in triples:
            if not self._is_typing_triple(triple):
                continue
            mention = str(triple.get("subject", {}).get("label", "")).strip()
            if not mention or mention.lower() in mention_class:
                continue
            cls = by_alias.get(str(triple.get("object", {}).get("label", "")).strip().lower())
            mention_class[mention.lower()] = (
                mention,
                str(cls.id) if cls is not None else None,
            )

        resolution: dict[str, tuple[str, str]] = {}
        near_matches: dict[str, list[dict]] = {}
        for key, (mention, class_id) in mention_class.items():
            resolved, near = self._recognize_mention(mention, class_id, dataset_id)
            if resolved is not None:
                resolution[key] = resolved
            elif near:
                near_matches[key] = near

        # Near misses ride on the mention's typing triples of the class that was
        # searched, for a reviewer to choose "use existing" over a new individual
        for triple in triples:
            if not self._is_typing_triple(triple):
                continue
            key = str(triple.get("subject", {}).get("label", "")).strip().lower()
            if not near_matches.get(key):
                continue
            cls = by_alias.get(str(triple.get("object", {}).get("label", "")).strip().lower())
            if (str(cls.id) if cls is not None else None) == mention_class[key][1]:
                triple["near_matches"] = [dict(match) for match in near_matches[key]]
        if not resolution:
            return triples

        for triple in triples:
            for role in ("subject", "object"):
                node = triple.get(role, {})
                if node.get("kind") == "class":
                    continue
                resolved = resolution.get(str(node.get("label", "")).strip().lower())
                if resolved is not None:
                    node["id"], node["label"] = resolved[0], resolved[1]
        return triples

    def _resolve_mention(
        self, mention: str, class_id: str | None, dataset_id: str | None = None
    ) -> tuple[str, str] | None:
        """
        Resolve one extracted mention to an existing individual, or None (new node).

        Returns ``(individual_id, canonical_title)`` on resolution; see
        `_recognize_mention` for the rules.
        """
        return self._recognize_mention(mention, class_id, dataset_id)[0]

    def _recognize_mention(
        self, mention: str, class_id: str | None, dataset_id: str | None = None
    ) -> tuple[tuple[str, str] | None, list[dict]]:
        """
        Resolve one extracted mention, and report its near misses when it stays new.

        Exact-label match (case-insensitive title within the grounded class) always
        wins. Otherwise a vector match is accepted only when it clears the
        recognition threshold, beats the runner-up by the ambiguity margin, and —
        for short/acronym mentions — clears a stricter bar.

        When the mention is not resolved, every candidate that scored within
        ``_RECOG_NEAR_BAND`` below the bar it had to clear (or above it, but
        refused by the ambiguity margin) is a near miss. Near misses never change
        the decision; they are offered to a reviewer as "use existing" choices.

        Returns:
            ``((individual_id, canonical_title) or None, near_matches)``, where
            each near match is ``{"entity_id", "label", "similarity"}``, best first
        """
        if self._individual_index is None:
            return None, []
        class_ids = [class_id] if class_id else []
        embedding = self._embedding_service.embed(mention)
        # Datasets share classes: only the run's dataset's individuals match.
        candidates = self._individual_index.search(
            embedding, class_ids=class_ids, top_k=5, threshold=0.0, dataset_id=dataset_id
        )
        if not candidates:
            return None, []

        mention_lower = mention.strip().lower()
        for candidate in candidates:
            if candidate.title.strip().lower() == mention_lower:
                return (candidate.individual_id, candidate.title), []

        top = candidates[0]
        min_score = (
            self._recog_acronym_threshold
            if len(mention.strip()) < self._recog_min_len
            else self._recog_threshold
        )
        near = [
            {
                "entity_id": candidate.individual_id,
                "label": candidate.title,
                "similarity": round(candidate.score, 4),
            }
            for candidate in candidates
            if candidate.score >= min_score - _RECOG_NEAR_BAND
        ]
        if top.score < min_score:
            return None, near
        if len(candidates) > 1 and (top.score - candidates[1].score) < self._recog_margin:
            return None, near
        return (top.individual_id, top.title), []

    def _is_typing_triple(self, triple: dict) -> bool:
        """Return True when a triple is an ``is_a``/rdf:type assertion (see `is_typing_triple`)."""
        return is_typing_triple(triple)

    def _identified_individuals(self, triples: list[dict]) -> list[tuple[str, str]]:
        """
        Collect the distinct typed individuals with their grounded class.

        Reads the typing triples: each individual is the subject of an
        ``is_a`` triple, grounded to the class named in the triple's object. The
        result is the (individual_label, class_label) input the relationship pass
        needs to enumerate which ontology predicates may hold between the pair.
        A blank class label is kept when the individual was extracted without a
        resolved type so it can still participate in a relationship.
        """
        individuals: dict[str, str] = {}
        for triple in triples:
            label = str(triple.get("subject", {}).get("label", "")).strip()
            if not label:
                continue
            class_label = ""
            if self._is_typing_triple(triple):
                class_label = str(triple.get("object", {}).get("label", "")).strip()
            # Prefer a grounded class label if one is available across duplicates.
            if label not in individuals or (not individuals[label] and class_label):
                individuals[label] = class_label
        return list(individuals.items())

    def _ontology_predicate_vocabulary(self, ontology) -> list[str]:
        """
        Return the finite set of predicates the ontology defines, for the relate stage's clamping.

        Pools the canonical predicate of every property definition the ontology
        declares (falling back to the property's title when no canonical form is
        set), de-duplicated case-insensitively and capped at
        `_MAX_VOCABULARY_PREDICATES`. This is the closed vocabulary the
        relationship pass offers the LLM so it chooses an existing predicate
        instead of inventing a free-form verb. Returns an empty list when the
        ontology declares no properties (e.g. a bare taxonomy), so the caller
        degrades to free-form relationship extraction rather than emitting nothing.
        """
        if not getattr(ontology, "id", None):
            return []

        vocabulary: list[str] = []
        seen: set[str] = set()
        _, by_id = self._class_index(ontology)
        for prop in self._taxonomy_property_definitions(str(ontology.id), by_id):
            if prop.derived:
                continue  # computed by its client, never an extraction target
            predicate = (prop.canonical_predicate or prop.title or "").strip()
            if not predicate:
                continue
            key = predicate.lower()
            if key in seen:
                continue
            seen.add(key)
            vocabulary.append(predicate)
            if len(vocabulary) >= _MAX_VOCABULARY_PREDICATES:
                break
        return vocabulary

    def _class_index(self, ontology) -> tuple[dict, dict]:
        """
        Index the ontology's classes by identifying alias and by id.

        Returns ``(by_alias, by_id)``: ``by_alias`` maps every identifying form of
        a class (external refs, machine identifier, title — lowercased) to the
        class, so a typed individual's grounded class label resolves to the class
        entity; ``by_id`` maps class id to class, for walking the hierarchy.
        """
        by_alias: dict[str, Any] = {}
        by_id: dict[str, Any] = {}
        taxonomy_id = getattr(ontology, "id", None)
        if not taxonomy_id:
            return by_alias, by_id
        for scheme in self._ontology_repo.list_concept_schemes(
            taxonomy_id=str(taxonomy_id), limit=None
        ):
            for cls in self._ontology_repo.list_classes(concept_scheme_id=scheme.id, limit=None):
                by_id[str(cls.id)] = cls
                if cls.derived:
                    continue  # kept for ancestry, never a type an extraction resolves to
                for alias in class_reference_aliases(cls):
                    by_alias.setdefault(alias.strip().lower(), cls)
        return by_alias, by_id

    def _class_ancestor_ids(self, cls, by_id: dict) -> set[str]:
        """The class's own id plus every ancestor id (walking ``parent_class_id``)."""
        ids: set[str] = set()
        current = cls
        while current is not None and str(current.id) not in ids:
            ids.add(str(current.id))
            parent_id = getattr(current, "parent_class_id", None)
            current = by_id.get(str(parent_id)) if parent_id else None
        return ids

    def _predicate_options_by_class(
        self, ontology, individuals: list[tuple[str, str]]
    ) -> dict[str, list[tuple[str, str | None]]]:
        """
        Per-subject-class predicate options for the identified individuals (design doc §7).

        The ontology is strongly typed: each property definition declares an
        rdfs:domain (`domain_class_id`) and rdfs:range (`range_class_id`), so a
        predicate is only valid FROM one class TO another. Rather than offer the relate stage
        the whole flat predicate vocabulary for every pair, this returns, for each
        class present among the identified individuals, the predicates the ontology
        permits from that class — honoring class hierarchy (a predicate whose
        domain is an ancestor of the individual's class applies) — paired with each
        predicate's target-class title as a range hint.

        Returns an ordered ``{subject_class_title: [(predicate, range_title|None)]}``
        mapping, or an empty dict when the ontology defines no domain-scoped
        predicates for the present classes (the caller then falls back to the flat
        vocabulary or free-form extraction).
        """
        by_alias, by_id = self._class_index(ontology)
        if not by_id:
            return {}

        # Resolve each identified individual's grounded class label to a class,
        # and precompute that class's ancestor-inclusive id set.
        present: dict[str, Any] = {}
        ancestors_of: dict[str, set[str]] = {}
        for _label, class_label in individuals:
            cls = by_alias.get(str(class_label).strip().lower()) if class_label else None
            if cls is None:
                continue
            cid = str(cls.id)
            present[cid] = cls
            ancestors_of[cid] = self._class_ancestor_ids(cls, by_id)
        if not present:
            return {}

        options: dict[str, list[tuple[str, str | None]]] = {}
        for prop in self._ontology_repo.list_property_definitions(limit=None):
            domain_id = getattr(prop, "domain_class_id", None)
            if not domain_id or prop.derived:
                continue
            predicate = (prop.canonical_predicate or prop.title or "").strip()
            if not predicate:
                continue
            range_id = getattr(prop, "range_class_id", None)
            range_title = None
            if range_id and str(range_id) in by_id:
                range_title = by_id[str(range_id)].title
            for cid, ancestor_ids in ancestors_of.items():
                if str(domain_id) not in ancestor_ids:
                    continue
                title = present[cid].title or cid
                bucket = options.setdefault(title, [])
                if (predicate, range_title) not in bucket:
                    bucket.append((predicate, range_title))
        return options

    def _build_relationship_extraction_prompt(
        self,
        text: str,
        ontology,
        individuals: list[tuple[str, str]],
        prompt: StagePrompt | None = None,
    ) -> tuple[str, str]:
        """
        Build the relate prompt: derive relationships over the typed individuals.

        Given the typed individuals (label + class), the prompt asks the
        LLM to state the relationships the text asserts between them, with the
        predicate clamped to what the ontology permits. Preferred clamp: the
        per-subject-class options scoped by the ontology's rdfs:domain/rdfs:range
        (`_predicate_options_by_class`) — for each individual's class the model is
        offered only the predicates the ontology defines FROM that class, each with
        its target class as a range hint. This uses the ontology's strongly-typed
        structure instead of a flat list, tightening the closed set per pair and
        enforcing direction. Fallbacks preserve prior behavior: when no domain/range
        is defined, the flat `_ontology_predicate_vocabulary` closed set; when the
        ontology declares no predicates at all, a free-form short-verb-phrase
        instruction so relationships are still derived.

        The object of a relationship may be a listed individual OR a new concept,
        quality, or outcome the text names as the relationship's target. Typing
        against a class catalog biases extraction toward concrete typeable
        entities and drops the abstract qualities/outcomes many relationships
        point at (readability, loose coupling, duplication), so restricting the
        object to the typed individuals left those relationships unformed. Only
        the OBJECT side is opened this way — the subject stays a typed individual and the predicate
        still clamps to the closed vocabulary — so this captures the missing
        relationship objects without loosening subject grounding or predicate drift.

        Args:
            text: Source text to extract from
            ontology: The target ontology
            individuals: (label, class_label) pairs of the typed individuals

        Returns:
            Tuple of (system_prompt, user_prompt)
        """
        # Prefer per-class predicate options scoped by the ontology's domain/range
        # (the strongly-typed closed set the design intends); fall back to the flat
        # global vocabulary, then to free-form, when the ontology lacks domain/range.
        options = self._predicate_options_by_class(ontology, individuals)
        vocabulary = [] if options else self._ontology_predicate_vocabulary(ontology)

        if options:
            predicate_instruction = (
                "predicate.label MUST be one of the predicates listed below for the "
                "SUBJECT individual's class — the ontology only permits those relations "
                "from that class. If none of the subject class's predicates fits, omit "
                "the relationship rather than inventing a predicate."
            )
        elif vocabulary:
            predicate_instruction = (
                "predicate.label MUST be copied EXACTLY from the allowed predicates "
                "listed in the prompt. If no allowed predicate fits a pair, omit "
                "that relationship rather than inventing a predicate."
            )
        else:
            predicate_instruction = (
                "predicate.label should be a short verb phrase describing the relationship."
            )

        prompt = prompt or _DEFAULT_PROMPTS[DERIVE_RELATIONSHIPS]
        system_prompt = render(prompt.system, {"predicate_instruction": predicate_instruction})

        ontology_title = ontology.title if hasattr(ontology, "title") else str(ontology)
        individuals_block = "\n".join(
            f"- {label}" + (f" (a {class_label})" if class_label else "")
            for label, class_label in individuals
        )

        if options:
            lines: list[str] = []
            budget = _MAX_VOCABULARY_PREDICATES
            for class_title, preds in options.items():
                rendered: list[str] = []
                for predicate, range_title in preds:
                    if budget <= 0:
                        break
                    rendered.append(f"{predicate} (-> {range_title})" if range_title else predicate)
                    budget -= 1
                if rendered:
                    lines.append(f"- From a {class_title}: " + ", ".join(rendered))
                if budget <= 0:
                    break
            allowed = (
                "\n\nAllowed relations by the SUBJECT individual's class (choose "
                "predicate.label from the list matching the subject's class; the arrow "
                "shows the predicate's expected target class as a hint):\n" + "\n".join(lines)
            )
        elif vocabulary:
            predicate_block = "\n".join(f"- {predicate}" for predicate in vocabulary)
            allowed = (
                "\n\nAllowed predicates (use the exact form as predicate.label):\n"
                f"{predicate_block}"
            )
        else:
            allowed = ""

        user_prompt = render(
            prompt.user,
            {
                "text": text,
                "ontology": ontology_title,
                "individuals": individuals_block,
                "allowed": allowed,
            },
        )

        return system_prompt, user_prompt

    def _parse_triple_extraction_response(
        self, response: str, text: str, ontology_id: str
    ) -> tuple[list[dict], list[str]]:
        """
        Parse LLM response to extract structured triples with span resolution.

        Args:
            response: LLM response text
            text: Original source text
            ontology_id: Target ontology ID

        Returns:
            Tuple of (list of extracted triple dictionaries, list of warnings)
            Unresolved spans are recorded as warnings; triples are always retained.

        Raises:
            IncompleteLLMResponseError: If the response is not a JSON object
                with a ``triples`` list
        """
        warnings: list[str] = []
        try:
            # Extract JSON from response
            json_match = re.search(r"\{.*\}", response or "", re.DOTALL)
            if not json_match:
                raise IncompleteLLMResponseError("it holds no complete JSON object")

            response_json = json.loads(json_match.group())
            triples_data = response_json.get("triples")
            if not isinstance(triples_data, list):
                raise IncompleteLLMResponseError("its JSON has no triples list")

            triples = []
            for triple_data in triples_data:
                try:
                    triple, triple_warnings = self._build_triple_from_llm_output(
                        triple_data, text, ontology_id
                    )
                    triples.append(triple)
                    warnings.extend(triple_warnings)
                except (TypeError, ValueError, KeyError, AttributeError) as e:
                    warning_msg = (
                        f"Failed to parse triple due to data error: {type(e).__name__}: {e}"
                    )
                    _logger.warning(warning_msg)
                    warnings.append(warning_msg)
                    continue
                except Exception as e:
                    error_msg = f"Unexpected error while parsing triple: {type(e).__name__}: {e}"
                    _logger.error(error_msg)
                    raise

            return triples, warnings

        except json.JSONDecodeError as e:
            raise IncompleteLLMResponseError(f"its JSON does not parse ({e})") from e

    def _build_triple_from_llm_output(
        self, triple_data: dict, text: str, ontology_id: str
    ) -> tuple[dict, list[str]]:
        """
        Build a triple dict from LLM-extracted data using span resolution.

        Args:
            triple_data: Triple data from LLM
            text: Original source text
            ontology_id: Target ontology ID

        Returns:
            Tuple of (triple dictionary, warnings list)
            Triple has provenance resolved via resolve_span(); unresolved spans
            are recorded as warnings and the triple is still retained.
        """
        subject_data = triple_data.get("subject", {})
        predicate_data = triple_data.get("predicate", {})
        object_data = triple_data.get("object", {})
        confidence = float(triple_data.get("confidence", 0.5))
        provenance_data = triple_data.get("provenance", {})

        warnings: list[str] = []

        # Resolve provenance span using Phase 1 resolution cascade
        hint_start = provenance_data.get("text_offset_start")
        hint_end = provenance_data.get("text_offset_end")
        raw_quote = provenance_data.get("raw")

        resolved_span = resolve_span(raw_quote, hint_start, hint_end, text)

        # Use SourceSpan directly instead of converting to dict
        if resolved_span.start is None and resolved_span.end is None:
            # Fuzzy match or unresolved: record warning if no quote
            subject_label = subject_data.get("label")
            predicate_label = predicate_data.get("label")
            object_label = object_data.get("label")
            if resolved_span.quote is None:
                warnings.append(
                    f"Unresolved triple provenance (no match found): "
                    f"subject={subject_label}, predicate={predicate_label}, object={object_label}"
                )
            else:
                warnings.append(
                    f"Unresolved triple provenance (fuzzy match only): "
                    f"subject={subject_label}, predicate={predicate_label}, object={object_label}"
                )
        provenance = resolved_span

        # Build subject
        subject_kind = subject_data.get("kind", "class")
        subject: dict = {
            "kind": subject_kind,
            "id": subject_data.get("id", ""),
            "label": subject_data.get("label", ""),
        }
        if subject_kind == "individual":
            class_id = subject_data.get("class_id", "")
            subject["class_ids"] = [class_id] if class_id else []

        # Build predicate
        predicate = {
            "property_definition_id": predicate_data.get("property_definition_id", ""),
            "label": predicate_data.get("label", ""),
        }

        # Build object (discriminated by kind)
        object_kind = object_data.get("kind", "literal")
        if object_kind == "literal":
            obj = {
                "kind": "literal",
                "value": object_data.get("value"),
                "datatype": object_data.get("datatype"),
            }
        else:
            obj = {
                "kind": object_kind,
                "id": object_data.get("id", ""),
                "label": object_data.get("label", ""),
            }

        triple = {
            "subject": subject,
            "predicate": predicate,
            "object": obj,
            "confidence": max(0.0, min(1.0, confidence)),
            "provenance": provenance,
        }

        return triple, warnings

    def _build_result(
        self,
        result_id: str,
        text: str,
        deduplicated: list[ExtractedEntity],
        layers_executed: list[ExtractionLayerResult],
        start_time: float,
    ) -> ExtractionResult:
        """
        Construct ExtractionResult from deduplicated entities and layer metadata.

        This helper consolidates common result assembly and event publishing logic
        used by extract(), analyze_text(), and enrich_from_references().

        Args:
            result_id: Unique identifier for this extraction result
            text: Original source text
            deduplicated: Deduplicated list of extracted entities
            layers_executed: Execution details for each layer that ran
            start_time: Start time (from time.time()) for calculating duration

        Returns:
            Fully constructed ExtractionResult with completion event published
        """
        # Calculate execution time
        duration_ms = int((time.time() - start_time) * 1000)

        # Create result
        result = ExtractionResult(
            id=result_id,
            text=text,
            extracted_entities=deduplicated,
            layers_executed=layers_executed,
            total_duration_ms=duration_ms,
            created_at=datetime.now(timezone.utc),
        )

        # Persist the result, but don't fail the entire extraction if persistence fails.
        # This is critical: extraction results from expensive LLM calls must never be
        # lost due to a persistence layer failure. The result is still returned to the
        # caller and the domain event is still published even if the database save fails.
        try:
            self._extraction_repo.save_extraction_result(result)
        except Exception as exc:
            _logger.error(
                "Failed to persist extraction result %s: %s: %s. Result will still be"
                " returned to caller.",
                result_id,
                type(exc).__name__,
                str(exc),
                exc_info=exc,
            )
            # IMPORTANT: Continue execution. The result is still returned to the caller
            # and the completion event is still published. Persistence is fire-and-forget.

        # Publish completion event
        failures = self._event_publisher.publish(
            ExtractionCompleted(
                result_id=result_id,
                entity_count=len(deduplicated),
                duration_ms=duration_ms,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for ExtractionCompleted (result_id=%s): %s. "
                "Extraction result is returned but audit trail may have gaps.",
                result_id,
                handler_names,
            )

        return result

    def _execute_layer(
        self,
        layer_num: int,
        layer_name: str,
        layer_fn,
        layers_executed: list[ExtractionLayerResult],
    ) -> LayerOutput:
        """
        Execute a single extraction layer with error isolation.

        If the layer raises an exception, it is caught, logged in metadata,
        and an empty LayerOutput is returned. The layer is still recorded
        in layers_executed with success=False.

        Args:
            layer_num: Layer index (0–3)
            layer_name: Human-readable layer name
            layer_fn: Callable returning LayerOutput
            layers_executed: List to append execution metadata to

        Returns:
            LayerOutput from the layer, or empty output if layer failed
        """
        layer_start = time.time()

        try:
            output = layer_fn()
            duration_ms = int((time.time() - layer_start) * 1000)

            layers_executed.append(
                ExtractionLayerResult(
                    layer_number=layer_num,
                    layer_name=layer_name,
                    entities_found=len(output.entities),
                    duration_ms=duration_ms,
                    success=True,
                )
            )

            return output

        except Exception as exc:
            duration_ms = int((time.time() - layer_start) * 1000)
            error_msg = str(exc)

            _logger.error(
                "Layer %d (%s) failed: %s: %s",
                layer_num,
                layer_name,
                type(exc).__name__,
                error_msg,
                exc_info=exc,
            )

            layers_executed.append(
                ExtractionLayerResult(
                    layer_number=layer_num,
                    layer_name=layer_name,
                    entities_found=0,
                    duration_ms=duration_ms,
                    success=False,
                    error_message=error_msg,
                )
            )

            # Return empty output so subsequent layers can continue
            return LayerOutput(entities=tuple(), metadata=MappingProxyType({"error": error_msg}))

    def _deduplicate(self, entities: list[ExtractedEntity]) -> list[ExtractedEntity]:
        """
        Deduplicate entities across layers using ID and string similarity.

        Deduplication rules:
        1. Sort by priority: source_layer 1 > 0 > 2 > 3
        2. Group entities by ID first (exact match) - entities with same ID are the same entity
           Special handling: if multiple entities share an ID, prefer enriched copies from layer 3
           (reference layer) as they contain additional URIs, descriptions, and metadata from
           external sources. Never discard enrichment data when deduplicating.
        3. Then group entities with normalized labels matching >= threshold similarity
        4. Keep the highest-priority entity in each group, or the enriched version if available
        5. Return deduplicated entities

        Args:
            entities: Unfiltered list of entities from all layers

        Returns:
            Deduplicated list of entities with enrichment data preserved
        """
        if not entities:
            return []

        if len(entities) == 1:
            return entities

        # Sort by priority (lower value = higher priority)
        # Layer 1 (LLM) has highest priority, then Layer 0 (KG), then
        # Layer 2 (NLP), then Layer 3 (Reference)
        sorted_entities = sorted(
            entities,
            key=lambda e: self.DEDUP_PRIORITY.get(e.source_layer, 999),
        )

        deduplicated: list[ExtractedEntity] = []
        used_indices: set[int] = set()

        for i, entity in enumerate(sorted_entities):
            if i in used_indices:
                continue

            # Find all entities that represent the same concept
            used_indices.add(i)
            entity_to_keep = entity
            enriched_from_layer_3 = False

            for j in range(i + 1, len(sorted_entities)):
                if j in used_indices:
                    continue

                other = sorted_entities[j]

                if entity.id == other.id:
                    # When reference enrichment (layer 3) provides additional metadata,
                    # merge it with the higher-priority entity for maximum data retention
                    if other.source_layer == 3 and not enriched_from_layer_3:
                        entity_to_keep = ExtractedEntity(
                            id=entity.id,
                            label=entity.label,
                            entity_type=entity.entity_type,
                            source_layer=entity.source_layer,
                            confidence=max(entity.confidence, other.confidence),
                            uri=other.uri or entity.uri,
                            description=other.description or entity.description,
                            matched_class_id=entity.matched_class_id,
                            span=entity.span or other.span,
                            properties={
                                **(entity.properties or {}),
                                **(other.properties or {}),
                            },
                        )
                        enriched_from_layer_3 = True
                    used_indices.add(j)
                    continue

                label_similarity = self._normalized_similarity(entity.label, other.label)

                if label_similarity >= self._similarity_threshold:
                    # Mark as used; higher-priority entity is kept
                    used_indices.add(j)

            deduplicated.append(entity_to_keep)

        return deduplicated

    def preview_recognition(
        self,
        triples: list[dict],
        confidence_threshold: float = 0.5,
        recognition_threshold: float = 0.90,
        dataset_id: str | None = None,
        recognition_model: str | None = None,
    ) -> RecognitionPreviewResult:
        """
        Preview which extracted individuals would match existing graph nodes.

        Computes at request time against current ontology state, with zero writes.
        For each distinct typing triple (subject is an individual) with confidence
        >= confidence_threshold, or with no confidence at all (is_below_confidence),
        attempts to resolve the mention via IndividualRecognizer
        if configured. Returns a hit for each qualifying mention, whether it would match
        or be created as new.

        Args:
            triples: List of extracted triples from a completed pipeline run
            confidence_threshold: Minimum confidence for extracted mentions (0.0–1.0).
                                  Mentions below this threshold are skipped.
            recognition_threshold: Minimum confidence for recognition matches (0.0–1.0).
                                  Matches below this threshold are not reported.
            dataset_id: Match only individuals of this dataset (None: any).
            recognition_model: The model that settles a recognition tie: the
                recognition_model of the run's configuration. None: no tiebreak
                call is made and a tie goes to the top-scoring candidate.

        Returns:
            RecognitionPreviewResult with hits and skipped_count.
        """
        hits: list[RecognitionPreviewHit] = []
        seen_mentions: set[str] = set()
        skipped_count = 0

        if self._individual_recognizer is None:
            _logger.warning(
                "Individual recognizer is not configured; returning empty recognition preview"
            )
            return RecognitionPreviewResult(hits=hits, skipped_count=skipped_count)

        for triple in triples:
            subject = triple.get("subject", {})
            if subject.get("kind") != "individual":
                continue

            mention_label = (subject.get("label") or "").strip()
            if not mention_label or mention_key(mention_label) in seen_mentions:
                continue

            seen_mentions.add(mention_key(mention_label))

            if is_below_confidence(triple, confidence_threshold):
                skipped_count += 1
                continue

            class_id = subject.get("class_id")
            class_ids = subject.get("class_ids") or ([class_id] if class_id else [])
            if not class_ids:
                hits.append(
                    RecognitionPreviewHit(
                        mention_label=mention_label,
                        resolved_individual_id=None,
                        resolved_individual_title=None,
                        match_method=None,
                        match_score=None,
                        will_match_existing=False,
                        candidate_class_ids=[],
                    )
                )
                continue

            match = self._individual_recognizer.recognize(
                label=mention_label,
                context="",
                class_ids=class_ids,
                taxonomy_id=None,
                threshold=recognition_threshold,
                dataset_id=dataset_id,
                model=recognition_model,
            )

            if match is not None:
                hits.append(
                    RecognitionPreviewHit(
                        mention_label=mention_label,
                        resolved_individual_id=match.individual_id,
                        resolved_individual_title=match.title,
                        match_method=match.method,
                        match_score=match.score,
                        will_match_existing=True,
                        candidate_class_ids=class_ids,
                    )
                )
            else:
                hits.append(
                    RecognitionPreviewHit(
                        mention_label=mention_label,
                        resolved_individual_id=None,
                        resolved_individual_title=None,
                        match_method=None,
                        match_score=None,
                        will_match_existing=False,
                        candidate_class_ids=class_ids,
                    )
                )

        return RecognitionPreviewResult(hits=hits, skipped_count=skipped_count)

    def _normalized_similarity(self, label_a: str, label_b: str) -> float:
        """
        Compute normalized string similarity between two labels.

        Uses case-insensitive comparison with Levenshtein distance normalization.

        Args:
            label_a: First label
            label_b: Second label

        Returns:
            Similarity score from 0.0 to 1.0
        """
        # Normalize: lowercase and strip whitespace
        a = label_a.lower().strip()
        b = label_b.lower().strip()

        # Exact match
        if a == b:
            return 1.0

        # Empty strings
        if not a or not b:
            return 0.0

        # Levenshtein distance normalization
        max_len = max(len(a), len(b))
        distance = self._levenshtein_distance(a, b)
        similarity = 1.0 - (distance / max_len)

        return max(0.0, similarity)

    @staticmethod
    def _levenshtein_distance(s1: str, s2: str) -> int:
        """
        Calculate Levenshtein distance between two strings.

        Args:
            s1: First string
            s2: Second string

        Returns:
            Minimum edit distance
        """
        if len(s1) < len(s2):
            return ExtractionService._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row: list[int] = list(range(len(s2) + 1))

        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                # j+1 instead of j since previous_row and current_row are one character longer
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]
