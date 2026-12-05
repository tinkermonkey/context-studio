"""
Domain entities for the LLM Pipeline Management bounded context.

PipelineRun and its per-type subclasses represent execution records for
knowledge extraction and refinement pipelines. They use inheritance to
share common fields while maintaining type-specific fields.

Architectural note: These entities are immutable (frozen dataclasses).
State transitions are represented by constructing new instances; the
repository manages persistence. Pipeline runs produce audit records
(change_events) that are individually revertable; the run itself is
not rolled back.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class PipelineRunStatus(str, Enum):
    """Status of a pipeline run."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    # The server stopped while the run was RUNNING; resume re-queues it
    INTERRUPTED = "interrupted"


class BatchStatus(str, Enum):
    """Status of a batch."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PipelineType(str, Enum):
    """Enumeration of pipeline types."""

    NO_OP = "no_op"
    INDIVIDUAL_EXTRACTION = "individual_extraction"
    SCHEMA_EXTRACTION = "schema_extraction"
    SCHEMA_NODE_GROUNDING = "schema_node_grounding"
    SCHEMA_NODE_DEFINITION_REFINEMENT = "schema_node_definition_refinement"
    SCHEMA_NODE_CONNECTION_REFINEMENT = "schema_node_connection_refinement"
    SCHEMA_RELATIONSHIP_REFLECTION = "schema_relationship_reflection"
    CLAIM_TRIAGE = "claim_triage"
    NOTES_TO_CLAIMS = "notes_to_claims"
    ADVOCATE_REVIEW = "advocate_review"
    LITMUS_DRAFTING = "litmus_drafting"


@dataclass(frozen=True)
class Batch:
    """
    Domain entity for a batch of pipeline runs.

    A batch is a container for one or more pipeline runs, providing lifecycle
    management and aggregated status. Each batch has its own UUID identity,
    independent of any single run. A batch transitions through states as its
    child runs complete, fail, or are cancelled.

    Attributes:
        id: Unique identifier (UUID as string)
        status: Current batch status (pending | running | completed | failed | cancelled)
        created_at: UTC timestamp of batch creation
        started_at: UTC timestamp when transitioned to RUNNING (None if not started)
        completed_at: UTC timestamp when transitioned to terminal state (None if not done)
        last_updated: UTC timestamp of last status change or run update
    """

    id: str = field(default_factory=lambda: str(uuid4()))
    status: BatchStatus = BatchStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    completed_at: datetime | None = None
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def create(cls, created_at: datetime | None = None) -> "Batch":
        """Create a new batch with status=PENDING."""
        now = created_at or datetime.now(timezone.utc)
        return cls(
            id=str(uuid4()),
            status=BatchStatus.PENDING,
            created_at=now,
            last_updated=now,
        )


@dataclass(frozen=True)
class PipelineRun:
    """
    Base domain entity for all pipeline runs.

    Tracks a pipeline execution from inception through completion,
    recording the pipeline type, implementation, configuration,
    and LLM metadata. This entity is immutable once constructed.

    A pipeline run belongs to a batch (identified by batch_id), which provides
    lifecycle management and status aggregation across multiple runs.

    Attributes:
        id: Unique identifier (UUID as string)
        batch_run_id: Batch identifier (FK to batches.id)
        pipeline_type: Discriminator (individual_extraction | schema_extraction | ...)
        implementation_id: Reference to registered implementation
        configuration_ref: Primary user-facing configuration identifier
        configuration_slug: Configuration slug part (non-null, immutable; used with
            configuration_version to uniquely identify a pinned configuration)
        configuration_version: Configuration version part (non-null, immutable; used with
            configuration_slug to uniquely identify a pinned configuration)
        input_summary: JSON dict with input metadata (small)
        output_summary: JSON dict with output counts and metrics
        llm_metadata: JSON dict with what the model calls of the run's current
            attempt cost (model, tokens_used, duration_ms; the keys depend on the
            pipeline type). On a re-queued run, earlier_attempts lists what each
            earlier attempt recorded here, oldest first
        status: Current status (pending | running | completed | failed | cancelled)
        created_at: UTC timestamp of run creation
        started_at: UTC timestamp when run actually started executing (RUNNING status)
        failure_reason: String description of failure reason if status=FAILED
        source_text: Input text the run extracted from (None for pipeline types
            without a text input); provenance span offsets index into it
        items_done: Work items finished so far (None until the run reports progress)
        items_total: Work items the run will process (None until known)
        stage: The stage the run last reported being in: the key of one of its
            implementation's stages (None when the implementation reports none)
        stage_done, stage_total: How far through that stage the run is, in
            what the stage counts (None with stage)
        proposal_id: The change proposal the run produced, when it produced one
    """

    id: str = field(default_factory=lambda: str(uuid4()))
    batch_run_id: str = ""
    pipeline_type: PipelineType = PipelineType.INDIVIDUAL_EXTRACTION
    implementation_id: str = ""
    configuration_ref: str = ""
    configuration_slug: str = ""
    configuration_version: int = 1
    input_summary: dict = field(default_factory=dict)
    output_summary: dict = field(default_factory=dict)
    llm_metadata: dict = field(default_factory=dict)
    status: PipelineRunStatus = PipelineRunStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    failure_reason: str | None = None
    source_text: str | None = None
    items_done: int | None = None
    items_total: int | None = None
    stage: str | None = None
    stage_done: int | None = None
    stage_total: int | None = None
    proposal_id: str | None = None

    def __post_init__(self) -> None:
        if not self.batch_run_id:
            raise ValueError("batch_run_id cannot be empty")
        if self.configuration_version <= 0:
            raise ValueError("configuration_version must be greater than 0")
        if self.status == PipelineRunStatus.PENDING and self.failure_reason is not None:
            raise ValueError("status=PENDING is incompatible with a set failure_reason")


@dataclass(frozen=True)
class NoOpPipelineRun(PipelineRun):
    """
    No-op pipeline execution record for testing.

    Exercises the full pipeline framework without domain logic:
    - Pipeline type and implementation registration
    - PipelineRun persistence
    - change_events linkage with batch_run_id

    This is used in functional tests to verify infrastructure and framework
    contracts before per-type implementations are added.
    """

    pipeline_type: PipelineType = field(default=PipelineType.NO_OP, init=False)


@dataclass(frozen=True)
class IndividualExtractionRun(PipelineRun):
    """
    Domain entity for individual text extraction operations.

    Migrated from Wave A's ExtractionRun; maintains backward compatibility
    with existing extraction pipeline configurations and results.

    Per-type fields:
        source_text_hash: SHA256 hash of extracted-from text (audit)
        source_document_uri: Optional URI/filename of the source document

    Inherits from PipelineRun:
        All pipeline-shared fields (pipeline_type, implementation_id, configuration_ref, etc.)
    """

    pipeline_type: PipelineType = field(default=PipelineType.INDIVIDUAL_EXTRACTION, init=False)
    source_text_hash: str = ""
    source_document_uri: str | None = None

    @classmethod
    def create(
        cls,
        id: str,
        batch_run_id: str,
        implementation_id: str,
        configuration_ref: str,
        configuration_slug: str,
        configuration_version: int,
        source_text_hash: str,
        source_document_uri: str | None = None,
        created_at: datetime | None = None,
    ) -> "IndividualExtractionRun":
        """
        Create a new IndividualExtractionRun with status=PENDING.

        Args:
            id: Unique identifier (UUID string)
            batch_run_id: FK to batches.id
            implementation_id: Implementation identifier
            configuration_ref: Configuration reference
            configuration_slug: Configuration slug part
            configuration_version: Configuration version part
            source_text_hash: SHA256 hash of source text
            source_document_uri: Optional document URI
            created_at: UTC timestamp (defaults to now)

        Returns:
            New IndividualExtractionRun with status=PENDING
        """
        return cls(
            id=id,
            batch_run_id=batch_run_id,
            implementation_id=implementation_id,
            configuration_ref=configuration_ref,
            configuration_slug=configuration_slug,
            configuration_version=configuration_version,
            input_summary={},
            output_summary={},
            llm_metadata={},
            status=PipelineRunStatus.PENDING,
            source_text_hash=source_text_hash,
            source_document_uri=source_document_uri,
            created_at=created_at or datetime.now(timezone.utc),
        )


@dataclass(frozen=True)
class SchemaExtractionRun(PipelineRun):
    """
    Domain entity for schema-level extraction operations.

    Per-type fields: (none at this stage; added in concrete implementation)

    Inherits from PipelineRun:
        All pipeline-shared fields
    """

    pipeline_type: PipelineType = field(default=PipelineType.SCHEMA_EXTRACTION, init=False)

    @classmethod
    def create(
        cls,
        id: str,
        batch_run_id: str,
        implementation_id: str,
        configuration_ref: str,
        configuration_slug: str,
        configuration_version: int,
        created_at: datetime | None = None,
    ) -> "SchemaExtractionRun":
        """Create a new SchemaExtractionRun with status=PENDING."""
        return cls(
            id=id,
            batch_run_id=batch_run_id,
            implementation_id=implementation_id,
            configuration_ref=configuration_ref,
            configuration_slug=configuration_slug,
            configuration_version=configuration_version,
            input_summary={},
            output_summary={},
            llm_metadata={},
            status=PipelineRunStatus.PENDING,
            created_at=created_at or datetime.now(timezone.utc),
        )


@dataclass(frozen=True)
class SchemaGroundingRun(PipelineRun):
    """
    Domain entity for schema node grounding operations.

    Per-type fields: (none at this stage; added in concrete implementation)

    Inherits from PipelineRun:
        All pipeline-shared fields
    """

    pipeline_type: PipelineType = field(default=PipelineType.SCHEMA_NODE_GROUNDING, init=False)

    @classmethod
    def create(
        cls,
        id: str,
        batch_run_id: str,
        implementation_id: str,
        configuration_ref: str,
        configuration_slug: str,
        configuration_version: int,
        created_at: datetime | None = None,
    ) -> "SchemaGroundingRun":
        """Create a new SchemaGroundingRun with status=PENDING."""
        return cls(
            id=id,
            batch_run_id=batch_run_id,
            implementation_id=implementation_id,
            configuration_ref=configuration_ref,
            configuration_slug=configuration_slug,
            configuration_version=configuration_version,
            input_summary={},
            output_summary={},
            llm_metadata={},
            status=PipelineRunStatus.PENDING,
            created_at=created_at or datetime.now(timezone.utc),
        )


@dataclass(frozen=True)
class SchemaDefinitionRefinementRun(PipelineRun):
    """
    Domain entity for schema node definition refinement operations.

    Per-type fields: (none at this stage; added in concrete implementation)

    Inherits from PipelineRun:
        All pipeline-shared fields
    """

    pipeline_type: PipelineType = field(
        default=PipelineType.SCHEMA_NODE_DEFINITION_REFINEMENT, init=False
    )

    @classmethod
    def create(
        cls,
        id: str,
        batch_run_id: str,
        implementation_id: str,
        configuration_ref: str,
        configuration_slug: str,
        configuration_version: int,
        created_at: datetime | None = None,
    ) -> "SchemaDefinitionRefinementRun":
        """Create a new SchemaDefinitionRefinementRun with status=PENDING."""
        return cls(
            id=id,
            batch_run_id=batch_run_id,
            implementation_id=implementation_id,
            configuration_ref=configuration_ref,
            configuration_slug=configuration_slug,
            configuration_version=configuration_version,
            input_summary={},
            output_summary={},
            llm_metadata={},
            status=PipelineRunStatus.PENDING,
            created_at=created_at or datetime.now(timezone.utc),
        )


@dataclass(frozen=True)
class SchemaConnectionRefinementRun(PipelineRun):
    """
    Domain entity for schema node connection refinement operations.

    Per-type fields: (none at this stage; added in concrete implementation)

    Inherits from PipelineRun:
        All pipeline-shared fields
    """

    pipeline_type: PipelineType = field(
        default=PipelineType.SCHEMA_NODE_CONNECTION_REFINEMENT, init=False
    )

    @classmethod
    def create(
        cls,
        id: str,
        batch_run_id: str,
        implementation_id: str,
        configuration_ref: str,
        configuration_slug: str,
        configuration_version: int,
        created_at: datetime | None = None,
    ) -> "SchemaConnectionRefinementRun":
        """Create a new SchemaConnectionRefinementRun with status=PENDING."""
        return cls(
            id=id,
            batch_run_id=batch_run_id,
            implementation_id=implementation_id,
            configuration_ref=configuration_ref,
            configuration_slug=configuration_slug,
            configuration_version=configuration_version,
            input_summary={},
            output_summary={},
            llm_metadata={},
            status=PipelineRunStatus.PENDING,
            created_at=created_at or datetime.now(timezone.utc),
        )


@dataclass(frozen=True)
class SchemaRelationshipReflectionRun(PipelineRun):
    """
    Domain entity for schema relationship reflection runs: sorting questions
    per relationship type, emitted as a change proposal (proposal_id).

    Per-type fields: (none)
    """

    pipeline_type: PipelineType = field(
        default=PipelineType.SCHEMA_RELATIONSHIP_REFLECTION, init=False
    )


@dataclass(frozen=True)
class ClaimTriageRun(PipelineRun):
    """
    Domain entity for claim triage runs: decision-model questions on each
    claim in scope, saved on the claims (no proposal).

    Per-type fields: (none)
    """

    pipeline_type: PipelineType = field(default=PipelineType.CLAIM_TRIAGE, init=False)


@dataclass(frozen=True)
class NotesToClaimsRun(PipelineRun):
    """
    Domain entity for notes-to-claims runs: maintainer and reviewer notes split
    into atomic claims, stored as claims (no proposal).

    Per-type fields: (none)
    """

    pipeline_type: PipelineType = field(default=PipelineType.NOTES_TO_CLAIMS, init=False)


@dataclass(frozen=True)
class AdvocateReviewRun(PipelineRun):
    """
    Domain entity for advocate review runs: advocates' opinions on a change
    proposal's operations, recorded as opinions (no proposal, no change).

    Per-type fields: (none)
    """

    pipeline_type: PipelineType = field(default=PipelineType.ADVOCATE_REVIEW, init=False)


@dataclass(frozen=True)
class LitmusDraftingRun(PipelineRun):
    """
    Domain entity for litmus drafting runs: litmus tests drafted for a
    taxonomy's confusable class pairs, measured on gold, and the reliable ones
    proposed as one change proposal (the run's result lists every pair).

    Per-type fields: (none)
    """

    pipeline_type: PipelineType = field(default=PipelineType.LITMUS_DRAFTING, init=False)


@dataclass(frozen=True)
class StageProgress:
    """
    The stage a run is in and how far through it the run is.

    Attributes:
        stage: The key of one of the implementation's stages
        done: How far through it the run is, in what the stage counts
        total: What the stage counts, in all
    """

    stage: str
    done: int
    total: int


@dataclass(frozen=True)
class SourceRun:
    """
    An extraction run on a source, as the source's last extraction shows it
    (the run's light columns only, never its text or output).

    Attributes:
        run_id: The run
        pipeline_type: individual_extraction or schema_extraction
        status: Where it stands
        source_id: The source it reads
        extraction_id: The extract call that started it (runs started together share it)
        dataset_id: The dataset the call extracts into
        created_at: When it was submitted
        items_done, items_total: Its progress (chunks), when it reports any
        stage, stage_done, stage_total: The stage it last reported and how far
            through it the run is, when its implementation reports stages
        proposal_id: The proposal it produced, once it has
    """

    run_id: str
    pipeline_type: PipelineType
    status: PipelineRunStatus
    source_id: str
    extraction_id: str | None
    dataset_id: str | None
    created_at: datetime
    items_done: int | None = None
    items_total: int | None = None
    stage: str | None = None
    stage_done: int | None = None
    stage_total: int | None = None
    proposal_id: str | None = None
