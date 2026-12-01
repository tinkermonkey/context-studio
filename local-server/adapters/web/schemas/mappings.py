"""Pydantic schemas for reading mappings between taxonomies (#1754)."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from domain.mapping.check import MappingCheck, MappingProblem
from domain.mapping.in_use import MappingUse, order_to_fix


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


class MappingProblemResponse(BaseModel):
    """One thing wrong with a mapping."""

    kind: str = Field(
        ...,
        description="broken_reference (a rule names something that is gone, of another kind or "
        "in the wrong taxonomy), guard_value_not_allowed (its attribute no longer allows a "
        "value the guard tests) or unreachable_rule (an earlier unguarded element rule for "
        "the same class matches first)",
    )
    message: str = Field(..., description="It in a line")
    rule_id: Optional[str] = Field(default=None, description="The rule (None: the settings)")
    rule_kind: Optional[str] = None
    rule_identifier: Optional[str] = None
    rule_position: Optional[int] = Field(default=None, description="Among the rules of its kind")
    role: Optional[str] = Field(default=None, description="Where it names the entity")
    entity_id: Optional[str] = Field(default=None, description="The entity it names")
    shadowed_by_rule_id: Optional[str] = Field(
        default=None, description="For an unreachable rule, the earlier rule that matches first"
    )

    @classmethod
    def from_domain(cls, problem: MappingProblem) -> "MappingProblemResponse":
        """The response for one problem of a check."""
        return cls(
            kind=problem.kind.value,
            message=problem.message,
            rule_id=problem.rule_id,
            rule_kind=problem.rule_kind.value if problem.rule_kind else None,
            rule_identifier=problem.rule_identifier,
            rule_position=problem.rule_position,
            role=problem.role,
            entity_id=problem.entity_id,
            shadowed_by_rule_id=problem.shadowed_by_rule_id,
        )


class MappingCheckResponse(BaseModel):
    """What is wrong with a mapping that proposals didn't catch."""

    mapping_id: str
    rules_checked: int
    ok: bool = Field(..., description="Nothing is wrong")
    problems: list[MappingProblemResponse] = Field(
        ..., description="Settings first, then by rule in the order they apply"
    )

    @classmethod
    def from_domain(cls, check: MappingCheck) -> "MappingCheckResponse":
        """The response for a mapping's check."""
        return cls(
            mapping_id=check.mapping_id,
            rules_checked=check.rules_checked,
            ok=check.ok,
            problems=[MappingProblemResponse.from_domain(p) for p in check.problems],
        )


class MappingUseResponse(BaseModel):
    """A rule, or a mapping's settings, that names an entity a change would remove."""

    mapping_id: str
    mapping_identifier: str
    mapping_title: str
    owner_taxonomy_id: str = Field(
        ...,
        description="The taxonomy that owns the mapping (its source): its rules change only "
        "in a proposal on it",
    )
    owner_taxonomy_title: Optional[str] = None
    rule_id: Optional[str] = Field(default=None, description="The rule (None: the settings)")
    rule_kind: Optional[str] = None
    rule_identifier: Optional[str] = None
    rule_position: Optional[int] = None
    role: str = Field(..., description="Where it names the entity (e.g. source_class)")
    side: str = Field(..., description="source or target: the mapping's taxonomy it is in")
    entity_kind: str = Field(..., description="class, predicate, property or attribute")
    entity_id: str
    detail: Optional[str] = Field(
        default=None, description="E.g. the removed allowed values its guard tests"
    )
    fixed_by_seq: Optional[int] = Field(
        default=None,
        description="The seq of the operation of this proposal that deletes or updates the "
        "rule so it no longer names the entity; that one applies first. Null when none does "
        "or the rule is on another taxonomy",
    )

    @classmethod
    def from_domain(cls, use: MappingUse) -> "MappingUseResponse":
        """The response for a use found by MappingService.uses_of."""
        return cls(
            mapping_id=use.mapping_id,
            mapping_identifier=use.mapping_identifier,
            mapping_title=use.mapping_title,
            owner_taxonomy_id=use.owner_taxonomy_id,
            owner_taxonomy_title=use.owner_taxonomy_title,
            rule_id=use.rule_id,
            rule_kind=use.rule_kind.value if use.rule_kind else None,
            rule_identifier=use.rule_identifier,
            rule_position=use.rule_position,
            role=use.role,
            side=use.side.value,
            entity_kind=use.entity_kind.value,
            entity_id=use.entity_id,
            detail=use.detail,
            fixed_by_seq=use.fixed_by_seq,
        )


class MappingInUseResponse(BaseModel):
    """What stops an operation from applying because mapping rules name what it removes."""

    uses: list[MappingUseResponse] = Field(..., description="The rules, by mapping and position")
    order: list[str] = Field(
        ...,
        description="The steps that let it through, in order: a fix on the taxonomy that owns "
        "rules of another taxonomy comes first (a proposal covers one taxonomy), then rules of "
        "this one in this proposal ahead of the operation, then applying the operation again",
    )

    @classmethod
    def from_domain(
        cls, uses: list[MappingUse], proposal_taxonomy_id: str
    ) -> "MappingInUseResponse":
        """The response for the uses an operation of a proposal on the taxonomy runs into."""
        return cls(
            uses=[MappingUseResponse.from_domain(u) for u in uses],
            order=order_to_fix(uses, proposal_taxonomy_id),
        )


class MappingUsesResponse(BaseModel):
    """Where mappings name some entities: the rules, by mapping and position."""

    uses: list[MappingUseResponse]
    total: int
