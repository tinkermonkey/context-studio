"""
Context Studio bundle (v3; v0 to v2 still import): plan a bundle import as proposal
operations; export one.

A bundle is one JSON document describing one taxonomy: its summary and vision,
concept schemes, classes and their attributes, relationship types (properties),
individuals and relationships. Planning and exporting both work on a dict;
reading and writing files is left to the scripts.

    {
      "format": "context-studio-bundle", "version": 3, "source": "house",
      "revision": {"repo", "commit", "version"},       # optional (v3)
      "taxonomy": {"identifier", "title", "description", "vision"},
      "schemes": [{"identifier", "title", "description"}],
      "predicates": [{"identifier", "previous_identifiers": [...], "title",
                      "description", "inverse",
                      "transitive", "symmetric", "reflexive", "functional",
                      "external_references": [...]}],
      "classes": [{"identifier", "previous_identifiers": [...], "scheme", "parent",
                   "title", "description",
                   "standard_reference", "evidence_signals": [...],
                   "distinguish_from": [{"class", "when"}],
                   "derived", "constraints": {}, "external_references": [...],
                   "attributes": [{"identifier", "previous_identifiers": [...],
                                   "title", "datatype", "description",
                                   "required", "allowed_values", "default",
                                   "schema": {}}]}],
      "properties": [{"identifier", "previous_identifiers": [...], "title",
                      "description", "predicate",
                      "domain", "range", "derived",
                      "cardinality": {"min_per_source", "max_per_source",
                                      "max_per_target"},
                      "hierarchy", "symmetric",
                      "attributes": [...],      # its edge attributes, as a class's
                      "constraints": {}, "external_references": [...]}],
      "individuals": [{"id", "classes": [...], "title", "description", "data": {},
                       "external_references": [...]}],
      "relationships": [{"source", "property", "target", "attributes": {}}],
      "dataset": {"identifier", "title"},
      "mappings": [{"identifier", "title", "description", "target", "settings": {},
                    "rules": [{"kind", "identifier", "description", "params": {},
                               "curation": {}}]}]
    }

Compatibility (#2094). The version number says whether a reader built for an
older version can still read the document, not how much it holds:

- Adding an optional key never bumps the version. A bundle without the key is
  as valid as before, and an import that finds it absent leaves the field as it is.
- A consumer ignores the keys it does not know. A v2 reader of a v3 export skips
  `inverse`, `previous_identifiers` and the rest, and reads everything else.
  Context Studio's own import is the exception where it checks a whole entry
  (a relationship's keys, `revision`, a `distinguish_from` entry): it refuses a
  key it does not know there, so a producer sends none of its own in those places.
- The version is bumped only for a breaking change: a key removed or renamed, a
  key's meaning changed, or a new required key. An old reader would misread such
  a document, so it must be told by the version.
- Each version lists what it added, below, and the export says its version in
  `version`. There is no version negotiation: an export is always the current version.

What each version added (the sections below say how each works):

- v0 (House's first bundle): a relationship type's structure and edge attributes
  inside `constraints`; no predicate catalog.
- v1 (#1483): `predicates`; a property's `cardinality`, `hierarchy`, `symmetric` and
  typed `attributes`; `derived` on classes and properties.
- v2 (#1757): `mappings`.
- v3 (#1900, #1893): a predicate's `inverse`, `transitive`, `symmetric`, `reflexive`
  and `functional`; `previous_identifiers`; the top-level `revision`. Optional keys
  only, added before this rule: under it, none would have bumped the version.
- v3, with no bump (#2030): a class's `standard_reference`, `evidence_signals` and
  `distinguish_from`, and an attribute's `schema`.

Datasets (#1487). A taxonomy's data can be split into named datasets over its
schema. An export of one dataset carries only that dataset's individuals and
relationships, and says which dataset in the optional top-level `dataset`; an
export of the schema alone has no `individuals` or `relationships` keys. A plain
export (neither) is as before: every individual of the taxonomy and no
`dataset`. Planning against one dataset matches, updates and deletes only that
dataset's individuals. A bundle with neither `individuals` nor `relationships`
plans no data at all, so a schema-only bundle never deletes data.

Planning. `plan_bundle` only reads: it compares the bundle with the workspace
and returns the operations that would make the workspace match, as drafts for
a change proposal (`domain.versioning.bundle_import` proposes and applies them).
A bundle that matches the workspace plans no operations. The taxonomy, schemes,
classes and properties are matched on `identifier` (then, v3, on
`previous_identifiers`). Individuals are matched on
the source's ExternalReference identifier, then on their UUID: an individual
created in Context Studio exports its UUID as its `id`. Relationships are
matched on their (source, property, target) triple; their `attributes` (JSON
scalars, e.g. a kit's quantity, unit and optional) may use only the names the
property lists in `constraints.edge_properties`.

Version 1 (#1483). The taxonomy's predicate catalog is `predicates`; a
property's structure is `cardinality`, `hierarchy` and `symmetric`, its edge
attributes are `attributes` (typed, in a class attribute's shape), and
`derived` is a field on classes and properties; `constraints` keeps only the
client's leftover reference metadata (the legacy `derived` copy #1465 left
there is neither exported nor removed). An attribute's `default` is JSON
typed by its datatype (a number, true or false, else text). An edge attribute
change that admits values the bundle's new relationships use applies before
them. A v1 property's `predicate` must be in `predicates` or the catalog.
Exports are the current version.

Version 2 (#1757) adds `mappings`, the mappings the taxonomy owns, and nothing
else: a v2 bundle's other sections are v1's. A v1 bundle reads as a v2 one with
no mappings. Planning also plans the section, as `mapping` and `mapping_rule`
operations on the taxonomy (#1756; see `domain.interchange.mapping_import`): the
target taxonomy must already be in the workspace, a name that resolves to
nothing refuses the bundle, and a re-import plans only what changed.

Version 3 (#1900) gives each predicate its `inverse` (the verb that reads the
relation the other way, or null) and its OWL property characteristics,
`transitive`, `symmetric`, `reflexive` and `functional` (true or false). An
export always lists all five; an import sets the ones an entry carries and
leaves the rest as they are, so a v0 to v2 bundle, which has none, changes
none. A client's other predicate fields (DR's category and ArchiMate alignment,
say) stay in its `external_references` metadata, round-tripped and never
checked. A v2 bundle reads as a v3 one whose predicates carry none of them.

Version 3 (#1893) also lets a class, an attribute (a class's or an edge
attribute), a relationship type or a predicate list the identifiers it had
before, `previous_identifiers`, and lets the bundle name the source revision it
was made from, `revision` ({repo, commit, version}, each optional text; at
least one), which the import proposal records as its source revision. Planning
matches an entry on its identifier first and, when nothing has it, on a
previous identifier, in the scope its identifier is matched in (the taxonomy's
classes, its class's or relationship type's attributes, the relationship types
this source loaded or that lie within the taxonomy, the taxonomy's predicate
catalog). A match plans an update that gives the entity its new identifier (a
class in another scheme is moved too), never a delete and a create, so it keeps
its id and everything that points at it: a class its individuals, attributes
and relationship types, an attribute its stored values. The source's reference
on a renamed class or relationship type takes the new identifier when it had
the old one. A previous identifier that is another entry's identifier in the
same scope while the workspace still has it (a swap), or entries whose previous
identifiers match more than one entity or the same one, refuse the bundle; an
old name the workspace no longer has may be reused by another entry. Context Studio doesn't keep previous
identifiers, so an export lists none, and it names no revision. Bundles without
them (v0 to v2) plan as before.

A class's operational definition (#2030), optional keys of version 3 and not a
new version: `standard_reference` (text, the standard the class follows),
`evidence_signals` (a list of text, observable signals of an instance) and
`distinguish_from` ([{"class": identifier, "when": text}], when to use another
class of the taxonomy instead, named by identifier like every other bundle
reference, a class this bundle creates included). An attribute (a class's or
an edge attribute) may carry `schema`, an object holding the JSON Schema its
datatype cannot (items, minimum, format), kept as metadata in the source's
reference on the attribute and never checked. An entry with the key sets the
field exactly (null, an empty list or object clears it); one without leaves it
as it is, so a bundle from a client that does not know them changes none. An
export lists each only when it is set.

Mappings. A mapping belongs to its source taxonomy, so it travels in that
taxonomy's bundle (a schema-only export carries it; so does a dataset's). It
reads models of the taxonomy as models of its `target` taxonomy (that
taxonomy's identifier), by an ordered list of typed rules. `mappings` is
always present, sorted by mapping identifier, and empty when the taxonomy owns
none. A mapping lists `identifier`, `title`, `description`, `target`,
`settings` and `rules`; a rule lists `kind` and `params`, and `identifier`,
`description` and `curation` when it has them. Rules come in the order they
apply: by kind (element, identity, containment, fold, relationship, derived),
then by position within the kind. Element rules are first match wins;
containment rules apply strict before shared. Context Studio stores, reviews
and checks mappings but never runs them: running one is the client's job.

Entities are named by identifier, as the rest of the bundle names them. A name
on the source side is the entity's identifier in this bundle (`security_actor`);
an attribute is `<owner identifier>.<attribute identifier>` (`security_actor.type`,
the owner a class or a relationship type). A name on the target side is the same
behind the target taxonomy's identifier (`c4:person`, `c4:container.technology`),
so a client resolves it in that taxonomy's own bundle. A mapping that names an
entity that no longer exists makes the export fail rather than drop the name.

Rule params by kind (S = a source-side name, T = a target-side name, as above):

    element       source_class: S class, target_class: T class,
                  when?: {attribute: S attribute, in | not_in: [value, ...]}
                         (the rule applies when the element's attribute value is in
                         or not in the list),
                  set?: [setter],
                  match?: skos:exactMatch | skos:closeMatch | skos:broadMatch |
                          skos:narrowMatch | skos:relatedMatch
                          (how the SSSOM export relates the two classes)
    identity      predicate: S predicate, target_class: T class
                  (two elements joined by the predicate are one element of the class)
    containment   relationship_type: S relationship type, parent: source | target
                  (which end is the parent), mode: strict | shared
    fold          predicate: S predicate, folded: source | target (which end folds
                  onto the other), classes?: [S class] (the classes the folded end
                  must be), set?: [setter]
    relationship  predicate: S predicate, target_relation: T predicate,
                  direction: keep | flip, label?: text
    derived       via_classes: [S class], from: leg, to: leg,
                  target_relation: T predicate, label: text
                  (leg = {predicate: S predicate, via_end: source | target,
                          target_classes?: [T class]})

A setter gives a target attribute its value: {attribute: T attribute} and
exactly one of `value` (a constant), `from` (an S attribute of the element, or of
the folded node for a fold) or `from_name: true` (that node's name), with an
optional `suffix` after a `from` or `from_name` value.

Mapping `settings` (both optional): `merge_by_name: [T class]` (elements of these
classes with the same name are one) and `fold_depth` (a positive integer: how many
links a fold may travel).

Curation (SSSOM's fields for a mapping; each only when set): `justification`
(a SEMAPV term such as `semapv:ManualMappingCuration`), `confidence` (0 to 1),
`author_id`, `reviewer_id`, `mapping_date` (YYYY-MM-DD) and `comment`.

SSSOM. The term-level rules of one mapping (element rules without a `when`
guard, and identity rules) also export as an SSSOM TSV file
(`adapters.interchange.sssom`).

Version 0 still imports. It has no predicate catalog: planning creates the
predicates its properties name. It carries a relationship type's structure in
`constraints` under House's keys (min, max, hierarchy, symmetric,
max_per_target) and its edge attributes as `constraints.edge_properties`;
planning reads those into the fields and edge attributes (v0 has no datatype,
so an edge attribute takes the type of the bundle's relationship values, kept
when the current one already holds them) and keeps the rest as the reference
metadata. v0 has no `default`, so a class attribute's default is left as it is.

Predicates. A bundle adds predicates and (v1) updates their title,
description, (v3) inverse and characteristics, and other sources' references;
it never deletes one. A create names its new entity
with a ref ("class:house_room"), so later operations point at it as "$class:...".

References. A class, property or individual the plan creates carries an
ExternalReference(source, identifier or id). A matched property or individual
that already has the source's reference keeps it, identifier included, and only
its metadata is set; one without gets a reference only if the bundle carries
`constraints` or `data` for it. A relationship type that is not the source's is
matched only if every end it has lies in this taxonomy. What a bundle cannot model is
carried in that reference's metadata, out of the definitions that drive vector
matching: a class's or property's `constraints` and an individual's `data`. A
class without `constraints` keeps its metadata (bundles before #1465 had none
for classes); a property or individual without its key has none.

Derived. A class or relationship type the client computes from other data (a
House kit) has `derived: true` (Class.derived, PropertyDefinition.derived). A
bundle without the key takes it from its `constraints` (House's earlier
`{"derived": true}`), else leaves the entity's flag as it is. A v1 export
leaves that legacy metadata flag out of `constraints`. A bundle
can't add an individual to a derived class or a relationship of a derived type
(the client computes those); one that clears a flag clears it before creating
anything, so it can add members in the same import.

Other sources' references. A class, property or individual also lists every
reference of another source as `external_references` ({source, identifier,
uri, metadata}, sorted; left out when there are none): DR's ids with a
relationship type's cardinality and strength, say, when the bundle source is
the taxonomy's identifier. Importing adds or updates each listed reference,
matched on (source, identifier), and never removes one, so a file pulled
before Context Studio added a reference doesn't drop it; removing one is done
in Context Studio. Listing the bundle's own source there is an error: its
reference is the entity's key and `constraints` or `data`.

Deletes. Classes, relationship types and individuals that carry this source's
reference, attributes on the bundle's classes, and relationships between the
source's individuals (or of a relationship type being deleted) that are no
longer in the bundle are planned as deletes, which are breaking.

Exporting is the inverse, scoped to one taxonomy: links that leave it (a
property whose domain or range is another taxonomy's class, a relationship to
an individual elsewhere) cannot be expressed and are skipped. Individuals'
data properties have no bundle field, so they do not travel to another workspace.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Iterable, TypeVar

from domain.interchange.errors import BundleError
from domain.interchange.mapping_import import MappingImporter, SourceNames
from domain.mapping.ports import MappingRepository
from domain.ontology.entities import (
    PREDICATE_CHARACTERISTICS,
    AttributeDefinition,
    Class,
    ConceptScheme,
    Individual,
    Predicate,
    PropertyDefinition,
    Taxonomy,
    edge_default,
    edge_value_problem,
    same_attributes,
    validate_relationship_attributes,
)
from domain.ontology.ports import OntologyRepository
from domain.ontology.value_objects import (
    ExternalReference,
    SourceRevision,
    normalize_evidence_signals,
    validate_predicate_identifier,
)
from domain.versioning.proposals import OperationDraft, OperationKind, OperationType

if TYPE_CHECKING:
    from domain.interchange.mapping_export import MappingBundleExporter

BUNDLE_FORMAT = "context-studio-bundle"
BUNDLE_VERSION = 3
# Versions an import reads: v0 carries a relationship type's structure and edge
# attributes in `constraints` (House's keys) and has no predicate catalog.
_READABLE_VERSIONS = (0, 1, 2, 3)
_RELATIONSHIP_KEYS = {"source", "property", "target", "attributes"}
_Keyed = TypeVar("_Keyed", ConceptScheme, Class)

K, T = OperationKind, OperationType


@dataclass
class KindCounts:
    """Planned creates, updates and deletes, and unchanged entities, for one kind."""

    created: int = 0
    updated: int = 0
    unchanged: int = 0
    deleted: int = 0

    def record(self, outcome: str) -> None:
        setattr(self, outcome, getattr(self, outcome) + 1)


@dataclass
class BundlePlan:
    """
    The operations that make the workspace match a bundle.

    Attributes:
        source: The bundle's source
        taxonomy: The bundle's taxonomy entry (identifier, title, description, vision)
        taxonomy_id: The matching taxonomy, or None when the import would create it
            (its schemes then point at the placeholder NEW_TAXONOMY)
        operations: Drafts in apply order: updates that clear a derived flag or
            rename a predicate or edge attribute, then creates, then other
            updates and moves, then deletes
        counts: Per kind of entity, what the plan does
        deletes: A description of each entity the plan deletes
        revision: The source revision the bundle names (v3), else None
    """

    source: str
    taxonomy: dict[str, Any]
    taxonomy_id: str | None = None
    operations: list[OperationDraft] = field(default_factory=list)
    counts: dict[str, KindCounts] = field(default_factory=dict)
    deletes: list[str] = field(default_factory=list)
    revision: SourceRevision | None = None

    def kind(self, name: str) -> KindCounts:
        return self.counts.setdefault(name, KindCounts())

    @property
    def changed(self) -> int:
        """How many entities the plan creates, updates or deletes."""
        return sum(c.created + c.updated + c.deleted for c in self.counts.values())


# The taxonomy id a plan uses when the taxonomy does not exist yet.
NEW_TAXONOMY = "<new taxonomy>"


def check_bundle_header(bundle: dict[str, Any]) -> None:
    """
    Check a bundle's format, version, source and taxonomy identifier.

    Raises:
        BundleError: If the bundle is not a v0 to v3 bundle or lacks a source or taxonomy
            identifier
    """
    if bundle.get("format") != BUNDLE_FORMAT or bundle.get("version") not in _READABLE_VERSIONS:
        raise BundleError(
            f"Not a {BUNDLE_FORMAT} v0 to v3 bundle "
            f"(format={bundle.get('format')!r}, version={bundle.get('version')!r})"
        )
    if not bundle.get("source") or not bundle.get("taxonomy", {}).get("identifier"):
        raise BundleError("A bundle needs a 'source' and a 'taxonomy.identifier'")


def plan_bundle(
    repo: OntologyRepository,
    bundle: dict[str, Any],
    dataset_id: str | None = None,
    mappings: MappingRepository | None = None,
) -> BundlePlan:
    """
    Plan the operations that make the workspace match a bundle; writes nothing.

    Args:
        dataset_id: Match, update and delete only this dataset's individuals
            (all of the taxonomy's when None)
        mappings: Reads the stored mappings, to plan the bundle's `mappings`
            against them (a bundle that carries some can't be planned without)

    Raises:
        BundleError: If the bundle is malformed, an identifier already belongs
            to another taxonomy, a reference inside the bundle does not resolve,
            a previous identifier is ambiguous, or a mapping's target taxonomy
            is not in the workspace
    """
    check_bundle_header(bundle)
    return _Planner(repo, bundle, dataset_id, mappings).run()


def _ref(kind: str, key: str) -> str:
    return f"{kind}:{key}"


# v0 carries a relationship type's structure in `constraints` under these keys
# (House's names), and its edge attributes as `constraints.edge_properties`.
_V0_STRUCTURE = {
    "min": "min_per_source",
    "max": "max_per_source",
    "max_per_target": "max_per_target",
    "hierarchy": "hierarchy",
    "symmetric": "symmetric",
}
_V0_EDGE_PROPERTIES = "edge_properties"


def _split_constraints(
    constraints: dict[str, Any] | None,
) -> tuple[dict[str, Any], list[str] | None, dict[str, Any]]:
    """
    A v0 property's constraints as its structure fields (only the keys given),
    its edge attribute names (None when not given), and the rest, which stays
    the source's reference metadata.
    """
    rest = dict(constraints or {})
    structure = {field: rest.pop(key) for key, field in _V0_STRUCTURE.items() if key in rest}
    names = rest.pop(_V0_EDGE_PROPERTIES, None)
    if structure.get("min_per_source") is None and "min_per_source" in structure:
        structure["min_per_source"] = 0
    return structure, list(names) if isinstance(names, list) else None, rest


def _v1_structure(spec: dict[str, Any], where: str) -> dict[str, Any]:
    """
    A v1 property's structure fields: `cardinality` {min_per_source,
    max_per_source, max_per_target}, `hierarchy` and `symmetric` (only the keys given).
    """
    cardinality = spec.get("cardinality") or {}
    if not isinstance(cardinality, dict):
        raise BundleError(f"{where}: cardinality must be an object")
    structure = {
        name: cardinality[name]
        for name in ("min_per_source", "max_per_source", "max_per_target")
        if name in cardinality
    }
    if structure.get("min_per_source") is None and "min_per_source" in structure:
        structure["min_per_source"] = 0
    for flag in ("hierarchy", "symmetric"):
        if flag in spec:
            if not isinstance(spec[flag], bool):
                raise BundleError(f"{where}: {flag} must be true or false")
            structure[flag] = spec[flag]
    return structure


def _text(value: Any) -> str:
    return value or ""


class _Planner:
    def __init__(
        self,
        repo: OntologyRepository,
        bundle: dict[str, Any],
        dataset_id: str | None = None,
        mappings: MappingRepository | None = None,
    ) -> None:
        self._repo = repo
        self._mapping_repo = mappings
        self._bundle = bundle
        self._dataset_id = dataset_id
        # A schema-only bundle says nothing about data, so it plans none.
        self._has_data = "individuals" in bundle or "relationships" in bundle
        self._source = bundle["source"]
        self._v1 = bundle.get("version", 0) >= 1
        self._v2 = bundle.get("version", 0) >= 2
        self.plan = BundlePlan(source=self._source, taxonomy=bundle["taxonomy"])
        # Updates that clear a derived flag, applied before the creates that may add
        # members to that class or relationship type.
        self._early: list[OperationDraft] = []
        # Relationship type id -> its bundle identifier, for its edge attributes.
        self._edge_owner: dict[str, str] = {}
        self._creates: list[OperationDraft] = []
        # Predicate identifier -> its id, or its "$ref" when this plan creates it.
        self._predicate_ids: dict[str, str] = {}
        self._created_refs: set[str] = set()
        self._updates: list[OperationDraft] = []
        self._deletes: list[OperationDraft] = []
        self._deleted_ids: set[str] = set()
        self._bundle_triples: set[tuple[str, str, str]] = set()
        # Classes and relationship types (ids or "$refs") derived once the plan applies.
        self._derived_ids: set[str] = set()
        # Entities matched on a previous identifier -> the entry that claimed them
        self._claimed: dict[str, str] = {}
        # A renamed predicate's old identifier -> its new one
        self._predicate_renames: dict[str, str] = {}
        # Relationship type id -> {an edge attribute's old identifier: its new one}
        self._edge_renames: dict[str, dict[str, str]] = {}

    # ------------------------------------------------------------------ run

    def run(self) -> BundlePlan:
        self.plan.revision = _revision(self._bundle)
        # Checked before anything else: a bad edge refuses the whole bundle.
        edge_properties = _edge_properties(self._bundle)
        for spec in self._bundle.get("relationships", []):
            _relationship_attributes(spec, edge_properties)
        taxonomy = self._plan_taxonomy(self._bundle["taxonomy"])
        taxonomy_id = taxonomy.id if taxonomy else None
        self.plan.taxonomy_id = taxonomy_id
        taxonomy_classes = self._taxonomy_classes(taxonomy_id)
        scheme_ids = self._plan_schemes(taxonomy_id, self._bundle.get("schemes", []))
        class_ids = self._plan_classes(taxonomy_id, scheme_ids, self._bundle.get("classes", []))
        taxonomy_class_ids = {cls.id for cls in taxonomy_classes}
        self._plan_predicates(taxonomy_id)
        property_ids = self._plan_properties(
            class_ids, taxonomy_class_ids, self._bundle.get("properties", [])
        )
        individual_ids: dict[str, str] = {}
        if self._has_data:
            individual_ids = self._plan_individuals(
                taxonomy_id, class_ids, taxonomy_class_ids, self._bundle.get("individuals", [])
            )
            self._plan_relationships(
                individual_ids, property_ids, self._bundle.get("relationships", [])
            )
        self._plan_mappings(taxonomy_id, class_ids, property_ids)
        self._plan_deletes(taxonomy_id, taxonomy_classes, class_ids, property_ids, individual_ids)
        planned = [*self._early, *self._creates, *self._updates, *self._deletes]
        for seq, draft in enumerate(planned, start=1):
            draft.seq = seq
            self.plan.operations.append(draft)
        self.plan.deletes.sort()
        return self.plan

    # ------------------------------------------------------------- mappings

    def _plan_mappings(
        self, taxonomy_id: str | None, class_ids: dict[str, str], property_ids: dict[str, str]
    ) -> None:
        """The bundle's mappings (v2), planned after every entity they may name."""
        specs = self._bundle.get("mappings")
        if not specs:
            return
        if not self._v2:
            raise BundleError(
                "Mappings come in a v2 bundle; this one is v" + str(self._bundle["version"])
            )
        if self._mapping_repo is None:
            raise BundleError(
                "This workspace can't plan mappings, so the bundle's can't be imported"
            )
        planned = MappingImporter(
            self._repo,
            self._mapping_repo,
            self._bundle["taxonomy"]["identifier"],
            SourceNames(
                taxonomy_id, class_ids, property_ids, self._predicate_ids, self._created_refs
            ),
            lambda kind, outcome: self.plan.kind(kind).record(outcome),
            self.plan.deletes.append,
        ).plan(specs)
        self._early.extend(planned.early)
        self._creates.extend(planned.creates)
        self._updates.extend(planned.updates)

    # ----------------------------------------------------------- predicates

    def _plan_predicates(self, taxonomy_id: str | None) -> None:
        """
        The taxonomy's predicate catalog: v1's `predicates` (created, or their
        title, description and other sources' references updated), or for v0
        the predicates its properties name (created when missing). A predicate
        the bundle doesn't list is kept: a bundle doesn't retire predicates.
        """
        counts = self.plan.kind("predicate")
        if self._v1:
            specs = list(self._bundle.get("predicates") or [])
        else:
            named = dict.fromkeys(
                str(p["predicate"])
                for p in self._bundle.get("properties", [])
                if p.get("predicate")
            )
            specs = [{"identifier": name} for name in named]
        for spec in specs:
            identifier = spec.get("identifier")
            if not isinstance(identifier, str) or not identifier:
                raise BundleError(f"A predicate needs an identifier: {spec!r}")
        _check_previous(
            specs,
            "predicate",
            lambda prev: (
                self._repo.get_predicate_by_identifier(taxonomy_id, prev) if taxonomy_id else None
            ),
        )
        for spec in specs:
            identifier = spec["identifier"]
            where = f"Predicate {identifier!r}"
            listed = _listed(spec, self._source, where)
            existing = (
                self._repo.get_predicate_by_identifier(taxonomy_id, identifier)
                if taxonomy_id
                else None
            )
            if existing is None and taxonomy_id:
                catalog = taxonomy_id
                existing = self._match_previous(
                    spec,
                    where,
                    lambda prev: self._repo.get_predicate_by_identifier(catalog, prev),
                )
            if existing is not None:
                self._predicate_ids[identifier] = existing.id
            characteristics = _predicate_characteristics(spec, where)
            if existing is None:
                self._predicate_ids[identifier] = self._create(
                    K.PREDICATE,
                    _ref("predicate", identifier),
                    {
                        "identifier": identifier,
                        "title": spec.get("title"),
                        "description": spec.get("description"),
                        **characteristics,
                        "external_references": [r.to_dict() for r in listed] or None,
                    },
                )
                counts.record("created")
                continue
            if not self._v1:
                counts.record("unchanged")
                continue
            changed = _changed(
                {
                    "identifier": (existing.identifier, identifier),
                    "title": (existing.title, spec.get("title") or identifier),
                    "description": (_text(existing.description), _text(spec.get("description"))),
                    **{
                        name: (getattr(existing, name), value)
                        for name, value in characteristics.items()
                    },
                }
            )
            references = _with_listed(list(existing.external_references), listed)
            if references != existing.external_references:
                changed["external_references"] = [r.to_dict() for r in references]
            if "identifier" in changed:
                # Before the creates and updates of relationship types that name it
                self._predicate_renames[existing.identifier] = identifier
                self._early.append(
                    OperationDraft(
                        seq=0, op=T.UPDATE, kind=K.PREDICATE, target_id=existing.id, fields=changed
                    )
                )
            elif changed:
                self._update(K.PREDICATE, existing.id, changed)
            counts.record("updated" if changed else "unchanged")

    def _create(self, kind: OperationKind, ref: str, fields: dict[str, Any]) -> str:
        """Plan a create; returns the "$ref" later operations point at it with."""
        self._created_refs.add(ref)
        self._creates.append(
            OperationDraft(
                seq=0,
                op=T.CREATE,
                kind=kind,
                ref=ref,
                fields={name: value for name, value in fields.items() if value is not None},
            )
        )
        return f"${ref}"

    def _update(
        self,
        kind: OperationKind,
        target_id: str,
        fields: dict[str, Any],
        op: OperationType = T.UPDATE,
    ) -> None:
        self._updates.append(
            OperationDraft(seq=0, op=op, kind=kind, target_id=target_id, fields=fields)
        )

    def _delete(self, kind: OperationKind, entity: Any, description: str, counted: str) -> None:
        if entity.id in self._deleted_ids:
            return
        self._deleted_ids.add(entity.id)
        self._deletes.append(OperationDraft(seq=0, op=T.DELETE, kind=kind, target_id=entity.id))
        self.plan.deletes.append(description)
        self.plan.kind(counted).record("deleted")

    # ------------------------------------------------------------- taxonomy

    def _plan_taxonomy(self, spec: dict[str, Any]) -> Taxonomy | None:
        counts = self.plan.kind("taxonomy")
        existing = self._repo.get_by_identifier(spec["identifier"])
        if existing is not None and not isinstance(existing, Taxonomy):
            raise BundleError(
                f"Identifier {spec['identifier']!r} already belongs to a"
                f" {type(existing).__name__}, not a taxonomy"
            )
        if existing is None:
            counts.record("created")
            return None
        changed = _changed(
            {
                "title": (existing.title, spec["title"]),
                "description": (_text(existing.description), _text(spec.get("description"))),
                "vision": (_text(existing.vision), _text(spec.get("vision"))),
            }
        )
        if changed:
            self._update(K.TAXONOMY, existing.id, changed)
        counts.record("updated" if changed else "unchanged")
        return existing

    # -------------------------------------------------------------- schemes

    def _plan_schemes(self, taxonomy_id: str | None, specs: list[dict[str, Any]]) -> dict[str, str]:
        counts = self.plan.kind("scheme")
        ids: dict[str, str] = {}
        for spec in specs:
            identifier = spec["identifier"]
            existing = self._in_taxonomy(ConceptScheme, taxonomy_id, identifier)
            if existing is None:
                ids[identifier] = self._create(
                    K.SCHEME,
                    _ref("scheme", identifier),
                    {
                        "taxonomy_id": taxonomy_id or NEW_TAXONOMY,
                        "title": spec["title"],
                        "description": spec.get("description"),
                        "identifier": identifier,
                    },
                )
                counts.record("created")
                continue
            changed = _changed(
                {
                    "title": (existing.title, spec["title"]),
                    "description": (_text(existing.description), _text(spec.get("description"))),
                }
            )
            if changed:
                self._update(K.SCHEME, existing.id, changed)
            counts.record("updated" if changed else "unchanged")
            ids[identifier] = existing.id
        return ids

    # -------------------------------------------------------------- classes

    def _plan_classes(
        self, taxonomy_id: str | None, scheme_ids: dict[str, str], specs: list[dict[str, Any]]
    ) -> dict[str, str]:
        counts = self.plan.kind("class")
        ids: dict[str, str] = {}
        _check_previous(
            specs,
            "class",
            lambda prev: self._class_named(taxonomy_id, prev) if taxonomy_id else None,
        )
        # distinguish_from names other classes, so it is planned once every class has an id
        later: list[tuple[Class | None, dict[str, Any], str, bool]] = []
        for spec in _parents_first(specs):
            identifier = spec["identifier"]
            where = f"Class {identifier!r}"
            scheme_id = scheme_ids.get(spec["scheme"])
            if scheme_id is None:
                raise BundleError(f"Class {identifier!r} names unknown scheme {spec['scheme']!r}")
            parent_id = None
            if spec.get("parent"):
                parent_id = ids.get(spec["parent"])
                if parent_id is None:
                    raise BundleError(
                        f"Class {identifier!r} names unknown parent {spec['parent']!r}"
                    )
            existing = self._in_taxonomy(Class, taxonomy_id, identifier)
            if existing is None and taxonomy_id is not None:
                existing = self._match_previous(
                    spec, where, lambda prev: self._class_named(taxonomy_id, prev)
                )
            if existing is None:
                derived = _derived(spec, spec.get("constraints"), None, where)
                ids[identifier] = self._create(
                    K.CLASS,
                    _ref("class", identifier),
                    {
                        "concept_scheme_id": scheme_id,
                        "title": spec["title"],
                        "description": spec.get("description"),
                        "parent_class_id": parent_id,
                        "identifier": identifier,
                        "derived": derived or None,
                        "external_references": [
                            self._reference(identifier, spec.get("constraints")).to_dict(),
                            *(r.to_dict() for r in _listed(spec, self._source, where)),
                        ],
                        **_definition_fields(spec, where),
                    },
                )
                if derived:
                    self._derived_ids.add(ids[identifier])
                counts.record("created")
                if spec.get("distinguish_from"):
                    later.append((None, spec, ids[identifier], True))
                self._plan_attributes(identifier, ids[identifier], {}, spec.get("attributes", []))
                continue
            references = (
                self._references(existing, identifier, spec["constraints"], keep_derived=True)
                if "constraints" in spec
                else list(existing.external_references)
            )
            references = _with_listed(
                self._follow_rename(references, existing.identifier, identifier),
                _listed(spec, self._source, where),
            )
            derived = _derived(spec, self._own_metadata(references), existing, where)
            if derived:
                self._derived_ids.add(existing.id)
            outcome = self._plan_class_update(
                existing, spec, scheme_id, parent_id, references, derived
            )
            ids[identifier] = existing.id
            if "distinguish_from" in spec:
                later.append((existing, spec, existing.id, outcome == "unchanged"))
                if outcome == "unchanged":
                    outcome = ""  # counted below, once distinguish_from is compared
            if outcome:
                counts.record(outcome)
            current = {
                a.identifier: a
                for a in self._repo.list_attribute_definitions(class_id=existing.id, limit=None)
            }
            self._plan_attributes(
                identifier, existing.id, current, spec.get("attributes", []), existing
            )
        for existing, spec, class_id, uncounted in later:
            self._plan_distinguish_from(existing, spec, class_id, ids, taxonomy_id, uncounted)
        return ids

    def _plan_distinguish_from(
        self,
        existing: Class | None,
        spec: dict[str, Any],
        class_id: str,
        ids: dict[str, str],
        taxonomy_id: str | None,
        uncounted: bool,
    ) -> None:
        """
        A class's `distinguish_from` ([{"class": identifier, "when"}]), each class
        resolved to its id, or "$ref" when the bundle creates it. A class this
        bundle creates gets it in an update of the create (a proposal lets that
        update set only this field, so two new classes can name each other).
        """
        where = f"Class {spec['identifier']!r}"
        wanted = _distinguish_from(spec, where)
        entries = []
        for entry in wanted:
            name = entry["class"]
            if name == spec["identifier"]:
                raise BundleError(f"{where} can't distinguish itself from itself")
            if name in ids:
                other = ids[name]
            else:
                found = self._class_named(taxonomy_id, name) if taxonomy_id else None
                if found is None:
                    raise BundleError(f"{where} distinguish_from names unknown class {name!r}")
                other = found.id
            entries.append({"class_id": other, "when": entry["when"]})
        if existing is not None:
            changed = entries != existing.distinguish_from
            if uncounted:
                self.plan.kind("class").record("updated" if changed else "unchanged")
            if not changed:
                return
        self._update(K.CLASS, class_id, {"distinguish_from": entries})

    def _plan_class_update(
        self,
        existing: Class,
        spec: dict[str, Any],
        scheme_id: str,
        parent_id: str | None,
        references: list[ExternalReference],
        derived: bool,
    ) -> str:
        changed = _changed(
            {
                "identifier": (existing.identifier, spec["identifier"]),
                "title": (existing.title, spec["title"]),
                "description": (_text(existing.description), _text(spec.get("description"))),
                "derived": (existing.derived, derived),
                **_definition_changes(existing, spec, f"Class {spec['identifier']!r}"),
            }
        )
        if existing.external_references != references:
            changed["external_references"] = [r.to_dict() for r in references]
        if "identifier" in changed:
            self._check_rename_free(
                existing.id, spec["identifier"], f"Class {spec['identifier']!r}"
            )
        cleared = self._clear_derived(K.CLASS, existing, changed)
        if changed:
            self._update(K.CLASS, existing.id, changed)
        move: dict[str, Any] = {}
        # A class moving to another scheme names its parent there (or None).
        if existing.concept_scheme_id != scheme_id:
            move = {"concept_scheme_id": scheme_id, "parent_class_id": parent_id}
        elif existing.parent_class_id != parent_id:
            move = {"parent_class_id": parent_id}
        if move:
            self._update(K.CLASS, existing.id, move, op=T.MOVE)
        return "updated" if changed or move or cleared else "unchanged"

    def _plan_attributes(
        self,
        class_key: str,
        class_id: str,
        current: dict[str, AttributeDefinition],
        specs: list[dict[str, Any]],
        cls: Class | PropertyDefinition | None = None,
        owner_field: str = "class_id",
    ) -> None:
        """
        A class's attributes, or (owner_field "property_definition_id") a
        relationship type's edge attributes: creates, updates and deletes.
        """
        counts = self.plan.kind("attribute")
        _check_previous(specs, f"attribute of {class_key!r}", current.get)
        # Each entry's attribute: by identifier, else by a previous one
        matched: dict[str, AttributeDefinition] = {}
        for spec in specs:
            found = current.get(spec["identifier"]) or self._match_previous(
                spec, f"Attribute {class_key}/{spec['identifier']}", current.get
            )
            if found is not None:
                matched[spec["identifier"]] = found
        kept = {a.id: key for key, a in matched.items()}
        for identifier, attribute in current.items():
            if attribute.id not in kept and cls is not None:
                self._delete(
                    K.ATTRIBUTE,
                    attribute,
                    f"AttributeDefinition {attribute.title!r} ({identifier}) on {cls.title!r}",
                    "attribute",
                )
        # Keyed by the entries' identifiers, so a renamed attribute keeps its place
        sort_orders = _sort_orders({kept.get(a.id, key): a for key, a in current.items()}, specs)
        edge = owner_field == "property_definition_id"
        for spec in specs:
            existing = matched.get(spec["identifier"])
            wanted = {
                "title": spec["title"],
                "description": spec.get("description") or None,
                "datatype": spec["datatype"],
                "is_required": bool(spec.get("required", False)),
                "allowed_values": spec.get("allowed_values") or None,
                "default_value": _default_text(spec, f"{class_key}/{spec['identifier']}"),
                "sort_order": sort_orders[spec["identifier"]],
            }
            if not self._v1 and "default" not in spec:
                # v0 has no `default`: a default set in Context Studio is kept.
                del wanted["default_value"]
            where = f"Attribute {class_key}/{spec['identifier']}"
            if existing is None:
                references = self._schema_references(
                    [], f"{class_key}.{spec['identifier']}", spec, where
                )
                self._create(
                    K.ATTRIBUTE,
                    _ref("attribute", f"{class_key}/{spec['identifier']}"),
                    {
                        owner_field: class_id,
                        "identifier": spec["identifier"],
                        **wanted,
                        "external_references": [r.to_dict() for r in references] or None,
                    },
                )
                counts.record("created")
                continue
            wanted = {"identifier": spec["identifier"], **wanted}
            have = {
                "identifier": existing.identifier,
                "title": existing.title,
                "description": existing.description or None,
                "datatype": str(getattr(existing.datatype, "value", existing.datatype)),
                "is_required": existing.is_required,
                "allowed_values": existing.allowed_values or None,
                "default_value": existing.default_value,
                "sort_order": existing.sort_order,
            }
            if "default" in spec and edge_default(existing) == spec["default"]:
                # Same value, however the stored text spells it ("1.50", 1.5).
                wanted["default_value"] = existing.default_value
            changed = {name: value for name, value in wanted.items() if have[name] != value}
            references = self._schema_references(
                list(existing.external_references), f"{class_key}.{spec['identifier']}", spec, where
            )
            if references != existing.external_references:
                changed["external_references"] = [r.to_dict() for r in references]
            if "identifier" in changed and edge:
                self._edge_renames.setdefault(class_id, {})[existing.identifier] = spec[
                    "identifier"
                ]
            if (
                changed
                and edge
                and ("identifier" in changed or self._widens(spec["identifier"], existing, changed))
            ):
                # Before the relationships that use its new name or whose values
                # only the change admits.
                self._early.append(
                    OperationDraft(
                        seq=0, op=T.UPDATE, kind=K.ATTRIBUTE, target_id=existing.id, fields=changed
                    )
                )
            elif changed:
                self._update(K.ATTRIBUTE, existing.id, changed)
            counts.record("updated" if changed else "unchanged")

    def _schema_references(
        self, references: list[ExternalReference], key: str, spec: dict[str, Any], where: str
    ) -> list[ExternalReference]:
        """
        The attribute's references with its `schema` (the JSON Schema a datatype
        can't hold: items, minimum, format) set in this source's reference
        metadata; an entry without the key keeps what the attribute has, and a
        null or empty schema clears it.
        """
        if "schema" not in spec:
            return references
        schema = spec["schema"]
        if schema is not None and not isinstance(schema, dict):
            raise BundleError(f"{where}: schema must be an object or null")
        metadata = {k: v for k, v in self._own_metadata(references).items() if k != "schema"}
        if schema:
            metadata["schema"] = schema
        own = next((r for r in references if r.source == self._source), None)
        if own is None:
            return [*references, self._reference(key, metadata)] if metadata else references
        wanted = self._reference(own.identifier, metadata)
        return [wanted if r is own else r for r in references]

    def _widens(self, name: str, existing: AttributeDefinition, changed: dict[str, Any]) -> bool:
        """
        Whether an edge attribute's update changes what it admits (datatype or
        allowed values) and a value the bundle's relationships give it fails the
        current definition, so it must apply before those relationships.
        """
        if not {"datatype", "allowed_values"} & set(changed):
            return False
        property_identifier = self._edge_owner.get(existing.property_definition_id or "")
        if property_identifier is None:
            return False
        return any(
            edge_value_problem(existing, value)
            for value in self._edge_values(property_identifier, name)
        )

    # ----------------------------------------------------------- properties

    def _plan_properties(
        self,
        class_ids: dict[str, str],
        taxonomy_class_ids: set[str],
        specs: list[dict[str, Any]],
    ) -> dict[str, str]:
        counts = self.plan.kind("property")
        ids: dict[str, str] = {}
        _check_previous(
            specs,
            "relationship type",
            lambda prev: self._property_named(prev, taxonomy_class_ids),
        )
        for spec in specs:
            identifier = spec["identifier"]
            where = f"Relationship type {identifier!r}"
            listed = _listed(spec, self._source, where)
            domain_id = self._class_ref(class_ids, spec.get("domain"), f"property {identifier}")
            range_id = self._class_ref(class_ids, spec.get("range"), f"property {identifier}")
            existing = self._repo.get_property_definition_by_identifier(identifier)
            if existing is not None and not (
                self._owns(existing) or _within(existing, taxonomy_class_ids)
            ):
                raise BundleError(
                    f"Relationship type {identifier!r} already exists, was not loaded from"
                    f" {self._source!r} and does not lie within this taxonomy; prefix the"
                    " bundle's identifiers"
                )
            if existing is None:
                existing = self._match_previous(
                    spec, where, lambda prev: self._property_named(prev, taxonomy_class_ids)
                )
            if self._v1:
                structure = _v1_structure(spec, where)
                edge_names, metadata = None, dict(spec.get("constraints") or {})
            else:
                structure, edge_names, metadata = _split_constraints(spec.get("constraints"))
            if existing is None:
                derived = _derived(spec, spec.get("constraints"), None, where)
                ids[identifier] = self._create(
                    K.PROPERTY,
                    _ref("property", identifier),
                    {
                        "identifier": identifier,
                        "title": spec["title"],
                        "description": spec.get("description"),
                        "canonical_predicate": spec.get("predicate"),
                        "domain_class_id": domain_id,
                        "range_class_id": range_id,
                        "derived": derived or None,
                        **structure,
                        "external_references": [
                            self._reference(identifier, metadata).to_dict(),
                            *(r.to_dict() for r in listed),
                        ],
                    },
                )
                if derived:
                    self._derived_ids.add(ids[identifier])
                self._plan_type_attributes(spec, identifier, ids[identifier], {}, edge_names, None)
                counts.record("created")
                continue
            references = _with_listed(
                self._follow_rename(
                    self._references(existing, identifier, metadata, keep_derived=True),
                    existing.identifier,
                    identifier,
                ),
                listed,
            )
            derived = _derived(spec, spec.get("constraints"), existing, where)
            if derived:
                self._derived_ids.add(existing.id)
            predicate = existing.canonical_predicate
            changed = _changed(
                {
                    "identifier": (existing.identifier, identifier),
                    "title": (existing.title, spec["title"]),
                    "description": (_text(existing.description), _text(spec.get("description"))),
                    "canonical_predicate": (
                        self._predicate_renames.get(predicate or "", predicate),
                        spec.get("predicate"),
                    ),
                    "domain_class_id": (existing.domain_class_id, domain_id),
                    "range_class_id": (existing.range_class_id, range_id),
                    "derived": (existing.derived, derived),
                    **{name: (getattr(existing, name), value) for name, value in structure.items()},
                }
            )
            if existing.external_references != references:
                changed["external_references"] = [r.to_dict() for r in references]
            if "identifier" in changed:
                self._check_rename_free(existing.id, identifier, where)
            cleared = self._clear_derived(K.PROPERTY, existing, changed)
            if changed:
                self._update(K.PROPERTY, existing.id, changed)
            counts.record("updated" if changed or cleared else "unchanged")
            ids[identifier] = existing.id
            current = {
                a.identifier: a
                for a in self._repo.list_attribute_definitions(
                    property_definition_id=existing.id, limit=None
                )
            }
            self._plan_type_attributes(spec, identifier, existing.id, current, edge_names, existing)
        return ids

    def _plan_type_attributes(
        self,
        spec: dict[str, Any],
        identifier: str,
        property_id: str,
        current: dict[str, AttributeDefinition],
        edge_names: list[str] | None,
        prop: PropertyDefinition | None,
    ) -> None:
        """A relationship type's edge attributes: v1's `attributes`, or v0's edge_properties."""
        if not self._v1:
            self._plan_edge_attributes(identifier, property_id, current, edge_names, prop)
            return
        self._edge_owner[property_id] = identifier
        self._plan_attributes(
            f"property:{identifier}",
            property_id,
            current,
            list(spec.get("attributes") or []),
            prop,
            owner_field="property_definition_id",
        )

    def _edge_values(self, property_identifier: str, name: str) -> list[Any]:
        """The values the bundle's relationships of a property give an edge attribute."""
        return [
            spec["attributes"][name]
            for spec in self._bundle.get("relationships") or []
            if spec.get("property") == property_identifier
            and isinstance(spec.get("attributes"), dict)
            and spec["attributes"].get(name) is not None
        ]

    def _edge_datatype(self, property_identifier: str, name: str) -> str | None:
        """
        The datatype the bundle's relationships' values of an edge attribute
        share (string when they're mixed); None when no relationship gives one.
        """
        values = self._edge_values(property_identifier, name)
        if not values:
            return None
        if all(isinstance(v, bool) for v in values):
            return "boolean"
        if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values):
            return "number"
        return "string"

    def _plan_edge_attributes(
        self,
        identifier: str,
        property_id: str,
        current: dict[str, AttributeDefinition],
        names: list[str] | None,
        prop: PropertyDefinition | None,
    ) -> None:
        """
        A v0 property's `constraints.edge_properties` as its edge attributes:
        a create for each new name, in listed order, a delete for one no longer
        listed. Not given, they're left alone. v0 has no datatype, so an edge
        attribute takes the type of the values the bundle's relationships give
        it (all numbers: number, all booleans: boolean, else string; a new one
        with no values is a string).
        """
        if names is None:
            return
        counts = self.plan.kind("attribute")
        for name, attribute in current.items():
            if name not in names and prop is not None:
                self._delete(
                    K.ATTRIBUTE,
                    attribute,
                    f"edge attribute {name!r} of {prop.title!r}",
                    "attribute",
                )
        for order, name in enumerate(names):
            if name in current:
                # v0 has no datatype: when the bundle's values don't fit the
                # current one (an integer or date that holds them is kept), take
                # the type they share, before any relationship using them applies.
                values = self._edge_values(identifier, name)
                datatype = self._edge_datatype(identifier, name)
                have = getattr(current[name].datatype, "value", current[name].datatype)
                if (
                    datatype is not None
                    and datatype != have
                    and any(edge_value_problem(current[name], v) for v in values)
                ):
                    self._early.append(
                        OperationDraft(
                            seq=0,
                            op=T.UPDATE,
                            kind=K.ATTRIBUTE,
                            target_id=current[name].id,
                            fields={"datatype": datatype},
                        )
                    )
                    counts.record("updated")
                continue
            self._create(
                K.ATTRIBUTE,
                _ref("attribute", f"property:{identifier}/{name}"),
                {
                    "property_definition_id": property_id,
                    "identifier": name,
                    "title": name,
                    "datatype": self._edge_datatype(identifier, name) or "string",
                    "sort_order": order,
                },
            )
            counts.record("created")

    # ---------------------------------------------------------- individuals

    def _plan_individuals(
        self,
        taxonomy_id: str | None,
        class_ids: dict[str, str],
        taxonomy_class_ids: set[str],
        specs: list[dict[str, Any]],
    ) -> dict[str, str]:
        counts = self.plan.kind("individual")
        existing_by_reference = self._owned_individuals(taxonomy_id)
        ids: dict[str, str] = {}
        for spec in specs:
            bundle_id = spec["id"]
            listed = _listed(spec, self._source, f"Individual {bundle_id!r}")
            wanted_classes = [
                self._class_id(class_ids, name, f"individual {bundle_id}")
                for name in spec["classes"]
            ]
            existing = existing_by_reference.get(bundle_id) or self._individual_by_uuid(
                bundle_id, taxonomy_class_ids
            )
            if existing is None:
                self._check_not_derived(wanted_classes, f"Individual {bundle_id!r}")
                ids[bundle_id] = self._create(
                    K.INDIVIDUAL,
                    _ref("individual", bundle_id),
                    {
                        "class_ids": wanted_classes,
                        "title": spec["title"],
                        "description": spec.get("description"),
                        "external_references": [
                            self._reference(bundle_id, spec.get("data")).to_dict(),
                            *(r.to_dict() for r in listed),
                        ],
                    },
                )
                counts.record("created")
                continue
            changed = _changed(
                {
                    "title": (existing.title, spec["title"]),
                    "description": (_text(existing.description), _text(spec.get("description"))),
                }
            )
            references = _with_listed(
                self._references(existing, bundle_id, spec.get("data")), listed
            )
            if existing.external_references != references:
                changed["external_references"] = [r.to_dict() for r in references]
            # Only this taxonomy's classes: a bundle cannot speak for the others.
            kept = [
                c for c in existing.class_ids if c not in taxonomy_class_ids or c in wanted_classes
            ]
            classes = kept + [c for c in wanted_classes if c not in kept]
            added = [c for c in classes if c not in existing.class_ids]
            self._check_not_derived(added, f"Individual {bundle_id!r}")
            if classes != list(existing.class_ids):
                changed["class_ids"] = classes
            if changed:
                self._update(K.INDIVIDUAL, existing.id, changed)
            counts.record("updated" if changed else "unchanged")
            ids[bundle_id] = existing.id
        return ids

    def _individual_by_uuid(
        self, bundle_id: str, taxonomy_class_ids: set[str]
    ) -> Individual | None:
        """An individual created in Context Studio, exported with its UUID as its id."""
        individual = self._repo.get_individual(bundle_id)
        if individual is None or not set(individual.class_ids) & taxonomy_class_ids:
            return None
        if self._dataset_id is not None and individual.dataset_id != self._dataset_id:
            return None
        return individual

    # -------------------------------------------------------- relationships

    def _plan_relationships(
        self,
        individual_ids: dict[str, str],
        property_ids: dict[str, str],
        specs: list[dict[str, Any]],
    ) -> None:
        counts = self.plan.kind("relationship")
        edge_properties = _edge_properties(self._bundle)
        for spec in specs:
            attributes = _relationship_attributes(spec, edge_properties)
            try:
                source_id = individual_ids[spec["source"]]
                target_id = individual_ids[spec["target"]]
                property_id = property_ids[spec["property"]]
            except KeyError as exc:
                raise BundleError(f"Relationship {spec} names unknown {exc}") from None
            self._bundle_triples.add((source_id, property_id, target_id))
            existing = []
            if not any(_is_ref(i) for i in (source_id, target_id, property_id)):
                existing = self._repo.list_relationships(
                    source_id=source_id, target_id=target_id, property_id=property_id, limit=None
                )
            if not existing:
                self._check_not_derived([property_id], f"Relationship {spec}")
                self._create(
                    K.RELATIONSHIP,
                    _ref("relationship", f"{spec['source']}/{spec['property']}/{spec['target']}"),
                    {
                        "source_id": source_id,
                        "target_id": target_id,
                        "property_definition_id": property_id,
                        "attributes": attributes or None,
                    },
                )
                counts.record("created")
            elif same_attributes(
                self._renamed_edge_values(property_id, existing[0].attributes),
                self._with_defaults(property_id, attributes),
            ):
                counts.record("unchanged")
            else:
                self._update(K.RELATIONSHIP, existing[0].id, {"attributes": attributes})
                counts.record("updated")

    def _with_defaults(self, property_id: str, attributes: dict[str, Any]) -> dict[str, Any]:
        """
        A relationship's attributes as storing them gives them: a missing required
        edge attribute takes its default (see edge_attribute_values).
        """
        values = dict(attributes)
        renames = self._edge_renames.get(property_id, {})
        for definition in self._repo.list_attribute_definitions(
            property_definition_id=property_id, limit=None
        ):
            name = renames.get(definition.identifier, definition.identifier)
            if definition.is_required and values.get(name) is None:
                default = edge_default(definition)
                if default is not None:
                    values[name] = default
        return values

    def _renamed_edge_values(self, property_id: str, values: dict[str, Any]) -> dict[str, Any]:
        """A relationship's attributes under the names the plan's renames give them."""
        renames = self._edge_renames.get(property_id, {})
        return {renames.get(name, name): value for name, value in values.items()}

    # -------------------------------------------------------------- deletes

    def _plan_deletes(
        self,
        taxonomy_id: str | None,
        taxonomy_classes: list[Class],
        class_ids: dict[str, str],
        property_ids: dict[str, str],
        individual_ids: dict[str, str],
    ) -> None:
        """
        Relationships first, then individuals, properties and classes (children
        first), so nothing is deleted while something planned to go still uses it.
        Attribute deletes were planned with their classes.
        """
        loaded = {*class_ids.values(), *property_ids.values(), *individual_ids.values()}
        owned_individuals = self._owned_individuals(taxonomy_id) if self._has_data else {}
        titles = {i.id: i.title for i in owned_individuals.values()}
        predicates = {prop_id: identifier for identifier, prop_id in property_ids.items()}
        for individual_id in titles:
            for rel in self._repo.list_relationships(source_id=individual_id, limit=None):
                # Both ends the source's: a link to an individual made in Context
                # Studio is not the bundle's to drop.
                if (
                    rel.target_id in titles
                    and rel.property_definition_id in predicates
                    and (rel.source_id, rel.property_definition_id, rel.target_id)
                    not in self._bundle_triples
                ):
                    self._delete(
                        K.RELATIONSHIP,
                        rel,
                        f"Relationship {titles[rel.source_id]!r}"
                        f" {predicates[rel.property_definition_id]}"
                        f" {titles[rel.target_id]!r}",
                        "relationship",
                    )
        stale_properties = [
            prop
            for prop in self._repo.list_property_definitions(limit=None)
            if self._owns(prop) and prop.id not in loaded
        ]
        # A relationship type can't be deleted while relationships use it.
        for prop in stale_properties:
            # Only the planned dataset's: other datasets' use of the type blocks its
            # delete for review instead (a schema-only bundle plans no data at all).
            using = (
                self._repo.list_relationships(
                    property_id=prop.id, limit=None, dataset_id=self._dataset_id
                )
                if self._has_data
                else []
            )
            for rel in using:
                self._delete(
                    K.RELATIONSHIP,
                    rel,
                    f"Relationship {rel.source_id} {prop.identifier} {rel.target_id}",
                    "relationship",
                )
        for individual in owned_individuals.values():
            if individual.id not in loaded:
                self._delete(
                    K.INDIVIDUAL, individual, _describe(individual, self._source), "individual"
                )
        for prop in stale_properties:
            self._delete(K.PROPERTY, prop, _describe(prop, self._source), "property")
        depth = _depths(taxonomy_classes)
        for cls in sorted(taxonomy_classes, key=lambda c: -depth[c.id]):
            if self._owns(cls) and cls.id not in loaded:
                self._delete(K.CLASS, cls, _describe(cls, self._source), "class")

    # -------------------------------------------------------------- helpers

    def _reference(self, identifier: str, metadata: dict[str, Any] | None) -> ExternalReference:
        return ExternalReference(
            source=self._source,
            identifier=identifier,
            metadata=MappingProxyType(dict(metadata)) if metadata else None,
        )

    def _clear_derived(self, kind: OperationKind, existing: Any, changed: dict[str, Any]) -> bool:
        """
        Move a change that clears an entity's derived flag out of its update and
        into an update applied before every create, so the plan's new members of
        that class or relationship type are created once it is no longer derived.
        Returns whether it did.
        """
        if changed.get("derived") is not False:
            return False
        del changed["derived"]
        self._early.append(
            OperationDraft(
                seq=0, op=T.UPDATE, kind=kind, target_id=existing.id, fields={"derived": False}
            )
        )
        return True

    def _check_not_derived(self, ids: Iterable[str], where: str) -> None:
        """
        Refuse a new individual of a derived class or relationship of a derived
        type: its client computes those (OntologyService refuses them too).
        """
        if any(i in self._derived_ids for i in ids):
            raise BundleError(
                f"{where} would be a new member of a derived class or relationship type;"
                " its client computes those, so a bundle can't carry new ones"
            )

    def _own_metadata(self, references: list[ExternalReference]) -> dict[str, Any]:
        """The metadata of this source's reference among these, if any."""
        own = next((r for r in references if r.source == self._source), None)
        return dict(own.metadata) if own and own.metadata else {}

    def _owns(self, entity: Any) -> bool:
        return any(ref.source == self._source for ref in entity.external_references)

    def _references(
        self,
        entity: Any,
        identifier: str,
        metadata: dict[str, Any] | None,
        keep_derived: bool = False,
    ) -> list[ExternalReference]:
        """
        The entity's references after the import.

        If the entity already has this source's reference, only that reference's
        metadata is set: its identifier may differ from the bundle key (the DR importer
        keys references by spec id) and is kept. Otherwise a reference is added only
        when the bundle carries metadata for the entity. A v1 bundle leaves a
        class's or property's legacy `derived` key (a copy of the first-class
        flag, #1465) out of `constraints`, so with keep_derived one the metadata
        already has is kept.
        """
        references = list(entity.external_references)
        for position, existing in enumerate(references):
            if existing.source == self._source:
                legacy = dict(existing.metadata or {})
                if (
                    keep_derived
                    and self._v1
                    and "derived" in legacy
                    and "derived" not in (metadata or {})
                ):
                    metadata = {**(metadata or {}), "derived": legacy["derived"]}
                wanted = self._reference(identifier, metadata)
                references[position] = replace(existing, metadata=wanted.metadata)
                return references
        wanted = self._reference(identifier, metadata)
        return [*references, wanted] if metadata else references

    def _taxonomy_classes(self, taxonomy_id: str | None) -> list[Class]:
        return _taxonomy_classes(self._repo, taxonomy_id) if taxonomy_id else []

    def _match_previous(self, spec: dict[str, Any], where: str, find: Any) -> Any:
        """
        The entity one of the entry's previous identifiers names (find: an
        identifier -> the entity of the entry's scope with it, or None).

        Raises:
            BundleError: If they name more than one entity, or another entry
                already claimed the one they name
        """
        found: dict[str, tuple[str, Any]] = {}
        for previous in _previous_identifiers(spec, where):
            entity = find(previous)
            if entity is not None:
                found.setdefault(entity.id, (previous, entity))
        if not found:
            return None
        if len(found) > 1:
            names = ", ".join(sorted(previous for previous, _ in found.values()))
            raise BundleError(
                f"{where}: its previous identifiers ({names}) name {len(found)} different"
                " entities; a rename names one"
            )
        previous, entity = next(iter(found.values()))
        if entity.id in self._claimed:
            raise BundleError(
                f"{where} and {self._claimed[entity.id]} both claim {previous!r} as a"
                " previous identifier"
            )
        self._claimed[entity.id] = where
        return entity

    def _check_rename_free(self, entity_id: str, identifier: str, where: str) -> None:
        """
        A class or relationship type renamed to `identifier`: no other entity of
        the namespace they share with taxonomies and schemes has it. Renames
        apply before deletes, so one that takes the name of an entity the
        bundle drops is refused here rather than failing when applied.

        Raises:
            BundleError: If another entity has it
        """
        holder = self._repo.get_by_identifier(identifier) or (
            self._repo.get_property_definition_by_identifier(identifier)
        )
        if holder is not None and holder.id != entity_id:
            raise BundleError(
                f"{where} is renamed to an identifier another entity has; rename or drop"
                " that one in an earlier import"
            )

    def _class_named(self, taxonomy_id: str, identifier: str) -> Class | None:
        """The taxonomy's class with this identifier, if any (none elsewhere counts)."""
        entity = self._repo.get_by_identifier(identifier)
        if isinstance(entity, Class) and entity.taxonomy_id == taxonomy_id:
            return entity
        return None

    def _property_named(
        self, identifier: str, taxonomy_class_ids: set[str]
    ) -> PropertyDefinition | None:
        """The relationship type with this identifier, if this source or taxonomy has it."""
        prop = self._repo.get_property_definition_by_identifier(identifier)
        if prop is not None and (self._owns(prop) or _within(prop, taxonomy_class_ids)):
            return prop
        return None

    def _follow_rename(
        self, references: list[ExternalReference], old: str | None, new: str
    ) -> list[ExternalReference]:
        """
        A renamed entity's references: the source's takes the new identifier when
        it had the old one (one keyed otherwise, as by a DR spec id, is kept).
        """
        if old is None or old == new:
            return references
        return [
            replace(r, identifier=new) if r.source == self._source and r.identifier == old else r
            for r in references
        ]

    def _owned_individuals(self, taxonomy_id: str | None) -> dict[str, Individual]:
        found: dict[str, Individual] = {}
        for cls in self._taxonomy_classes(taxonomy_id):
            for individual in self._repo.list_individuals(
                class_id=cls.id, limit=None, dataset_id=self._dataset_id
            ):
                for ref in individual.external_references:
                    if ref.source == self._source:
                        found[ref.identifier] = individual
        return found

    def _in_taxonomy(
        self, kind: type[_Keyed], taxonomy_id: str | None, identifier: str
    ) -> _Keyed | None:
        """The scheme or class with this identifier, refusing one owned elsewhere."""
        entity = self._repo.get_by_identifier(identifier)
        if entity is None:
            return None
        if not isinstance(entity, kind) or entity.taxonomy_id != taxonomy_id:
            raise BundleError(
                f"Identifier {identifier!r} already belongs to another taxonomy or kind;"
                " identifiers are unique across the workspace, so prefix the bundle's"
                " identifiers"
            )
        return entity

    @staticmethod
    def _class_ref(class_ids: dict[str, str], name: str | None, where: str) -> str | None:
        return None if name is None else _Planner._class_id(class_ids, name, where)

    @staticmethod
    def _class_id(class_ids: dict[str, str], name: str, where: str) -> str:
        if name not in class_ids:
            raise BundleError(f"{where} names unknown class {name!r}")
        return class_ids[name]


def _previous_identifiers(spec: dict[str, Any], where: str) -> list[str]:
    """
    An entry's `previous_identifiers` (none when absent), less its own identifier.

    Raises:
        BundleError: If it isn't a list of non-empty text
    """
    raw = spec.get("previous_identifiers")
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(i, str) and i for i in raw):
        raise BundleError(f"{where}: previous_identifiers must be a list of identifiers")
    return [i for i in dict.fromkeys(raw) if i != spec.get("identifier")]


def _check_previous(specs: list[dict[str, Any]], kind: str, find: Any) -> None:
    """
    No entry of one scope lists, as a previous identifier, another entry's
    identifier that the workspace has (find: an identifier -> the scope's
    entity with it, or None): that entity is the other entry's, so the rename
    would be ambiguous. A previous identifier the workspace no longer has may
    be another entry's (an old rename whose name was then reused).

    Raises:
        BundleError: If one does, or previous_identifiers is malformed
    """
    current = {spec.get("identifier") for spec in specs}
    for spec in specs:
        where = f"The {kind} {spec.get('identifier')!r}"
        for previous in _previous_identifiers(spec, where):
            if previous in current and find(previous) is not None:
                raise BundleError(
                    f"{where} lists {previous!r} as a previous identifier, but another"
                    f" {kind} in the bundle has that identifier"
                )


def _revision(bundle: dict[str, Any]) -> SourceRevision | None:
    """
    The source revision a bundle names (v3 `revision`), or None.

    Raises:
        BundleError: If it isn't an object of repo, commit and version (text,
            at least one)
    """
    raw = bundle.get("revision")
    if raw is None:
        return None
    if not isinstance(raw, dict) or set(raw) - {"repo", "commit", "version"}:
        raise BundleError(f"A bundle's revision is an object of repo, commit and version: {raw!r}")
    try:
        return SourceRevision(
            repo=raw.get("repo"), commit=raw.get("commit"), spec_version=raw.get("version")
        )
    except ValueError as exc:
        raise BundleError(f"revision: {exc}") from None


def _evidence_signals(spec: dict[str, Any], where: str) -> list[str]:
    try:
        return normalize_evidence_signals(spec["evidence_signals"])
    except ValueError as error:
        raise BundleError(f"{where}: {error}") from error


def _standard_reference(spec: dict[str, Any], where: str) -> str:
    value = spec["standard_reference"]
    if value is not None and not isinstance(value, str):
        raise BundleError(f"{where}: standard_reference must be text or null")
    return _text(value).strip()


def _distinguish_from(spec: dict[str, Any], where: str) -> list[dict[str, str]]:
    """A class's `distinguish_from` entries, [{"class": identifier, "when"}], checked."""
    entries = spec["distinguish_from"]
    if not isinstance(entries, list):
        raise BundleError(f"{where}: distinguish_from must be a list of {{class, when}}")
    checked: list[dict[str, str]] = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) - {"class", "when"}:
            raise BundleError(f"{where}: each distinguish_from entry is {{class, when}}")
        name, when = entry.get("class"), entry.get("when")
        if not isinstance(name, str) or not name.strip():
            raise BundleError(f"{where}: a distinguish_from entry needs a class")
        if not isinstance(when, str) or not when.strip():
            raise BundleError(f"{where}: the distinguish_from entry for {name!r} needs a when")
        if any(c["class"] == name.strip() for c in checked):
            raise BundleError(f"{where}: distinguish_from names {name!r} twice")
        checked.append({"class": name.strip(), "when": when.strip()})
    return checked


def _definition_fields(spec: dict[str, Any], where: str) -> dict[str, Any]:
    """
    The class operational definition a bundle class carries, other than
    distinguish_from (planned once every class has an id): `evidence_signals`
    and `standard_reference`, each only when the entry has the key.
    """
    fields: dict[str, Any] = {}
    if "evidence_signals" in spec:
        fields["evidence_signals"] = _evidence_signals(spec, where) or None
    if "standard_reference" in spec:
        fields["standard_reference"] = _standard_reference(spec, where) or None
    return fields


def _definition_changes(
    existing: Class, spec: dict[str, Any], where: str
) -> dict[str, tuple[Any, Any]]:
    """(have, want) pairs for the definition fields the entry has."""
    pairs: dict[str, tuple[Any, Any]] = {}
    if "evidence_signals" in spec:
        pairs["evidence_signals"] = (existing.evidence_signals, _evidence_signals(spec, where))
    if "standard_reference" in spec:
        pairs["standard_reference"] = (
            _text(existing.standard_reference),
            _standard_reference(spec, where),
        )
    return pairs


def _changed(pairs: dict[str, tuple[Any, Any]]) -> dict[str, Any]:
    """The fields whose (have, want) differ, with the wanted value ("" becomes None: clear it)."""
    return {
        name: want if want != "" else None for name, (have, want) in pairs.items() if have != want
    }


def _is_ref(value: str) -> bool:
    return value.startswith("$")


def _describe(entity: Any, source: str) -> str:
    reference = _source_reference(entity, source)
    key = reference.identifier if reference else entity.id
    return f"{type(entity).__name__} {entity.title!r} ({key})"


def _depths(classes: list[Class]) -> dict[str, int]:
    """Each class's depth in its hierarchy (a root is 0)."""
    parents = {cls.id: cls.parent_class_id for cls in classes}
    depths: dict[str, int] = {}
    for class_id in parents:
        depth, current, seen = 0, parents.get(class_id), {class_id}
        while current is not None and current in parents and current not in seen:
            seen.add(current)
            depth += 1
            current = parents[current]
        depths[class_id] = depth
    return depths


class BundleExporter:
    """
    Export one taxonomy as a v3 bundle, the inverse of `plan_bundle`.

    Planning the exported bundle against the same workspace plans nothing.
    Context Studio keeps no previous identifiers, so entries list none, and the
    bundle names no revision.
    Entries are sorted by key so that a bundle kept in a repository diffs cleanly.
    """

    def __init__(
        self,
        repository: OntologyRepository,
        mappings: "MappingBundleExporter | None" = None,
    ) -> None:
        """
        Args:
            repository: The workspace's ontology
            mappings: Builds the `mappings` section; without it the section is empty
        """
        self._repo = repository
        self._mappings = mappings

    def export(
        self,
        taxonomy_id: str,
        source: str | None = None,
        dataset_id: str | None = None,
        schema_only: bool = False,
    ) -> dict[str, Any]:
        """
        Export a taxonomy as a bundle dict: its schema with every individual, one
        dataset's, or none.

        Args:
            taxonomy_id: The taxonomy to export
            source: The bundle source; its ExternalReferences supply individuals'
                ids, properties' constraints and individuals' data. Defaults to the
                taxonomy's identifier.
            dataset_id: Export only this dataset's individuals and relationships,
                and name the dataset in the bundle's `dataset`
            schema_only: Export the schema alone: no `individuals` or
                `relationships` keys

        Raises:
            BundleError: If the taxonomy does not exist, or it, one of its schemes or
                one of its classes has no identifier, or the dataset is not one of
                the taxonomy's
        """
        taxonomy = self._repo.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise BundleError(f"No taxonomy {taxonomy_id!r}")
        schemes = self._repo.list_concept_schemes(taxonomy_id=taxonomy_id, limit=None)
        classes = _taxonomy_classes(self._repo, taxonomy_id)
        # An entity saved without an identifier reads back with a display-only
        # fallback that does not resolve; a load would then create a duplicate.
        keyed: list[Taxonomy | ConceptScheme | Class] = [taxonomy, *schemes, *classes]
        missing = [
            f"{type(e).__name__} {e.title!r}"
            for e in keyed
            if not e.identifier
            or getattr(self._repo.get_by_identifier(e.identifier), "id", None) != e.id
        ]
        if missing:
            raise BundleError(
                "Bundles key the taxonomy, schemes and classes by identifier; these have"
                f" no stored identifier: {', '.join(missing)}"
            )
        keys = {e.id: str(e.identifier) for e in keyed}
        source = source or keys[taxonomy.id]
        scheme_keys = {s.id: keys[s.id] for s in schemes}
        class_keys = {c.id: keys[c.id] for c in classes}
        properties = self._properties(source, class_keys)
        dataset = self._repo.get_dataset(dataset_id) if dataset_id is not None else None
        if dataset_id is not None and (dataset is None or dataset.taxonomy_id != taxonomy_id):
            raise BundleError(f"No dataset {dataset_id!r} in taxonomy {taxonomy.identifier!r}")
        individuals = [] if schema_only else self._individuals(classes, dataset_id)
        individual_keys = {i.id: _bundle_id(i, source) for i in individuals}
        bundle = {
            "format": BUNDLE_FORMAT,
            "version": BUNDLE_VERSION,
            "source": source,
            "taxonomy": {
                "identifier": taxonomy.identifier,
                "title": taxonomy.title,
                "description": taxonomy.description,
                "vision": taxonomy.vision,
            },
            "schemes": sorted(
                (
                    {"identifier": s.identifier, "title": s.title, "description": s.description}
                    for s in schemes
                ),
                key=lambda s: s["identifier"] or "",
            ),
            "predicates": [_predicate(p, source) for p in self._repo.list_predicates(taxonomy_id)],
            "classes": sorted(
                (self._class(c, source, scheme_keys, class_keys) for c in classes),
                key=lambda c: c["identifier"],
            ),
            "properties": sorted(
                (
                    _property(
                        p,
                        source,
                        class_keys,
                        self._repo.list_attribute_definitions(
                            property_definition_id=p.id, limit=None
                        ),
                    )
                    for p in properties
                ),
                key=lambda p: p["identifier"],
            ),
            "individuals": sorted(
                (_individual(i, source, individual_keys[i.id], class_keys) for i in individuals),
                key=lambda i: i["id"],
            ),
            "relationships": self._relationships(
                individual_keys, {p.id: p.identifier for p in properties}
            ),
            "mappings": self._mappings.section(taxonomy_id) if self._mappings else [],
        }
        if schema_only:
            del bundle["individuals"], bundle["relationships"]
        elif dataset is not None:
            bundle["dataset"] = {"identifier": dataset.identifier, "title": dataset.title}
        return bundle

    def _class(
        self, cls: Class, source: str, scheme_keys: dict[str, str], class_keys: dict[str, str]
    ) -> dict[str, Any]:
        spec: dict[str, Any] = {
            "identifier": cls.identifier,
            "scheme": scheme_keys[cls.concept_scheme_id],
            "title": cls.title,
            "description": cls.description,
            "derived": cls.derived,
            "constraints": _constraints(cls, source),
        }
        if cls.parent_class_id:
            spec["parent"] = class_keys[cls.parent_class_id]
        if cls.standard_reference:
            spec["standard_reference"] = cls.standard_reference
        if cls.evidence_signals:
            spec["evidence_signals"] = list(cls.evidence_signals)
        distinguish = [
            {"class": class_keys[e["class_id"]], "when": e["when"]}
            for e in cls.distinguish_from
            if e["class_id"] in class_keys
        ]
        if distinguish:
            spec["distinguish_from"] = distinguish
        _add_other_references(spec, cls, source)
        attributes = _attribute_order(
            self._repo.list_attribute_definitions(class_id=cls.id, limit=None)
        )
        if attributes:
            spec["attributes"] = [_attribute(a, source) for a in attributes]
        return spec

    def _properties(self, source: str, class_keys: dict[str, str]) -> list[PropertyDefinition]:
        """Properties this source loaded or that touch the taxonomy, if both ends fit."""
        return [
            prop
            for prop in self._repo.list_property_definitions(limit=None)
            if (
                any(r.source == source for r in prop.external_references)
                or prop.domain_class_id in class_keys
                or prop.range_class_id in class_keys
            )
            and all(
                end is None or end in class_keys
                for end in (prop.domain_class_id, prop.range_class_id)
            )
        ]

    def _individuals(self, classes: list[Class], dataset_id: str | None = None) -> list[Individual]:
        found: dict[str, Individual] = {}
        for cls in classes:
            for individual in self._repo.list_individuals(
                class_id=cls.id, limit=None, dataset_id=dataset_id
            ):
                found[individual.id] = individual
        return list(found.values())

    def _relationships(
        self, individual_keys: dict[str, str], property_keys: dict[str, str]
    ) -> list[dict[str, Any]]:
        by_triple = {
            (
                individual_keys[rel.source_id],
                property_keys[rel.property_definition_id],
                individual_keys[rel.target_id],
            ): rel.attributes
            for individual_id in individual_keys
            for rel in self._repo.list_relationships(source_id=individual_id, limit=None)
            if rel.target_id in individual_keys and rel.property_definition_id in property_keys
        }
        relationships: list[dict[str, Any]] = []
        for (source, prop, target), attributes in sorted(by_triple.items()):
            spec: dict[str, Any] = {"source": source, "property": prop, "target": target}
            if attributes:
                spec["attributes"] = dict(sorted(attributes.items()))
            relationships.append(spec)
        return relationships


def _edge_properties(bundle: dict[str, Any]) -> dict[str, list[str]]:
    """
    Per bundle property identifier, the attribute names its relationships may
    carry: v1's `attributes`, v0's `constraints.edge_properties`.
    """
    if bundle.get("version", 0) >= 1:
        return {
            prop["identifier"]: [a["identifier"] for a in prop.get("attributes") or []]
            for prop in bundle.get("properties", [])
        }
    return {
        prop["identifier"]: (prop.get("constraints") or {}).get("edge_properties") or []
        for prop in bundle.get("properties", [])
    }


def _relationship_attributes(
    spec: dict[str, Any], edge_properties: dict[str, list[str]]
) -> dict[str, Any]:
    """
    A bundle relationship's attributes, checked against its property's edge_properties.

    Raises:
        BundleError: For keys other than source, property, target and attributes,
            attributes that are not an object of JSON scalars, or names the
            property's constraints.edge_properties does not list
    """
    extra = set(spec) - _RELATIONSHIP_KEYS
    if extra:
        raise BundleError(
            f"Relationship {spec} has unknown keys {sorted(extra)}; edge values go in 'attributes'"
        )
    attributes = spec.get("attributes") or {}
    try:
        validate_relationship_attributes(attributes)
    except ValueError as exc:
        raise BundleError(f"Relationship {spec}: {exc}") from None
    allowed = edge_properties.get(str(spec.get("property")), [])
    unknown = sorted(set(attributes) - set(allowed))
    if unknown:
        listed = ", ".join(allowed) if allowed else "none"
        raise BundleError(
            f"Relationship {spec} carries attributes {unknown} that property"
            f" {spec.get('property')!r} does not list in its attributes"
            f" (allowed: {listed})"
        )
    return dict(attributes)


def _within(prop: PropertyDefinition, class_ids: set[str] | dict[str, str]) -> bool:
    """Whether a property has an end and every end it has is one of these classes."""
    ends = [end for end in (prop.domain_class_id, prop.range_class_id) if end is not None]
    return bool(ends) and all(end in class_ids for end in ends)


def _source_reference(entity: Any, source: str) -> ExternalReference | None:
    return next((r for r in entity.external_references if r.source == source), None)


def _bundle_id(individual: Individual, source: str) -> str:
    """The source's identifier for an individual, or its UUID if it was made here."""
    reference = _source_reference(individual, source)
    return reference.identifier if reference else individual.id


def _metadata(entity: Any, source: str) -> dict[str, Any]:
    reference = _source_reference(entity, source)
    return dict(reference.metadata) if reference and reference.metadata else {}


def _attribute(attribute: AttributeDefinition, source: str) -> dict[str, Any]:
    spec: dict[str, Any] = {
        "identifier": attribute.identifier,
        "title": attribute.title,
        "datatype": str(getattr(attribute.datatype, "value", attribute.datatype)),
        "description": attribute.description,
    }
    if attribute.is_required:
        spec["required"] = True
    if attribute.allowed_values:
        spec["allowed_values"] = list(attribute.allowed_values)
    if attribute.default_value is not None:
        # Typed JSON (a number, true or false) where the stored text reads as one.
        spec["default"] = edge_default(attribute)
    schema = _metadata(attribute, source).get("schema")
    if schema:
        spec["schema"] = schema
    return spec


def _default_text(spec: dict[str, Any], where: str) -> str | None:
    """
    A bundle attribute's `default` as Context Studio stores it: text, a number
    or boolean as its JSON spelling (true, 5, 1.5).

    Raises:
        BundleError: If the default is a list or object
    """
    default = spec.get("default")
    if default is None or isinstance(default, str):
        return default
    if isinstance(default, (bool, int, float)):
        return json.dumps(default)
    raise BundleError(f"Attribute {where!r}: default must be text, a number or true/false")


def _predicate(predicate: Predicate, source: str) -> dict[str, Any]:
    spec = {
        "identifier": predicate.identifier,
        "title": predicate.title,
        "description": predicate.description,
        "inverse": predicate.inverse,
        **{name: getattr(predicate, name) for name in PREDICATE_CHARACTERISTICS},
    }
    return _add_other_references(spec, predicate, source)


def _predicate_characteristics(spec: dict[str, Any], where: str) -> dict[str, Any]:
    """
    The inverse and OWL characteristics a predicate entry gives (v3): only the
    keys it carries, so an entry without them (v0 to v2) leaves them as they are.

    Raises:
        BundleError: If the inverse isn't a predicate verb or null, or a
            characteristic isn't true or false
    """
    found: dict[str, Any] = {}
    if "inverse" in spec:
        inverse = spec["inverse"]
        if inverse is not None:
            try:
                inverse = validate_predicate_identifier(inverse if isinstance(inverse, str) else "")
            except ValueError as exc:
                raise BundleError(f"{where}: inverse {spec['inverse']!r} is not a verb") from exc
        found["inverse"] = inverse
    for name in PREDICATE_CHARACTERISTICS:
        if name in spec:
            if not isinstance(spec[name], bool):
                raise BundleError(f"{where}: {name} must be true or false, not {spec[name]!r}")
            found[name] = spec[name]
    return found


def _constraints(entity: Any, source: str) -> dict[str, Any]:
    """
    A class's or property's v1 constraints: the source's reference metadata, less
    the legacy `derived` copy (the flag is the entity's `derived`).
    """
    constraints = _metadata(entity, source)
    constraints.pop("derived", None)
    return constraints


def _property(
    prop: PropertyDefinition,
    source: str,
    class_keys: dict[str, str],
    edge_attributes: list[AttributeDefinition],
) -> dict[str, Any]:
    spec: dict[str, Any] = {
        "identifier": prop.identifier,
        "title": prop.title,
        "description": prop.description,
        "predicate": prop.canonical_predicate,
        "domain": class_keys.get(prop.domain_class_id) if prop.domain_class_id else None,
        "range": class_keys.get(prop.range_class_id) if prop.range_class_id else None,
        "derived": prop.derived,
        "cardinality": {
            "min_per_source": prop.min_per_source,
            "max_per_source": prop.max_per_source,
            "max_per_target": prop.max_per_target,
        },
        "hierarchy": prop.hierarchy,
        "symmetric": prop.symmetric,
        "constraints": _constraints(prop, source),
    }
    if edge_attributes:
        spec["attributes"] = [_attribute(a, source) for a in _attribute_order(edge_attributes)]
    return _add_other_references(spec, prop, source)


def _individual(
    individual: Individual, source: str, bundle_id: str, class_keys: dict[str, str]
) -> dict[str, Any]:
    spec = {
        "id": bundle_id,
        "classes": [class_keys[c] for c in individual.class_ids if c in class_keys],
        "title": individual.title,
        "description": individual.description,
        "data": _metadata(individual, source),
    }
    return _add_other_references(spec, individual, source)


def _add_other_references(spec: dict[str, Any], entity: Any, source: str) -> dict[str, Any]:
    """Add the entity's references of other sources than the bundle's, if any, sorted."""
    others = sorted(
        (
            {key: value for key, value in r.to_dict().items() if value is not None}
            for r in entity.external_references
            if r.source != source
        ),
        key=lambda r: (r["source"], r["identifier"]),
    )
    if others:
        spec["external_references"] = others
    return spec


def _listed(spec: dict[str, Any], source: str, where: str) -> list[ExternalReference]:
    """
    A bundle entry's `external_references` (none when absent).

    Raises:
        BundleError: If it isn't a list of objects with a source and identifier
            (text) and object metadata, or lists the bundle's own source
    """
    raw = spec.get("external_references")
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise BundleError(f"{where}: external_references must be a list")
    listed = []
    for item in raw:
        if not _is_reference(item):
            raise BundleError(
                f"{where}: each external reference needs a source and an identifier (text),"
                f" and its metadata must be an object: {item!r}"
            )
        if item["source"] == source:
            raise BundleError(
                f"{where} lists a {source!r} external reference; the bundle's own source"
                " is the entity's key and its constraints or data"
            )
        listed.append(ExternalReference.from_dict(item))
    return listed


def _derived(
    spec: dict[str, Any], metadata: dict[str, Any] | None, existing: Any, where: str
) -> bool:
    """
    A bundle class's or property's derived flag: its `derived` key, else the
    `derived` its source metadata carries (House's earlier convention), else
    what the entity has (False for a new one).

    Raises:
        BundleError: If `derived` is given and isn't true or false
    """
    if "derived" in spec:
        if not isinstance(spec["derived"], bool):
            raise BundleError(f"{where}: derived must be true or false")
        return spec["derived"]
    if metadata and "derived" in metadata:
        return bool(metadata["derived"])
    return bool(existing.derived) if existing is not None else False


def _is_reference(item: Any) -> bool:
    """A bundle external reference: text source and identifier, text uri and object metadata."""
    return (
        isinstance(item, dict)
        and all(isinstance(item.get(k), str) and item[k] for k in ("source", "identifier"))
        and isinstance(item.get("uri", ""), (str, type(None)))
        and isinstance(item.get("metadata", {}), (dict, type(None)))
    )


def _with_listed(
    references: list[ExternalReference], listed: list[ExternalReference]
) -> list[ExternalReference]:
    """
    The references with each listed one added, or replacing the one with the same
    source and identifier in place; none is removed.
    """
    result = list(references)
    for reference in listed:
        key = (reference.source, reference.identifier)
        position = next((i for i, r in enumerate(result) if (r.source, r.identifier) == key), None)
        if position is None:
            result.append(reference)
        else:
            result[position] = reference
    return result


def _taxonomy_classes(repo: OntologyRepository, taxonomy_id: str) -> list[Class]:
    return [
        cls
        for scheme in repo.list_concept_schemes(taxonomy_id=taxonomy_id, limit=None)
        for cls in repo.list_classes(concept_scheme_id=scheme.id, limit=None)
    ]


def _attribute_order(attributes: Iterable[AttributeDefinition]) -> list[AttributeDefinition]:
    return sorted(attributes, key=lambda a: (a.sort_order, a.title))


def _sort_orders(
    current: dict[str, AttributeDefinition], specs: list[dict[str, Any]]
) -> dict[str, int]:
    """
    The sort_order each bundle attribute should have: its position in the bundle.

    Attributes authored in Context Studio may all sit at sort_order 0, ordered by
    title. When the bundle lists them in the order they already sort in, their
    sort_order is kept, unless they tie and a title changes: the tie would then
    break differently on the next load, so positions (all distinct) are written.
    """
    positions = {spec["identifier"]: position for position, spec in enumerate(specs)}
    order = sorted(current, key=lambda key: (current[key].sort_order, current[key].title))
    if order != list(positions):
        return positions
    tied = len({a.sort_order for a in current.values()}) < len(current)
    retitled = any(current[spec["identifier"]].title != spec["title"] for spec in specs)
    if tied and retitled:
        return positions
    return {identifier: attribute.sort_order for identifier, attribute in current.items()}


def stale_entities(entities: Iterable[Any], source: str, loaded_ids: set[str]) -> list[str]:
    """
    Describe entities that carry `source`'s reference but were not loaded this time.

    Shared with the DR spec importer, which reports spec entities a newer spec
    version dropped.
    """
    stale = []
    for entity in entities:
        refs = [r for r in entity.external_references if r.source == source]
        if refs and entity.id not in loaded_ids:
            kind = type(entity).__name__
            stale.append(f"{kind} {entity.title!r} ({refs[0].identifier})")
    return sorted(stale)


def _parents_first(specs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Order class specs so every parent comes before its children."""
    by_identifier = {spec["identifier"]: spec for spec in specs}
    ordered: list[dict[str, Any]] = []
    placed: set[str] = set()

    def place(spec: dict[str, Any], trail: tuple[str, ...]) -> None:
        identifier = spec["identifier"]
        if identifier in placed:
            return
        if identifier in trail:
            raise BundleError(f"Class hierarchy has a cycle: {' -> '.join((*trail, identifier))}")
        parent = spec.get("parent")
        if parent and parent in by_identifier:
            place(by_identifier[parent], (*trail, identifier))
        placed.add(identifier)
        ordered.append(spec)

    for spec in specs:
        place(spec, ())
    return ordered
