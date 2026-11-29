"""
Domain events of the mapping context.

Each carries the entity's snapshot (`domain.ontology.snapshots.entity_snapshot`)
or, for an update, the changed fields before and after, so the change recorder
can store it and the revert service can undo it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar

from domain.events import DomainEvent


@dataclass(frozen=True)
class MappingCreated(DomainEvent):
    """A mapping was created; `snapshot` is every field of it."""

    _aggregate_id_field: ClassVar[str] = "mapping_id"
    mapping_id: str = ""
    snapshot: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MappingUpdated(DomainEvent):
    """A mapping's title, description or settings changed."""

    _aggregate_id_field: ClassVar[str] = "mapping_id"
    mapping_id: str = ""
    old_values: dict[str, Any] = field(default_factory=dict)
    new_values: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MappingDeleted(DomainEvent):
    """A mapping was deleted (its rules first, each with its own event)."""

    _aggregate_id_field: ClassVar[str] = "mapping_id"
    mapping_id: str = ""
    snapshot: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MappingRuleCreated(DomainEvent):
    """A rule was added to a mapping; `snapshot` is every field of it."""

    _aggregate_id_field: ClassVar[str] = "rule_id"
    rule_id: str = ""
    snapshot: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MappingRuleUpdated(DomainEvent):
    """A rule's params, position, identifier, description or curation changed."""

    _aggregate_id_field: ClassVar[str] = "rule_id"
    rule_id: str = ""
    old_values: dict[str, Any] = field(default_factory=dict)
    new_values: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MappingRuleDeleted(DomainEvent):
    """A rule was deleted."""

    _aggregate_id_field: ClassVar[str] = "rule_id"
    rule_id: str = ""
    snapshot: dict[str, Any] = field(default_factory=dict)
