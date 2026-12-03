"""
What each side of a mapping offers a rule (#1874).

A rule names classes, predicates, relationship types and attributes of the
mapping's source or target taxonomy (see `domain.mapping.rules`). A person
editing a rule picks them from these lists, so the editor offers only what
the side the params name has: `MappingService.choices` reads them from the
two taxonomies.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Choice:
    """
    One entity a rule can name.

    Attributes:
        id: The entity's id
        title: Its title
        identifier: Its identifier, if it has one
        owner_id: For an attribute, the class or relationship type it is on
        owner_title: That owner's title
        allowed_values: For an attribute, the values it allows (empty: any)
    """

    id: str
    title: str
    identifier: str | None = None
    owner_id: str | None = None
    owner_title: str | None = None
    allowed_values: tuple[str, ...] = ()


@dataclass(frozen=True)
class SideChoices:
    """What one taxonomy of a mapping offers, by kind, each by title."""

    taxonomy_id: str
    classes: list[Choice] = field(default_factory=list)
    predicates: list[Choice] = field(default_factory=list)
    relationship_types: list[Choice] = field(default_factory=list)
    attributes: list[Choice] = field(default_factory=list)


@dataclass(frozen=True)
class MappingChoices:
    """What a mapping's source and target taxonomies offer its rules."""

    mapping_id: str
    source: SideChoices
    target: SideChoices
