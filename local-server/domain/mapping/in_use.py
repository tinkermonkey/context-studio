"""
Mapping rules that name an entity a change would remove (#1753).

Deleting a class, predicate, relationship type or attribute that a mapping rule
(or a mapping's settings) names, or removing an allowed value a guard uses,
leaves the rule pointing at nothing. Such a change is flagged on review with the
rules it affects (a `MappingUse` each), and apply refuses it until none names
the entity any more.

A proposal covers one taxonomy, and a mapping belongs to its source taxonomy,
so what a refusal asks for depends on where the rules live:

- rules of the proposal's own taxonomy are fixed in the same proposal (update
  or delete the rule, earlier in seq than the change they block);
- rules of another taxonomy can't be fixed by this proposal: the fix is
  proposed on the taxonomy that owns them first, and the change is applied
  again once it has landed. An open proposal there that fixes the rule is the
  one that must land first (`FixElsewhere`, #1866): computed on each read,
  never stored.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from domain.mapping.value_objects import EntityKind, RuleKind, Side

if TYPE_CHECKING:
    from domain.mapping.fixes import SuggestedFix


@dataclass(frozen=True)
class FixElsewhere:
    """
    The open proposal on the taxonomy that owns a rule which fixes it (#1866):
    the one a change blocked by the rule waits on. Computed when a proposal is
    read, never stored; once it lands the rule no longer names the entity.

    Attributes:
        proposal_id: The proposal on the owning taxonomy
        proposal_title: Its title
        proposal_status: Its status (open while it has undecided operations)
        seq: The seq of its operation that stops the rule naming the entity
        operation_status: That operation's status (pending or failed)
    """

    proposal_id: str
    proposal_title: str
    proposal_status: str
    seq: int
    operation_status: str


@dataclass(frozen=True)
class MappingUse:
    """
    One place a mapping names an entity: a rule's params, or a mapping's settings.

    Attributes:
        mapping_id: The mapping
        mapping_identifier: Its identifier on its source taxonomy (e.g. "c4")
        mapping_title: Its title
        owner_taxonomy_id: The taxonomy that owns it (its source), where changes
            to it are proposed
        owner_taxonomy_title: That taxonomy's title (None when it is gone)
        rule_id: The rule (None for the mapping's settings)
        rule_kind: The rule's kind (None for the mapping's settings)
        rule_identifier: The rule's own identifier, if it has one
        rule_position: The rule's position among its mapping's rules of its kind
        role: Where it names the entity (a params path such as "source_class",
            "when.attribute" or "settings.merge_by_name")
        side: Which of the mapping's taxonomies the entity is in
        entity_kind: The kind of entity named
        entity_id: The entity named (an attribute, for a deleted class's attribute)
        detail: What about the entity matters (e.g. the guard values removed)
        fixed_by_seq: Set on review: the seq of the operation of the same proposal
            that stops this rule naming the entity (None when none does, or when
            the rule is on another taxonomy, which the proposal can't change)
        suggested_fixes: Set on review when nothing fixes it yet: the edits
            that would stop the rule naming the entity, each a ready operation
            (see `domain.mapping.fixes`, #1871)
        fixed_elsewhere: Set on review for a rule of another taxonomy: the open
            proposal there that fixes it, which must land first (#1866)
    """

    mapping_id: str
    mapping_identifier: str
    mapping_title: str
    owner_taxonomy_id: str
    owner_taxonomy_title: str | None
    rule_id: str | None
    rule_kind: RuleKind | None
    rule_identifier: str | None
    rule_position: int | None
    role: str
    side: Side
    entity_kind: EntityKind
    entity_id: str
    detail: str | None = None
    fixed_by_seq: int | None = None
    suggested_fixes: tuple["SuggestedFix", ...] = ()
    fixed_elsewhere: FixElsewhere | None = None

    @property
    def label(self) -> str:
        """The place as a person reads it: "element rule #2 'persona' of mapping c4 (role)"."""
        if self.rule_kind is None:
            return f"the settings of mapping {self.mapping_identifier} ({self.role})"
        name = f" '{self.rule_identifier}'" if self.rule_identifier else ""
        return (
            f"{self.rule_kind.value} rule #{(self.rule_position or 0) + 1}{name}"
            f" of mapping {self.mapping_identifier} ({self.role})"
        )


def order_to_fix(uses: list[MappingUse], proposal_taxonomy_id: str) -> list[str]:
    """
    The steps that let a change go through, for an agent to follow: the rules
    of another taxonomy are fixed by a proposal on that taxonomy first (this
    proposal covers one taxonomy and can't); the rules of the proposal's own
    taxonomy are fixed in the proposal, ahead of the change.
    """
    steps: list[str] = []
    by_owner: dict[str, list[MappingUse]] = {}
    for use in uses:
        if use.owner_taxonomy_id != proposal_taxonomy_id:
            by_owner.setdefault(use.owner_taxonomy_id, []).append(use)
    for owner_id, found in by_owner.items():
        title = found[0].owner_taxonomy_title or owner_id
        waiting = {
            u.fixed_elsewhere.proposal_id: u.fixed_elsewhere for u in found if u.fixed_elsewhere
        }
        for fix in waiting.values():
            steps.append(
                f"Apply proposal '{fix.proposal_title}' ({fix.proposal_id}) on taxonomy"
                f" {title}: its operation #{fix.seq} ({fix.operation_status}) fixes a rule"
                " that names the entity, so it must land first."
            )
        unfixed = [u for u in found if u.fixed_elsewhere is None]
        if unfixed:
            steps.append(
                f"Propose the fix on taxonomy {title} ({owner_id}), which owns the mapping:"
                f" update or delete {_listing(unfixed)} so none names the entity, and apply it."
                " A proposal covers one taxonomy, so this one can't make that change."
            )
    own = [u for u in uses if u.owner_taxonomy_id == proposal_taxonomy_id]
    if own:
        steps.append(
            f"In this proposal, update or delete {_listing(own)} so none names the entity,"
            " with a lower seq than this operation, and apply that first."
        )
    if steps:
        steps.append("Then apply this operation again: it goes through once no rule names it.")
    return steps


def refusal(uses: list[MappingUse], proposal_taxonomy_id: str, what: str) -> str:
    """
    The reason apply gives for refusing a change: what names the entity, and
    the order to fix it in.
    """
    named = "; ".join(_describe(u) for u in uses[:5])
    more = f" and {len(uses) - 5} more" if len(uses) > 5 else ""
    steps = " ".join(
        f"({n}) {step}" for n, step in enumerate(order_to_fix(uses, proposal_taxonomy_id), 1)
    )
    return f"{what} is named by {len(uses)} mapping rule(s): {named}{more}. {steps}"


def _describe(use: MappingUse) -> str:
    owner = f" on taxonomy {use.owner_taxonomy_title}" if use.owner_taxonomy_title else ""
    detail = f", {use.detail}" if use.detail else ""
    return f"{use.label}{owner}{detail}"


def _listing(uses: list[MappingUse]) -> str:
    return ", ".join(
        f"rule {u.rule_id}" if u.rule_id else f"the settings of mapping {u.mapping_id}"
        for u in uses
    )
