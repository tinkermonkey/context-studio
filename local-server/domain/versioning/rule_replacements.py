"""
Replacement candidates for a mapping rule a delete would orphan, and what a
rule would match (#1867).

A proposal that deletes, merges, splits or renames a class, predicate or
relationship type a mapping rule names gets a retarget fix per candidate
(`domain.mapping.fixes`). The candidates come from what the proposal and the
taxonomy already say, never a guess at meaning:

- the successor the delete names (a merge's target, a rename's new entity, a
  split's named part), as an id or a "$ref" of a create in the proposal;
- the deleted class's parent class;
- an entity of the same kind on the taxonomy with the same identifier or title,
  existing or created by the proposal.

A candidate already removed by the proposal is never offered. Each fix's effect
is read from the source taxonomy's data: see `domain.mapping.effect`.
"""

from __future__ import annotations

from typing import Any, Collection, Iterable, Mapping

from domain.mapping.effect import (
    SAMPLE_SIZE,
    MatchedEntity,
    MatchKind,
    RuleEffect,
    rule_scope,
)
from domain.mapping.fixes import Replacement, ReplacementBasis
from domain.mapping.value_objects import RuleKind
from domain.ontology.ports import OntologyRepository
from domain.versioning.proposals import (
    ChangeProposal,
    OperationKind,
    OperationType,
    ProposedOperation,
)

K = OperationKind
_REF_PREFIX = "$"
# The kinds whose delete can be replaced by another entity of the same kind
REPLACEABLE_KINDS = frozenset({K.CLASS, K.PREDICATE, K.PROPERTY})


def replacements_for(
    repo: OntologyRepository,
    proposal: ChangeProposal,
    operation: ProposedOperation,
    gone: Collection[str],
    successor: str | None,
) -> list[Replacement]:
    """
    The candidates for what a pending delete removes, successor first, then
    the parent class, then same-named entities; each entity once.

    Args:
        repo: Reads the taxonomy
        proposal: The proposal the delete is in
        operation: The delete
        gone: Everything the proposal's deletes remove (never a candidate)
        successor: The replacement the delete names, resolved (an id or "$ref")
    """
    if operation.op is not OperationType.DELETE or operation.kind not in REPLACEABLE_KINDS:
        return []
    target = str(operation.target_id)
    entity = _load(repo, operation.kind, target)
    found: list[tuple[ReplacementBasis, str]] = []
    if successor:
        found.append((ReplacementBasis.SUCCESSOR, successor))
    if operation.kind is K.CLASS and entity is not None and entity.parent_class_id:
        found.append((ReplacementBasis.PARENT, str(entity.parent_class_id)))
    names = _names_of(entity) or _names_of_fields(operation.base)
    if names:
        for other in _same_named(repo, proposal, operation, names):
            found.append((ReplacementBasis.SAME_NAME, other))
    attributes = _attributes(repo, operation.kind, target)
    out: list[Replacement] = []
    seen: set[str] = set()
    for basis, candidate in found:
        if candidate == target or candidate in gone or candidate in seen:
            continue
        seen.add(candidate)
        substitutions = {target: candidate}
        if attributes and not candidate.startswith(_REF_PREFIX):
            theirs = {a.identifier: a.id for a in _attributes(repo, operation.kind, candidate)}
            for attribute in attributes:
                if attribute.identifier in theirs and theirs[attribute.identifier] not in gone:
                    substitutions[attribute.id] = theirs[attribute.identifier]
        out.append(Replacement(basis, candidate, substitutions))
    return out


def rule_effect(
    repo: OntologyRepository,
    rule_kind: RuleKind,
    params: Mapping[str, Any],
    source_taxonomy_id: str,
) -> RuleEffect | None:
    """
    What a rule with these params would match in its source taxonomy's data
    (None when the params can't be read). An id that is a "$ref" names an
    entity the proposal creates: it matches nothing yet.
    """
    try:
        scope = rule_scope(rule_kind, params)
    except (KeyError, TypeError, ValueError):
        return None
    names_new = any(i.startswith(_REF_PREFIX) for i in scope.ids)
    if scope.matches is MatchKind.INDIVIDUALS:
        return _individuals_effect(repo, scope.class_ids, scope.guard, names_new)
    property_ids = [p for p in scope.property_ids if not p.startswith(_REF_PREFIX)]
    predicates = {p for p in scope.predicate_ids if not p.startswith(_REF_PREFIX)}
    if predicates:
        types = repo.list_property_definitions(taxonomy_id=source_taxonomy_id, limit=None)
        property_ids += [t.id for t in types if t.predicate_id in predicates]
    count = sum(repo.count_relationships(property_id=p) for p in property_ids)
    sample: list[MatchedEntity] = []
    for property_id in property_ids:
        if len(sample) >= SAMPLE_SIZE:
            break
        for rel in repo.list_relationships(
            property_id=property_id, limit=SAMPLE_SIZE - len(sample)
        ):
            sample.append(MatchedEntity(rel.id, _relationship_title(repo, rel)))
    return RuleEffect(MatchKind.RELATIONSHIPS, count, tuple(sample), names_new)


def _individuals_effect(
    repo: OntologyRepository, class_ids: Iterable[str], guard: Any, names_new: bool
) -> RuleEffect:
    classes = [c for c in class_ids if not c.startswith(_REF_PREFIX)]
    if guard is not None and guard.attribute_id.startswith(_REF_PREFIX):
        guard = None  # a new attribute: nothing has a value for it yet
    if guard is None and len(classes) == 1:
        count = repo.count_individuals(class_id=classes[0])
        listed = repo.list_individuals(class_id=classes[0], limit=SAMPLE_SIZE)
        sample = tuple(MatchedEntity(i.id, i.title) for i in listed)
        return RuleEffect(MatchKind.INDIVIDUALS, count, sample, names_new)
    identifier = None
    if guard is not None:
        attribute = repo.get_attribute_definition(guard.attribute_id)
        identifier = attribute.identifier if attribute is not None else None
    matched: dict[str, Any] = {}
    for class_id in classes:
        for individual in repo.list_individuals(class_id=class_id, limit=None):
            if guard is not None:
                values = {p.property_identifier: p.value for p in individual.data_properties}
                if not guard.admits(values.get(identifier) if identifier else None):
                    continue
            matched.setdefault(individual.id, individual)
    sample = tuple(MatchedEntity(i.id, i.title) for i in list(matched.values())[:SAMPLE_SIZE])
    return RuleEffect(MatchKind.INDIVIDUALS, len(matched), sample, names_new)


def _relationship_title(repo: OntologyRepository, rel: Any) -> str:
    ends = [repo.get_individual(rel.source_id), repo.get_individual(rel.target_id)]
    names = [e.title if e is not None else i for e, i in zip(ends, (rel.source_id, rel.target_id))]
    return f"{names[0]} → {names[1]}"


def _load(repo: OntologyRepository, kind: OperationKind, entity_id: str) -> Any:
    if kind is K.CLASS:
        return repo.get_class(entity_id)
    if kind is K.PREDICATE:
        return repo.get_predicate(entity_id)
    return repo.get_property_definition(entity_id)


def _attributes(repo: OntologyRepository, kind: OperationKind, owner_id: str) -> list[Any]:
    if owner_id.startswith(_REF_PREFIX):
        return []
    if kind is K.CLASS:
        return repo.list_attribute_definitions(class_id=owner_id, limit=None)
    if kind is K.PROPERTY:
        return repo.list_attribute_definitions(property_definition_id=owner_id, limit=None)
    return []


def _names_of(entity: Any) -> set[str]:
    if entity is None:
        return set()
    return _folded(getattr(entity, "identifier", None), getattr(entity, "title", None))


def _names_of_fields(fields: Mapping[str, Any]) -> set[str]:
    return _folded(fields.get("identifier"), fields.get("title"))


def _folded(*names: Any) -> set[str]:
    return {n.strip().casefold() for n in names if isinstance(n, str) and n.strip()}


def _same_named(
    repo: OntologyRepository,
    proposal: ChangeProposal,
    delete: ProposedOperation,
    names: set[str],
) -> list[str]:
    """
    Entities of the delete's kind on the proposal's taxonomy named alike, or
    created by the proposal ahead of the delete: a fix naming a later create
    could not apply before the delete it unblocks.
    """
    taxonomy_id, kind = proposal.taxonomy_id, delete.kind
    existing: list[Any]
    if kind is K.CLASS:
        existing = [
            c
            for name in sorted(names)
            for c in repo.list_classes(taxonomy_id=taxonomy_id, query=name, limit=None)
        ]
    elif kind is K.PREDICATE:
        existing = repo.list_predicates(taxonomy_id)
    else:
        existing = [
            p
            for name in sorted(names)
            for p in repo.list_property_definitions(taxonomy_id=taxonomy_id, query=name, limit=None)
        ]
    found = [str(e.id) for e in existing if _names_of(e) & names]
    for operation in proposal.pending:
        if (
            operation.op is OperationType.CREATE
            and operation.kind is kind
            and operation.ref
            and operation.seq < delete.seq
        ):
            if _names_of_fields(operation.fields) & names:
                found.append(f"{_REF_PREFIX}{operation.ref}")
    return list(dict.fromkeys(found))
