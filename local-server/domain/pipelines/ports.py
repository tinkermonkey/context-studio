"""
Port interfaces (protocols) for the Pipeline Management bounded context.

Ports define contracts for external adapters (persistence, embedding, events, etc.).
Using typing.Protocol enables structural subtyping — implementations need not
explicitly inherit from these protocols.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal, Mapping, Protocol, Sequence

from .entities import (
    Batch,
    BatchStatus,
    PipelineRun,
    PipelineRunStatus,
    PipelineType,
    SourceRun,
    StageProgress,
)

if TYPE_CHECKING:
    from domain.extraction.entities import (
        FoundIndividual,
        FoundIndividualsResult,
        Mention,
        MentionsResult,
        TypingPrompt,
        TypingResult,
    )
    from domain.extraction.attribute_values import AttributeTarget, AttributeValuesResult
    from domain.extraction.pre_review import PreReviewResult

# ============================================================================
# LLM provider value types and port
# ============================================================================


@dataclass(frozen=True)
class LLMResponse:
    """
    Response from an LLM completion request.

    Attributes:
        content: The generated text response
        tokens_in: Count of input tokens consumed
        tokens_out: Count of output tokens generated
        duration_ms: Time spent processing the request in milliseconds
        finish_reason: Reason the model stopped (e.g., 'stop', 'length')
        model: Name of the model that generated the response
        tokens_cached: How many of tokens_in the provider read from its prompt
            cache (0 for a provider that reports none)
    """

    content: str
    tokens_in: int
    tokens_out: int
    duration_ms: float
    finish_reason: str
    model: str
    tokens_cached: int = 0


class LLMProvider(Protocol):
    """Port for LLM completion and model introspection."""

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 2000,
        response_format: Literal["json", "text"] | None = None,
        timeout: float | None = None,
        seed: int | None = None,
        effort: str | None = None,
    ) -> LLMResponse:
        """
        Request a completion from an LLM.

        ``effort`` asks a model that thinks before it answers how much to think
        ("low", "medium", "high", "xhigh" or "max"); None leaves the model's
        default, and a provider whose requests have no such setting ignores
        it. A caller that names none need not pass it.

        A provider may cache the system prompt, so a caller that makes many
        calls with one long system prompt should keep it the same, byte for
        byte, and put what varies in the user prompt. tokens_in counts every
        input token of the response, cached or not.

        complete and forget may be called from several threads at once (a
        pipeline that types many mentions asks side by side), so a provider
        that keeps state between calls, a response cache for one, must be
        safe for that.

        Raises:
            LLMTransientError: The same request may be answered if made again
                (a server error, a timeout); an LLMRateLimitError for a rate limit
            LLMRequestRefusedError: Neither this nor any other request for the
                model will be answered (a rejected key, an unknown model)
            LLMProviderError: Another failure of a known kind, not worth asking
                again (the provider's client already retried it). Like the two
                above, its message is written for the run's caller
            Exception: Any other failure, of a kind the provider does not know
        """
        ...

    async def complete_async(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 2000,
        response_format: Literal["json", "text"] | None = None,
        timeout: float | None = None,
        seed: int | None = None,
    ) -> LLMResponse:
        """Request a completion from an LLM (async version)."""
        ...

    def forget(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 2000,
        response_format: Literal["json", "text"] | None = None,
    ) -> None:
        """
        Drop any response the provider keeps for this request, so the next
        identical request asks the model. A caller that found a response
        unusable calls this before asking again; only the caller knows what it
        needed. A provider that keeps no responses does nothing.
        """
        ...

    def is_model_available(self, model: str) -> bool:
        """Check if a specific model is available."""
        ...

    def list_available_models(self) -> list[str]:
        """Get list of available model identifiers."""
        ...


class TripleExtractionResult(Protocol):
    """
    Result returned by ExtractionPort.extract_triples().

    Matches the shape of domain.extraction.entities.TripleExtractionResult
    without importing it, breaking the cross-context dependency.
    """

    triples: list[dict]
    warnings: list[str]
    metadata: dict[str, Any]
    # Why the extraction failed (its triples are then empty); None when it succeeded
    failure_reason: str | None
    # True when it failed because an LLM response stayed incomplete
    incomplete_response: bool
    # True when it failed because the LLM provider did not answer a request. With
    # this flag or incomplete_response the failure_reason is written for the
    # caller, while any other may quote an internal error
    provider_failed: bool
    # True when that provider failure is one any other text would meet too: the
    # provider refuses the model's requests (a rejected key, an unknown model)
    # or its rate limit turned every attempt away. Never true without provider_failed
    provider_refused: bool


class ExtractionPort(Protocol):
    """
    Port describing what the pipelines context needs from the extraction context.

    Decouples IndividualExtractionOrchestrator from the concrete ExtractionService.
    Any object that exposes extract_triples() with this signature satisfies the protocol.
    """

    def extract_triples(
        self,
        text: str,
        ontology_id: str,
        model: str,
        temperature: float,
        stage_prompts: Mapping[str, Any] | None = None,
        dataset_id: str | None = None,
        max_tokens: int | None = None,
        configuration_ref: str | None = None,
    ) -> TripleExtractionResult:
        """
        Extract RDF triples from text scoped to a specific ontology.

        stage_prompts are a configuration's prompt overrides (stage key ->
        {"system", "user"}); None uses the default prompts. dataset_id scopes
        recognition to the dataset the run extracts into. max_tokens is the
        most output tokens one LLM call may produce (here and in the calls
        below); None leaves each stage its own limit. configuration_ref is
        the run's configuration, recorded with the extraction.
        """
        ...

    # Find-then-type extraction: the calls FindThenTypeOrchestrator makes in
    # place of extract_triples (see domain/extraction/find_then_type.py).

    def find_mentions(
        self,
        text: str,
        ontology_id: str,
        model: str,
        temperature: float,
        stage_prompts: Mapping[str, Any] | None = None,
        max_tokens: int | None = None,
    ) -> "MentionsResult":
        """
        List what a text mentions, typing nothing: one LLM call. A
        failure_reason on the result means the text was not read.
        """
        ...

    def typing_prompt(
        self, ontology_id: str, stage_prompts: Mapping[str, Any] | None = None
    ) -> "TypingPrompt":
        """The prompt that types a run's mentions (the whole class catalog), built once."""
        ...

    def type_mention(
        self,
        prompt: "TypingPrompt",
        context: str,
        mention: "Mention",
        model: str,
        temperature: float,
        max_tokens: int | None = None,
    ) -> "TypingResult":
        """
        Type one mention: one LLM call that reads nothing but its arguments,
        so calls can be made from several threads at once. A class_ref of None
        with no failure_reason means the mention is not something to record.
        """
        ...

    def find_individuals(
        self,
        text: str,
        ontology_id: str,
        model: str,
        temperature: float,
        stage_prompts: Mapping[str, Any] | None = None,
        max_tokens: int | None = None,
        effort: str | None = None,
    ) -> "FoundIndividualsResult":
        """
        Find and type every individual of a text in one call against the
        whole class catalog (SingleCallOrchestrator). effort is how much the
        model thinks; None leaves its default. A failure_reason on the result
        means the text was not read.
        """
        ...

    def review_individuals(
        self,
        text: str,
        individuals: "Sequence[FoundIndividual]",
        ontology_id: str,
        model: str,
        temperature: float,
        max_tokens: int | None = None,
        effort: str | None = None,
    ) -> "PreReviewResult":
        """
        Review a text's extracted individuals in one call against the whole
        class catalog (the pre_review stage): split one that names several
        things, retype one whose class is not the best fit. A failure_reason
        on the result means nothing was reviewed.
        """
        ...

    def fill_attributes(
        self,
        targets: "Sequence[AttributeTarget]",
        ontology_id: str,
        model: str,
        temperature: float,
        max_tokens: int | None = None,
        effort: str | None = None,
    ) -> "AttributeValuesResult":
        """
        Set the attribute values the passages of typed individuals state (the
        fill_attributes stage). A batch that could not be read leaves its
        individuals without values and a warning on the result says so.
        """
        ...

    def relate(
        self,
        text: str,
        typing_triples: list[dict[str, Any]],
        ontology_id: str,
        model: str,
        temperature: float,
        stage_prompts: Mapping[str, Any] | None = None,
        max_tokens: int | None = None,
    ) -> TripleExtractionResult:
        """
        State the relationships a text asserts between the individuals of the
        given typing triples: one LLM call (none with fewer than two).
        """
        ...

    def recognize(
        self, triples: list[dict[str, Any]], ontology_id: str, dataset_id: str | None = None
    ) -> list[dict[str, Any]]:
        """Resolve the triples' individuals to existing graph nodes, in the given order."""
        ...


PipelineRunList = list[PipelineRun]
BatchList = list[Batch]
ChangeEventDictList = list[dict[str, Any]]


class PipelineRunRepository(Protocol):
    """
    Port for persisting and retrieving pipeline run entities.

    Handles all data access for pipeline runs, including creation, updates,
    status queries, and change_events correlation.
    """

    def create(
        self,
        batch_run_id: str,
        pipeline_type: PipelineType,
        implementation_id: str,
        configuration_ref: str,
        configuration_slug: str,
        configuration_version: int,
        specific_data: dict[str, Any] | None = None,
    ) -> PipelineRun:
        """
        Create a new pipeline run and persist it.

        Args:
            batch_run_id: ID of the batch this run belongs to
            pipeline_type: Type of pipeline
            implementation_id: Implementation identifier
            configuration_ref: Configuration reference (the full ref)
            configuration_slug: Configuration slug part
            configuration_version: Configuration version part
            specific_data: Type-specific fields

        Returns:
            Domain entity
        """
        ...

    def get(self, run_id: str) -> PipelineRun | None:
        """
        Retrieve a pipeline run by ID.

        Args:
            run_id: Pipeline run ID

        Returns:
            Domain entity if found, None otherwise
        """
        ...

    def list(self) -> PipelineRunList:
        """
        List all pipeline runs.

        Returns:
            List of all domain entities
        """
        ...

    def list_by_status(self, status: PipelineRunStatus) -> PipelineRunList:
        """
        List all pipeline runs with a specific status.

        Args:
            status: PipelineRunStatus to filter by

        Returns:
            List of domain entities
        """
        ...

    def list_by_type(self, pipeline_type: PipelineType) -> PipelineRunList:
        """
        List all pipeline runs of a specific type.

        Args:
            pipeline_type: PipelineType to filter by

        Returns:
            List of domain entities
        """
        ...

    def update_status(self, run_id: str, status: PipelineRunStatus) -> bool:
        """
        Update a pipeline run's status.

        When status is PENDING, implementations must ensure failure_reason is cleared to maintain
        the invariant that failure_reason is None when status is PENDING.

        Args:
            run_id: Pipeline run ID
            status: New status

        Returns:
            True if updated, False if not found
        """
        ...

    def update_summaries(
        self,
        run_id: str,
        input_summary: dict[str, Any] | None = None,
        output_summary: dict[str, Any] | None = None,
        llm_metadata: dict[str, Any] | None = None,
    ) -> bool:
        """
        Update pipeline run summaries and metadata.

        Args:
            run_id: Pipeline run ID
            input_summary: Input metadata dict
            output_summary: Output counts/metrics dict
            llm_metadata: LLM metadata dict of the run's current attempt; what
                earlier attempts of a re-queued run recorded is kept beside it

        Returns:
            True if updated, False if not found
        """
        ...

    def get_change_events_for_run(self, run_id: str) -> ChangeEventDictList:
        """
        Get all change_events correlated with a pipeline run via batch_run_id.

        Args:
            run_id: Pipeline run ID

        Returns:
            List of change_event dicts
        """
        ...

    def list_by_batch_id(self, batch_id: str) -> PipelineRunList:
        """
        List all pipeline runs in a specific batch.

        Args:
            batch_id: Batch ID

        Returns:
            List of domain entities
        """
        ...

    def list_filtered(
        self,
        pipeline_type: PipelineType | None = None,
        status: PipelineRunStatus | None = None,
        implementation_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        applied: bool | None = None,
        example_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[PipelineRunList, int]:
        """
        List pipeline runs with DB-level filtering and pagination.

        Args:
            pipeline_type: Filter by pipeline type
            status: Filter by status
            implementation_id: Filter by implementation ID
            start_date: Include only runs created on or after this UTC datetime
            end_date: Include only runs created on or before this UTC datetime
            applied: Filter by applied status (True for applied, False for not-applied)
            example_id: Only runs started from this library example
            limit: Maximum number of rows to return
            offset: Number of rows to skip (for pagination)

        Returns:
            Tuple of (page of domain entities, total matching count)
        """
        ...

    def update_running_status(self, run_id: str, started_at: datetime) -> bool:
        """
        Atomically update status to RUNNING and set started_at timestamp.

        Args:
            run_id: Pipeline run ID
            started_at: Started timestamp

        Returns:
            True if updated, False if not found
        """
        ...

    def update_failure_info(
        self,
        run_id: str,
        failure_reason: str,
        output_summary: dict[str, Any] | None = None,
    ) -> bool:
        """
        Atomically update status to FAILED, set failure_reason, and optionally
        update output_summary.

        Args:
            run_id: Pipeline run ID
            failure_reason: Failure reason string
            output_summary: Output metadata dict (optional)

        Returns:
            True if updated, False if not found
        """
        ...

    def update_started_at(self, run_id: str, started_at: datetime) -> bool:
        """
        Update a pipeline run's started_at timestamp.

        Args:
            run_id: Pipeline run ID
            started_at: Started timestamp

        Returns:
            True if updated, False if not found
        """
        ...

    def update_failure_reason(self, run_id: str, failure_reason: str) -> bool:
        """
        Update a pipeline run's failure_reason.

        Args:
            run_id: Pipeline run ID
            failure_reason: Failure reason string

        Returns:
            True if updated, False if not found
        """
        ...


class BatchRepository(Protocol):
    """
    Port for persisting and retrieving batch entities.

    Handles batch lifecycle management, including creation, status updates,
    and retrieval of batch-level information.
    """

    def create(self) -> Batch:
        """
        Create a new batch and persist it.

        Returns:
            Domain entity with status=PENDING
        """
        ...

    def get(self, batch_id: str) -> Batch | None:
        """
        Retrieve a batch by ID.

        Args:
            batch_id: Batch ID

        Returns:
            Domain entity if found, None otherwise
        """
        ...

    def list(self) -> BatchList:
        """
        List all batches.

        Returns:
            List of all domain entities
        """
        ...

    def list_by_status(self, status: BatchStatus) -> BatchList:
        """
        List all batches with a specific status.

        Args:
            status: BatchStatus to filter by

        Returns:
            List of domain entities
        """
        ...

    def update_status(self, batch_id: str, status: BatchStatus) -> bool:
        """
        Update a batch's status.

        Args:
            batch_id: Batch ID
            status: New status

        Returns:
            True if updated, False if not found
        """
        ...

    def update_started_at(self, batch_id: str) -> bool:
        """
        Update a batch's started_at timestamp (PENDING -> RUNNING transition).

        Args:
            batch_id: Batch ID

        Returns:
            True if updated, False if not found
        """
        ...

    def update_completed_at(self, batch_id: str) -> bool:
        """
        Update a batch's completed_at timestamp (terminal state transition).

        Args:
            batch_id: Batch ID

        Returns:
            True if updated, False if not found
        """
        ...

    def compute_aggregate_status(self, batch_id: str) -> BatchStatus:
        """
        Compute batch status from child pipeline runs.

        Batch status priority (when all runs are terminal):
        1. COMPLETED: At least one run is COMPLETED
        2. CANCELLED: No runs COMPLETED, but at least one CANCELLED
        3. FAILED: All runs are FAILED

        Batch status transitions:
        - PENDING: No child runs started yet, or all runs still PENDING
        - RUNNING: At least one run is RUNNING
        - COMPLETED: All runs terminal, at least one COMPLETED (highest priority)
        - CANCELLED: All runs terminal, no COMPLETED, at least one CANCELLED
        - FAILED: All runs terminal, all FAILED (lowest priority)

        Args:
            batch_id: Batch ID

        Returns:
            Computed BatchStatus (does not update database)
        """
        ...

    def get_run_counts(self, batch_id: str) -> dict[str, int]:
        """
        Get count of runs in each status for a batch.

        Args:
            batch_id: Batch ID

        Returns:
            Dict with keys: pending, running, completed, failed, cancelled
        """
        ...


class PipelineRunStatusWriter(Protocol):
    """Port for writing pipeline run status to persistence.

    Narrower interface than PipelineRunRepository — orchestrators use this
    to update run status at the start of execution without depending on the
    full repository contract.
    """

    def update_running_status(self, run_id: str, started_at: datetime) -> bool:
        """Update run status to RUNNING with started_at timestamp."""
        ...

    def update_progress(
        self,
        run_id: str,
        items_done: int,
        items_total: int | None,
        stage: StageProgress | None = None,
    ) -> bool:
        """
        Record how many work items the run has finished, out of how many, and
        with ``stage`` the stage it is in, in the same write: a reader never
        sees the one without the other. Without ``stage`` the run's stage is
        left as it is.
        """
        ...


class PipelineRunSubmitter(Protocol):
    """Port for queueing a pipeline run to execute in the background."""

    def submit(
        self,
        pipeline_type: PipelineType,
        implementation_id: str | None,
        configuration_ref: str | None,
        input_data: dict[str, Any],
    ) -> PipelineRun:
        """
        Store a PENDING run with its input for a worker to execute; return it.
        An implementation or configuration left None is the default one (see
        domain/pipelines/selection.py).

        Raises:
            PipelineSelectionError: If what was named cannot be selected
        """
        ...


class SourceRunReader(Protocol):
    """Port for finding the extraction runs on sources."""

    def list_source_runs(self, source_ids: list[str]) -> list[SourceRun]:
        """Every extraction run on these sources (light columns only), in no particular order."""
        ...
