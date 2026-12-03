"""In-memory MappingRepository for domain unit tests."""

from __future__ import annotations

from dataclasses import replace

from domain.mapping.entities import Mapping, MappingRule
from domain.mapping.exceptions import MappingNotFoundError
from domain.mapping.value_objects import RuleKind


class FakeMappingRepository:
    """Mappings and rules in dicts; references are read from them on each lookup."""

    def __init__(self) -> None:
        self.mappings: dict[str, Mapping] = {}
        self.rules: dict[str, MappingRule] = {}

    def save_mapping(self, mapping: Mapping) -> Mapping:
        self.mappings[mapping.id] = replace(mapping)
        return mapping

    def get_mapping(self, mapping_id: str) -> Mapping | None:
        return self.mappings.get(mapping_id)

    def list_mappings(self, taxonomy_id: str | None = None) -> list[Mapping]:
        found = [
            m
            for m in self.mappings.values()
            if taxonomy_id is None or taxonomy_id in (m.source_taxonomy_id, m.target_taxonomy_id)
        ]
        return sorted(found, key=lambda m: m.identifier)

    def delete_mapping(self, mapping_id: str) -> bool:
        if self.mappings.pop(mapping_id, None) is None:
            return False
        self.rules = {k: r for k, r in self.rules.items() if r.mapping_id != mapping_id}
        return True

    def save_rule(self, rule: MappingRule) -> MappingRule:
        if rule.mapping_id not in self.mappings:
            raise MappingNotFoundError(f"Mapping {rule.mapping_id} not found")
        self.rules[rule.id] = replace(rule)
        return rule

    def get_rule(self, rule_id: str) -> MappingRule | None:
        return self.rules.get(rule_id)

    def list_rules(self, mapping_id: str) -> list[MappingRule]:
        kinds = list(RuleKind)
        found = [r for r in self.rules.values() if r.mapping_id == mapping_id]
        return sorted(found, key=lambda r: (kinds.index(r.kind), r.position))

    def delete_rule(self, rule_id: str) -> bool:
        return self.rules.pop(rule_id, None) is not None

    def rules_referencing(self, entity_id: str) -> list[MappingRule]:
        return [
            r for r in self.rules.values() if any(x.entity_id == entity_id for x in r.references)
        ]

    def mappings_referencing(self, entity_id: str) -> list[Mapping]:
        return [
            m for m in self.mappings.values() if any(x.entity_id == entity_id for x in m.references)
        ]
