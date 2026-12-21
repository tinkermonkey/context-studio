"""Pydantic schemas for reading mappings between taxonomies (#1754)."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from domain.mapping.check import MappingCheck, MappingProblem
from domain.mapping.choices import Choice, MappingChoices, SideChoices
from domain.mapping.effect import RuleEffect
from domain.mapping.fixes import SuggestedFix
from domain.mapping.in_use import FixElsewhere, MappingUse, order_to_fix
from domain.versioning.proposal_service import RuleAtRisk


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
        ...,
        description="element, identity, containment, placement, fold, relationship or derived",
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
    suggested_fixes: list["SuggestedFixResponse"] = Field(
        default_factory=list,
        description="For a broken reference or a guard value no longer allowed: the edits that "
        "would stop the rule (or the settings) naming it, the ones that keep most of it first "
        "(drop the parts that name it, narrow the guard, edit the settings, then delete the "
        "rule). Each operation has no seq: propose it on the mapping's source taxonomy (a new "
        "proposal, or an open one's /amend with the next free seq). A check has no proposal, "
        "so in_this_proposal is always true here: the fix goes on the mapping's own taxonomy. "
        "A proposal holds one operation per target, so an open proposal that already changes "
        "the rule refuses a second one",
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
            suggested_fixes=[
                SuggestedFixResponse.from_domain(fix, fix.taxonomy_id)
                for fix in problem.suggested_fixes
            ],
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


class MatchedEntityResponse(BaseModel):
    """One individual or relationship a rule matches."""

    id: str
    title: str


class RuleEffectResponse(BaseModel):
    """What a rule would match in its source taxonomy's data once the fix is applied."""

    matches: str = Field(..., description="individuals or relationships")
    count: int = Field(..., description="How many it matches today")
    sample: list[MatchedEntityResponse] = Field(
        default_factory=list, description="Up to 5 of them, by name"
    )
    names_new: bool = Field(
        False,
        description="It names an entity this proposal creates, which has no data yet: the "
        "count is what the rest of the rule matches today",
    )

    @classmethod
    def from_domain(cls, effect: RuleEffect) -> "RuleEffectResponse":
        return cls(
            matches=effect.matches.value,
            count=effect.count,
            sample=[MatchedEntityResponse(id=m.id, title=m.title) for m in effect.sample],
            names_new=effect.names_new,
        )


class SuggestedFixResponse(BaseModel):
    """One edit that stops a rule (or a mapping's settings) naming what a change removes."""

    kind: str = Field(
        ...,
        description="retarget_rule (name a replacement candidate, see basis), narrow_guard (stop "
        "testing the removed values), drop_parts (leave out the optional parts that name it), "
        "edit_settings (the mapping's settings), or delete_rule",
    )
    summary: str = Field(..., description="The fix as a person reads it")
    basis: Optional[str] = Field(
        None,
        description="For a retarget (or a settings edit naming a replacement), where the "
        "candidate comes from: successor (the replacement the change names: a merge, rename "
        "or split), parent (the deleted class's parent), same_name (an entity of the same "
        "kind with the same identifier or title on the taxonomy, or created by this "
        "proposal). Each candidate is its own fix; none is picked for you",
    )
    replacement_id: Optional[str] = Field(
        None, description='That candidate: an id, or "$<ref>" of a create in this proposal'
    )
    effect: Optional[RuleEffectResponse] = Field(
        None,
        description="For a rule update: what the rule would then match in its source "
        "taxonomy's data (individuals or relationships, a count and a sample)",
    )
    taxonomy_id: str = Field(
        ..., description="The taxonomy that owns the mapping, where the fix is proposed"
    )
    taxonomy_title: Optional[str] = None
    in_this_proposal: bool = Field(
        ...,
        description="Whether the fix goes in this proposal. False for a rule of another "
        "taxonomy: propose `operation` on that taxonomy and apply it first",
    )
    operation: dict[str, Any] = Field(
        ...,
        description="The fix as a ready operation ({seq, op, kind, target_id, fields, "
        "rationale}), to add to this proposal as it is (amend_proposal add, or the REST "
        "amend). seq is the highest free seq ahead of the change when one is free (after the "
        "create of a successor it names), else the next free one: applied together, the fix "
        "still runs ahead of the change. No seq for another taxonomy's rule",
    )

    @classmethod
    def from_domain(cls, fix: SuggestedFix, proposal_taxonomy_id: str) -> "SuggestedFixResponse":
        """The response for a fix ProposalService.mapping_uses suggests."""
        operation: dict[str, Any] = {
            "op": fix.op,
            "kind": fix.target_kind,
            "target_id": fix.target_id,
            "fields": fix.fields,
            "rationale": fix.summary,
        }
        if fix.seq is not None:
            operation = {"seq": fix.seq, **operation}
        return cls(
            kind=fix.kind.value,
            summary=fix.summary,
            basis=fix.basis.value if fix.basis else None,
            replacement_id=fix.replacement_id,
            effect=RuleEffectResponse.from_domain(fix.effect) if fix.effect else None,
            taxonomy_id=fix.taxonomy_id,
            taxonomy_title=fix.taxonomy_title,
            in_this_proposal=fix.taxonomy_id == proposal_taxonomy_id,
            operation=operation,
        )


class FixElsewhereResponse(BaseModel):
    """The open proposal on the taxonomy that owns a rule which fixes it, and must land first."""

    proposal_id: str
    proposal_title: str
    proposal_status: str = Field(..., description="open while it has undecided operations")
    seq: int = Field(..., description="Its operation that stops the rule naming the entity")
    operation_status: str = Field(..., description="That operation's status: pending or failed")

    @classmethod
    def from_domain(cls, fix: FixElsewhere) -> "FixElsewhereResponse":
        return cls(
            proposal_id=fix.proposal_id,
            proposal_title=fix.proposal_title,
            proposal_status=fix.proposal_status,
            seq=fix.seq,
            operation_status=fix.operation_status,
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
    fixed_elsewhere: Optional[FixElsewhereResponse] = Field(
        default=None,
        description="On a proposal read, for a rule of another taxonomy: the open proposal "
        "there with an undecided operation that fixes it, which must land first (computed on "
        "each read, never stored). Once it lands nothing names the entity and the use is gone",
    )
    suggested_fixes: list[SuggestedFixResponse] = Field(
        default_factory=list,
        description="On a proposal read, when nothing fixes it yet (here or elsewhere): "
        "the edits that would let the change through, the ones that keep most of the rule "
        "first (retarget, narrow or drop parts, then delete). Apply one, then the change. "
        "Empty on the /mappings/uses lookup",
    )

    @classmethod
    def from_domain(
        cls, use: MappingUse, proposal_taxonomy_id: Optional[str] = None
    ) -> "MappingUseResponse":
        """The response for a use found by MappingService.uses_of (or a proposal's review)."""
        return cls(
            suggested_fixes=[
                SuggestedFixResponse.from_domain(f, proposal_taxonomy_id or use.owner_taxonomy_id)
                for f in use.suggested_fixes
            ],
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
            fixed_elsewhere=(
                FixElsewhereResponse.from_domain(use.fixed_elsewhere)
                if use.fixed_elsewhere
                else None
            ),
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
            uses=[MappingUseResponse.from_domain(u, proposal_taxonomy_id) for u in uses],
            order=order_to_fix(uses, proposal_taxonomy_id),
        )


class RuleAtRiskResponse(BaseModel):
    """A rule (or the settings) an open proposal's undecided operation would orphan."""

    proposal_id: str
    proposal_title: str
    taxonomy_id: str = Field(..., description="The taxonomy the proposal is on")
    operation_id: str
    seq: int
    op: str = Field(..., description="delete, or update (an allowed-value removal)")
    kind: str = Field(..., description="What it changes: class, predicate, property or attribute")
    target_id: str
    target_title: Optional[str] = Field(
        default=None, description="The title (else identifier) of what it changes, as proposed"
    )
    status: str = Field(..., description="pending or failed")
    use: MappingUseResponse = Field(
        ...,
        description="Where the rule names it; fixed_by_seq is set when another operation of the "
        "proposal already stops the rule naming it",
    )

    @classmethod
    def from_domain(cls, risk: RuleAtRisk) -> "RuleAtRiskResponse":
        operation, proposal = risk.operation, risk.proposal
        base = operation.base or {}
        title = base.get("title") or base.get("identifier")
        return cls(
            proposal_id=proposal.id,
            proposal_title=proposal.title,
            taxonomy_id=proposal.taxonomy_id,
            operation_id=operation.id,
            seq=operation.seq,
            op=operation.op.value,
            kind=operation.kind.value,
            target_id=str(operation.target_id),
            target_title=title if isinstance(title, str) else None,
            status=operation.status.value,
            use=MappingUseResponse.from_domain(risk.use, proposal.taxonomy_id),
        )


class MappingRulesAtRiskResponse(BaseModel):
    """The rules of a mapping that open proposals would orphan (#1868)."""

    mapping_id: str
    risks: list[RuleAtRiskResponse] = Field(
        ..., description="By proposal (newest first), then operation seq"
    )
    total: int


class MappingUsesResponse(BaseModel):
    """Where mappings name some entities: the rules, by mapping and position."""

    uses: list[MappingUseResponse]
    total: int


class ChoiceResponse(BaseModel):
    """One entity a rule can name."""

    id: str
    title: str
    identifier: Optional[str] = None
    owner_id: Optional[str] = Field(
        default=None, description="For an attribute, the class or relationship type it is on"
    )
    owner_title: Optional[str] = None
    allowed_values: list[str] = Field(
        default_factory=list, description="For an attribute, the values it allows (empty: any)"
    )

    @classmethod
    def from_domain(cls, choice: Choice) -> "ChoiceResponse":
        return cls(
            id=choice.id,
            title=choice.title,
            identifier=choice.identifier,
            owner_id=choice.owner_id,
            owner_title=choice.owner_title,
            allowed_values=list(choice.allowed_values),
        )


class SideChoicesResponse(BaseModel):
    """What one taxonomy of a mapping offers a rule, each list by title."""

    taxonomy_id: str
    classes: list[ChoiceResponse]
    predicates: list[ChoiceResponse]
    relationship_types: list[ChoiceResponse] = Field(
        ..., description="Those whose predicate, or one of whose ends, is in the taxonomy"
    )
    attributes: list[ChoiceResponse] = Field(
        ..., description="Of its classes and of its relationship types (edge attributes)"
    )

    @classmethod
    def from_domain(cls, side: SideChoices) -> "SideChoicesResponse":
        def each(choices: list[Choice]) -> list[ChoiceResponse]:
            return [ChoiceResponse.from_domain(c) for c in choices]

        return cls(
            taxonomy_id=side.taxonomy_id,
            classes=each(side.classes),
            predicates=each(side.predicates),
            relationship_types=each(side.relationship_types),
            attributes=each(side.attributes),
        )


class MappingChoicesResponse(BaseModel):
    """What a mapping's source and target taxonomies offer its rules, for a rule editor."""

    mapping_id: str
    source: SideChoicesResponse
    target: SideChoicesResponse

    @classmethod
    def from_domain(cls, choices: MappingChoices) -> "MappingChoicesResponse":
        return cls(
            mapping_id=choices.mapping_id,
            source=SideChoicesResponse.from_domain(choices.source),
            target=SideChoicesResponse.from_domain(choices.target),
        )


# MappingProblemResponse names SuggestedFixResponse, defined after it
MappingProblemResponse.model_rebuild()
