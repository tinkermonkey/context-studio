"""
Documentation Robotics (DR) relationship types in the workspace, and the rules
a change proposal's operations on them are under.

The DR spec is held as the `dr_spec` taxonomy (see
`scripts/dr_ontology_loader.py`): one class per spec node, and one property
definition per relationship schema, each keyed back to DR by an external
reference (source "documentation_robotics"; a class's identifier is its spec
node id, a property definition's the relationship id
"{source}.{predicate}.{destination}"). The loader, the reflection-plan importer
(`dr_reflection_plan.py`) and `DrRelationshipRules`, which ProposalService
applies to changes of DR relationship types, share what is here.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping

from domain.ontology.entities import PropertyDefinition
from domain.ontology.ports import OntologyRepository
from domain.ontology.value_objects import ExternalReference
from domain.versioning.proposals import (
    ChangeProposal,
    OperationKind,
    OperationStatus,
    ProposedOperation,
)

DR_SOURCE = "documentation_robotics"
DR_TAXONOMY_IDENTIFIER = "dr_spec"
# The spec's predicate catalog is the dr_spec taxonomy's predicates (the
# predicates table); the spec revision it was imported at is the taxonomy's
# source_revision. A predicate's DR-only fields, kept on its own DR reference's
# metadata:
DR_PREDICATE_KEYS = ("inverse", "category", "archimate_alignment", "semantics")
# A relationship type's spec attributes, kept on its DR reference's metadata:
# "strength" (the schema's properties.strength.const) and "evidence" (its
# x-dr-evidence lines; absent when the schema has none). Its cardinality is
# the type's structure fields instead (see DR_CARDINALITIES).
DR_ATTRIBUTE_KEYS = ("strength", "evidence")
# DR's relationship cardinalities as a relationship type's structure fields
# (see PropertyDefinition). DR has no minimum, so min_per_source is always 0,
# and each maximum is 1 or none; DR has no hierarchy or symmetric either.
DR_CARDINALITIES: Mapping[str, Mapping[str, int | None]] = MappingProxyType(
    {
        "many-to-many": {"min_per_source": 0, "max_per_source": None, "max_per_target": None},
        "many-to-one": {"min_per_source": 0, "max_per_source": 1, "max_per_target": None},
        "one-to-many": {"min_per_source": 0, "max_per_source": None, "max_per_target": 1},
        "one-to-one": {"min_per_source": 0, "max_per_source": 1, "max_per_target": 1},
    }
)
# The structure fields a DR cardinality sets, with a new type's defaults.
DR_CARDINALITY_FIELDS: Mapping[str, int | None] = MappingProxyType(DR_CARDINALITIES["many-to-many"])
# A node attribute's attribute definition keeps the attribute's JSON Schema,
# less what the definition itself holds, under this key of its DR reference's
# metadata (the reference's identifier is the attribute's name).
DR_ATTRIBUTE_SCHEMA = "schema"
# A DR reflection plan's predicate retirements ([{from, to, note}]: retire
# predicate `from` into `to`), kept under this key of its proposal's client
# metadata and exported as `retire-predicate` records.
PREDICATE_RETIREMENTS = "predicate_retirements"
# The ArchiMate 3.2 core relationships DR's reflection offers after a type's own
# predicates (`sortingQuestions()` in cli/scripts/spec-enrich/triage-reflect.ts).
DR_GENERAL_PREDICATES = (
    "realizes",
    "serves",
    "assigned-to",
    "composes",
    "aggregates",
    "accesses",
    "triggers",
    "flows-to",
    "uses",
    "depends-on",
    "associated-with",
    "specializes",
    "references",
)

_IDENTIFIER_MAX_LENGTH = 64
_TRUNCATED_LENGTH = 59


@dataclass(frozen=True)
class RelationshipSchemaRecord:
    """One `schemas/relationships/**/*.relationship.schema.json` file."""

    source_spec_node_id: str
    source_layer: str
    destination_spec_node_id: str
    destination_layer: str
    predicate: str
    title: str
    description: str | None
    cardinality: str | None = None
    strength: str | None = None
    evidence: tuple[str, ...] = ()

    @property
    def attributes(self) -> dict[str, Any]:
        """The DR attributes as its DR reference's metadata keeps them (see DR_ATTRIBUTE_KEYS)."""
        attributes: dict[str, Any] = {}
        if self.strength is not None:
            attributes["strength"] = self.strength
        if self.evidence:
            attributes["evidence"] = list(self.evidence)
        return attributes

    @property
    def structure(self) -> dict[str, int | None]:
        """Its cardinality as structure fields (many-to-many when the schema gives none)."""
        return dr_cardinality_fields(self.cardinality or "many-to-many")

    @property
    def full_identifier(self) -> str:
        """Long-form, always-fully-qualified id: {source}.{predicate}.{destination}."""
        return f"{self.source_spec_node_id}.{self.predicate}.{self.destination_spec_node_id}"


def dr_cardinality_fields(cardinality: str) -> dict[str, int | None]:
    """
    A DR cardinality as structure fields: many-to-many is (0, None, None),
    many-to-one max_per_source 1, one-to-many max_per_target 1, one-to-one both.

    Raises:
        ValueError: If it isn't one of DR's four cardinalities
    """
    fields = DR_CARDINALITIES.get(cardinality)
    if fields is None:
        raise ValueError(f"{cardinality!r} is not a DR cardinality ({', '.join(DR_CARDINALITIES)})")
    return dict(fields)


def dr_cardinality(structure: PropertyDefinition | Mapping[str, Any]) -> str | None:
    """
    The DR cardinality of a relationship type's structure fields (a property
    definition, or fields where a missing one has its default), or None when
    DR can't express them: min_per_source other than 0, or a maximum other
    than None or 1.
    """
    if isinstance(structure, PropertyDefinition):
        values = {name: getattr(structure, name) for name in DR_CARDINALITY_FIELDS}
    else:
        values = {name: structure.get(name, d) for name, d in DR_CARDINALITY_FIELDS.items()}
    for cardinality, fields in DR_CARDINALITIES.items():
        # type() so that True and False don't pass for 1 and 0
        if all(
            (
                values[name] is None
                if value is None
                else (type(values[name]) is int and values[name] == value)
            )
            for name, value in fields.items()
        ):
            return cardinality
    return None


def _stripped_relationship_identifier(record: RelationshipSchemaRecord) -> str:
    """
    Layer-qualified type names already encode their layer for compound names
    (e.g. 'applicationcollaboration'), so the leading '{layer}.' segment of
    each side is redundant and can be dropped.
    """
    source_type = record.source_spec_node_id.split(".", 1)[1]
    destination_type = record.destination_spec_node_id.split(".", 1)[1]
    predicate = record.predicate.replace("-", "_")
    return f"{source_type}_{predicate}_{destination_type}"


def _hashed_relationship_identifier(record: RelationshipSchemaRecord) -> str:
    """Deterministic fallback: 59-char truncation + 4-hex-char SHA-256 suffix."""
    stripped = _stripped_relationship_identifier(record)
    digest = hashlib.sha256(record.full_identifier.encode("utf-8")).hexdigest()[:4]
    return f"{stripped[:_TRUNCATED_LENGTH]}_{digest}"


def dr_property_definitions(repo: OntologyRepository) -> dict[str, PropertyDefinition]:
    """The workspace's property definitions by their DR relationship id (external reference)."""
    return {
        ref.identifier: prop
        for prop in repo.list_property_definitions(limit=None)
        for ref in prop.external_references
        if ref.source == DR_SOURCE
    }


def assign_relationship_identifiers(
    records: Iterable[RelationshipSchemaRecord],
    repo: OntologyRepository,
    owners: dict[str, str | None],
    only: Iterable[str] | None = None,
) -> dict[str, str]:
    """
    The identifier each relationship schema of a spec gets, as the loader assigns it.

    Like `compress_relationship_identifiers`, plus: a form held by an entity
    outside this spec's own property definitions (a non-DR or stale property
    definition, a taxonomy, scheme or class) falls back to the hashed form.
    The reflection-plan importer calls this on the spec a plan would produce,
    so the identifiers it proposes are the ones a re-import computes.

    Args:
        records: Every relationship schema of the spec
        repo: The workspace
        owners: Each record's full id -> the property definition that holds it
            (None for a schema with none yet)
        only: The full ids whose identifiers are wanted, if not all: only
            their forms are looked up in the workspace (one or two queries
            each, instead of one per record), and only they are returned
    """
    records = list(records)
    own = {prop_id for prop_id in owners.values() if prop_id}
    wanted = set(only) if only is not None else None
    # Whether another record's form is taken can't change a wanted one's: forms
    # that collide are hashed regardless, and hashed forms are unique.
    forms = (
        None
        if wanted is None
        else {
            form
            for record in records
            if record.full_identifier in wanted
            for form in (
                _stripped_relationship_identifier(record),
                _hashed_relationship_identifier(record),
            )
        }
    )

    def taken(identifier: str) -> bool:
        if forms is not None and identifier not in forms:
            return False
        holder = repo.get_property_definition_by_identifier(identifier)
        if holder is not None:
            return holder.id not in own
        return repo.get_by_identifier(identifier) is not None

    identifiers = compress_relationship_identifiers(records, taken)
    if wanted is None:
        return identifiers
    return {full_id: identifiers[full_id] for full_id in wanted}


def compress_relationship_identifiers(
    records: Iterable[RelationshipSchemaRecord],
    is_taken: Callable[[str], bool] = lambda identifier: False,
) -> dict[str, str]:
    """
    Map each relationship record's full long-form id to a compressed identifier
    that is <=64 chars and globally unique across all records.

    Three independent reasons a compressed id needs the hash-suffix fallback:
    - the layer-stripped form alone exceeds 64 chars,
    - two distinct relationships (different source/destination layers) strip
      down to the identical short form (e.g. 'ux.view' and 'data-store.view'
      both stripping to 'view'), or
    - `is_taken` says something outside these records already holds the form.

    Raises:
        ValueError: If compression cannot produce a fully unique, <=64-char
            identifier set (should not happen for the current DR spec; this
            is the "verify zero collisions" guard from the design).
    """
    records = list(records)
    compressed: dict[str, str] = {}
    for record in records:
        stripped = _stripped_relationship_identifier(record)
        compressed[record.full_identifier] = (
            stripped
            if len(stripped) <= _IDENTIFIER_MAX_LENGTH
            else _hashed_relationship_identifier(record)
        )

    # Resolve identifiers that collided even though each individually fit in 64 chars.
    by_compressed: dict[str, list[str]] = defaultdict(list)
    for full_id, compressed_id in compressed.items():
        by_compressed[compressed_id].append(full_id)

    by_full_id = {record.full_identifier: record for record in records}
    for compressed_id, full_ids in by_compressed.items():
        if len(full_ids) > 1:
            for full_id in full_ids:
                compressed[full_id] = _hashed_relationship_identifier(by_full_id[full_id])

    for full_id, compressed_id in compressed.items():
        if is_taken(compressed_id):
            compressed[full_id] = _hashed_relationship_identifier(by_full_id[full_id])
            if is_taken(compressed[full_id]):
                raise ValueError(
                    f"Relationship '{full_id}': identifiers '{compressed_id}' and "
                    f"'{compressed[full_id]}' are both held by other entities"
                )

    final_ids = list(compressed.values())
    if len(final_ids) != len(set(final_ids)):
        raise ValueError("Relationship identifier compression produced duplicate identifiers")
    too_long = [identifier for identifier in final_ids if len(identifier) > _IDENTIFIER_MAX_LENGTH]
    if too_long:
        raise ValueError(
            f"Relationship identifiers exceed {_IDENTIFIER_MAX_LENGTH} chars: {too_long}"
        )

    return compressed


@dataclass(frozen=True)
class Triple:
    """A DR relationship id split into its parts."""

    source: str
    predicate: str
    destination: str

    @classmethod
    def parse(cls, relationship_id: str) -> "Triple":
        """'api.operation.delivers.api.response' -> (api.operation, delivers, api.response)."""
        parts = relationship_id.split(".")
        if len(parts) != 5 or not all(parts):
            raise ValueError(
                f"'{relationship_id}' is not a {{source}}.{{predicate}}.{{destination}} id"
            )
        return cls(f"{parts[0]}.{parts[1]}", parts[2], f"{parts[3]}.{parts[4]}")

    @property
    def id(self) -> str:
        return f"{self.source}.{self.predicate}.{self.destination}"

    def record(self) -> RelationshipSchemaRecord:
        return RelationshipSchemaRecord(
            source_spec_node_id=self.source,
            source_layer=self.source.split(".")[0],
            destination_spec_node_id=self.destination,
            destination_layer=self.destination.split(".")[0],
            predicate=self.predicate,
            title=f"{self.source} {self.predicate} {self.destination}",
            description=None,
        )

    @property
    def default_description(self) -> str:
        """The description DR's relationship schemas give a triple unless curated."""
        return f"Defines relationship: {self.source} {self.predicate} {self.destination}"

    def fields(self) -> dict[str, str]:
        """The triple in DR's vocabulary, as DR's decisions file carries it."""
        return {
            "predicate": self.predicate,
            "source_spec_node_id": self.source,
            "destination_spec_node_id": self.destination,
        }


def dr_relationship_id(external_references: Iterable[Any] | None) -> str | None:
    """The DR relationship id among external references (objects or their dicts), if any."""
    for ref in external_references or []:
        source = ref.get("source") if isinstance(ref, dict) else getattr(ref, "source", None)
        identifier = (
            ref.get("identifier") if isinstance(ref, dict) else getattr(ref, "identifier", None)
        )
        if source == DR_SOURCE and isinstance(identifier, str):
            return identifier
    return None


def _dr_reference_dict(external_references: Any) -> dict[str, Any] | None:
    """The DR reference among external reference dicts (an edit's fields), if any."""
    for ref in external_references or []:
        if isinstance(ref, dict) and ref.get("source") == DR_SOURCE:
            return ref
    return None


def dr_spec_classes(repo: OntologyRepository) -> dict[str, str]:
    """
    The dr_spec taxonomy's classes: spec node id -> class id.

    Raises:
        ValueError: If the DR spec has not been imported
    """
    taxonomy = repo.get_by_identifier(DR_TAXONOMY_IDENTIFIER)
    if taxonomy is None:
        raise ValueError(f"No '{DR_TAXONOMY_IDENTIFIER}' taxonomy; import the DR spec first")
    return {
        ref.identifier: cls.id
        for scheme in repo.list_concept_schemes(taxonomy_id=taxonomy.id, limit=None)
        for cls in repo.list_classes(concept_scheme_id=scheme.id, limit=None)
        for ref in cls.external_references
        if ref.source == DR_SOURCE
    }


def dr_predicate_catalog(repo: OntologyRepository) -> dict[str, dict[str, Any]] | None:
    """
    The dr_spec taxonomy's predicate catalog, by predicate id: each predicate's
    description and the DR metadata on its DR reference (inverse, category,
    archimate_alignment, semantics). None if it has no predicates.
    """
    taxonomy = repo.get_by_identifier(DR_TAXONOMY_IDENTIFIER)
    if taxonomy is None:
        return None
    catalog = {
        predicate.identifier: {
            **_dr_reference_metadata(predicate.external_references),
            "description": predicate.description,
        }
        for predicate in repo.list_predicates(taxonomy.id)
    }
    return catalog or None


def _dr_reference_metadata(references: list[ExternalReference]) -> dict[str, Any]:
    """The metadata of the DR reference among references; empty when there's none."""
    for ref in references:
        if ref.source == DR_SOURCE:
            return dict(ref.metadata or {})
    return {}


def is_dr_taxonomy(repo: OntologyRepository, taxonomy_id: str) -> bool:
    """Whether the taxonomy is the imported DR spec (dr_spec)."""
    taxonomy = repo.get_by_identifier(DR_TAXONOMY_IDENTIFIER)
    return taxonomy is not None and taxonomy.id == taxonomy_id


def dr_predicate_catalog_for(
    repo: OntologyRepository, taxonomy_id: str
) -> dict[str, dict[str, Any]] | None:
    """The DR predicate catalog when the taxonomy is the dr_spec taxonomy; else None."""
    return dr_predicate_catalog(repo) if is_dr_taxonomy(repo, taxonomy_id) else None


def dr_general_predicates_for(repo: OntologyRepository, taxonomy_id: str) -> tuple[str, ...]:
    """DR_GENERAL_PREDICATES for the dr_spec taxonomy; none for any other."""
    return DR_GENERAL_PREDICATES if is_dr_taxonomy(repo, taxonomy_id) else ()


def swapped_dr_reference(
    target: PropertyDefinition, current: Triple, new: Triple
) -> list[dict[str, Any]]:
    """
    The target's external references with its DR id moved to the new triple, as dicts.

    A reversal (source and destination swapped) drops the evidence lines, as DR
    does when it derives the reversed schema: they describe the old direction.
    """
    reversed_pair = (
        new.source == current.destination
        and new.destination == current.source
        and current.source != current.destination
    )

    def moved(ref: ExternalReference) -> ExternalReference:
        metadata = dict(ref.metadata or {})
        if reversed_pair:
            metadata.pop("evidence", None)
        return ExternalReference(
            source=ref.source,
            identifier=new.id,
            uri=ref.uri,
            metadata=MappingProxyType(metadata) if metadata else None,
        )

    return [
        (moved(ref) if ref.source == DR_SOURCE and ref.identifier == current.id else ref).to_dict()
        for ref in target.external_references
    ]


def _check_cardinality(target: PropertyDefinition | None, fields: dict[str, Any]) -> None:
    """
    Refuse structure fields DR's cardinality can't express: the fields' values,
    else the target's (a create's defaults when there is no target).
    """
    values = {
        name: fields[name] if name in fields else (getattr(target, name) if target else default)
        for name, default in DR_CARDINALITY_FIELDS.items()
    }
    if dr_cardinality(values) is None:
        given = ", ".join(f"{name} {value!r}" for name, value in values.items())
        *others, last = DR_CARDINALITIES
        raise ValueError(
            f"DR's spec can't express {given}: a DR relationship type's cardinality is"
            f" {', '.join(others)} or {last} (min_per_source 0; max_per_source and"
            " max_per_target each null or 1)"
        )


class DrRelationshipRules:
    """
    ProposalApplyRules for the DR spec's relationship types.

    They govern a property-definition operation whose target is a DR
    relationship type (it has a DR relationship id) or that would touch the
    DR spec: its fields bring a DR relationship id, or the target's or the
    new domain or range is a dr_spec class. That holds whichever proposal
    the operation is in. An edit of a governed target without a DR
    relationship id is refused. An unedited create or update that leaves a DR
    relationship id is refused when another relationship type already holds
    it (e.g. one another proposal's edit applied since), or when its
    predicate, domain or range disagree with it. A create between DR spec
    classes that gives no DR reference gets the one its triple names (#2029);
    one with only one end in the DR spec is refused.

    A reviewer edits a DR relationship type's triple in Context Studio fields:
    canonical_predicate (DR's predicate), domain_class_id and range_class_id
    (the classes of DR's source and destination spec nodes), plus title or
    description. Fields the edit leaves out keep the target's current values.
    The edit is refused, with the reason, unless both classes are imported DR
    spec classes, no other relationship type has the triple, and no other operation of the proposal
    (pending, failed, or edited in the same apply) produces it; the
    predicate must be in the dr_spec taxonomy's predicate catalog, which the
    ontology service checks when the edit applies. The applied
    fields always carry the whole triple: the predicate and both classes, the
    identifier a re-import of the edited spec computes, and the DR external
    reference (whatever the edit gave for those two; an edit's DR reference
    metadata, its strength and evidence, is kept). A title or description
    still the default for the old triple follows the new one.

    A DR relationship type's cardinality is its structure fields, so a create,
    or an update or edit that sets them, is refused unless they are one of
    DR's four cardinalities (see DR_CARDINALITIES): min_per_source 0, and
    max_per_source and max_per_target each null or 1. hierarchy and symmetric
    aren't DR's: they are left alone, and don't export.
    """

    def __init__(self, repo: OntologyRepository) -> None:
        self._repo = repo

    def governs(self, operation: ProposedOperation, fields: dict[str, Any]) -> bool:
        if operation.kind is not OperationKind.PROPERTY:
            return False
        target = (
            self._repo.get_property_definition(operation.target_id) if operation.target_id else None
        )
        if target is not None and dr_relationship_id(target.external_references):
            return True
        if dr_relationship_id(fields.get("external_references") or []):
            return True
        taxonomy = self._repo.get_by_identifier(DR_TAXONOMY_IDENTIFIER)
        if taxonomy is None:
            return False
        class_ids = [fields.get("domain_class_id"), fields.get("range_class_id")]
        if target is not None:
            class_ids += [target.domain_class_id, target.range_class_id]
        for class_id in class_ids:
            cls = self._repo.get_class(class_id) if isinstance(class_id, str) else None
            if cls is not None and cls.taxonomy_id == taxonomy.id:
                return True
        return False

    def check(self, operation: ProposedOperation, fields: dict[str, Any]) -> dict[str, Any]:
        target = (
            self._repo.get_property_definition(operation.target_id) if operation.target_id else None
        )
        if target is None and dr_relationship_id(fields.get("external_references")) is None:
            fields = self._with_dr_reference(fields)
        current = dr_relationship_id(target.external_references) if target else None
        after = current
        if "external_references" in fields:
            after = dr_relationship_id(fields["external_references"] or [])
        if after is not None and (target is None or set(DR_CARDINALITY_FIELDS) & set(fields)):
            _check_cardinality(target, fields)
        triple_fields = {"canonical_predicate", "domain_class_id", "range_class_id"} & set(fields)
        if after is None or (after == current and not triple_fields):
            return fields  # no DR relationship id afterwards, or its triple stays as it is
        triple = Triple.parse(after)
        classes = dr_spec_classes(self._repo)
        spec_nodes = {class_id: node for node, class_id in classes.items()}
        base = Triple.parse(current) if current else triple
        if self._edited(fields, base, spec_nodes) != triple:
            raise ValueError(
                f"its predicate, domain and range don't match its DR relationship id {after}"
            )
        holder = dr_property_definitions(self._repo).get(after)
        if holder is not None and (target is None or holder.id != target.id):
            raise ValueError(f"{after} already exists")
        return fields

    def _with_dr_reference(self, fields: dict[str, Any]) -> dict[str, Any]:
        """
        A create between DR spec classes that gives no DR reference, with the
        one its triple names (#2029): DR's spec, and every client that looks a
        relationship type up by its DR id, needs it. A create with one end
        outside the DR spec is refused; one with neither end in it is returned
        as it is.
        """
        spec_nodes = {class_id: node for node, class_id in dr_spec_classes(self._repo).items()}
        domain, range_ = fields.get("domain_class_id"), fields.get("range_class_id")
        source = spec_nodes.get(domain) if isinstance(domain, str) else None
        destination = spec_nodes.get(range_) if isinstance(range_, str) else None
        if source is None and destination is None:
            return fields
        if source is None or destination is None:
            name, value = (
                ("domain_class_id", domain) if source is None else ("range_class_id", range_)
            )
            raise ValueError(
                f"it creates a relationship type on the DR spec, but its {name} {value!r} "
                "is not an imported DR spec class"
            )
        predicate = fields.get("canonical_predicate")
        predicate = predicate.strip() if isinstance(predicate, str) else predicate
        if not isinstance(predicate, str) or not predicate or "." in predicate:
            raise ValueError(f"predicate {predicate!r} is not a DR predicate")
        reference = ExternalReference(
            source=DR_SOURCE, identifier=Triple(source, predicate, destination).id
        ).to_dict()
        references = [*(fields.get("external_references") or []), reference]
        return {**fields, "external_references": references}

    def prepare(
        self,
        proposal: ChangeProposal,
        operation: ProposedOperation,
        fields: dict[str, Any],
        other_edits: Mapping[str, dict[str, Any]],
    ) -> dict[str, Any]:
        target = self._repo.get_property_definition(operation.target_id or "")
        if target is None:
            raise ValueError(f"No property definition {operation.target_id}")
        current = self._triple_of(target)
        classes = dr_spec_classes(self._repo)
        spec_nodes = {class_id: node for node, class_id in classes.items()}
        properties = dr_property_definitions(self._repo)
        new = self._edited(fields, current, spec_nodes)
        if set(DR_CARDINALITY_FIELDS) & set(fields):
            _check_cardinality(target, fields)

        holder = properties.get(new.id)
        if holder is not None and holder.id != target.id:
            raise ValueError(f"{new.id} already exists")
        for other in proposal.operations:
            if other.id != operation.id and self._produces(other, other_edits, spec_nodes) == new:
                raise ValueError(f"seq {other.seq} also produces {new.id}")

        return self._completed(target, fields, current, new, classes, properties)

    def complete_triple_fields(
        self, target: PropertyDefinition, fields: dict[str, Any]
    ) -> dict[str, Any]:
        """
        A proposed update of a DR relationship type's triple, completed as an
        edit is when applied: the whole triple, the identifier a re-import
        computes, the DR reference, and a default title or description that
        follows the new triple. Fields of a type without a DR relationship id
        are returned as they are.
        """
        if dr_relationship_id(target.external_references) is None:
            return dict(fields)
        classes = dr_spec_classes(self._repo)
        spec_nodes = {class_id: node for node, class_id in classes.items()}
        current = self._triple_of(target)
        new = self._edited(fields, current, spec_nodes)
        properties = dr_property_definitions(self._repo)
        return self._completed(target, fields, current, new, classes, properties)

    def _completed(
        self,
        target: PropertyDefinition,
        fields: dict[str, Any],
        current: Triple,
        new: Triple,
        classes: dict[str, str],
        properties: dict[str, PropertyDefinition],
    ) -> dict[str, Any]:
        completed = dict(fields)
        completed["canonical_predicate"] = new.predicate
        completed["domain_class_id"] = classes[new.source]
        completed["range_class_id"] = classes[new.destination]
        if new == current:
            completed["identifier"] = target.identifier
        else:
            completed["identifier"] = self._identifier(new, current, target, properties)
            if "title" not in fields and target.title == current.record().title:
                completed["title"] = new.record().title
            if "description" not in fields and target.description == current.default_description:
                completed["description"] = new.default_description
        references = swapped_dr_reference(target, current, new)
        edited = _dr_reference_dict(fields.get("external_references"))
        if edited is not None:
            # The edit's DR attributes (metadata) win over the target's current ones.
            for ref in references:
                if ref["source"] == DR_SOURCE and ref["identifier"] == new.id:
                    ref["metadata"] = edited.get("metadata")
        completed["external_references"] = references
        return completed

    @staticmethod
    def _triple_of(prop: PropertyDefinition) -> Triple:
        relationship_id = dr_relationship_id(prop.external_references)
        if relationship_id is None:
            raise ValueError(f"{prop.identifier} has no DR relationship id")
        return Triple.parse(relationship_id)

    @staticmethod
    def _edited(fields: dict[str, Any], current: Triple, spec_nodes: dict[str, str]) -> Triple:
        """The triple the edit produces from the current one."""

        def node(name: str, fallback: str) -> str:
            if name not in fields:
                return fallback
            found = spec_nodes.get(fields[name]) if isinstance(fields[name], str) else None
            if found is None:
                raise ValueError(f"{name} {fields[name]!r} is not an imported DR spec class")
            return found

        predicate = fields.get("canonical_predicate", current.predicate)
        if not isinstance(predicate, str) or not predicate or "." in predicate:
            raise ValueError(f"predicate {predicate!r} is not a DR predicate")
        return Triple(
            node("domain_class_id", current.source),
            predicate,
            node("range_class_id", current.destination),
        )

    def _produces(
        self,
        operation: ProposedOperation,
        edits: Mapping[str, dict[str, Any]],
        spec_nodes: dict[str, str],
    ) -> Triple | None:
        """
        The triple another operation would produce if applied: its edit's, or
        its proposed one. Applied ones are already in the workspace and
        rejected ones never will be, so they produce none; nor does a delete.
        """
        if operation.status not in (OperationStatus.PENDING, OperationStatus.FAILED):
            return None
        try:
            if operation.id in edits:
                target = self._repo.get_property_definition(operation.target_id or "")
                if target is None:
                    return None
                return self._edited(edits[operation.id], self._triple_of(target), spec_nodes)
            relationship_id = dr_relationship_id(operation.fields.get("external_references"))
            return Triple.parse(relationship_id) if relationship_id else None
        except ValueError:
            return None  # an edit that is itself invalid fails on its own

    def _identifier(
        self,
        new: Triple,
        current: Triple,
        target: PropertyDefinition,
        properties: dict[str, PropertyDefinition],
    ) -> str:
        """The identifier a re-import computes for the new triple in place of the current one."""
        owners: dict[str, str | None] = {}
        for relationship_id, prop in properties.items():
            try:
                Triple.parse(relationship_id)
            except ValueError:
                continue
            owners[relationship_id] = prop.id
        owners.pop(current.id, None)
        owners[new.id] = target.id
        records = [Triple.parse(relationship_id).record() for relationship_id in owners]
        return assign_relationship_identifiers(records, self._repo, owners, only=[new.id])[new.id]
