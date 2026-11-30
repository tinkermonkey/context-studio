"""
Pydantic schemas for the Knowledge Extraction bounded context.

Entity extraction:
- ExtractRequest (entity-centric)
- ExtractionResultSchema (entity-centric response)
- ExtractedEntitySchema, ExtractionLayerResultSchema (supporting)

Text analysis & enrichment:
- AnalyzeTextRequest, EnrichFromReferencesRequest

These schemas handle serialization/deserialization between HTTP and domain models.
"""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class SourceSpanSchema(BaseModel):
    """Immutable representation of a span in source text with provenance information."""

    model_config = ConfigDict(from_attributes=True)

    quote: Optional[str] = Field(
        default=None,
        description="The verbatim or matched text from the source, or None if unresolved",
    )
    start: Optional[int] = Field(
        default=None,
        ge=0,
        description="Zero-indexed character position where the span begins, or None if unresolved",
    )
    end: Optional[int] = Field(
        default=None,
        ge=0,
        description=(
            "Zero-indexed character position where the span ends "
            "(exclusive), or None if unresolved"
        ),
    )


class ExtractedEntitySchema(BaseModel):
    """Response containing extracted entity data."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier for the entity")
    label: str = Field(..., description="The extracted entity label/name")
    entity_type: str = Field(..., description="Classification of the entity")
    source_layer: int = Field(..., description="Which layer extracted this entity (0-3)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score from 0.0 to 1.0")
    uri: Optional[str] = Field(default=None, description="Optional URI to external knowledge base")
    description: Optional[str] = Field(
        default=None, description="Optional description of the entity"
    )
    matched_class_id: Optional[str] = Field(
        default=None, description="ID of matched ontology class, if any"
    )
    span: Optional[SourceSpanSchema] = Field(
        default=None,
        description="Optional span with provenance information (quote and character offsets)",
    )
    properties: dict = Field(default_factory=dict, description="Optional metadata key-value pairs")


class ExtractionLayerResultSchema(BaseModel):
    """Response containing execution metadata for a single extraction layer."""

    model_config = ConfigDict(from_attributes=True)

    layer_number: int = Field(..., description="Layer index (0-3)")
    layer_name: str = Field(..., description="Human-readable name of the layer")
    entities_found: int = Field(..., description="Count of entities extracted by this layer")
    duration_ms: int = Field(..., description="Execution time in milliseconds")
    success: bool = Field(..., description="Whether layer completed successfully")
    error_message: Optional[str] = Field(default=None, description="Error message if layer failed")


class ExtractionResultSchema(BaseModel):
    """Response containing the complete output of an extraction operation."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier for this extraction result")
    text: str = Field(..., description="The source text that was extracted")
    extracted_entities: list[ExtractedEntitySchema] = Field(
        default_factory=list, description="Deduplicated list of extracted entities"
    )
    layers_executed: list[ExtractionLayerResultSchema] = Field(
        default_factory=list, description="Execution details for each layer that ran"
    )
    total_duration_ms: int = Field(..., description="Total extraction time in milliseconds")
    created_at: str = Field(..., description="ISO 8601 timestamp when extraction completed")


class ExtractRequest(BaseModel):
    """Request to extract entities from text."""

    text: str = Field(..., description="Text to extract entities from", min_length=1)


class AnalyzeTextRequest(BaseModel):
    """Request to analyze text for linguistic features and named entities."""

    text: str = Field(..., description="Text to analyze", min_length=1)


class EnrichFromReferencesRequest(BaseModel):
    """Request to enrich extracted entities with external reference knowledge."""

    text: str = Field(..., description="Original source text", min_length=1)
    extracted_entities: list[ExtractedEntitySchema] = Field(
        ..., description="Entities to enrich with reference knowledge"
    )


class RecognitionPreviewRequest(BaseModel):
    """Request to preview recognition results for a pipeline run."""

    confidence_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimum confidence threshold for extracted mentions (0.0–1.0). "
        "Mentions below this threshold are skipped.",
    )
    recognition_threshold: float = Field(
        default=0.90,
        ge=0.0,
        le=1.0,
        description="Minimum confidence threshold for individual recognition matches (0.0–1.0). "
        "Matches below this threshold are not reported.",
    )
    taxonomy_id: Optional[str] = Field(
        default=None,
        description="Taxonomy the run would be applied to. Required for "
        "schema_extraction runs, whose candidates are matched against every class "
        "in it; ignored for individual_extraction runs.",
    )


class RecognitionPreviewHitSchema(BaseModel):
    """Preview of recognition result for a single extracted mention."""

    model_config = ConfigDict(from_attributes=True)

    mention_label: str = Field(..., description="The extracted mention's surface text")
    resolved_individual_id: Optional[str] = Field(
        default=None,
        description="ID of the matched existing individual, or None if no match",
    )
    resolved_individual_title: Optional[str] = Field(
        default=None,
        description="Canonical title of the matched individual, or None if no match",
    )
    match_method: Optional[str] = Field(
        default=None,
        description='Match method when resolved: "exact", "vector", or "llm", or None',
    )
    match_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Confidence of the match (0.0–1.0), or None if no match",
    )
    will_match_existing: bool = Field(
        ...,
        description="True if the mention would match an existing individual, "
        "False if it would be created as new",
    )
    candidate_class_ids: list[str] = Field(
        default_factory=list,
        description="List of class IDs that drove this recognition match decision",
    )


class SchemaRecognitionHitSchema(BaseModel):
    """Whether one schema extraction candidate matches an existing schema entity."""

    model_config = ConfigDict(from_attributes=True)

    candidate_id: str = Field(
        ..., description="Candidate id (class-{i}, property-{i}, connection-{i})"
    )
    candidate_type: Literal["schema_class", "schema_property", "schema_connection"] = Field(
        ..., description="Kind of schema candidate"
    )
    label: str = Field(
        ..., description="Candidate label; 'subject → predicate → object' for connections"
    )
    will_match_existing: bool = Field(
        ...,
        description="True if apply reuses the existing entity instead of creating one "
        "(exact matches only)",
    )
    existing_entity_id: Optional[str] = Field(
        default=None,
        description="ID of the matched class, property definition or relationship, or None",
    )
    existing_entity_title: Optional[str] = Field(
        default=None, description="Title of the matched entity, or None"
    )
    match_method: Optional[Literal["exact", "vector"]] = Field(
        default=None,
        description='"exact": same rule apply uses to deduplicate; "vector" (classes '
        "only): advisory — the label is close to an existing class title, but apply "
        "still creates a new class",
    )
    match_score: Optional[float] = Field(
        default=None, ge=0.0, le=1.0, description="Similarity of the match (1.0 for exact), or None"
    )


class RecognitionPreviewResponse(BaseModel):
    """Response from recognition preview endpoint."""

    model_config = ConfigDict(from_attributes=True)

    hits: list[RecognitionPreviewHitSchema] = Field(
        default_factory=list,
        description="Preview results for each distinct extracted individual mention "
        "(individual_extraction runs)",
    )
    schema_hits: list[SchemaRecognitionHitSchema] = Field(
        default_factory=list,
        description="Preview results for each class, property and connection candidate "
        "(schema_extraction runs)",
    )
    total_mentions: int = Field(
        ...,
        ge=0,
        description="Total number of individual mentions or schema candidates previewed",
    )
    matched_count: int = Field(
        ...,
        ge=0,
        description="Number of mentions or candidates that would match an existing entity",
    )
    unmatched_count: int = Field(
        ...,
        ge=0,
        description="Number of mentions or candidates that would be created as new",
    )
    skipped_count: int = Field(
        ...,
        ge=0,
        description="Number of mentions skipped due to being below the confidence threshold",
    )
