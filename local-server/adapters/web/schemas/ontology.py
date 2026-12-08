"""
Pydantic schemas for the Ontology bounded context.

Request schemas (for POST/PUT):
- TaxonomyCreateRequest
- ConceptSchemeCreateRequest
- ClassCreateRequest
- ClassUpdateRequest
- RelationshipCreateRequest
- PropertyDefinitionCreateRequest
- IndividualCreateRequest
- IndividualUpdateRequest
- IndividualClassRequest
- IndividualClassListRequest

Response schemas (for GET/returns):
- TaxonomyResponse
- ConceptSchemeResponse
- ClassResponse
- RelationshipResponse
- PropertyDefinitionResponse
- IndividualResponse

These schemas handle serialization/deserialization between HTTP and domain models.
"""

import re
from datetime import datetime
from typing import Any, Generic, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from domain.ontology.value_objects import DataType, SourceRevision

T = TypeVar("T")


_IDENTIFIER_PATTERN = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
_HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-f]{6}$")


def _validate_identifier(value: str) -> str:
    candidate = value.strip().lower()
    if not _IDENTIFIER_PATTERN.match(candidate):
        raise ValueError(
            "identifier must start with a lowercase letter and contain only "
            "lowercase letters, digits, and underscores (2-64 chars)"
        )
    return candidate


def _validate_color(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    candidate = value.strip().lower()
    if not candidate:
        return None
    if not _HEX_COLOR_PATTERN.match(candidate):
        raise ValueError("color must be a 7-char hex string like '#a3f2e4'")
    return candidate


def slugify_title(text: str) -> str:
    """Generate a slug-style identifier from a title."""
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


# ==================== Taxonomy Schemas ====================


class TaxonomyCreateRequest(BaseModel):
    """Request to create a new taxonomy."""

    title: str = Field(..., description="Display name for the taxonomy", min_length=1)
    identifier: Optional[str] = Field(
        default=None,
        description="Optional slug-style identifier (e.g. 'tax_life'); auto-generated from title",
    )
    description: Optional[str] = Field(
        default=None, description="One-paragraph summary of what the taxonomy is for"
    )
    vision: Optional[str] = Field(default=None, description="Full vision statement (markdown)")
    color: Optional[str] = Field(default=None, description="Optional hex color '#rrggbb'")

    @field_validator("title")
    @classmethod
    def _validate_title_field(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Title cannot be empty")
        return value

    @field_validator("color")
    @classmethod
    def _validate_color_field(cls, value: Optional[str]) -> Optional[str]:
        return _validate_color(value)


class TaxonomyUpdateRequest(BaseModel):
    """Request to update a taxonomy. Identifier is immutable post-create."""

    title: Optional[str] = Field(
        default=None, description="New title for the taxonomy", min_length=1
    )
    description: Optional[str] = Field(default=None, description="New one-paragraph summary")
    vision: Optional[str] = Field(
        default=None, description="New vision statement (markdown); empty string clears it"
    )
    color: Optional[str] = Field(
        default=None, description="New hex color '#rrggbb' or null to clear"
    )
    mirrored: Optional[bool] = Field(
        default=None,
        description=(
            "Whether the taxonomy mirrors an external source of truth; a governance"
            " setting, recorded without a change event"
        ),
    )

    @field_validator("color")
    @classmethod
    def _validate_color_field(cls, value: Optional[str]) -> Optional[str]:
        return _validate_color(value)


class TaxonomyPublishRequest(BaseModel):
    """Request to publish a taxonomy."""

    commit_message: str = Field(..., description="Commit message for the publication", min_length=1)


class PublishDiffStats(BaseModel):
    """Response containing diff statistics for publishing."""

    added: int = Field(..., description="Number of classes that will be added")
    modified: int = Field(..., description="Number of classes that will be modified")
    removed: int = Field(..., description="Number of classes that will be removed")


class SchemeCountsResponse(BaseModel):
    """Content counts for one concept scheme."""

    model_config = ConfigDict(from_attributes=True)

    scheme_id: str = Field(..., description="Concept scheme ID")
    class_count: int = Field(..., description="Classes in the scheme")
    individual_count: int = Field(
        ..., description="Distinct individuals typed by at least one of the scheme's classes"
    )
    property_definition_count: int = Field(
        ..., description="Property definitions whose domain is one of the scheme's classes"
    )


class DatasetResponse(BaseModel):
    """A named body of data over one taxonomy's schema, with its size."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    taxonomy_id: str
    identifier: str = Field(..., description="Slug, unique within the taxonomy")
    title: str
    yields_to_schema: bool = Field(
        default=False,
        description="Schema operations never block on its data, which follows them instead "
        "(set by the DR model loader; no UI toggle)",
    )
    individual_count: int = Field(default=0, description="Individuals in the dataset")
    relationship_count: int = Field(
        default=0, description="Relationships in the dataset (by their source individual)"
    )
    created_at: Optional[datetime] = None
    last_modified: Optional[datetime] = None


class DatasetCreateRequest(BaseModel):
    """Request to create a dataset over a taxonomy's schema."""

    taxonomy_id: str
    identifier: str = Field(
        ...,
        min_length=2,
        max_length=64,
        description="Slug: a lowercase letter, then lowercase letters, digits, - or _",
    )
    title: str = Field(..., min_length=1, max_length=255)


class DatasetDeletionResponse(BaseModel):
    """What deleting a dataset removed."""

    model_config = ConfigDict(from_attributes=True)

    dataset_id: str
    individual_count: int
    relationship_count: int


class ClassCountsResponse(BaseModel):
    """Content counts for one class."""

    model_config = ConfigDict(from_attributes=True)

    class_id: str = Field(..., description="Class ID")
    individual_count: int = Field(..., description="Individuals typed by the class")
    property_definition_count: int = Field(
        ..., description="Property definitions with the class as domain"
    )
    relationship_count: int = Field(
        ..., description="Relationships whose source is an individual of the class"
    )


class ExternalReferenceResponse(BaseModel):
    """Response containing external reference data."""

    model_config = ConfigDict(from_attributes=True)

    source: str = Field(..., description="Source of the reference")
    identifier: str = Field(..., description="External identifier")
    uri: Optional[str] = Field(default=None, description="External URI")
    metadata: Optional[dict[str, Any]] = Field(default=None, description="Source-specific metadata")


class SourceRevisionSchema(BaseModel):
    """A revision of a mirrored taxonomy's external source (a client's spec)."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    repo: Optional[str] = Field(default=None, min_length=1, description="The source repository")
    commit: Optional[str] = Field(default=None, min_length=1, description="The commit")
    spec_version: Optional[str] = Field(
        default=None, min_length=1, description="The source's own version label"
    )

    def to_domain(self) -> SourceRevision:
        """The domain value; ValueError when every key is missing."""
        return SourceRevision(repo=self.repo, commit=self.commit, spec_version=self.spec_version)

    @classmethod
    def from_domain(cls, revision: Optional[SourceRevision]) -> Optional["SourceRevisionSchema"]:
        if revision is None:
            return None
        return cls(repo=revision.repo, commit=revision.commit, spec_version=revision.spec_version)


class TaxonomyResponse(BaseModel):
    """Response containing taxonomy data."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier (UUID)")
    identifier: str = Field(..., description="Slug-style identifier (e.g. 'tax_life')")
    title: str = Field(..., description="Display name")
    description: Optional[str] = Field(default=None, description="One-paragraph summary")
    vision: Optional[str] = Field(default=None, description="Full vision statement (markdown)")
    color: Optional[str] = Field(default=None, description="Optional hex color '#rrggbb'")
    external_references: list[ExternalReferenceResponse] = Field(
        default_factory=list,
        description="References to the source it was imported from (dr_spec: the DR spec, "
        "whose metadata holds the predicate catalog)",
    )
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    last_modified: Optional[datetime] = Field(
        default=None, description="Last modification timestamp"
    )
    version: int = Field(default=1, description="Version number for optimistic concurrency control")
    status: Literal["draft", "published"] = Field(
        default="draft", description="Publication status (draft or published)"
    )
    mirrored: bool = Field(
        default=False,
        description=(
            "Mirrors an external source of truth (a client's spec): nothing auto-applies,"
            " Context Studio runs no reflection on it, and a landed proposal can't be"
            " reverted here"
        ),
    )
    source_revision: Optional[SourceRevisionSchema] = Field(
        default=None, description="The source revision the taxonomy was last imported at"
    )


# ==================== ConceptScheme Schemas ====================


class ConceptSchemeCreateRequest(BaseModel):
    """Request to create a new concept scheme."""

    title: str = Field(..., description="Display name for the concept scheme", min_length=1)
    identifier: Optional[str] = Field(
        default=None,
        description="Optional slug-style identifier (e.g. 'scheme_ecology'); auto-generated",
    )
    description: Optional[str] = Field(
        default=None, description="Scope note: what belongs in the scheme and what does not"
    )

    @field_validator("title")
    @classmethod
    def _validate_title_field(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Title cannot be empty")
        return value


class ConceptSchemeUpdateRequest(BaseModel):
    """Request to update a concept scheme. Identifier is immutable post-create."""

    title: Optional[str] = Field(default=None, description="New title", min_length=1)
    description: Optional[str] = Field(default=None, description="New scope note")
    color: Optional[str] = Field(
        default=None, description="New hex color '#rrggbb' or null to clear"
    )
    taxonomy_id: Optional[str] = Field(
        default=None, description="Move scheme to a different taxonomy"
    )

    @field_validator("color")
    @classmethod
    def _validate_color_field(cls, value: Optional[str]) -> Optional[str]:
        return _validate_color(value)


class ConceptSchemeResponse(BaseModel):
    """Response containing concept scheme data."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier (UUID)")
    taxonomy_id: str = Field(..., description="Parent taxonomy ID")
    identifier: str = Field(..., description="Slug-style identifier (e.g. 'scheme_ecology')")
    title: str = Field(..., description="Display name")
    description: Optional[str] = Field(default=None, description="Scope note")
    color: Optional[str] = Field(default=None, description="Optional hex color '#rrggbb'")
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    last_modified: Optional[datetime] = Field(
        default=None, description="Last modification timestamp"
    )
    version: int = Field(default=1, description="Version number for optimistic concurrency control")
    status: Literal["draft", "published"] = Field(
        default="draft", description="Publication status (draft or published)"
    )


# ==================== Class Schemas ====================


class ExternalReferenceRequest(BaseModel):
    """Request to add an external reference."""

    source: str = Field(..., description="Source of the reference (e.g., 'dbpedia', 'wikidata')")
    identifier: str = Field(..., description="External identifier")
    uri: Optional[str] = Field(default=None, description="URI to external resource")
    metadata: Optional[dict[str, Any]] = Field(default=None, description="Source-specific metadata")


class LexicalSenseRequest(BaseModel):
    """Request to add a lexical sense."""

    label: str = Field(..., description="The sense label or term")
    language_code: str = Field(..., description="ISO 639-1 language code")
    sense_type: str = Field(..., description="Type of sense (e.g., 'synset', 'word_sense')")


class DataPropertyValueRequest(BaseModel):
    """Request to add a data property value."""

    property_identifier: str = Field(..., description="Property identifier")
    value: str | int | float | bool | None = Field(..., description="Value of the property")
    datatype: Optional[str] = Field(
        default=None, description="Type of the value (e.g., 'xsd:string', 'xsd:integer')"
    )


class DistinguishFromSchema(BaseModel):
    """When to use another class instead of this one."""

    class_id: str = Field(..., min_length=1, description="The other class, in the same taxonomy")
    when: str = Field(..., min_length=1, description="When to use it instead")


class ClassDefinitionFields(BaseModel):
    """A class's operational definition (DR's x-dr-distinguish, -evidence, -standard)."""

    distinguish_from: Optional[list[DistinguishFromSchema]] = Field(
        default=None, description="When to use a sibling class instead; [] clears it"
    )
    evidence_signals: Optional[list[str]] = Field(
        default=None, description="Observable signals that something is an instance; [] clears them"
    )
    standard_reference: Optional[str] = Field(
        default=None, description='The standard the class follows; "" clears it'
    )

    def definition_kwargs(self) -> dict:
        """The given fields, as OntologyService takes them (unset ones left out)."""
        return self.model_dump(include=set(ClassDefinitionFields.model_fields), exclude_none=True)


class ClassCreateRequest(ClassDefinitionFields):
    """Request to create a new class."""

    title: str = Field(..., description="Display name for the class", min_length=1)
    identifier: Optional[str] = Field(
        default=None,
        description="Optional slug-style identifier (e.g. 'cls_gene'); auto-generated from title",
    )
    description: Optional[str] = Field(default=None, description="Optional longer description")
    parent_class_id: Optional[str] = Field(
        default=None, description="Optional ID of parent class for hierarchy"
    )

    @field_validator("title")
    @classmethod
    def _validate_title_field(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Title cannot be empty")
        return value


class ClassUpdateRequest(ClassDefinitionFields):
    """
    Request to update a class. This route keeps the identifier; a proposal's
    class update may change it (#1893).
    """

    title: Optional[str] = Field(default=None, description="New title", min_length=1)
    description: Optional[str] = Field(default=None, description="New description")
    color: Optional[str] = Field(
        default=None, description="New hex color '#rrggbb' or null to clear"
    )

    @field_validator("color")
    @classmethod
    def _validate_color_field(cls, value: Optional[str]) -> Optional[str]:
        return _validate_color(value)


class ClassMoveRequest(BaseModel):
    """Request to move a class to a different concept scheme."""

    target_scheme_id: str = Field(..., description="ID of the target concept scheme")


class LexicalSenseResponse(BaseModel):
    """Response containing lexical sense data."""

    model_config = ConfigDict(from_attributes=True)

    label: str = Field(..., description="The sense label or term")
    language_code: str = Field(..., description="ISO 639-1 language code")
    sense_type: str = Field(..., description="Type of sense")


class DataPropertyValueResponse(BaseModel):
    """Response containing data property value."""

    model_config = ConfigDict(from_attributes=True)

    property_identifier: str = Field(..., description="Property identifier")
    value: Any = Field(
        ...,
        description="Value of the property: text, number, boolean, null, or a JSON array or "
        "object for an array or object attribute",
    )
    datatype: Optional[str] = Field(default=None, description="Type of the value")


class ClassResponse(BaseModel):
    """Response containing class data."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier (UUID)")
    concept_scheme_id: str = Field(..., description="Parent concept scheme ID")
    taxonomy_id: str = Field(..., description="Parent taxonomy ID")
    identifier: str = Field(..., description="Slug-style identifier (e.g. 'cls_organism')")
    title: str = Field(..., description="Display name")
    description: Optional[str] = Field(default=None, description="Optional description")
    color: Optional[str] = Field(default=None, description="Optional hex color '#rrggbb'")
    parent_class_id: Optional[str] = Field(default=None, description="Optional parent class ID")
    structural_property_id: Optional[str] = Field(
        default=None, description="Optional structural property ID"
    )
    derived: bool = Field(
        default=False,
        description=(
            "The client computes its individuals from other data: none is created"
            " directly, and extraction doesn't target it"
        ),
    )
    distinguish_from: list[DistinguishFromSchema] = Field(
        default_factory=list, description="When to use a sibling class instead"
    )
    evidence_signals: list[str] = Field(
        default_factory=list, description="Observable signals that something is an instance"
    )
    standard_reference: Optional[str] = Field(
        default=None, description="The standard the class follows"
    )
    external_references: list[ExternalReferenceResponse] = Field(default_factory=list)
    lexical_senses: list[LexicalSenseResponse] = Field(default_factory=list)
    data_properties: list[DataPropertyValueResponse] = Field(default_factory=list)
    embedding: Optional[list[float]] = Field(
        default=None, description="Optional semantic embedding"
    )
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    last_modified: Optional[datetime] = Field(
        default=None, description="Last modification timestamp"
    )
    version: int = Field(default=1, description="Version number for optimistic concurrency control")
    status: Literal["draft", "published"] = Field(
        default="draft", description="Publication status (draft or published)"
    )


# ==================== Relationship Schemas ====================


class RelationshipCreateRequest(BaseModel):
    """Request to create a new relationship."""

    source_id: str = Field(..., description="ID of source entity")
    target_id: str = Field(..., description="ID of target entity")
    relationship_type: str = Field(
        ...,
        description="Relationship type identifier (e.g., 'related_to', 'parent_of')",
    )
    attributes: Optional[dict[str, str | int | float | bool | None]] = Field(
        default=None,
        description="Values carried on the edge; only names the relationship type allows",
    )


class RelationshipResponse(BaseModel):
    """Response containing relationship data."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier")
    source_id: str = Field(..., description="Source entity ID")
    target_id: str = Field(..., description="Target entity ID")
    property_definition_id: str = Field(
        ..., description="Property definition ID (relationship type)"
    )
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    attributes: dict[str, str | int | float | bool | None] = Field(
        default_factory=dict,
        description=(
            "Values carried on the edge (e.g. a kit's quantity, unit, optional), keyed by"
            " the names the relationship type allows"
        ),
    )


# ==================== PropertyDefinition Schemas ====================


class PropertyDefinitionCreateRequest(BaseModel):
    """Request to create a new property definition."""

    identifier: str = Field(..., description="Machine-readable identifier", min_length=1)
    title: str = Field(..., description="Display name for the property", min_length=1)
    description: Optional[str] = Field(default=None, description="Optional longer description")
    canonical_predicate: Optional[str] = Field(
        default=None,
        description=(
            "The predicate (relation verb, e.g. 'navigates-to') this relationship type"
            " uses, from its taxonomy's predicate catalog (the taxonomy of its domain"
            " class, else its range class); added to the catalog when it's missing"
        ),
    )
    domain_class_id: Optional[str] = Field(
        default=None, description="Class the relationship's source must belong to"
    )
    range_class_id: Optional[str] = Field(
        default=None, description="Class the relationship's target must belong to"
    )
    min_per_source: Optional[int] = Field(
        default=None, ge=0, description="Fewest relationships of this type a source has (default 0)"
    )
    max_per_source: Optional[int] = Field(
        default=None,
        ge=1,
        description="Most relationships of this type a source has (null: no limit)",
    )
    max_per_target: Optional[int] = Field(
        default=None,
        ge=1,
        description="Most relationships of this type a target has (null: no limit)",
    )
    hierarchy: Optional[bool] = Field(
        default=None,
        description="Its relationships form no cycles (needs the same domain and range)",
    )
    symmetric: Optional[bool] = Field(
        default=None,
        description="A relationship one way holds the other way too (same domain and range)",
    )


class PropertyDefinitionUpdateRequest(BaseModel):
    """Request to update a property definition."""

    title: Optional[str] = Field(default=None, description="New title", min_length=1)
    description: Optional[str] = Field(default=None, description="New description")
    canonical_predicate: Optional[str] = Field(
        default=None,
        description=(
            "New predicate (relation verb) from the taxonomy's catalog, added when it's"
            " missing. Only applied when the field is present in the request body; a"
            " type's predicate can't be cleared."
        ),
    )
    is_relevant: Optional[bool] = Field(
        default=None,
        description="Relevance flag (None=not evaluated, True=relevant, False=irrelevant)",
    )
    min_per_source: Optional[int] = Field(default=None, ge=0, description="New minimum per source")
    max_per_source: Optional[int] = Field(
        default=None, ge=1, description="New maximum per source; null removes the limit"
    )
    max_per_target: Optional[int] = Field(
        default=None, ge=1, description="New maximum per target; null removes the limit"
    )
    hierarchy: Optional[bool] = Field(default=None, description="New hierarchy flag")
    symmetric: Optional[bool] = Field(default=None, description="New symmetric flag")


class PredicateResponse(BaseModel):
    """A predicate in a taxonomy's predicate catalog."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier")
    taxonomy_id: str = Field(..., description="The taxonomy whose catalog holds it")
    identifier: str = Field(
        ..., description="The relation verb (e.g. 'part_of'), unique in the taxonomy"
    )
    title: str = Field(..., description="Display name")
    description: Optional[str] = Field(default=None, description="What the relation means")
    inverse: Optional[str] = Field(
        default=None,
        description=(
            "The verb that reads the relation the other way (owl:inverseOf), or null;"
            " it need not be in the catalog"
        ),
    )
    transitive: bool = Field(
        default=False, description="a -> b and b -> c give a -> c (owl:TransitiveProperty)"
    )
    symmetric: bool = Field(
        default=False, description="a -> b gives b -> a (owl:SymmetricProperty)"
    )
    reflexive: bool = Field(
        default=False, description="Every element relates to itself (owl:ReflexiveProperty)"
    )
    functional: bool = Field(
        default=False,
        description="An element relates to at most one other (owl:FunctionalProperty)",
    )
    external_references: list[ExternalReferenceResponse] = Field(
        default_factory=list,
        description=(
            "Client metadata, round-tripped and never checked (DR's category and"
            " archimate_alignment, say)"
        ),
    )
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    last_modified: Optional[datetime] = Field(
        default=None, description="Last modification timestamp"
    )
    version: int = Field(default=1, description="Version number")


class PropertyDefinitionResponse(BaseModel):
    """Response containing property definition data."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier")
    identifier: str = Field(..., description="Machine-readable identifier")
    title: str = Field(..., description="Display name")
    description: Optional[str] = Field(default=None, description="Optional description")
    canonical_predicate: Optional[str] = Field(
        default=None,
        description=(
            "Identifier of the predicate this relationship type uses (e.g. "
            "'navigates-to'), or null if it has none"
        ),
    )
    predicate_id: Optional[str] = Field(
        default=None, description="ID of that predicate in its taxonomy's predicate catalog"
    )
    domain_class_id: Optional[str] = Field(
        default=None, description="Class the relationship's source must belong to, if constrained"
    )
    range_class_id: Optional[str] = Field(
        default=None, description="Class the relationship's target must belong to, if constrained"
    )
    min_per_source: int = Field(
        default=0, description="Fewest relationships of this type a source has (0: optional)"
    )
    max_per_source: Optional[int] = Field(
        default=None, description="Most relationships of this type a source has (null: no limit)"
    )
    max_per_target: Optional[int] = Field(
        default=None, description="Most relationships of this type a target has (null: no limit)"
    )
    hierarchy: bool = Field(
        default=False,
        description="Its relationships form no cycles (needs the same domain and range)",
    )
    symmetric: bool = Field(
        default=False,
        description="A relationship one way holds the other way too (same domain and range)",
    )
    derived: bool = Field(
        default=False,
        description=(
            "The client computes its relationships from other data: none is created"
            " directly, and extraction doesn't target it"
        ),
    )
    is_relevant: Optional[bool] = Field(
        default=None,
        description=("Relevance flag (None=not evaluated, True=relevant, False=irrelevant)"),
    )
    lexical_senses: list[LexicalSenseResponse] = Field(
        default_factory=list,
        description=(
            "Word-sense disambiguation entries. A property whose label has "
            "more than one distinct meaning across the corpus (e.g. 'service' "
            "or 'clock') carries one LexicalSense per sense."
        ),
    )
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    last_modified: Optional[datetime] = Field(
        default=None, description="Last modification timestamp"
    )
    version: int = Field(default=1, description="Version number for optimistic concurrency control")
    status: Literal["draft", "published"] = Field(
        default="draft", description="Publication status (draft or published)"
    )


# ==================== Individual Schemas ====================


class IndividualCreateRequest(BaseModel):
    """Request to create a new individual."""

    class_ids: list[str] | str = Field(
        ...,
        description="ID(s) of the class(es) this individual instantiates (≥1 required)",
    )
    title: str = Field(..., description="Display name for the individual", min_length=1)
    description: Optional[str] = Field(default=None, description="Optional longer description")
    dataset_id: Optional[str] = Field(
        default=None,
        description="The dataset to create it in; may be omitted while the classes' taxonomy "
        "has at most one dataset",
    )

    @field_validator("class_ids", mode="before")
    @classmethod
    def validate_class_ids(cls, v: list[str] | str) -> list[str]:
        """Normalize class_ids to list and validate it's not empty."""
        # Normalize string to list
        if isinstance(v, str):
            v = [v]

        # Reject empty lists
        if not v:
            raise ValueError("At least one class ID is required")

        return v


class IndividualUpdateRequest(BaseModel):
    """Request to update an individual."""

    title: Optional[str] = Field(
        default=None, description="New title for the individual", min_length=1
    )
    description: Optional[str] = Field(default=None, description="New description")
    alternative_labels: Optional[list[str]] = Field(
        default=None, description="The complete new list of other names (replaces the current one)"
    )


class IndividualResponse(BaseModel):
    """Response containing individual data."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier")
    class_ids: list[str] = Field(..., description="Ordered list of parent class IDs")
    dataset_id: Optional[str] = Field(
        default=None, description="The dataset the individual belongs to"
    )
    title: str = Field(..., description="Display name")
    description: Optional[str] = Field(default=None, description="Optional description")
    data_properties: list[DataPropertyValueResponse] = Field(default_factory=list)
    external_references: list[ExternalReferenceResponse] = Field(default_factory=list)
    alternative_labels: list[str] = Field(
        default_factory=list,
        description="Other names for the individual; the duplicate checks match them like the title",
    )
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    last_modified: Optional[datetime] = Field(
        default=None, description="Last modification timestamp"
    )
    version: int = Field(default=1, description="Version number for optimistic concurrency control")
    status: Literal["draft", "published"] = Field(
        default="draft", description="Publication status (draft or published)"
    )


class IndividualClassRequest(BaseModel):
    """Request to manage individual class membership."""

    class_id: str = Field(..., description="ID of the class")


class IndividualClassListRequest(BaseModel):
    """Request to reorder individual class membership."""

    class_ids: list[str] = Field(
        ..., description="Ordered list of class IDs (must match current membership)"
    )


# ==================== AttributeDefinition Schemas ====================


class AttributeDefinitionCreateRequest(BaseModel):
    """Request to create a new attribute definition."""

    identifier: str = Field(..., description="Machine-readable identifier", min_length=1)
    title: str = Field(..., description="Display name for the attribute", min_length=1)
    datatype: str = Field(
        ...,
        description="Data type ('string', 'integer', 'number', 'date' as YYYY-MM-DD, 'boolean', 'array' or 'object')",
        min_length=1,
    )
    description: Optional[str] = Field(default=None, description="Optional longer description")
    is_required: bool = Field(
        default=False, description="Whether attribute is required on instances"
    )
    allowed_values: Optional[list[str]] = Field(
        default=None, description="Optional enum constraint"
    )
    default_value: Optional[str] = Field(default=None, description="Optional default value")
    sort_order: int = Field(
        default=0, description="Display order within the class's attribute list"
    )

    @field_validator("title")
    @classmethod
    def _validate_title_field(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Title cannot be empty")
        return value

    @field_validator("datatype")
    @classmethod
    def _validate_datatype_field(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Datatype cannot be empty")
        valid_types = {dt.value for dt in DataType}
        if value.strip().lower() not in valid_types:
            raise ValueError(
                f"Invalid datatype '{value}'. Must be one of: {', '.join(sorted(valid_types))}"
            )
        return value.strip().lower()


class AttributeDefinitionUpdateRequest(BaseModel):
    """Request to update an attribute definition (partial update)."""

    title: Optional[str] = Field(default=None, description="New title", min_length=1)
    description: Optional[str] = Field(default=None, description="New description")
    datatype: Optional[str] = Field(
        default=None,
        description="New data type ('string', 'integer', 'number', 'date' as YYYY-MM-DD, 'boolean', 'array' or 'object')",
        min_length=1,
    )
    is_required: Optional[bool] = Field(default=None, description="Update required flag")
    allowed_values: Optional[list[str]] = Field(
        default=None, description="Update enum constraint; pass [] to clear"
    )
    default_value: Optional[str] = Field(
        default=None, description="Update default value; pass empty string to clear"
    )
    sort_order: Optional[int] = Field(default=None, description="Update display order")

    @field_validator("datatype")
    @classmethod
    def _validate_datatype_field(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not value.strip():
            raise ValueError("Datatype cannot be empty")
        if value is not None:
            valid_types = {dt.value for dt in DataType}
            if value.strip().lower() not in valid_types:
                raise ValueError(
                    f"Invalid datatype '{value}'. Must be one of: {', '.join(sorted(valid_types))}"
                )
            return value.strip().lower()
        return value


class AttributeDefinitionResponse(BaseModel):
    """Response containing attribute definition data."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique identifier (UUID)")
    class_id: Optional[str] = Field(
        default=None, description="Parent class ID (null for an edge attribute)"
    )
    property_definition_id: Optional[str] = Field(
        default=None,
        description="Relationship type an edge attribute is on (null for a class attribute)",
    )
    identifier: str = Field(..., description="Machine-readable identifier")
    title: str = Field(..., description="Display name")
    datatype: str = Field(
        ..., description="Data type: string, integer, number, date, boolean, array or object"
    )
    description: Optional[str] = Field(default=None, description="Optional description")
    is_required: bool = Field(default=False, description="Whether this attribute is required")
    allowed_values: Optional[list[str]] = Field(
        default=None, description="Optional enum constraint"
    )
    default_value: Optional[str] = Field(default=None, description="Optional default value")
    sort_order: int = Field(default=0, description="Display order within the class's attributes")
    external_references: list[ExternalReferenceResponse] = Field(
        default_factory=list, description="References to external knowledge bases"
    )
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    last_modified: Optional[datetime] = Field(
        default=None, description="Last modification timestamp"
    )
    version: int = Field(default=1, description="Version number for optimistic concurrency control")
    status: Literal["draft", "published"] = Field(
        default="draft", description="Publication status (draft or published)"
    )
    source_run_id: Optional[str] = Field(
        default=None,
        description="ID of the pipeline run that created or last modified this entity",
    )


# ==================== List Response Schemas ====================


class ListResponse(BaseModel, Generic[T]):
    """Generic paginated list response."""

    model_config = ConfigDict(from_attributes=True)

    items: list[T] = Field(..., description="List of items")
    total: int = Field(..., description="Total number of items")
    limit: int = Field(..., description="Limit applied")
    offset: int = Field(..., description="Offset applied")


# ==================== Error Response Schema ====================


class ErrorResponse(BaseModel):
    """Error response."""

    detail: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(default=None, description="Error code for client handling")
