"""
An attribute's stored values follow its rename (#1893): they are kept on
individuals and relationships under the attribute's identifier.
"""

from __future__ import annotations

from dataclasses import replace

from .entities import AttributeDefinition
from .ports import OntologyRepository


def move_attribute_values(
    repository: OntologyRepository, attribute: AttributeDefinition, from_identifier: str
) -> None:
    """
    Move the values stored under `from_identifier` to the attribute's identifier:
    an edge attribute's on its relationship type's relationships, a class
    attribute's on the individuals of its class and of the subclasses that
    don't define `from_identifier` themselves. A value already held under the
    new identifier is left as it is, and so is the old value beside it (a
    subclass that defines the new identifier itself has its own value there). Called when the attribute is renamed, and
    when a revert gives it its old identifier back.
    """
    to_identifier = attribute.identifier
    if attribute.property_definition_id:
        for relationship in repository.list_relationships(
            property_id=attribute.property_definition_id, limit=None
        ):
            values = relationship.attributes
            if from_identifier in values and to_identifier not in values:
                renamed = {
                    (to_identifier if k == from_identifier else k): v for k, v in values.items()
                }
                repository.save_relationship(replace(relationship, attributes=renamed))
        return
    if not attribute.class_id:
        return
    moved: set[str] = set()
    for class_id in _classes_using(repository, attribute.class_id, from_identifier):
        for individual in repository.list_individuals(class_id=class_id, limit=None):
            held = {v.property_identifier for v in individual.data_properties}
            if individual.id in moved or from_identifier not in held or to_identifier in held:
                continue
            individual.data_properties = [
                (
                    replace(v, property_identifier=to_identifier)
                    if v.property_identifier == from_identifier
                    else v
                )
                for v in individual.data_properties
            ]
            repository.save_individual(individual)
            moved.add(individual.id)


def _classes_using(repository: OntologyRepository, class_id: str, identifier: str) -> list[str]:
    """
    A class and its subclasses, less every subclass (with its own subclasses)
    that defines an attribute `identifier` of its own: its individuals' values
    under that identifier are that attribute's.
    """
    cls = repository.get_class(class_id)
    if cls is None:
        return []
    children: dict[str, list[str]] = {}
    for other in repository.list_classes(concept_scheme_id=cls.concept_scheme_id, limit=None):
        if other.parent_class_id:
            children.setdefault(other.parent_class_id, []).append(other.id)
    found, pending = [class_id], list(children.get(class_id, []))
    while pending:
        current = pending.pop()
        if current in found:
            continue
        if any(
            a.identifier == identifier
            for a in repository.list_attribute_definitions(class_id=current, limit=None)
        ):
            continue
        found.append(current)
        pending.extend(children.get(current, []))
    return found
