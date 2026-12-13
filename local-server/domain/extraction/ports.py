"""
Extraction domain ports (interfaces).

Protocol definitions for external dependencies required by the extraction domain,
plus value objects used in port contracts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Protocol, Sequence

if TYPE_CHECKING:
    from domain.extraction.entities import ExtractionResult, ExtractionRun
    from domain.extraction.sources import (
        FetchedPage,
        Source,
        SourceKind,
        SourceStatus,
        SourceText,
    )


# ============================================================================
# Value types used in port contracts
# ============================================================================


@dataclass(frozen=True)
class NLPEntity:
    """
    A named entity identified by an NLP processor.

    Attributes:
        text: The literal text of the entity in the source document
        label: The entity type label (e.g., 'ORG', 'PERSON', 'GPE')
        start: Character offset where entity begins
        end: Character offset where entity ends
        confidence: Confidence score from 0.0 to 1.0
        linked_uri: Optional URI linking to external knowledge base

    Raises:
        ValueError: If confidence is not 0.0-1.0 or end < start
    """

    text: str
    label: str
    start: int
    end: int
    confidence: float
    linked_uri: str | None = None

    def __post_init__(self) -> None:
        """Validate NLP entity invariants."""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")
        if self.end < self.start:
            raise ValueError(f"end must be >= start, got start={self.start}, end={self.end}")


@dataclass(frozen=True)
class NLPResult:
    """
    Complete output from NLP processing.

    Attributes:
        tokens: List of tokenized words/phrases
        entities: Named entities identified in the text
        noun_chunks: List of noun phrases extracted from the text
        language: Detected language code (e.g., 'en', 'es')
    """

    tokens: tuple[str, ...]
    entities: list[NLPEntity]
    noun_chunks: list[str]
    language: str


@dataclass(frozen=True)
class ReferenceResult:
    """
    A single search result from a reference source.

    Attributes:
        uri: Unique URI for this resource
        label: Human-readable label or title
        description: Optional longer description
        confidence: Confidence score from 0.0 to 1.0
        source: Which reference source returned this result

    Raises:
        ValueError: If confidence is not 0.0-1.0
    """

    uri: str
    label: str
    description: str | None = None
    confidence: float = 1.0
    source: str = ""

    def __post_init__(self) -> None:
        """Validate reference result invariants."""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")


@dataclass(frozen=True)
class ReferenceRelation:
    """
    A relationship between concepts in a reference source.

    Attributes:
        subject_uri: URI of the source concept
        predicate: Type of relationship (e.g., 'narrower', 'broader')
        object_uri: URI of the target concept
        weight: Optional strength/confidence weight for the relation
        source: Which reference source this relation comes from
    """

    subject_uri: str
    predicate: str
    object_uri: str
    weight: float | None = None
    source: str = ""


@dataclass(frozen=True)
class RecognitionMatch:
    """
    An existing graph individual that an extracted mention was resolved to.

    Attributes:
        individual_id: ID of the matched existing individual.
        title: The individual's canonical title — the label recognition
            adopts when it resolves a mention to this node.
        score: Confidence the match was accepted at, 0.0-1.0. 1.0 for an
            exact-label match; the vector cosine similarity for a vector or
            LLM-tiebreak resolution.
        method: Which cascade tier produced the match — an exact label match,
            a clear vector-similarity winner (including the no-LLM ambiguous
            fallback, still a vector-based pick), or an LLM tiebreak among
            near-equal candidates.

    Raises:
        ValueError: If score is not 0.0-1.0
    """

    individual_id: str
    title: str
    score: float
    method: Literal["exact", "vector", "llm"]

    def __post_init__(self) -> None:
        """Validate recognition match invariants."""
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"score must be 0.0-1.0, got {self.score}")


# ============================================================================
# Port interfaces (Protocols)
# ============================================================================


class NLPProcessor(Protocol):
    """
    Port for natural language processing.

    Implementations provide entity extraction, tokenization, and
    language detection capabilities.
    """

    def process(self, text: str) -> NLPResult:
        """
        Perform full NLP processing on text.

        Args:
            text: Text to process

        Returns:
            NLPResult with tokens, entities, and language
        """
        ...

    def extract_entities(self, text: str) -> list[NLPEntity]:
        """
        Extract named entities from text.

        Args:
            text: Text to process

        Returns:
            List of NLPEntity objects found in the text
        """
        ...

    def is_ready(self) -> bool:
        """
        Check if the processor is ready to use.

        Returns:
            True if initialized and ready, False otherwise
        """
        ...


class ReferenceSource(Protocol):
    """
    Port for external reference knowledge sources.

    Implementations provide search and relationship retrieval from
    sources like ConceptNet, DBpedia, Wikidata, or schema.org.
    """

    @property
    def source_name(self) -> str:
        """
        Get the name of this reference source.

        Returns:
            Human-readable name (e.g., 'ConceptNet', 'DBpedia')
        """
        ...

    def search(self, term: str, limit: int = 10) -> list[ReferenceResult]:
        """
        Search for entities matching a term.

        An empty list means the source answered and has no match. A source that
        cannot be queried raises instead, so callers can tell the two apart.

        Args:
            term: Search query
            limit: Maximum number of results

        Returns:
            List of matching ReferenceResult objects
        """
        ...

    def get_relations(self, uri: str, limit: int = 10) -> list[ReferenceRelation]:
        """
        Get relationships connected to a URI.

        As with search(), a source that cannot be queried raises rather than
        returning an empty list.

        Args:
            uri: URI of the resource to find relations for
            limit: Maximum number of relations

        Returns:
            List of ReferenceRelation objects
        """
        ...

    def is_available(self) -> bool:
        """
        Check if this source is available.

        Returns:
            True if the source can be queried, False otherwise
        """
        ...

    async def search_async(self, term: str, limit: int = 10) -> list[ReferenceResult]:
        """
        Search for entities matching a term asynchronously.

        Async variant of search(). Implementations must ensure this method
        does not block the event loop, typically by delegating to the
        synchronous search() method via an executor.

        Args:
            term: Search query
            limit: Maximum number of results

        Returns:
            List of matching ReferenceResult objects
        """
        ...

    async def get_relations_async(self, uri: str, limit: int = 10) -> list[ReferenceRelation]:
        """
        Get relationships connected to a URI asynchronously.

        Async variant of get_relations(). Implementations must ensure this method
        does not block the event loop, typically by delegating to the
        synchronous get_relations() method via an executor.

        Args:
            uri: URI of the resource to find relations for
            limit: Maximum number of relations

        Returns:
            List of ReferenceRelation objects
        """
        ...

    async def is_available_async(self) -> bool:
        """
        Check if this source is available asynchronously.

        Async variant of is_available(). Implementations must ensure this method
        does not block the event loop, typically by delegating to the
        synchronous is_available() method via an executor.

        Returns:
            True if the source can be queried, False otherwise
        """
        ...


class IndividualRecognizer(Protocol):
    """
    Port for resolving an extracted individual mention to an existing graph node.

    Entity resolution ("does this individual already exist?") kept as its own
    port — separate from ExtractionService's inline recognition logic — so the
    match cascade can be tuned and observed independently. Implementations run
    a three-tier cascade over the candidate classes: an exact label match
    returns immediately, a single clear vector-similarity winner returns
    immediately, and multiple candidates within a small score band of each
    other trigger an LLM tiebreak (degrading to the highest-scoring candidate
    when no LLM is configured or no model is named).
    """

    def recognize(
        self,
        label: str,
        context: str,
        class_ids: Sequence[str],
        taxonomy_id: str | None = None,
        threshold: float | None = None,
        dataset_id: str | None = None,
        model: str | None = None,
    ) -> RecognitionMatch | None:
        """
        Resolve an extracted mention to an existing individual, or None.

        Args:
            label: The extracted mention's surface text (e.g. "K8s").
            context: Surrounding text (e.g. the mention's sentence) offered to
                an LLM tiebreak to disambiguate near-equal candidates.
            class_ids: Candidate classes to scope the search to — matching is
                restricted to individuals instantiating at least one of these.
                Cross-class matching is out of scope for this port's first
                adapter, but the signature does not preclude it later.
            taxonomy_id: Optional taxonomy to further scope candidates within.
                Reserved for a future multi-taxonomy index; the first adapter
                does not filter on it.
            threshold: Minimum similarity (0.0-1.0) a vector or LLM-tiebreak
                resolution must clear to be accepted. Defaults to the
                implementation's own configured value when omitted, kept
                independent of any class-grounding similarity threshold used
                elsewhere in extraction.
            dataset_id: Match only individuals of this dataset (None: any).
                Datasets share classes, so "API Gateway" in one platform's
                dataset must not resolve to another's.
            model: The model the LLM tiebreak asks: the recognition_model of
                the configuration of the run whose mention this is. None: no
                tiebreak call is made and a tie goes to the top candidate.

        Returns:
            A RecognitionMatch on resolution, or None when no existing
            individual is confidently identified as the same entity.
        """
        ...


class ExtractionRepository(Protocol):
    """
    Port for persistence of extraction results.

    Implementations store and retrieve extraction results, processing metrics,
    and related extraction pipeline artifacts.
    """

    def save_extraction_result(self, result: ExtractionResult) -> ExtractionResult:
        """
        Save an extraction result to persistent storage.

        Args:
            result: The ExtractionResult to save

        Returns:
            The saved ExtractionResult (may have updated metadata like id or timestamp)
        """
        ...

    def get_extraction_result(self, result_id: str) -> ExtractionResult | None:
        """
        Retrieve an extraction result by ID.

        Args:
            result_id: The ID of the extraction result

        Returns:
            The ExtractionResult or None if not found
        """
        ...

    def list_extraction_results(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> Sequence[ExtractionResult]:
        """
        List extraction results with pagination.

        Args:
            limit: Maximum number of results to return
            offset: Number of results to skip

        Returns:
            Sequence of ExtractionResult objects
        """
        ...


class ExtractionRunRepository(Protocol):
    """
    Port for persistence of extraction runs.

    Implementations store and retrieve extraction run records, which track
    extraction operations from initiation through completion, including
    pipeline configuration, LLM settings, and resource metrics.
    """

    def save_extraction_run(self, run: ExtractionRun) -> ExtractionRun:
        """
        Save an extraction run to persistent storage.

        Args:
            run: The ExtractionRun to save

        Returns:
            The saved ExtractionRun
        """
        ...

    def get_extraction_run(self, run_id: str) -> ExtractionRun | None:
        """
        Retrieve an extraction run by ID.

        Args:
            run_id: The ID of the extraction run

        Returns:
            The ExtractionRun or None if not found
        """
        ...

    def list_extraction_runs(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> Sequence[ExtractionRun]:
        """
        List extraction runs with pagination.

        Args:
            limit: Maximum number of results to return
            offset: Number of results to skip

        Returns:
            Sequence of ExtractionRun objects
        """
        ...

    def update_extraction_run(self, run: ExtractionRun) -> ExtractionRun:
        """
        Update an existing extraction run.

        Args:
            run: The ExtractionRun with updated fields

        Returns:
            The updated ExtractionRun
        """
        ...


# ============================================================================
# Sources (#1551)
# ============================================================================


class SourceRepository(Protocol):
    """Port for storing sources: files, web pages and text extraction reads."""

    def save(self, source: Source) -> Source:
        """Insert a source, or replace the one with its id; returns it as stored."""
        ...

    def get(self, source_id: str) -> Source | None:
        """A source by id, with its text, removed or not; None if there is none."""
        ...

    def list_sources(
        self,
        taxonomy_id: str | None = None,
        dataset_id: str | None = None,
        status: SourceStatus | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Source]:
        """
        Sources matching every filter given, newest first, without removed ones.

        Listed sources come WITHOUT their text (`text` is ""): `get` one for
        its text, and never `save` a listed source, which would erase it.
        """
        ...

    def count_sources(
        self,
        taxonomy_id: str | None = None,
        dataset_id: str | None = None,
        status: SourceStatus | None = None,
    ) -> int:
        """How many sources list_sources would return without a limit."""
        ...


class SourceReader(Protocol):
    """Port for reading one format's text, with its page and heading offsets."""

    def read(self, data: bytes) -> SourceText:
        """
        Read a file's text.

        Raises:
            SourceFailedError: If the file can't be read (no_text for a PDF with
                no text layer, for instance)
        """
        ...


class PageFetcher(Protocol):
    """Port for fetching one web page (http or https; no links followed)."""

    def fetch(self, url: str, max_bytes: int) -> FetchedPage:
        """
        Fetch a URL's body.

        Raises:
            SourceFailedError: too_large past max_bytes, fetch_failed otherwise
        """
        ...


class SourceFileStore(Protocol):
    """Port for keeping a source's original file beside the workspace databases."""

    def save(self, source_id: str, kind: SourceKind, data: bytes) -> None:
        """Keep a source's original."""
        ...

    def delete(self, source_id: str) -> None:
        """Delete a source's original, if one is kept."""
        ...
