"""Pydantic schemas for reading mappings between taxonomies (#1754)."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class MappingTaxonomySchema(BaseModel):
    """One side of a mapping."""

    id: str = Field(..., description="The taxonomy's id")
    identifier: Optional[str] = Field(
        default=None, description="Its identifier (None if it is gone)"
    )
    title: Optional[str] = Field(default=None, description="Its title (None if it is gone)")


class RuleReferenceResponse(BaseModel):
    """One entity a rule, or the mapping's settings, names."""

    side: str = Field(..., description="source or target: the taxonomy it is in")
    kind: str = Field(..., description="class, predicate, property or attribute")
    entity_id: str = Field(..., description="Its id")
    role: str = Field(
        ..., description="Where it appears in the params (e.g. source_class, when.attribute)"
    )
    values: list[str] = Field(
        default_factory=list, description="For a guard's attribute, the values the guard uses"
    )
    identifier: Optional[str] = Field(default=None, description="Its identifier")
    title: Optional[str] = Field(default=None, description="Its title")
    found: bool = Field(..., description="The entity still exists")


class MappingRuleResponse(BaseModel):
    """One rule of a mapping."""

    id: str
    kind: str = Field(
        ..., description="element, identity, containment, fold, relationship or derived"
    )
    position: int = Field(..., description="Its order among the rules of its kind (0 first)")
    identifier: Optional[str] = None
    description: Optional[str] = None
    params: dict[str, Any] = Field(..., description="What the rule says, by kind")
    curation: Optional[dict[str, Any]] = Field(
        default=None, description="Who made it and how sure they are (SSSOM's fields that are set)"
    )
    references: list[RuleReferenceResponse] = Field(..., description="The entities it names")
    last_modified: datetime


class MappingSummaryResponse(BaseModel):
    """A mapping as a list shows it."""

    id: str
    identifier: str = Field(..., description="Its name on the source taxonomy")
    title: str
    description: Optional[str] = None
    source_taxonomy: MappingTaxonomySchema = Field(..., description="The taxonomy it reads")
    target_taxonomy: MappingTaxonomySchema = Field(..., description="The taxonomy it reads it as")
    rule_count: int
    last_modified: datetime


class MappingResponse(MappingSummaryResponse):
    """A mapping with its settings and its rules in the order they apply."""

    settings: dict[str, Any] = Field(..., description="Mapping-wide values (e.g. merge_by_name)")
    settings_references: list[RuleReferenceResponse] = Field(
        ..., description="The entities the settings name"
    )
    created_at: datetime
    rules: list[MappingRuleResponse] = Field(..., description="By kind, then position")


class MappingListResponse(BaseModel):
    """Mappings, by identifier."""

    items: list[MappingSummaryResponse]
    total: int
