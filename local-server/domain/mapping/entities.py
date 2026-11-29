"""
Entities of the mapping context: a Mapping and its rules.

A mapping is directional (source taxonomy to target taxonomy) and belongs to
its source taxonomy: its changes are proposed on that taxonomy, and a reverse
mapping is a second Mapping. Its rules are ordered within their kind: element
rules apply first match wins, containment rules in order (strict ones first, so
shared ones can use the tree they build).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from domain.mapping.rules import check_params, check_settings
from domain.mapping.value_objects import Curation, RuleKind, RuleReference
from domain.ontology.snapshots import register_snapshot_type
from domain.ontology.value_objects import validate_identifier


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Mapping:
    """
    A mapping from one taxonomy to another.

    Attributes:
        id: Unique id
        identifier: Its name on the source taxonomy (e.g. "c4"), unique there
        title: Display name
        source_taxonomy_id: The taxonomy whose models it reads
        target_taxonomy_id: The taxonomy it reads them as
        description: What it is for
        settings: Mapping-wide values (see domain.mapping.rules.check_settings)
        created_at: When it was created
        last_modified: When it last changed
    """

    id: str
    identifier: str
    title: str
    source_taxonomy_id: str
    target_taxonomy_id: str
    description: str | None = None
    settings: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=_now)
    last_modified: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self.identifier = validate_identifier(self.identifier)
        if not self.title or not self.title.strip():
            raise ValueError("A mapping needs a title")
        if str(self.source_taxonomy_id) == str(self.target_taxonomy_id):
            raise ValueError("A mapping's source and target taxonomies must differ")
        self.settings, _ = check_settings(self.settings)

    @property
    def references(self) -> list[RuleReference]:
        """The entities its settings name."""
        return check_settings(self.settings)[1]


@dataclass
class MappingRule:
    """
    One rule of a mapping.

    Attributes:
        id: Unique id
        mapping_id: The mapping it belongs to
        kind: Its kind
        position: Its order among the mapping's rules of the same kind (0 first)
        params: What it says, by kind (see domain.mapping.rules)
        identifier: An optional name, unique within the mapping (e.g. a derived
            rule's "person-uses-what-realizes-their-feature")
        description: Why it is there
        curation: Who made it and how sure they are (SSSOM's fields)
        created_at: When it was created
        last_modified: When it last changed
    """

    id: str
    mapping_id: str
    kind: RuleKind
    position: int
    params: dict[str, Any]
    identifier: str | None = None
    description: str | None = None
    curation: Curation | None = None
    created_at: datetime = field(default_factory=_now)
    last_modified: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self.kind = RuleKind(self.kind)
        if (
            not isinstance(self.position, int)
            or isinstance(self.position, bool)
            or self.position < 0
        ):
            raise ValueError("A rule's position must be a non-negative integer")
        if self.identifier is not None and not self.identifier.strip():
            raise ValueError("A rule's identifier, when given, must not be empty")
        self.params, _ = check_params(self.kind, self.params)

    @property
    def references(self) -> list[RuleReference]:
        """The entities it names."""
        return check_params(self.kind, self.params)[1]


# Mappings and rules change, are recorded and revert as ontology entities do
register_snapshot_type("mapping", Mapping)
register_snapshot_type("mapping_rule", MappingRule, {"curation": Curation.from_json})
