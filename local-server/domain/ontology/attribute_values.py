"""
An attribute's stored values follow its rename (#1893): they are kept on
individuals and relationships under the attribute's identifier. Also the
attributes an individual of some classes has, and whether a value fits one.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import replace
from datetime import date
from typing import Any

from .entities import AttributeDefinition
from .value_objects import DataType
from .ports import OntologyRepository

# The JSON type a value of each attribute datatype must have.
_DATATYPE_TYPES: dict[DataType, tuple[type, ...]] = {
    DataType.STRING: (str,),
    DataType.INTEGER: (int,),
    DataType.NUMBER: (int, float),
    DataType.DATE: (str,),
    DataType.BOOLEAN: (bool,),
    DataType.ARRAY: (list,),
    DataType.OBJECT: (dict,),
}
# How a date value is written (ISO 8601 calendar date).
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def attributes_of_classes(
    repository: OntologyRepository, class_ids: Iterable[str]
) -> dict[str, AttributeDefinition]:
    """
    The attributes an individual of these classes has, by identifier: each
    class's own, then its parent's and so on up; the first class (in order) to
    define an identifier wins.
    """
    found: dict[str, AttributeDefinition] = {}
    for class_id in class_ids:
        current: str | None = class_id
        seen: set[str] = set()
        while current and current not in seen:
            seen.add(current)
            for attribute in repository.list_attribute_definitions(class_id=current, limit=None):
                found.setdefault(attribute.identifier, attribute)
            cls = repository.get_class(current)
            current = cls.parent_class_id if cls is not None else None
    return found


def attribute_value_problem(attribute: AttributeDefinition, value: Any) -> str | None:
    """Why a (non-None) value doesn't fit an attribute's datatype or allowed values."""
    datatype = DataType(attribute.datatype)
    wrong_type = not isinstance(value, _DATATYPE_TYPES[datatype]) or (
        datatype in (DataType.INTEGER, DataType.NUMBER) and isinstance(value, bool)
    )
    if wrong_type:
        return f"is {datatype.value}, so {value!r} doesn't fit"
    if datatype is DataType.DATE and not _is_iso_date(value):
        return f"is a date (YYYY-MM-DD), so {value!r} doesn't fit"
    allowed = attribute.allowed_values
    if allowed and not isinstance(value, dict):
        # Allowed values are text: a number or boolean matches its JSON text ("3", "true").
        items = value if isinstance(value, list) else [value]
        unknown = [
            item
            for item in items
            if (item if isinstance(item, str) else json.dumps(item)) not in allowed
        ]
        if unknown:
            return f"allows only {allowed}, not {unknown}"
    return None


def fitting_values(
    attributes: Mapping[str, AttributeDefinition], values: Mapping[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """
    The values that are for one of the attributes and fit it, and a note for
    each that is not or does not. A null value is dropped without a note.
    """
    kept: dict[str, Any] = {}
    problems: list[str] = []
    for identifier, value in values.items():
        if value is None:
            continue
        attribute = attributes.get(identifier)
        if attribute is None:
            problems.append(f"'{identifier}' is not an attribute of the individual's classes")
            continue
        problem = attribute_value_problem(attribute, value)
        if problem:
            problems.append(f"'{identifier}' {problem}")
            continue
        kept[identifier] = value
    return kept, problems


def _is_iso_date(value: str) -> bool:
    """Whether value is a calendar date written YYYY-MM-DD."""
    if not _ISO_DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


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
