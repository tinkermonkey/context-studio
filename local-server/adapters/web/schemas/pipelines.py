"""
Pydantic schemas for the Pipeline Orchestration bounded context.

Request schemas (for POST/PUT):
- IndividualExtractionRunRequest — Per-type request; documented for Wave B per-type implementation
- SchemaExtractionRunRequest — Per-type request; documented for Wave B per-type implementation
- SchemaGroundingRunRequest — Per-type request; documented for Wave B per-type implementation
- SchemaDefinitionRefinementRunRequest — Per-type request; documented for Wave B
  per-type implementation
- SchemaConnectionRefinementRunRequest — Per-type request; documented for Wave B
  per-type implementation

Response schemas (for GET/returns):
- PipelineRunResponse
- PipelineTypeResponse
- ImplementationResponse
- ConfigurationResponse
- PipelineConfigurationResponse (rich schema for user-editable configs)

Candidate response schemas:
- SourceSpanSchema — quote and character offsets (start, end)
- CandidateBase — shared candidate fields (candidate_type, confidence, provenance)
- Discriminated union variants:
  - SchemaClassCandidate — class extraction candidate
  - SchemaPropertyCandidate — property definition candidate
  - SchemaAttributeCandidate — attribute (measurement or other value) of a class
  - SchemaConnectionCandidate — connection/relationship candidate
  - NodeReference — reference to an extracted node (individual_extraction)
  - PredicateReference — reference to a predicate/property (individual_extraction)
  - TripleCandidate — subject-predicate-object triple (individual_extraction)
  - GroundingCandidate — external knowledge grounding (schema_node_grounding)
  - RefinementCandidate — refined definition or connection (refinement pipelines)
- CandidateItem — Annotated discriminated union covering all variants

Legacy schemas (deprecated, kept for reference):
- CandidateResponse — flat candidate schema (replaced by discriminated union)

These schemas handle serialization/deserialization between HTTP and domain models.
"""

from datetime import datetime
from typing import Annotated, Any, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Discriminator, Field, Tag, model_validator

from adapters.web.schemas.extraction import SourceSpanSchema
from domain.pipelines.apply_result import SkipReason
from domain.pipelines.entities import PipelineRun
from domain.pipelines.selection import MAX_OUTPUT_TOKENS


class PipelineTypeResponse(BaseModel):
    """Response containing pipeline type metadata."""

    model_config = ConfigDict(from_attributes=True)

    pipeline_type: str = Field(..., description="Pipeline type identifier")
    description: str = Field(..., description="Human-readable description")
    input_contract: dict[str, Any] = Field(..., description="Expected input schema")
    output_contract: dict[str, Any] = Field(..., description="Expected output schema")


class ImplementationResponse(BaseModel):
    """Response containing implementation metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Implementation identifier")
    pipeline_type: str = Field(..., description="Pipeline type for this implementation")
    is_default: bool = Field(
        default=False,
        description=(
            "The pipeline type's default implementation: the one a run uses when it names"
            " none. A type has exactly one"
        ),
    )
    default_configuration: Optional[str] = Field(
        default=None,
        description=(
            "The implementation's default configuration (its config_ref): the one a run uses"
            " when it names none"
        ),
    )
    extracts_sources: bool = Field(
        default=False,
        description=(
            "It can extract a source (POST /api/sources/{id}/extract): read it chunk by chunk"
            " and end in one change proposal"
        ),
    )
    source_configuration: Optional[str] = Field(
        default=None,
        description=(
            "Superseded by extracts_sources and default_configuration, and kept until the"
            " Extract page reads those: default_configuration when extracts_sources, else null"
        ),
    )


class ConfigurationResponse(BaseModel):
    """Response containing configuration metadata."""

    model_config = ConfigDict(from_attributes=True)

    config_ref: str = Field(..., description="Configuration reference slug")
    version: int = Field(..., description="Configuration version number")
    config: dict[str, Any] = Field(..., description="Configuration data")


MAX_TOKENS_DESCRIPTION = (
    "The most output tokens one model call of a run may produce. A model that thinks"
    " before it answers spends part of it thinking, so it needs well above what the"
    " answer takes (the system configurations of Claude 5.5 models use 16000-64000)."
    f" At most {MAX_OUTPUT_TOKENS}; a model that produces less refuses a larger limit"
)


class PipelineConfigurationParameters(BaseModel):
    """
    The LLM parameters in effect for a pipeline configuration: what its runs
    are given. A temperature or output limit the configuration leaves unset is
    its implementation's default configuration's; one neither sets is null,
    and a run is then given none. Stored values are shown as they are, not
    checked against the bounds new values must meet.
    """

    temperature: Optional[float] = Field(
        default=None, description="Sampling temperature in effect; null when none is set"
    )
    max_tokens: Optional[int] = Field(
        default=None,
        description=(
            "Output-token limit in effect: the most output tokens one model call of a run"
            " may produce; null when none is set"
        ),
    )
    top_p: float = Field(default=0.9, description="Nucleus sampling probability")


class PipelineConfigurationParameterValues(BaseModel):
    """
    What a configuration itself sets, as stored: a null temperature or
    max_tokens is unset. The shape of PipelineConfigurationParameterSettings,
    without its bounds: a listing shows a stored value as it is.
    """

    temperature: Optional[float] = Field(
        default=None, description="Sampling temperature; null = unset"
    )
    max_tokens: Optional[int] = Field(default=None, description="Output-token limit; null = unset")
    top_p: float = Field(default=0.9, description="Nucleus sampling probability")


class PipelineConfigurationParameterSettings(BaseModel):
    """
    The LLM parameters a user-created configuration sets. A temperature or
    output limit left out (or null) is unset: its runs use the value of the
    implementation's default configuration, never a default of this form.
    """

    temperature: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=2.0,
        description=(
            "Sampling temperature; the implementation's default configuration's when omitted"
        ),
    )
    max_tokens: Optional[int] = Field(
        default=None,
        ge=64,
        le=MAX_OUTPUT_TOKENS,
        description=(
            MAX_TOKENS_DESCRIPTION + ". The implementation's default configuration's when omitted"
        ),
    )
    top_p: float = Field(default=0.9, ge=0.0, le=1.0, description="Nucleus sampling probability")


class StagePromptPayload(BaseModel):
    """A configuration's prompts for one stage; a blank or missing field keeps the default."""

    system: Optional[str] = Field(default=None, description="System prompt")
    user: Optional[str] = Field(
        default=None, description="User prompt template; {placeholder} names are filled per call"
    )


class StagePromptView(BaseModel):
    """The prompts a configuration sends at one LLM stage."""

    key: str = Field(..., description="Stage key used in stage_prompts")
    label: str = Field(..., description="Stage name")
    description: str = Field(..., description="What the stage does")
    placeholders: dict[str, str] = Field(
        ..., description="Placeholder name -> what it is filled with"
    )
    system: str = Field(..., description="System prompt in effect")
    user: str = Field(..., description="User prompt template in effect")
    is_default: bool = Field(..., description="True when both prompts are the defaults")


STAGE_PROMPTS_FIELD_DESCRIPTION = (
    "Stage key -> prompts to use instead of the defaults; a stage that is left out, "
    "null, or equal to the default uses the default. Only for implementations with stages."
)


class PipelineConfigurationCreateRequest(BaseModel):
    """Request body for creating a new user pipeline configuration."""

    name: str = Field(..., min_length=1, max_length=120, description="Configuration display name")
    description: Optional[str] = Field(
        default=None, max_length=1000, description="Optional description"
    )
    provider: str = Field(..., description="LLM provider (openai or anthropic)")
    model: str = Field(..., description="Model identifier")
    stage_prompts: Optional[dict[str, Optional[StagePromptPayload]]] = Field(
        default=None, description=STAGE_PROMPTS_FIELD_DESCRIPTION
    )
    parameters: PipelineConfigurationParameterSettings = Field(
        default_factory=PipelineConfigurationParameterSettings,
        description="LLM generation parameters",
    )
    enabled: bool = Field(default=True, description="Whether this configuration is active")


class PipelineConfigurationUpdateRequest(BaseModel):
    """Request body for updating an existing user pipeline configuration."""

    name: str = Field(..., min_length=1, max_length=120, description="Configuration display name")
    description: Optional[str] = Field(
        default=None, max_length=1000, description="Optional description"
    )
    provider: str = Field(..., description="LLM provider (openai or anthropic)")
    model: str = Field(..., description="Model identifier")
    stage_prompts: Optional[dict[str, Optional[StagePromptPayload]]] = Field(
        default=None, description=STAGE_PROMPTS_FIELD_DESCRIPTION
    )
    parameters: PipelineConfigurationParameterSettings = Field(
        default_factory=PipelineConfigurationParameterSettings,
        description=(
            "LLM generation parameters; the configuration's `parameter_settings` to keep"
            " them as they are. Omitted, the temperature and output limit are unset"
        ),
    )
    enabled: bool = Field(..., description="Whether this configuration is active")


class ModelPriceView(BaseModel):
    """What a configuration's model costs, in USD per million tokens."""

    input: float = Field(..., description="Input tokens read at full price")
    cache_read: float = Field(..., description="Input tokens read from the prompt cache")
    output: float = Field(..., description="Output tokens")


class PipelineConfigurationResponse(BaseModel):
    """Rich response for a pipeline configuration (user-created or system-defined)."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Stable configuration UUID (synthetic for system configs)")
    config_ref: str = Field(..., description="Configuration reference slug (registry key)")
    pipeline_type: str = Field(..., description="Pipeline type identifier")
    implementation_id: str = Field(..., description="Implementation identifier")
    name: str = Field(..., description="Configuration display name")
    description: Optional[str] = Field(default=None, description="Optional description")
    provider: Optional[str] = Field(default=None, description="LLM provider")
    model: Optional[str] = Field(default=None, description="Model identifier")
    price: Optional[ModelPriceView] = Field(
        default=None,
        description=(
            "What the configuration's model costs per million tokens; null when the model"
            " has no listed price, and what its runs cost is then not known"
        ),
    )
    stage_prompts: Optional[list[StagePromptView]] = Field(
        default=None,
        description="The prompts sent at each LLM stage; null when the implementation has none",
    )
    parameters: Optional[PipelineConfigurationParameters] = Field(
        default=None,
        description=(
            "The LLM parameters in effect: what the configuration's runs are given, a value"
            " it leaves unset shown as the implementation's default configuration's (null"
            " when that sets none either). Null for a configuration whose runs take no"
            " temperature or output limit"
        ),
    )
    parameter_settings: Optional[PipelineConfigurationParameterValues] = Field(
        default=None,
        description=(
            "What the configuration itself sets, in the shape of the create and update"
            " bodies' `parameters`: a null temperature or max_tokens is unset, and its run"
            " then uses the value in `parameters`. Send this back as `parameters` when"
            " updating, so a value that is inherited stays inherited. Null where"
            " `parameters` is null"
        ),
    )
    enabled: bool = Field(
        default=True,
        description="Whether this configuration is active; a disabled one starts no run",
    )
    is_default: bool = Field(
        default=False,
        description=(
            "The implementation's default configuration: the one a run uses when it names none"
        ),
    )
    version: int = Field(..., description="Configuration version number")
    is_system: bool = Field(..., description="True for code-defined system configurations")
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(default=None, description="Last update timestamp")


class ExtractionExampleResponse(BaseModel):
    """An example paragraph from the library for trying the extraction pipelines."""

    model_config = ConfigDict(extra="ignore")

    id: str = Field(
        ..., min_length=1, description="Stable example id; runs started from it record it"
    )
    title: str = Field(..., min_length=1, description="Short name")
    description: str = Field(..., min_length=1, description="What the example exercises")
    pipelines: list[str] = Field(
        ..., min_length=1, description="Pipeline types the example is written for"
    )
    taxonomy_hint: Optional[str] = Field(
        default=None,
        description="Identifier of the taxonomy the example suits (e.g. dr_spec), if any",
    )
    text: str = Field(..., min_length=1, description="The paragraph")


class PipelineRunRequest(BaseModel):
    """Base request to invoke a pipeline (polymorphic)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    implementation_id: Optional[str] = Field(
        default=None,
        description=(
            "Implementation identifier; the pipeline type's default implementation when"
            " omitted (GET /api/pipelines/types/{type}/implementations marks it is_default)"
        ),
    )
    configuration_ref: Optional[str] = Field(
        default=None,
        description=(
            "One of the implementation's configurations; its default configuration when"
            " omitted. Its model, temperature and output-token limit are the run's unless"
            " the body names its own (model, temperature, max_tokens; max_tokens at most"
            f" {MAX_OUTPUT_TOKENS}, above which the run is refused with a 422)"
        ),
    )
    run_async: Optional[bool] = Field(
        default=None,
        alias="async",
        description=(
            "Return the pending run at once (202) and execute it in the background; "
            "poll GET /api/pipelines/runs/{id} for status and progress"
        ),
    )


class IndividualExtractionRunRequest(PipelineRunRequest):
    """Request to invoke individual_extraction pipeline."""

    text: str = Field(..., min_length=1, description="Source text to extract from")
    ontology_id: str = Field(..., min_length=1, description="Target ontology ID")
    dataset_id: Optional[str] = Field(
        default=None,
        description="The dataset to extract into: recognition and apply stay inside it. "
        "May be omitted while the taxonomy has at most one dataset",
    )


class SchemaExtractionRunRequest(PipelineRunRequest):
    """Request to invoke schema_extraction pipeline."""

    documents: list[str] = Field(..., min_length=1, description="Source documents")
    scope: Optional[str] = Field(default=None, description="Extraction scope (optional)")


class SchemaGroundingRunRequest(PipelineRunRequest):
    """Request to invoke schema_node_grounding pipeline."""

    node_id: Optional[str] = Field(
        default=None,
        min_length=1,
        description="Class to ground (its title is the label)",
    )
    node_label: Optional[str] = Field(
        default=None, min_length=1, description="Label to ground directly, instead of node_id"
    )
    node_type: Literal["Class", "PropertyDefinition"] = Field(
        default="Class", description="Node type of node_label"
    )
    sources: Optional[list[str]] = Field(
        default=None,
        min_length=1,
        description="External knowledge sources (default: the configuration's sources)",
    )


class SchemaDefinitionRefinementRunRequest(PipelineRunRequest):
    """Request to invoke schema_node_definition_refinement pipeline."""

    node_id: str = Field(
        ..., min_length=1, description="ID of the class or property definition to refine"
    )
    current_definition: str = Field(..., description="Current definition to refine")
    groundings: Optional[list[dict[str, Any]]] = Field(
        default=None, description="External groundings (optional)"
    )
    extraction_usages: Optional[list[dict[str, Any]]] = Field(
        default=None, description="Extraction usage examples (optional)"
    )


class SchemaConnectionRefinementRunRequest(PipelineRunRequest):
    """Request to invoke schema_node_connection_refinement pipeline."""

    scope_id: str = Field(..., min_length=1, description="Schema node ID to refine connections for")
    current_connections: list[dict[str, Any]] = Field(
        ..., description="Current connections for the scope"
    )
    groundings: Optional[list[dict[str, Any]]] = Field(
        default=None, description="External groundings (optional)"
    )
    extraction_usages: Optional[list[dict[str, Any]]] = Field(
        default=None, description="Extraction usage examples (optional)"
    )


GenericPipelineRunRequest = Union[
    IndividualExtractionRunRequest,
    SchemaExtractionRunRequest,
    SchemaGroundingRunRequest,
    SchemaDefinitionRefinementRunRequest,
    SchemaConnectionRefinementRunRequest,
]


class PipelineRunResponse(BaseModel):
    """Response containing a PipelineRun."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique run ID")
    batch_run_id: str = Field(..., description="Batch run FK")
    pipeline_type: str = Field(..., description="Pipeline type (discriminator)")
    implementation_id: str = Field(..., description="Implementation ID")
    configuration_ref: str = Field(..., description="Configuration reference")
    configuration_slug: str = Field(..., description="Configuration slug")
    configuration_version: int = Field(..., description="Configuration version")
    input_summary: dict[str, Any] = Field(default_factory=dict, description="Input metadata")
    output_summary: dict[str, Any] = Field(
        default_factory=dict, description="Output counts/metrics"
    )
    llm_metadata: dict[str, Any] = Field(default_factory=dict, description="LLM execution metadata")
    status: str = Field(..., description="Current status")
    created_at: Optional[datetime] = Field(
        default=None, description="Creation timestamp (reserved for future use)"
    )
    updated_at: Optional[datetime] = Field(
        default=None, description="Last update timestamp (reserved for future use)"
    )
    started_at: Optional[datetime] = Field(
        default=None, description="Timestamp when run transitioned to RUNNING"
    )
    failure_reason: Optional[str] = Field(
        default=None, description="Failure reason if status=FAILED"
    )
    source_text: Optional[str] = Field(
        default=None,
        description=(
            "Input text the run extracted from; provenance span offsets index into it. "
            "Returned by run detail and run execution; omitted (null) in run lists."
        ),
    )
    items_done: Optional[int] = Field(
        default=None, description="Work items finished so far (null until the run reports progress)"
    )
    items_total: Optional[int] = Field(
        default=None, description="Work items the run will process (null until known)"
    )
    stage: Optional[str] = Field(
        default=None,
        description=(
            "The stage the run last reported being in: the key of one of its "
            "implementation's stages (single_call: find_individuals, derive_relationships; "
            "find_then_type: find_mentions, type_mention, derive_relationships). Null when "
            "the implementation reports no stages"
        ),
    )
    stage_done: Optional[int] = Field(
        default=None,
        description=(
            "How far through that stage the run is, in what the stage counts (find_mentions "
            "and derive_relationships: chunks; type_mention: distinct mentions; "
            "find_individuals: sections of the text, one for most)"
        ),
    )
    stage_total: Optional[int] = Field(default=None, description="What the stage counts, in all")
    proposal_id: Optional[str] = Field(
        default=None, description="The change proposal the run produced, if it produced one"
    )

    @classmethod
    def from_domain(
        cls, run: PipelineRun, include_source_text: bool = True
    ) -> "PipelineRunResponse":
        """
        A run as the API returns it.

        Args:
            run: The run
            include_source_text: Whether to return the run's input text (left out
                of list responses to keep pages small)
        """
        return cls.model_validate(
            {
                "id": run.id,
                "batch_run_id": run.batch_run_id,
                "pipeline_type": run.pipeline_type.value,
                "implementation_id": run.implementation_id,
                "configuration_ref": run.configuration_ref,
                "configuration_slug": run.configuration_slug,
                "configuration_version": run.configuration_version,
                "input_summary": run.input_summary,
                "output_summary": run.output_summary,
                "llm_metadata": run.llm_metadata,
                "status": run.status.value,
                "created_at": run.created_at,
                "updated_at": None,
                "started_at": run.started_at,
                "failure_reason": run.failure_reason,
                "source_text": run.source_text if include_source_text else None,
                "items_done": run.items_done,
                "items_total": run.items_total,
                "stage": run.stage,
                "stage_done": run.stage_done,
                "stage_total": run.stage_total,
                "proposal_id": run.proposal_id,
            }
        )


class ApplyRunResponse(BaseModel):
    """Response from applying a pipeline run's output to the ontology."""

    run_id: str = Field(..., description="ID of the applied pipeline run")
    pipeline_type: str = Field(..., description="Pipeline type that was applied")
    classes_created: int = Field(default=0, description="Class entities created")
    classes_updated: int = Field(default=0, description="Class entities updated")
    classes_skipped: int = Field(default=0, description="Class candidates skipped (already exist)")
    properties_created: int = Field(default=0, description="PropertyDefinition entities created")
    properties_updated: int = Field(default=0, description="PropertyDefinition entities updated")
    properties_skipped: int = Field(
        default=0, description="PropertyDefinition candidates skipped (already exist)"
    )
    attributes_created: int = Field(default=0, description="AttributeDefinition entities created")
    attributes_skipped: int = Field(
        default=0,
        description="Attribute candidates skipped (already exist, not selected, or no class)",
    )
    relationships_created: int = Field(default=0, description="Relationship entities created")
    relationships_removed: int = Field(default=0, description="Relationship entities removed")
    relationships_modified: int = Field(default=0, description="Relationship entities modified")
    relationships_skipped: int = Field(
        default=0,
        description="Relationship candidates skipped (already exist or unresolvable)",
    )
    individuals_created: int = Field(default=0, description="Individual entities created")
    individuals_skipped: int = Field(
        default=0,
        description=(
            "Selected triples that could not be applied (invalid subject, missing "
            "class). Unselected or below-threshold triples are not counted; they "
            "appear in skip_reasons as not_selected / below_threshold."
        ),
    )
    individuals_recognized: int = Field(
        default=0,
        description="Individual candidates resolved to an existing graph node by recognition",
    )
    external_references_created: int = Field(
        default=0, description="External references added to classes"
    )
    external_references_skipped: int = Field(
        default=0, description="External references skipped (already exist)"
    )
    created_class_ids: list[str] = Field(default_factory=list, description="IDs of created classes")
    created_individual_ids: list[str] = Field(
        default_factory=list, description="IDs of created individuals"
    )
    created_relationship_ids: list[str] = Field(
        default_factory=list, description="IDs of created relationships"
    )
    created_property_definition_ids: list[str] = Field(
        default_factory=list, description="IDs of created property definitions"
    )
    created_attribute_definition_ids: list[str] = Field(
        default_factory=list, description="IDs of created attribute definitions"
    )
    created_external_reference_ids: list[str] = Field(
        default_factory=list, description="URIs of created external references"
    )
    recognized_individual_ids: list[str] = Field(
        default_factory=list,
        description="IDs of individuals resolved to an existing graph node by recognition",
    )
    applied_candidate_ids: list[str] = Field(
        default_factory=list,
        description=(
            "candidate_ids that were selected and materialized (created, or already "
            "present). Populated for schema_extraction and individual_extraction."
        ),
    )
    skipped_candidate_ids: list[str] = Field(
        default_factory=list,
        description=(
            "candidate_ids not applied: not selected, below confidence_threshold, or "
            "unresolvable (e.g. a connection whose endpoint class does not exist)"
        ),
    )
    skip_reasons: dict[str, SkipReason] = Field(
        default_factory=dict,
        description=(
            "Why each skipped_candidate_id was skipped (one entry per id). "
            "not_selected / below_threshold: never selected for apply. Every other "
            "reason means the candidate was selected but could not be applied: "
            "invalid (malformed candidate), unresolved_endpoint (a relationship "
            "endpoint is neither accepted nor in the graph), unresolved_predicate "
            "(the property definition does not exist), title_conflict (an existing "
            "entity owns the title), identifier_taken (a class, scheme or taxonomy "
            "already has a new relationship type's identifier), missing_class (no "
            "existing class to type an individual), self_loop (source and target "
            "are the same entity), "
            "derived_type (its class or relationship type is derived: the client "
            "computes those, so none is created), domain_range_mismatch (a "
            "relationship's ends don't fit its type's domain or range), no_class (an "
            "attribute's class is neither accepted nor in the taxonomy). "
            "Populated for schema_extraction and individual_extraction."
        ),
    )
    existing_candidate_ids: list[str] = Field(
        default_factory=list,
        description=(
            "Subset of applied_candidate_ids satisfied by an entity that already "
            "existed (class title in scheme, property identifier, or relationship "
            "triple). Nothing was created for these, so revert will not remove them. "
            "Populated by schema_extraction; individual_extraction reports these via "
            "merged_mentions."
        ),
    )
    merged_mentions: list["MergedMentionSchema"] = Field(
        default_factory=list,
        description=(
            "Extracted mentions merged into an individual that already existed "
            "(individual_extraction only; one entry per mention)"
        ),
    )


class RecognitionDecisionSchema(BaseModel):
    """A reviewer's per-mention recognition decision for individual_extraction apply."""

    mention_label: str = Field(
        ...,
        min_length=1,
        description=(
            "Extracted mention, matched case-insensitively after trimming — use "
            "RecognitionPreviewHitSchema.mention_label"
        ),
    )
    decision: Literal["merge", "separate"] = Field(
        ...,
        description=(
            "merge: adopt individual_id (an existing individual of any class) instead of "
            "creating a node; separate: skip recognition and create a new individual "
            "(an existing individual with the same title in the same class still wins)"
        ),
    )
    individual_id: Optional[str] = Field(
        default=None, description="Merge target individual id; required when decision is merge"
    )

    @model_validator(mode="after")
    def _merge_needs_target(self) -> "RecognitionDecisionSchema":
        if self.decision == "merge" and not self.individual_id:
            raise ValueError("individual_id is required when decision is 'merge'")
        return self


class ApplyRunRequest(BaseModel):
    """Optional explicit reviewer selections for POST /runs/{run_id}/apply.

    Omitting the body (or a field) keeps the threshold-only behaviour.
    """

    accepted_candidate_ids: Optional[list[str]] = Field(
        default=None,
        description=(
            "candidate_ids to apply (extraction, grounding and refinement runs). When "
            "present this is the full selection: every other candidate is skipped and "
            "confidence_threshold is ignored. Unknown ids are rejected with 422."
        ),
    )
    recognition_decisions: Optional[list[RecognitionDecisionSchema]] = Field(
        default=None,
        description=(
            "Per-mention merge/separate decisions (individual_extraction only; 422 for "
            "other pipeline types). Mentions without a decision use recognition as usual."
        ),
    )


class MergedMentionSchema(BaseModel):
    """An extracted mention that apply merged into a pre-existing individual."""

    model_config = ConfigDict(from_attributes=True)

    mention_label: str = Field(..., description="Extracted mention surface text")
    individual_id: str = Field(..., description="Pre-existing individual it was merged into")
    source: Literal["decision", "recognition", "existing_title"] = Field(
        ...,
        description=(
            "decision: reviewer chose merge; recognition: the recognizer matched it; "
            "existing_title: an individual with the same title already exists in the class"
        ),
    )


class RevertRunResponse(BaseModel):
    """Response from reverting a pipeline run."""

    run_id: str = Field(..., description="ID of the reverted pipeline run")
    events_reverted: int = Field(..., description="Number of change events reverted")
    classes_deleted: int = Field(default=0, description="Number of classes deleted during revert")
    individuals_deleted: int = Field(
        default=0, description="Number of individuals deleted during revert"
    )
    relationships_deleted: int = Field(
        default=0, description="Number of relationships deleted during revert"
    )
    properties_deleted: int = Field(
        default=0, description="Number of properties deleted during revert"
    )
    taxonomies_deleted: int = Field(
        default=0, description="Number of taxonomies deleted during revert"
    )
    concept_schemes_deleted: int = Field(
        default=0, description="Number of concept schemes deleted during revert"
    )
    entities_restored: int = Field(
        default=0, description="Number of entities restored during revert"
    )


class CandidateBase(BaseModel):
    """Base class for all candidates from pipeline execution.

    Provides shared fields: candidate_type (discriminator), confidence, and provenance.
    Each concrete candidate type specifies its variant via candidate_type.
    """

    model_config = ConfigDict(from_attributes=True)

    candidate_type: str = Field(..., description="Discriminator: identifies the candidate variant")
    candidate_id: str = Field(
        ...,
        description=(
            "Stable id within the run (triple-{i}, class-{i}, property-{i}, connection-{i}, "
            "attribute-{i}, grounding-{i}, refinement-{i}); pass to apply's "
            "accepted_candidate_ids"
        ),
    )
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score (0.0-1.0)")
    provenance: list[SourceSpanSchema] = Field(
        default_factory=list, description="List of source spans with provenance information"
    )


class SchemaClassCandidate(CandidateBase):
    """Candidate class entity from schema extraction or grounding.

    Represents a proposed or grounded class in the schema.
    """

    candidate_type: Literal["schema_class"] = "schema_class"
    label: str = Field(..., description="Class label/name")
    proposed_definition: Optional[str] = Field(
        default=None, description="Proposed definition or description of the class"
    )
    disambiguation_rationale: Optional[str] = Field(
        default=None,
        description="Rationale for this candidate when multiple senses are disambiguated",
    )
    proposed_parent: Optional[str] = Field(
        default=None,
        description=(
            "Title of the class it is a kind of: an existing class of the taxonomy or another"
            " class candidate; null for a top-level class"
        ),
    )


class SchemaAttributeCandidate(CandidateBase):
    """Candidate attribute from schema extraction: a measurement or other value
    describing the instances of a class (an existing class or a class candidate)."""

    candidate_type: Literal["schema_attribute"] = "schema_attribute"
    label: str = Field(..., description="Attribute label/name")
    proposed_definition: Optional[str] = Field(
        default=None, description="Proposed definition of the attribute"
    )
    of_class: Optional[str] = Field(
        default=None,
        description=(
            "Title of the class it describes; null when the run named none that resolves"
            " (it is then skipped on apply as no_class)"
        ),
    )
    value_type: str = Field(
        default="string", description="Its datatype: string, integer, number, date or boolean"
    )
    unit: Optional[str] = Field(default=None, description='Its unit, such as "V" or "%"')


class SchemaPropertyCandidate(CandidateBase):
    """Candidate property definition from schema extraction.

    Represents a proposed property/relationship type.
    """

    candidate_type: Literal["schema_property"] = "schema_property"
    label: str = Field(..., description="Property label/name")
    proposed_definition: Optional[str] = Field(
        default=None, description="Proposed definition or semantics of the property"
    )
    proposed_domain: Optional[str] = Field(
        default=None, description="Proposed domain (subject class) for this property"
    )
    proposed_range: Optional[str] = Field(
        default=None, description="Proposed range (object class) for this property"
    )


class SchemaConnectionCandidate(CandidateBase):
    """Candidate connection/relationship from schema extraction or refinement.

    Represents a proposed relationship between schema entities.
    """

    candidate_type: Literal["schema_connection"] = "schema_connection"
    subject_ref: str = Field(..., description="Subject entity reference or label")
    predicate: str = Field(..., description="Relationship/property type")
    object_ref: str = Field(..., description="Object entity reference or label")


class NodeReference(BaseModel):
    """Reference to an extracted node (individual/class/literal) in individual extraction.

    Identifies a subject or object node with optional mapping to existing ontology.
    Non-empty id means mapped to existing ontology entity; empty/None means new candidate.
    """

    model_config = ConfigDict(from_attributes=True)

    kind: str = Field(..., description="Node kind: individual, class, or literal")
    label: str = Field(..., description="Node label/name")
    id: Optional[str] = Field(
        default=None,
        description="Ontology entity ID (empty/None=new, non-empty=mapped)",
    )
    title: Optional[str] = Field(
        default=None,
        description="Canonical title of the mapped entity when id resolves to an existing node",
    )
    class_ids: Optional[list[str]] = Field(
        default=None, description="Class IDs if this node is an individual instance"
    )
    value: Optional[str] = Field(default=None, description="Literal value (only for kind=literal)")
    datatype: Optional[str] = Field(
        default=None, description="Literal data type URI (only for kind=literal)"
    )


class PredicateReference(BaseModel):
    """Reference to a property/predicate in individual extraction.

    Identifies a relationship type with optional mapping to existing property definition.
    Non-empty property_definition_id means mapped; empty/None means new candidate.
    """

    model_config = ConfigDict(from_attributes=True)

    kind: str = Field(..., description="Predicate kind: property or relation type")
    label: str = Field(..., description="Predicate label/name")
    property_definition_id: Optional[str] = Field(
        default=None,
        description="Property definition ID; empty/None = new candidate, non-empty = mapped",
    )


class TripleCandidate(CandidateBase):
    """Subject-predicate-object triple candidate from individual extraction.

    Represents a proposed relationship between two extracted entities.
    """

    candidate_type: Literal["triple"] = "triple"
    subject: NodeReference = Field(..., description="Subject node reference")
    predicate: PredicateReference = Field(..., description="Predicate reference")
    object: NodeReference = Field(..., description="Object node reference")


class GroundingCandidate(CandidateBase):
    """Grounding candidate linking a schema node to external knowledge.

    Represents an external resource that grounds or validates a schema entity.
    """

    candidate_type: Literal["grounding"] = "grounding"
    uri: str = Field(..., description="External resource URI or identifier")
    label: str = Field(..., description="External resource label")
    description: str = Field(default="", description="External resource description")
    source: str = Field(default="", description="Source database or knowledge base")


class RefinementCandidate(CandidateBase):
    """Refined definition or connection candidate from refinement pipelines.

    Represents a proposed refinement to an existing schema entity or relationship.
    Follows the same shape as GroundingCandidate for consistency.
    """

    candidate_type: Literal["refinement"] = "refinement"
    uri: str = Field(..., description="Refined entity URI or identifier")
    label: str = Field(..., description="Human-readable label for the refinement")
    description: str = Field(default="", description="Refined description or definition")
    source: str = Field(default="", description="Source or rationale for this refinement")


CandidateItem = Annotated[
    Union[
        Annotated[SchemaClassCandidate, Tag("schema_class")],
        Annotated[SchemaPropertyCandidate, Tag("schema_property")],
        Annotated[SchemaAttributeCandidate, Tag("schema_attribute")],
        Annotated[SchemaConnectionCandidate, Tag("schema_connection")],
        Annotated[TripleCandidate, Tag("triple")],
        Annotated[GroundingCandidate, Tag("grounding")],
        Annotated[RefinementCandidate, Tag("refinement")],
    ],
    Discriminator("candidate_type"),
]


class CandidateResponse(BaseModel):
    """Response containing a single candidate from a pipeline run.

    DEPRECATED: Use CandidateItem (discriminated union) for new implementations.

    Represents a candidate result from pipeline execution with full provenance
    and confidence information. Structure adapts based on pipeline type but
    maintains a consistent interface. Kept for backwards compatibility until
    all consumers migrate to discriminated union variants.
    """

    model_config = ConfigDict(from_attributes=True)

    uri: str = Field(..., description="Candidate URI or identifier")
    label: str = Field(..., description="Human-readable candidate label")
    description: str = Field(default="", description="Candidate description or definition")
    source: str = Field(default="", description="Source or database where candidate originates")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score (0.0-1.0)")
    provenance: str = Field(default="", description="Rationale or provenance for the candidate")


class RunCountsResponse(BaseModel):
    """Response containing run counts by status."""

    model_config = ConfigDict(from_attributes=True)

    pending: int = Field(..., ge=0, description="Number of pending runs")
    running: int = Field(..., ge=0, description="Number of running runs")
    completed: int = Field(..., ge=0, description="Number of completed runs")
    failed: int = Field(..., ge=0, description="Number of failed runs")
    cancelled: int = Field(..., ge=0, description="Number of cancelled runs")


class BatchResponse(BaseModel):
    """Response containing batch information."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Batch UUID")
    status: str = Field(
        ...,
        description="Status: pending, running, completed, failed, or cancelled",
    )
    created_at: datetime = Field(..., description="UTC timestamp of batch creation")
    started_at: Optional[datetime] = Field(
        default=None, description="UTC timestamp when batch started"
    )
    completed_at: Optional[datetime] = Field(
        default=None, description="UTC timestamp when batch completed"
    )
    last_updated: datetime = Field(..., description="UTC timestamp of last update")
    run_count: int = Field(..., ge=0, description="Total number of runs in batch")
    run_counts: RunCountsResponse = Field(..., description="Breakdown of runs by status")


class EnqueueBatchRunsRequest(BaseModel):
    """Request to enqueue multiple runs in a batch."""

    model_config = ConfigDict(from_attributes=True)

    runs: list[dict[str, Any]] = Field(
        ...,
        min_length=1,
        description=(
            "Run specs to enqueue: pipeline_type, implementation_id (the type's default "
            "implementation when omitted), configuration_ref (that implementation's default "
            "configuration when omitted), specific_data, and input_data (a run given an "
            "input_data is executed by the background workers; one without stays pending)"
        ),
    )
    idempotency_key: Optional[str] = Field(
        default=None, description="Optional idempotency key for replay"
    )


class EnqueueBatchRunsResponse(BaseModel):
    """Response from batch enqueue operation."""

    model_config = ConfigDict(from_attributes=True)

    batch_id: str = Field(..., description="Batch UUID")
    run_ids: list[str] = Field(..., description="IDs of created runs")
    run_count: int = Field(..., ge=0, description="Total runs now in batch")


class CancelBatchResponse(BaseModel):
    """Response from batch cancel operation."""

    model_config = ConfigDict(from_attributes=True)

    batch_id: str = Field(..., description="Batch UUID")
    cancelled_count: int = Field(..., ge=0, description="Number of runs cancelled")
    status: str = Field(..., description="Batch status after operation")
    run_counts: RunCountsResponse = Field(..., description="Run counts after operation")


class ResumeBatchResponse(BaseModel):
    """Response from batch resume operation."""

    model_config = ConfigDict(from_attributes=True)

    batch_id: str = Field(..., description="Batch UUID")
    resumed_count: int = Field(
        ..., ge=0, description="Number of runs resumed (runs without a stored input are skipped)"
    )
    status: str = Field(..., description="Batch status after operation")
    run_counts: RunCountsResponse = Field(..., description="Run counts after operation")
