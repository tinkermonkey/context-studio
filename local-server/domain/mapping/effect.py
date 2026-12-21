"""
What a mapping rule would match in its source taxonomy's data (#1867).

Context Studio stores and checks mapping rules; clients run them. To show what
a suggested edit would do, a rule is read here for the part of the source data
it applies to, which is all a reviewer needs to compare two candidates:

- an element rule: the individuals of its source class that pass its guard;
- a derived rule: the individuals of its via classes (the elements its path
  goes through);
- a containment or placement rule: the relationships of its relationship type;
- an identity, fold or relationship rule: the relationships whose type uses
  its predicate.

This module only reads the params (`rule_scope`); the proposal service counts
the matches in the data. Nothing here knows what any taxonomy means.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping

from domain.mapping.value_objects import RuleKind

# How many matches an effect lists by name
SAMPLE_SIZE = 5


class MatchKind(str, Enum):
    """What a rule matches in the source data."""

    INDIVIDUALS = "individuals"
    RELATIONSHIPS = "relationships"


@dataclass(frozen=True)
class Guard:
    """An element rule's guard: an attribute's value in (or not in) a list."""

    attribute_id: str
    values: frozenset[str]
    include: bool

    def admits(self, value: Any) -> bool:
        """Whether an individual with this value of the attribute passes (None: no value)."""
        if value is None:
            held: set[str] = set()
        elif isinstance(value, list):
            held = {_text(v) for v in value}
        else:
            held = {_text(value)}
        return bool(held & self.values) if self.include else not held & self.values


@dataclass(frozen=True)
class RuleScope:
    """
    The source data a rule applies to, read from its params.

    Attributes:
        matches: Individuals or relationships
        class_ids: For individuals, the classes they belong to (any of them)
        guard: For individuals, the guard they must pass
        property_ids: For relationships, the relationship types they have
        predicate_ids: For relationships, the predicates their type uses
    """

    matches: MatchKind
    class_ids: tuple[str, ...] = ()
    guard: Guard | None = None
    property_ids: tuple[str, ...] = ()
    predicate_ids: tuple[str, ...] = ()

    @property
    def ids(self) -> tuple[str, ...]:
        """Every entity id the scope names (a guard's attribute included)."""
        guard = (self.guard.attribute_id,) if self.guard else ()
        return self.class_ids + guard + self.property_ids + self.predicate_ids


@dataclass(frozen=True)
class MatchedEntity:
    """One individual or relationship a rule matches, as a person reads it."""

    id: str
    title: str


@dataclass(frozen=True)
class RuleEffect:
    """
    What a rule would match in its source taxonomy's data.

    Attributes:
        matches: Individuals or relationships
        count: How many it matches today
        sample: Up to SAMPLE_SIZE of them, by name
        names_new: It names an entity the proposal creates, which has no data
            yet: the count is what the rest of the rule matches today
    """

    matches: MatchKind
    count: int
    sample: tuple[MatchedEntity, ...] = ()
    names_new: bool = False


def rule_scope(kind: RuleKind | str, params: Mapping[str, Any]) -> RuleScope:
    """The source data a rule of this kind applies to (params as check_params stores them)."""
    kind = RuleKind(kind)
    if kind is RuleKind.ELEMENT:
        when = params.get("when")
        guard = None
        if isinstance(when, Mapping) and when.get("attribute"):
            include = "in" in when
            guard = Guard(
                attribute_id=str(when["attribute"]),
                values=frozenset(str(v) for v in when.get("in" if include else "not_in", [])),
                include=include,
            )
        return RuleScope(
            MatchKind.INDIVIDUALS, class_ids=(str(params["source_class"]),), guard=guard
        )
    if kind is RuleKind.DERIVED:
        return RuleScope(
            MatchKind.INDIVIDUALS, class_ids=tuple(str(c) for c in params["via_classes"])
        )
    if kind in (RuleKind.CONTAINMENT, RuleKind.PLACEMENT):
        return RuleScope(MatchKind.RELATIONSHIPS, property_ids=(str(params["relationship_type"]),))
    return RuleScope(MatchKind.RELATIONSHIPS, predicate_ids=(str(params["predicate"]),))


def _text(value: Any) -> str:
    """A stored value as a guard lists it (a boolean as true or false)."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
