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
