"""Port interfaces of the mapping context."""

from __future__ import annotations

from typing import Protocol

from domain.mapping.entities import Mapping, MappingRule


class MappingRepository(Protocol):
    """
    Storage for mappings and their rules. Saving a mapping or a rule also stores
    the references it makes, so `rules_referencing` can find them.
    """

    def save_mapping(self, mapping: Mapping) -> Mapping:
        """
        Create or replace a mapping.

        Raises:
            DuplicateMappingError: if another mapping on the source taxonomy has
                its identifier
        """
        ...

    def get_mapping(self, mapping_id: str) -> Mapping | None:
        """The mapping, or None."""
        ...

    def list_mappings(self, taxonomy_id: str | None = None) -> list[Mapping]:
        """Every mapping, or those whose source or target is the taxonomy, by identifier."""
        ...

    def delete_mapping(self, mapping_id: str) -> bool:
        """Delete a mapping and its rules; False if there was none."""
        ...

    def save_rule(self, rule: MappingRule) -> MappingRule:
        """
        Create or replace a rule.

        Raises:
            MappingNotFoundError: if its mapping doesn't exist
            DuplicateMappingError: if another rule of the mapping has its identifier
        """
        ...

    def get_rule(self, rule_id: str) -> MappingRule | None:
        """The rule, or None."""
        ...

    def list_rules(self, mapping_id: str) -> list[MappingRule]:
        """A mapping's rules, by kind (in RuleKind order), then position."""
        ...

    def delete_rule(self, rule_id: str) -> bool:
        """Delete a rule; False if there was none."""
        ...

    def rules_referencing(self, entity_id: str) -> list[MappingRule]:
        """The rules that name the entity, in any mapping, on either side."""
        ...

    def mappings_referencing(self, entity_id: str) -> list[Mapping]:
        """The mappings whose settings name the entity."""
        ...
