"""
The report `check_mapping` gives (#1753): what is wrong with a mapping that
proposals didn't catch, such as a first import or a direct write.

Proposals refuse a rule that names something missing or a guard value the
attribute doesn't allow, and flag a delete that would orphan a rule. What gets
past them is found here:

- broken references: a rule (or the mapping's settings) names an entity that
  is gone, of another kind, or in the wrong taxonomy;
- guard values no longer allowed: a guard's attribute no longer allows a value
  the guard tests;
- unreachable element rules: element rules apply first match wins, so a rule
  after an unguarded rule for the same source class never applies.

Whether a rule ever fires on real models is not checked here: only an engine
that runs the mapping can say (DR's coverage audit, documentation_robotics#1400).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

from domain.mapping.value_objects import RuleKind

if TYPE_CHECKING:
    from domain.mapping.fixes import SuggestedFix


class ProblemKind(str, Enum):
    """What is wrong."""

    BROKEN_REFERENCE = "broken_reference"
    GUARD_VALUE_NOT_ALLOWED = "guard_value_not_allowed"
    UNREACHABLE_RULE = "unreachable_rule"


@dataclass(frozen=True)
class MappingProblem:
    """
    One problem of a mapping.

    Attributes:
        kind: What is wrong
        message: It in a line
        rule_id: The rule it is in (None for the mapping's settings)
        rule_kind: That rule's kind
        rule_identifier: That rule's own identifier, if it has one
        rule_position: That rule's position among the rules of its kind
        role: Where in the rule or settings the entity is named (a params path)
        entity_id: The entity named, for the reference problems
        shadowed_by_rule_id: For an unreachable rule, the earlier rule that
            matches every element it could
        suggested_fixes: For a broken reference or a guard value no longer
            allowed, the edits that would stop the rule (or settings) naming it,
            the ones that keep most of it first (see `domain.mapping.fixes`).
            Each has no seq: it is proposed on the mapping's source taxonomy
    """

    kind: ProblemKind
    message: str
    rule_id: str | None = None
    rule_kind: RuleKind | None = None
    rule_identifier: str | None = None
    rule_position: int | None = None
    role: str | None = None
    entity_id: str | None = None
    shadowed_by_rule_id: str | None = None
    suggested_fixes: tuple["SuggestedFix", ...] = ()


@dataclass(frozen=True)
class MappingCheck:
    """
    A mapping's report.

    Attributes:
        mapping_id: The mapping checked
        rules_checked: How many rules it has
        problems: Everything wrong, settings first, then by rule in apply order
    """

    mapping_id: str
    rules_checked: int
    problems: list[MappingProblem] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """Whether nothing is wrong."""
        return not self.problems
