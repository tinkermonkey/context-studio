"""
Domain events of the litmus context, one shape for tests, attachments and examples.

Each carries the entity's type ("litmus_test", "litmus_attachment",
"litmus_example") and its snapshot (`domain.ontology.snapshots.entity_snapshot`)
or, for an update, the changed fields before and after, so the change recorder
can store it and the revert service can undo it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar

from domain.events import DomainEvent


@dataclass(frozen=True)
class LitmusEntityCreated(DomainEvent):
    """A test, attachment or example was created; `snapshot` is every field of it."""

    _aggregate_id_field: ClassVar[str] = "entity_id"
    entity_type: str = ""
    entity_id: str = ""
    snapshot: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LitmusEntityUpdated(DomainEvent):
    """A test, attachment or example changed."""

    _aggregate_id_field: ClassVar[str] = "entity_id"
    entity_type: str = ""
    entity_id: str = ""
    old_values: dict[str, Any] = field(default_factory=dict)
    new_values: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LitmusEntityDeleted(DomainEvent):
    """A test (its attachments and examples first, each with its own event), attachment or example was deleted."""

    _aggregate_id_field: ClassVar[str] = "entity_id"
    entity_type: str = ""
    entity_id: str = ""
    snapshot: dict[str, Any] = field(default_factory=dict)
