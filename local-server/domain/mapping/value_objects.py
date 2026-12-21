"""
Value objects of the mapping context.

A rule names entities of the two taxonomies by id. Each name is also kept as a
RuleReference (its side, entity kind and role in the rule), so the entities a
mapping uses can be looked up without reading rule params: that is what in-use
checks and the stale-rule report query.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Any


class RuleKind(str, Enum):
    """
    The seven kinds of mapping rule.

    - element: a source class (with an optional guard on one of its attributes)
      becomes a target class; first match wins within a mapping
    - identity: two source elements joined by a predicate are one target element
    - containment: a source relationship type means parent and child in the target
    - placement: a source relationship type puts one element on each host, so
      one element on three hosts is three instances, each of that element with
      its host as parent
    - fold: a source element with no target class attaches to the element at the
      other end of a predicate
    - relationship: a source predicate becomes a target relation, kept or flipped
    - derived: a target relation stands for a two-link path through a source element
    """

    ELEMENT = "element"
    IDENTITY = "identity"
    CONTAINMENT = "containment"
    PLACEMENT = "placement"
    FOLD = "fold"
    RELATIONSHIP = "relationship"
    DERIVED = "derived"


class Side(str, Enum):
    """Which taxonomy a reference points into."""

    SOURCE = "source"
    TARGET = "target"


class EntityKind(str, Enum):
    """The kind of ontology entity a reference names."""

    CLASS = "class"
    PREDICATE = "predicate"
    # A relationship type (PropertyDefinition): source class, predicate, target class
    PROPERTY = "property"
    ATTRIBUTE = "attribute"


# SKOS mapping predicates an element rule may name for an SSSOM export
SKOS_MATCHES = frozenset(
    {
        "skos:exactMatch",
        "skos:closeMatch",
        "skos:broadMatch",
        "skos:narrowMatch",
        "skos:relatedMatch",
    }
)


@dataclass(frozen=True)
class RuleReference:
    """
    One entity a rule (or a mapping's settings) names.

    Attributes:
        side: The taxonomy it is in
        kind: The kind of entity
        entity_id: Its id
        role: Where in the rule it appears (a params path, e.g. "source_class",
            "when.attribute", "from.predicate", "settings.merge_by_name")
        values: For a guard's attribute, the allowed values the guard relies on
    """

    side: Side
    kind: EntityKind
    entity_id: str
    role: str
    values: tuple[str, ...] = ()


@dataclass(frozen=True)
class Curation:
    """
    Who made a rule and how sure they are, in the fields SSSOM gives a mapping
    (subject, predicate and object are the rule itself).

    Attributes:
        justification: How the rule was made, as a SEMAPV term
            (e.g. "semapv:ManualMappingCuration")
        confidence: How sure its author is, 0 to 1
        author_id: Who made it
        reviewer_id: Who reviewed it
        mapping_date: When it was made
        comment: Free text
    """

    justification: str | None = None
    confidence: float | None = None
    author_id: str | None = None
    reviewer_id: str | None = None
    mapping_date: date | None = None
    comment: str | None = None

    def __post_init__(self) -> None:
        for name in ("justification", "author_id", "reviewer_id", "comment"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"Curation {name} must be text")
        if self.confidence is not None:
            if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)):
                raise ValueError("Curation confidence must be a number between 0 and 1")
            if not 0 <= self.confidence <= 1:
                raise ValueError("Curation confidence must be between 0 and 1")
        if self.mapping_date is not None and not isinstance(self.mapping_date, date):
            raise ValueError("Curation mapping_date must be a date (YYYY-MM-DD)")

    def to_json(self) -> dict[str, Any]:
        """The fields that are set, as JSON values."""
        data: dict[str, Any] = {
            "justification": self.justification,
            "confidence": self.confidence,
            "author_id": self.author_id,
            "reviewer_id": self.reviewer_id,
            "mapping_date": self.mapping_date.isoformat() if self.mapping_date else None,
            "comment": self.comment,
        }
        return {k: v for k, v in data.items() if v is not None}

    @classmethod
    def from_json(cls, data: Any) -> "Curation | None":
        """A curation from its JSON form; None for none."""
        if not data:
            return None
        if not isinstance(data, dict):
            raise ValueError("Curation must be an object")
        unknown = set(data) - {
            "justification",
            "confidence",
            "author_id",
            "reviewer_id",
            "mapping_date",
            "comment",
        }
        if unknown:
            raise ValueError(f"Unknown curation fields: {', '.join(sorted(unknown))}")
        when = data.get("mapping_date")
        if isinstance(when, str):
            try:
                when = date.fromisoformat(when)
            except ValueError:
                raise ValueError("Curation mapping_date must be a date (YYYY-MM-DD)") from None
        return cls(
            justification=data.get("justification"),
            confidence=data.get("confidence"),
            author_id=data.get("author_id"),
            reviewer_id=data.get("reviewer_id"),
            mapping_date=when,
            comment=data.get("comment"),
        )
