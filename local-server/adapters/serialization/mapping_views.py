"""
The read view of a mapping, shared by REST (GET /api/mappings/{id}) and the
get_mapping tool, so both show the same thing (#1754).

A mapping is shown with its two taxonomies by name, its settings and its rules
in the order they apply (by kind, then position). Every entity a rule or the
settings name is listed with its side, id, identifier and title, so a reader
needn't look each one up; `found` is false for one that no longer exists.
"""

from __future__ import annotations

from typing import Any, Iterable, Optional

from domain.mapping.entities import Mapping, MappingRule
from domain.mapping.services import MappingService
from domain.mapping.value_objects import RuleReference


def _taxonomy(service: MappingService, taxonomy_id: str) -> dict[str, Any]:
    taxonomy = service.get_taxonomy(taxonomy_id)
    return {
        "id": taxonomy_id,
        "identifier": getattr(taxonomy, "identifier", None),
        "title": getattr(taxonomy, "title", None),
    }


def _references(service: MappingService, refs: Iterable[RuleReference]) -> list[dict[str, Any]]:
    views = []
    for ref in refs:
        entity = service.referenced_entity(ref)
        views.append(
            {
                "side": ref.side.value,
                "kind": ref.kind.value,
                "entity_id": ref.entity_id,
                "role": ref.role,
                "values": list(ref.values),
                "identifier": getattr(entity, "identifier", None),
                "title": getattr(entity, "title", None),
                "found": entity is not None,
            }
        )
    return views


def rule_view(service: MappingService, rule: MappingRule) -> dict[str, Any]:
    """One rule with what it names."""
    return {
        "id": rule.id,
        "kind": rule.kind.value,
        "position": rule.position,
        "identifier": rule.identifier,
        "description": rule.description,
        "params": rule.params,
        "curation": rule.curation.to_json() if rule.curation else None,
        "references": _references(service, rule.references),
        "last_modified": rule.last_modified.isoformat(),
    }


def mapping_summary(service: MappingService, mapping: Mapping) -> dict[str, Any]:
    """A mapping as a list shows it."""
    return {
        "id": mapping.id,
        "identifier": mapping.identifier,
        "title": mapping.title,
        "description": mapping.description,
        "source_taxonomy": _taxonomy(service, mapping.source_taxonomy_id),
        "target_taxonomy": _taxonomy(service, mapping.target_taxonomy_id),
        "rule_count": len(service.list_rules(mapping.id)),
        "last_modified": mapping.last_modified.isoformat(),
    }


def mapping_view(
    service: MappingService, mapping: Mapping, kind: Optional[str] = None
) -> dict[str, Any]:
    """A mapping whole: settings and rules (only those of `kind`, when given)."""
    rules = service.list_rules(mapping.id)
    shown = [rule for rule in rules if kind is None or rule.kind.value == kind]
    return {
        **mapping_summary(service, mapping),
        "settings": mapping.settings,
        "settings_references": _references(service, mapping.references),
        "created_at": mapping.created_at.isoformat(),
        "rules": [rule_view(service, rule) for rule in shown],
    }
