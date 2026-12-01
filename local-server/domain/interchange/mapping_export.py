"""
The `mappings` section of a Context Studio bundle (v2): the mappings a taxonomy
owns, with every entity their rules name written by identifier.

A mapping belongs to its source taxonomy, so it travels in that taxonomy's
bundle. The bundle names entities as the rest of it does, by identifier, so a
client needs no Context Studio ids:

    source side         `security_actor` (a class, predicate or relationship type)
                        or `security_actor.type` (an attribute: owner.attribute)
    target side         the same names, behind the target taxonomy's identifier:
                        `c4:person`, `c4:uses`, `c4:container.technology`;
                        a client resolves them in that taxonomy's bundle

Which keys of a rule's params are source and which target is fixed by its kind
(see domain.mapping.rules). `MappingNames` is the one place that spells a name,
shared by the bundle and the SSSOM export.
"""

from __future__ import annotations

from typing import Any, Callable

from domain.interchange.bundle import BundleError
from domain.mapping.entities import Mapping, MappingRule
from domain.mapping.ports import MappingRepository
from domain.mapping.rules import check_params, check_settings
from domain.mapping.value_objects import EntityKind, RuleReference, Side
from domain.ontology.entities import Taxonomy
from domain.ontology.ports import OntologyRepository


class MappingNames:
    """Names the entities of a mapping's two taxonomies the way a bundle does."""

    def __init__(self, ontology: OntologyRepository, mapping: Mapping) -> None:
        self._ontology = ontology
        self._mapping = mapping
        self._taxonomies = {
            Side.SOURCE: self._taxonomy(mapping.source_taxonomy_id),
            Side.TARGET: self._taxonomy(mapping.target_taxonomy_id),
        }

    def _taxonomy(self, taxonomy_id: str) -> Taxonomy:
        taxonomy = self._ontology.get_taxonomy(taxonomy_id)
        if taxonomy is None or not taxonomy.identifier:
            raise BundleError(
                f"Mapping {self._mapping.identifier!r}: taxonomy {taxonomy_id!r} has no"
                " stored identifier, so its entities cannot be named"
            )
        return taxonomy

    def taxonomy_identifier(self, side: Side) -> str:
        """The identifier of the mapping's source or target taxonomy."""
        return str(self._taxonomies[side].identifier)

    def local(self, ref: RuleReference) -> tuple[str, str]:
        """
        The entity's name within its taxonomy, and its title.

        Raises:
            BundleError: if the entity no longer exists
        """
        repo = self._ontology
        entity: Any
        if ref.kind is EntityKind.CLASS:
            entity = repo.get_class(ref.entity_id)
            name = entity.identifier if entity else None
        elif ref.kind is EntityKind.PREDICATE:
            entity = repo.get_predicate(ref.entity_id)
            name = entity.identifier if entity else None
        elif ref.kind is EntityKind.PROPERTY:
            entity = repo.get_property_definition(ref.entity_id)
            name = entity.identifier if entity else None
        else:
            entity = repo.get_attribute_definition(ref.entity_id)
            owner = None
            if entity is not None:
                owner = (
                    repo.get_class(entity.class_id)
                    if entity.class_id
                    else repo.get_property_definition(entity.property_definition_id or "")
                )
            name = f"{owner.identifier}.{entity.identifier}" if owner else None
        if not name:
            raise BundleError(
                f"Mapping {self._mapping.identifier!r} names a {ref.kind.value}"
                f" {ref.entity_id!r} ({ref.role}) that no longer exists or has no identifier"
            )
        return name, entity.title

    def name(self, ref: RuleReference) -> str:
        """The name a bundle gives the entity: target entities behind their taxonomy."""
        local, _ = self.local(ref)
        if ref.side is Side.TARGET:
            return f"{self.taxonomy_identifier(Side.TARGET)}:{local}"
        return local


def _resolver(names: MappingNames, refs: list[RuleReference]) -> Callable[[str], str]:
    """Maps each entity id the references make to its bundle name."""
    by_id = {ref.entity_id: names.name(ref) for ref in refs}
    return by_id.__getitem__


def rule_entry(names: MappingNames, rule: MappingRule) -> dict[str, Any]:
    """One rule as the bundle carries it; identifier, description and curation only when set."""
    entry: dict[str, Any] = {"kind": rule.kind.value}
    if rule.identifier:
        entry["identifier"] = rule.identifier
    if rule.description:
        entry["description"] = rule.description
    params, refs = check_params(rule.kind, rule.params)
    entry["params"] = check_params(rule.kind, params, resolve=_resolver(names, refs))[0]
    if rule.curation:
        curation = rule.curation.to_json()
        if curation:
            entry["curation"] = curation
    return entry


def mapping_entry(
    names: MappingNames, mapping: Mapping, rules: list[MappingRule]
) -> dict[str, Any]:
    """One mapping as the bundle carries it, its rules in the order they apply."""
    return {
        "identifier": mapping.identifier,
        "title": mapping.title,
        "description": mapping.description,
        "target": names.taxonomy_identifier(Side.TARGET),
        "settings": check_settings(mapping.settings, resolve=_resolver(names, mapping.references))[
            0
        ],
        "rules": [rule_entry(names, rule) for rule in rules],
    }


class MappingBundleExporter:
    """Builds the `mappings` section of a taxonomy's bundle."""

    def __init__(self, ontology: OntologyRepository, mappings: MappingRepository) -> None:
        self._ontology = ontology
        self._mappings = mappings

    def section(self, taxonomy_id: str) -> list[dict[str, Any]]:
        """
        The mappings the taxonomy owns (it is their source), by identifier.

        Raises:
            BundleError: if a rule names an entity that no longer exists
        """
        owned = [
            m
            for m in self._mappings.list_mappings(taxonomy_id)
            if str(m.source_taxonomy_id) == str(taxonomy_id)
        ]
        return [
            mapping_entry(
                MappingNames(self._ontology, mapping),
                mapping,
                self._mappings.list_rules(mapping.id),
            )
            for mapping in sorted(owned, key=lambda m: m.identifier)
        ]
