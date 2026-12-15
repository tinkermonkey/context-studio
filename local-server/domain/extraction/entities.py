"""
Extraction domain entities.

Immutable dataclasses representing the core domain model for knowledge extraction.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, Mapping
from uuid import uuid4

if TYPE_CHECKING:
    from domain.extraction.value_objects import ExtractionLayerResult, SourceSpan


class ExtractionRunStatus(str, Enum):
    """
    Status of an extraction run.

    Unlike ImportRunStatus (which has ROLLED_BACK), ExtractionRunStatus
    is simpler: extraction produces candidate triples that are individually
    revertable via change_events. The run itself has no rollback operation.
    """

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ExtractedEntity:
    """
    An entity extracted from text through one or more extraction layers.

    Attributes:
        id: Unique identifier for this extracted entity (UUID)
        label: The extracted entity label/name
        entity_type: Classification of the entity (e.g., PERSON, ORGANIZATION, LOCATION)
        source_layer: Which layer extracted this entity (0=KG, 1=LLM, 2=NLP, 3=reference)
        confidence: Confidence score from 0.0 to 1.0
        matched_class_id: Optional ID linking to an existing Class entity when resolved
        uri: Optional URI linking to external knowledge base
        description: Optional free-text description
        span: Optional SourceSpan containing provenance information (quote, char offsets)
        properties: Optional key-value metadata associated with the entity

    Raises:
        ValueError: If source_layer is not 0-3 or confidence is not 0.0-1.0
    """

    id: str = field(default_factory=lambda: str(uuid4()))
    label: str = ""
    entity_type: str = ""
    source_layer: int = 0
    confidence: float = 0.0
    matched_class_id: str | None = None
    uri: str | None = None
    description: str | None = None
    span: SourceSpan | None = None
    properties: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate extracted entity invariants."""
        if not 0 <= self.source_layer <= 3:
            raise ValueError(f"source_layer must be 0-3, got {self.source_layer}")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")


@dataclass(frozen=True)
class ProcessingMetrics:
    """
    Metrics for an extraction layer or full extraction operation.

    Attributes:
        layer_name: Name of the layer or overall operation
        duration_ms: Time spent processing (milliseconds)
        tokens_processed: Total tokens processed
        entities_found: Number of entities found in this stage
        relationships_found: Number of relationships found in this stage
        error_count: Number of errors encountered
        skipped_count: Number of items skipped

    Raises:
        ValueError: If any metric is negative
    """

    layer_name: str
    duration_ms: int
    tokens_processed: int = 0
    entities_found: int = 0
    relationships_found: int = 0
    error_count: int = 0
    skipped_count: int = 0

    def __post_init__(self) -> None:
        """Validate processing metrics invariants."""
        if self.duration_ms < 0:
            raise ValueError(f"duration_ms must be non-negative, got {self.duration_ms}")
        if self.tokens_processed < 0:
            raise ValueError(f"tokens_processed must be non-negative, got {self.tokens_processed}")
        if self.entities_found < 0:
            raise ValueError(f"entities_found must be non-negative, got {self.entities_found}")
        if self.relationships_found < 0:
            raise ValueError(
                f"relationships_found must be non-negative, got {self.relationships_found}"
            )
        if self.error_count < 0:
            raise ValueError(f"error_count must be non-negative, got {self.error_count}")
        if self.skipped_count < 0:
            raise ValueError(f"skipped_count must be non-negative, got {self.skipped_count}")


@dataclass
class ExtractionResult:
    """
    The complete output of an extraction operation.

    Attributes:
        id: Unique identifier for this extraction result (UUID)
        text: The source text that was extracted
        extracted_entities: Deduplicated list of extracted entities
        layers_executed: Execution details for each layer that ran
        total_duration_ms: Total time spent on extraction (milliseconds)
        created_at: Timestamp when extraction completed

    Raises:
        ValueError: If total_duration_ms is negative
    """

    id: str = field(default_factory=lambda: str(uuid4()))
    text: str = ""
    extracted_entities: list[ExtractedEntity] = field(default_factory=list)
    layers_executed: list[ExtractionLayerResult] = field(default_factory=list)
    total_duration_ms: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        """Validate extraction result invariants."""
        if self.total_duration_ms < 0:
            raise ValueError(
                f"total_duration_ms must be non-negative, got {self.total_duration_ms}"
            )


@dataclass(frozen=True)
class ExtractionRun:
    """
    First-class domain entity representing an extraction operation.

    Tracks an extraction operation from inception through completion,
    recording the pipeline configuration, LLM settings, resource metrics,
    and outcome counts. This entity is immutable once constructed. State
    transitions are represented by constructing new ExtractionRun instances
    with updated field values; the repository manages this lifecycle.

    ARCHITECTURAL NOTE: This entity MUST NOT have a rollback mechanism.
    Unlike ImportRun (which can be rolled back, undoing all changes),
    extraction produces candidate triples that are individually revertable
    via change_events in the versioning context. The ExtractionRun itself
    is a read-only audit record of what was extracted, not a reversible
    operation.

    This entity carries no reference to benchmark runs; that link belongs in
    the benchmark harness (see #698), not in the core data model.

    Attributes:
        id: Unique identifier (UUID as string)
        batch_run_id: Optional reference to the batch run that produced this extraction
            (always None on domain entity; not populated from persistence)
        source_document_uri: Optional URI/filename of the source document
        source_text_hash: SHA256 hash of the extracted-from text (audit)
        pipeline_config_ref: Pipeline configuration slug (e.g., "extraction-single-call")
            Validation that this slug exists is deferred to the repository.
        model: LLM model name (e.g., "gpt-4", "claude-opus")
        temperature: Sampling temperature (0.0–2.0, typically 0.0–1.0)
        tokens_used: Total tokens consumed by the LLM call
        duration_ms: Total wall-clock execution time (milliseconds)
        triples_extracted: Count of triples returned by the LLM API
        triples_committed: Count of triples persisted after review
        status: Current status (pending, completed, failed)
            Status transitions are managed by the repository, not by this entity.
    """

    id: str
    source_document_uri: str | None
    source_text_hash: str
    pipeline_config_ref: str
    model: str
    temperature: float
    tokens_used: int
    duration_ms: int
    triples_extracted: int
    triples_committed: int
    status: ExtractionRunStatus
    batch_run_id: str | None = None

    def __post_init__(self) -> None:
        """Validate extraction run invariants."""
        if not 0.0 <= self.temperature <= 2.0:
            raise ValueError(f"temperature must be between 0.0 and 2.0, got {self.temperature}")
        if self.tokens_used < 0:
            raise ValueError(f"tokens_used must be non-negative, got {self.tokens_used}")
        if self.duration_ms < 0:
            raise ValueError(f"duration_ms must be non-negative, got {self.duration_ms}")
        if self.triples_extracted < 0:
            raise ValueError(
                f"triples_extracted must be non-negative, got {self.triples_extracted}"
            )
        if self.triples_committed < 0:
            raise ValueError(
                f"triples_committed must be non-negative, got {self.triples_committed}"
            )
        if self.triples_committed > self.triples_extracted:
            raise ValueError(
                f"triples_committed ({self.triples_committed}) cannot exceed "
                f"triples_extracted ({self.triples_extracted})"
            )

    @staticmethod
    def create(
        id: str,
        source_document_uri: str | None,
        source_text_hash: str,
        pipeline_config_ref: str,
        model: str,
        temperature: float,
    ) -> ExtractionRun:
        """
        Create a new ExtractionRun with status=PENDING.

        The created run has all metrics zeroed; the repository will update
        these fields as the extraction completes.

        Args:
            id: Unique identifier (UUID string)
            source_document_uri: Optional document URI for audit trail
            source_text_hash: SHA256 hash of source text
            pipeline_config_ref: Pipeline configuration slug
            model: LLM model name
            temperature: Sampling temperature

        Returns:
            New ExtractionRun with status=PENDING, all metrics at 0

        Raises:
            ValueError: If temperature is invalid (not 0.0–2.0)
        """
        return ExtractionRun(
            id=id,
            source_document_uri=source_document_uri,
            source_text_hash=source_text_hash,
            pipeline_config_ref=pipeline_config_ref,
            model=model,
            temperature=temperature,
            tokens_used=0,
            duration_ms=0,
            triples_extracted=0,
            triples_committed=0,
            status=ExtractionRunStatus.PENDING,
        )


@dataclass
class TripleExtractionResult:
    """
    Result of triple extraction from text.

    Attributes:
        triples: List of extracted triple dictionaries
        warnings: List of warnings or validation issues encountered
        metadata: Extraction metadata (model, tokens_used, duration_ms);
            tokens_used counts every LLM response received, also those of an
            extraction that failed
        failure_reason: Why the extraction failed, in which case triples is
            empty; None when it succeeded (an empty success found nothing)
        incomplete_response: True when it failed because an LLM response
            stayed incomplete
        provider_failed: True when it failed because the LLM provider did not
            answer a request (an LLMProviderError). With this flag or
            incomplete_response the failure_reason is written for the caller;
            any other may quote an internal error
        provider_refused: True when that provider failure is one any other
            text would meet too: the provider refuses the model's requests (a
            rejected key, an unknown model) or its rate limit turned every
            attempt away. Never true without provider_failed
    """

    triples: list[dict]
    warnings: list[str]
    metadata: dict[str, int | str]
    failure_reason: str | None = None
    incomplete_response: bool = False
    provider_failed: bool = False
    provider_refused: bool = False


@dataclass(frozen=True)
class Mention:
    """
    Something a text mentions that may be an individual, before it is typed.

    Attributes:
        name: What to call it: for a thing the name the text uses, for a
            statement a short paraphrase
        kind: "thing" (something the text names) or "statement" (something the
            text asserts: a goal, a requirement, a finding)
        quote: The passage that says what it is or states it, as placed in the
            text; None when the passage the LLM quoted is not in the text
        start: Offset of the passage's first character in the text; None when
            the passage was not placed exactly
        end: Offset just past the passage's last character; None with start
    """

    name: str
    kind: str
    quote: str | None = None
    start: int | None = None
    end: int | None = None


@dataclass
class MentionsResult:
    """
    The mentions found in one text (the find stage of find-then-type extraction).

    ``metadata`` and the failure fields read as on TripleExtractionResult: a
    failure_reason means the text was not read, never that it mentions nothing.
    """

    mentions: list[Mention]
    warnings: list[str]
    metadata: dict[str, int | str]
    failure_reason: str | None = None
    incomplete_response: bool = False
    provider_failed: bool = False
    provider_refused: bool = False


@dataclass(frozen=True)
class FoundIndividual:
    """
    An individual found and typed in one call (single-call extraction).

    Attributes:
        mention: What the text calls it and the passage that says what it is,
            placed in the text the call read (kind is "thing")
        class_ref: The reference of its class, as the ontology writes it
    """

    mention: Mention
    class_ref: str


class PreReviewQuestion(str, Enum):
    """A question the pre-review stage asks of an extracted individual."""

    # Is it one item or several?
    SPLIT = "split"
    # Is its class the best fit, compared with the classes it could be?
    RETYPE = "retype"


class PreReviewAnswer(str, Enum):
    """What the pre-review stage answers for one extracted individual."""

    KEEP = "keep"
    SPLIT = "split"
    RETYPE = "retype"
    # It could not decide: a question for the reviewer, nothing changed
    UNSURE = "unsure"


@dataclass(frozen=True)
class PreReviewPart:
    """
    One part of an individual the pre-review stage split: what it is called,
    its class, and its passage (offsets into the text the stage read; None
    when its quote was not found there).
    """

    title: str
    class_ref: str
    quote: str | None = None
    start: int | None = None
    end: int | None = None


@dataclass(frozen=True)
class PreReviewVerdict:
    """
    The pre-review stage's answer for one extracted individual
    (documentation/extraction/experiments/2026-11-22-pre-review-stage.md).

    Attributes:
        answer: Keep, split, retype or unsure
        question: The question the answer is to (keep answers every question asked)
        reasoning: Why, in the stage's words: the deciding sentence of a
            definition, or what the reviewer is asked
        original_title: The individual's title as extracted
        original_class_ref: Its class as extracted
        class_ref: A retype's class
        compared: The class references the stage weighed
        parts: A split's parts (at least two)
        model: The model that answered
    """

    answer: PreReviewAnswer
    question: PreReviewQuestion | None
    reasoning: str
    original_title: str
    original_class_ref: str
    class_ref: str | None = None
    compared: tuple[str, ...] = ()
    parts: tuple[PreReviewPart, ...] = ()
    model: str = ""

    def __post_init__(self) -> None:
        if self.answer is PreReviewAnswer.RETYPE and (
            not self.class_ref or self.class_ref == self.original_class_ref
        ):
            raise ValueError("A retype names a class other than the original")
        if self.answer is PreReviewAnswer.SPLIT and len(self.parts) < 2:
            raise ValueError("A split has at least two parts")
        if self.answer is not PreReviewAnswer.SPLIT and self.parts:
            raise ValueError("Only a split has parts")
        if self.answer is not PreReviewAnswer.RETYPE and self.class_ref is not None:
            raise ValueError("Only a retype names a class")

    @property
    def changes(self) -> bool:
        """Whether the verdict changes the individual (a split or a retype)."""
        return self.answer in (PreReviewAnswer.SPLIT, PreReviewAnswer.RETYPE)


@dataclass
class FoundIndividualsResult:
    """
    The individuals one call found and typed in a text.

    ``metadata`` and the failure fields read as on TripleExtractionResult: a
    failure_reason means the text was not read, never that it holds nothing.
    """

    individuals: list[FoundIndividual]
    warnings: list[str]
    metadata: dict[str, int | str]
    failure_reason: str | None = None
    incomplete_response: bool = False
    provider_failed: bool = False
    provider_refused: bool = False


@dataclass(frozen=True)
class TypingPrompt:
    """
    The prompt that types one mention against a taxonomy's whole class catalog,
    built once per run.

    Attributes:
        system: The system prompt, the catalog included: the same for every
            mention of the run, so a provider can cache it
        user: The user prompt template ({context}, {name}, {quote})
        class_refs: The class references an answer may name, each under its
            lowercased form
    """

    system: str
    user: str
    class_refs: Mapping[str, str]


@dataclass
class TypingResult:
    """
    The class one mention was typed with (the type stage).

    Attributes:
        class_ref: The reference of the class the mention is an instance of;
            None when it is not something to record, or when typing failed
        confidence: How sure the answer is, 0..1
        metadata: model, tokens_used, duration_ms of the call and its retries
        failure_reason and the three flags: as on TripleExtractionResult. A
            failure_reason means the mention was not typed, never that it is
            not something to record.
    """

    class_ref: str | None
    confidence: float
    metadata: dict[str, int | str]
    failure_reason: str | None = None
    incomplete_response: bool = False
    provider_failed: bool = False
    provider_refused: bool = False


@dataclass(frozen=True)
class RecognitionPreviewHit:
    """
    A preview of what would happen if an extracted individual mention were applied.

    This represents a mention from an extraction run and whether/how it would match
    an existing ontology individual if the run were applied. Used by the recognition
    preview endpoint to report recognition results without writing any data.

    Attributes:
        mention_label: The extracted mention's surface text
        resolved_individual_id: ID of the matched existing individual, or None if no match
        resolved_individual_title: Canonical title of the matched individual, or None
        match_method: Match method when resolved ("exact", "vector", "llm"), or None
        match_score: Confidence of the match (0.0–1.0), or None if no match
        will_match_existing: True if the mention would match an existing individual,
            False if it would be created as new
        candidate_class_ids: List of class IDs that drove this recognition match decision

    Raises:
        ValueError: If match_score is not None and not 0.0–1.0, or if resolved_individual_id
            and resolved_individual_title are inconsistent with match_method
    """

    mention_label: str
    resolved_individual_id: str | None
    resolved_individual_title: str | None
    match_method: str | None
    match_score: float | None
    will_match_existing: bool
    candidate_class_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate recognition preview hit invariants."""
        if self.match_score is not None and not (0.0 <= self.match_score <= 1.0):
            raise ValueError(f"match_score must be 0.0–1.0 or None, got {self.match_score}")
        if self.will_match_existing:
            if not self.resolved_individual_id or not self.resolved_individual_title:
                raise ValueError(
                    "will_match_existing=True requires both resolved_individual_id "
                    "and resolved_individual_title"
                )
            if self.match_method not in ("exact", "vector", "llm"):
                raise ValueError(
                    f"will_match_existing=True requires valid match_method, got {self.match_method}"
                )
        else:
            if self.resolved_individual_id or self.resolved_individual_title:
                raise ValueError(
                    "will_match_existing=False requires no resolved_individual_id/title"
                )
            if self.match_method or self.match_score is not None:
                raise ValueError("will_match_existing=False requires no match_method/score")


@dataclass(frozen=True)
class RecognitionPreviewResult:
    """
    Result of a recognition preview operation.

    This represents the output of preview_recognition(), containing the set of
    mentions that passed the confidence threshold and were sent for recognition,
    along with a count of mentions that were skipped due to low confidence.

    Attributes:
        hits: List of RecognitionPreviewHit entities reporting match status for
            mentions that passed the confidence threshold
        skipped_count: Number of unique individual mentions that were skipped
            because their confidence was below the confidence_threshold
    """

    hits: list[RecognitionPreviewHit]
    skipped_count: int

    def __post_init__(self) -> None:
        """Validate recognition preview result invariants."""
        if self.skipped_count < 0:
            raise ValueError(f"skipped_count must be non-negative, got {self.skipped_count}")
