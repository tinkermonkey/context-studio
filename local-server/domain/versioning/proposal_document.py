"""
The proposal document (`context-studio-proposal`, version 1): a change proposal's
operations by identifier, used to submit a proposal and to export one with its
decisions (#1894).

A client that keeps its own copy of a taxonomy (Documentation Robotics keeps
its spec) writes the changes it wants as a proposal document, Context Studio
proposes them for review, and once a person has decided them the client reads
the same document back, each operation now carrying its decision. Nothing in
it is an internal id: the taxonomy, each operation's target, and every entity a
field points at are named by identifier, in the bundle's vocabulary
(`domain.interchange.bundle`), so a client resolves them in the taxonomy's own
bundle.

    {
      "format": "context-studio-proposal", "version": 1,
      "taxonomy": "<taxonomy identifier>",
      "title": "...", "rationale": "<markdown>", "source_detail": "...",
      "base_revision": {"repo", "commit", "spec_version"} | null,
      "operations": [
        {"seq": 1, "op": "create" | "update" | "move" | "delete",
         "kind": "scheme" | "class" | "attribute" | "property" | "predicate"
                 | "mapping" | "mapping_rule",
         "target": "<name>",                # update, move, delete
         "fields": {...},                   # create, update, move
         "replacement": "<name>",           # a class, property or predicate delete
         "scope": "editorial" | "additive" | "breaking",
         "rationale", "notes", "evidence": [...], "probability",
         "decision": {...}}                 # export only
      ]
    }

Names. `property` is a relationship type, as the bundle's `properties` are.
Schemes, classes, relationship types, predicates and mappings are named by
their identifier in the taxonomy. An attribute is `<owner>.<attribute>`, its
owner a class or a relationship type (the attribute's own identifier is what
follows the last dot). A mapping rule is `<mapping>/<rule identifier>`, or
`<mapping>/<kind>#<n>` for one without an identifier: the nth rule of that kind
(1 first), as it stood when the document was written.

Fields are the bundle's: a class's `scheme` and `parent` (identifiers); a
relationship type's `predicate`, `domain`, `range` (class identifiers) and
`cardinality` ({min_per_source, max_per_source, max_per_target}; an update
gives only the keys it changes), `hierarchy`, `symmetric`, `derived`; an
attribute's `class` or `property` (its owner, on a create), `datatype`,
`required`, `allowed_values` and `default` (text, or a number or true/false);
a mapping's `target` (the target taxonomy's identifier) and `settings`; a
mapping rule's `mapping`, `kind`, `params`, `position` (0 first among its
kind's rules), `curation`. On every kind `identifier`, `title`, `description`
and the rest of what an operation on it may set (`color`,
`external_references`, a class's `distinguish_from` (a list of
{"class": <class identifier>, "when": when to use that class instead}; export
writes "class": null for a class deleted since) /
`evidence_signals` / `standard_reference`, an attribute's `sort_order`, a relationship type's
`is_relevant`). A relationship type is the taxonomy's when one of its ends
is one of the taxonomy's classes, or it has no ends. A rule's params and a
mapping's settings name entities as the bundle's mappings do: a source-side
name as above, a target-side one behind the target taxonomy's identifier
(`c4:person`). A scheme belongs to the document's taxonomy. A move changes a
class's `scheme`, `parent` or both, or a mapping rule's `position`.

A field may name an entity created earlier in the same document; Context
Studio links the two. A delete's `replacement` names the class, relationship
type or predicate that replaces the deleted one, in the workspace or created
earlier in the document. An operation's `target` must already be in the
workspace: to change what a create makes, put it in the create's fields. The
one exception is a class's `distinguish_from`, so two new classes can name
each other: create the first, create the second naming the first, then update
the first, its `target` the first's identifier, with only `distinguish_from`.

`base_revision` is the revision of the client's source the changes were drafted
against; without one, the proposal records the revision the taxonomy was last
imported at, and the export gives that.

`scope` is the proposer's claim of how much the change can break; Context
Studio computes its own. Export adds the proposal's `proposal_id`, `status`,
`source`, `created_at` and `landed` ({revision, landed_at} once the client
landed it), each operation's `scope` (now the computed one) and its
`decision`:

    {"status": "pending" | "applied" | "rejected" | "failed" | "withdrawn",
     "reason", "reason_code",           # a rejection's note and code
     "edits": {...} | null,             # the fields a reviewer applied instead
     "result": "<name>",                # what an applied create made
     "resolution": {"strategy": "move" | "delete", "replacement"},
     "decided_at", "decided_by"}

`edits` is in the same vocabulary as `fields`: an edited relationship-type
delete applied as an update, so its edits are that update's fields. An
operation of a kind the document doesn't carry (an individual, a relationship,
the taxonomy), or one that names something no identifier names (such as an
entity deleted since by another proposal), is listed in `skipped` with the
reason instead. An attribute's `default` is exported as the text Context Studio
stores (`5` as `"5"`).

Import reads only what a proposer submits: export's additions other than
`scope` are ignored, so a document exported and imported again proposes the
same changes afresh, claiming the scope Context Studio computed.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

from domain.mapping.ports import MappingRepository
from domain.mapping.rules import check_params, check_settings
from domain.mapping.value_objects import EntityKind, RuleReference, Side
from domain.ontology.entities import Taxonomy
from domain.ontology.ports import OntologyRepository
from domain.ontology.value_objects import SourceRevision
from domain.versioning.gold import ProposalDecision
from domain.versioning.proposal_service import OPERATION_FIELDS, ProposalService
from domain.versioning.proposals import (
    MOVE_FIELDS,
    ChangeProposal,
    OperationDraft,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposalSource,
    ProposedOperation,
)

PROPOSAL_DOCUMENT_FORMAT = "context-studio-proposal"
PROPOSAL_DOCUMENT_VERSION = 1

K = OperationKind

# The kinds a proposal document carries.
DOCUMENT_KINDS = (
    K.SCHEME,
    K.CLASS,
    K.ATTRIBUTE,
    K.PROPERTY,
    K.PREDICATE,
    K.MAPPING,
    K.MAPPING_RULE,
)
_MAPPING_KINDS = (K.MAPPING, K.MAPPING_RULE)

# A relationship type's cardinality, nested in the document as the bundle nests it
CARDINALITY = "cardinality"
CARDINALITY_FIELDS = ("min_per_source", "max_per_source", "max_per_target")
# A field that names the operation's taxonomy (a scheme's), implied by the document
_TAXONOMY_FIELD = "taxonomy_id"
# The fields that name entities inside them: a rule's params, a mapping's settings,
# a class's distinguish_from entries
_PARAMS, _SETTINGS = "params", "settings"
_DISTINGUISH_FROM = "distinguish_from"
# The kind of entity a rule reference names, as an operation kind
_REFERENCE_KINDS = {
    EntityKind.CLASS: K.CLASS,
    EntityKind.PREDICATE: K.PREDICATE,
    EntityKind.PROPERTY: K.PROPERTY,
    EntityKind.ATTRIBUTE: K.ATTRIBUTE,
}


@dataclass(frozen=True)
class _Renamed:
    """An operation field the document calls by another name, and what it names."""

    name: str
    names: OperationKind | None = None


# Operation fields the document calls by the bundle's name; `names` is the kind
# of entity an id field points at, which the document names by identifier.
_RENAMED: dict[OperationKind, dict[str, _Renamed]] = {
    K.SCHEME: {},
    K.CLASS: {
        "concept_scheme_id": _Renamed("scheme", K.SCHEME),
        "parent_class_id": _Renamed("parent", K.CLASS),
    },
    K.PROPERTY: {
        "canonical_predicate": _Renamed("predicate"),
        "domain_class_id": _Renamed("domain", K.CLASS),
        "range_class_id": _Renamed("range", K.CLASS),
    },
    K.ATTRIBUTE: {
        "class_id": _Renamed("class", K.CLASS),
        "property_definition_id": _Renamed("property", K.PROPERTY),
        "is_required": _Renamed("required"),
        "default_value": _Renamed("default"),
    },
    K.PREDICATE: {},
    K.MAPPING: {"target_taxonomy_id": _Renamed("target", K.TAXONOMY)},
    K.MAPPING_RULE: {"mapping_id": _Renamed("mapping", K.MAPPING)},
}
# Operation field names a document field stands for, per kind
_FROM_DOCUMENT = {
    kind: {renamed.name: name for name, renamed in fields.items()}
    for kind, fields in _RENAMED.items()
}

# What export adds to an operation; import ignores it
_EXPORT_ONLY_KEYS = frozenset({"decision"})
_OPERATION_KEYS = frozenset(
    {
        "seq",
        "op",
        "kind",
        "target",
        "fields",
        "replacement",
        "scope",
        "rationale",
        "notes",
        "evidence",
        "probability",
    }
)


class ProposalDocumentError(ValueError):
    """The document can't be proposed; `problems` lists each one, by seq."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("; ".join(problems))


def check_document_header(document: Any) -> None:
    """
    Check a document's format, version and lists.

    Raises:
        ProposalDocumentError: If it is not a version 1 proposal document
    """
    if not isinstance(document, dict):
        raise ProposalDocumentError(["the document is not a JSON object"])
    problems = []
    if document.get("format") != PROPOSAL_DOCUMENT_FORMAT:
        problems.append(
            f"format is {document.get('format')!r}, expected {PROPOSAL_DOCUMENT_FORMAT!r}"
        )
    if document.get("version") != PROPOSAL_DOCUMENT_VERSION:
        problems.append(
            f"version is {document.get('version')!r}; this Context Studio reads version"
            f" {PROPOSAL_DOCUMENT_VERSION}"
        )
    if not isinstance(document.get("taxonomy"), str) or not document["taxonomy"]:
        problems.append("taxonomy must be the taxonomy's identifier")
    if not isinstance(document.get("operations"), list):
        problems.append("operations is not a list")
    if problems:
        raise ProposalDocumentError(problems)


def find_taxonomy(repo: OntologyRepository, identifier: str) -> Taxonomy | None:
    """The taxonomy a document names, by identifier (or id)."""
    found = repo.get_by_identifier(identifier)
    if isinstance(found, Taxonomy):
        return found
    return repo.get_taxonomy(identifier)


def rule_name(mapping: str, kind: str, position: int, identifier: str | None) -> str:
    """A mapping rule's name: by its identifier, else by its kind and place among them."""
    return f"{mapping}/{identifier}" if identifier else f"{mapping}/{kind}#{position + 1}"


class _Names:
    """
    Identifier <-> id for one taxonomy's schemes, classes, relationship types,
    predicates, attributes, mappings and their rules. A relationship type is the
    taxonomy's when one of its ends is one of its classes, as the bundle exports it.
    """

    def __init__(
        self,
        repo: OntologyRepository,
        taxonomy: Taxonomy,
        mappings: MappingRepository | None = None,
    ) -> None:
        self._repo = repo
        self._mappings = mappings
        self.taxonomy = taxonomy
        schemes = repo.list_concept_schemes(taxonomy_id=taxonomy.id, limit=None)
        classes = [
            cls
            for scheme in schemes
            for cls in repo.list_classes(concept_scheme_id=scheme.id, limit=None)
        ]
        class_ids = {cls.id for cls in classes}
        properties = [
            prop
            for prop in repo.list_property_definitions(limit=None)
            if prop.domain_class_id in class_ids
            or prop.range_class_id in class_ids
            or (prop.domain_class_id is None and prop.range_class_id is None)
        ]
        entities: dict[OperationKind, list[Any]] = {
            K.SCHEME: schemes,
            K.CLASS: classes,
            K.PROPERTY: properties,
            K.PREDICATE: repo.list_predicates(taxonomy.id),
            K.MAPPING: mappings.list_mappings(taxonomy.id) if mappings else [],
        }
        self._ids: dict[OperationKind, dict[str, str]] = {
            kind: {str(e.identifier): e.id for e in found if e.identifier}
            for kind, found in entities.items()
        }
        self._names: dict[str, str] = {
            e.id: str(e.identifier) for found in entities.values() for e in found if e.identifier
        }
        self._attributes: dict[str, dict[str, str]] = {}

    def id_of(self, kind: OperationKind, name: str) -> str | None:
        """The id of the entity of this kind with this name, if the taxonomy has one."""
        if kind is K.ATTRIBUTE:
            owner, _, identifier = name.rpartition(".")
            found = [
                attribute_id
                for k in (K.CLASS, K.PROPERTY)
                if (owner_id := self.id_of(k, owner)) is not None
                and (attribute_id := self._owned_attributes(owner_id).get(identifier))
            ]
            return found[0] if len(found) == 1 else None
        if kind is K.MAPPING_RULE:
            mapping, _, rest = name.partition("/")
            mapping_id = self._ids[K.MAPPING].get(mapping)
            if mapping_id is None or self._mappings is None:
                return None
            return next(
                (
                    rule.id
                    for rule in self._mappings.list_rules(mapping_id)
                    if rest in (rule.identifier, f"{rule.kind.value}#{rule.position + 1}")
                ),
                None,
            )
        return self._ids.get(kind, {}).get(name)

    def _owned_attributes(self, owner_id: str) -> dict[str, str]:
        if owner_id not in self._attributes:
            on_class = owner_id in self._ids[K.CLASS].values()
            found = self._repo.list_attribute_definitions(
                class_id=owner_id if on_class else None,
                property_definition_id=None if on_class else owner_id,
                limit=None,
            )
            self._attributes[owner_id] = {a.identifier: a.id for a in found if a.identifier}
        return self._attributes[owner_id]

    def name_of(self, kind: OperationKind, entity_id: str) -> str | None:
        """The name of an entity of the workspace, by id; None when it has none."""
        if kind is K.ATTRIBUTE:
            attribute = self._repo.get_attribute_definition(entity_id)
            if attribute is None:
                return None
            owner = attribute.class_id or attribute.property_definition_id
            owner_name = self._names.get(owner or "") or self._entity_name(owner)
            return f"{owner_name}.{attribute.identifier}" if owner_name else None
        if kind is K.MAPPING_RULE:
            rule = self._mappings.get_rule(entity_id) if self._mappings else None
            mapping = self._names.get(rule.mapping_id) if rule else None
            if rule is None or mapping is None:
                return None
            return rule_name(mapping, rule.kind.value, rule.position, rule.identifier)
        if kind is K.TAXONOMY:
            taxonomy = self._repo.get_taxonomy(entity_id)
            return taxonomy.identifier if taxonomy else None
        return self._names.get(entity_id) or self._entity_name(entity_id, kind)

    def _entity_name(self, entity_id: str | None, kind: OperationKind | None = None) -> str | None:
        """An entity outside the taxonomy's index (another taxonomy's class, say), by id."""
        if not entity_id:
            return None
        lookups: dict[OperationKind, Callable[[str], Any]] = {
            K.SCHEME: self._repo.get_concept_scheme,
            K.CLASS: self._repo.get_class,
            K.PROPERTY: self._repo.get_property_definition,
            K.PREDICATE: self._repo.get_predicate,
        }
        if self._mappings is not None:
            lookups[K.MAPPING] = self._mappings.get_mapping
        for k, lookup in lookups.items():
            if kind is not None and k is not kind:
                continue
            found = lookup(entity_id)
            if found is not None and found.identifier:
                return str(found.identifier)
        return None


class _Targets:
    """Names in mappings' target taxonomies, one index per taxonomy, built when first needed."""

    def __init__(self, repo: OntologyRepository) -> None:
        self._repo = repo
        self._names: dict[str, _Names] = {}

    def names(self, taxonomy_id: str) -> _Names:
        if taxonomy_id not in self._names:
            taxonomy = self._repo.get_taxonomy(taxonomy_id)
            if taxonomy is None:
                raise ValueError(f"the mapping's target taxonomy {taxonomy_id} is gone")
            self._names[taxonomy_id] = _Names(self._repo, taxonomy)
        return self._names[taxonomy_id]


# ==================== Import ====================


@dataclass
class _Reader:
    """A document's operations as drafts, every name resolved to an id or a "$ref"."""

    names: _Names
    targets: _Targets
    mappings: MappingRepository | None
    # (kind, name) of what an earlier create in the document makes -> "$<ref>"
    planned: dict[tuple[OperationKind, str], str] = field(default_factory=dict)
    # A mapping create's "$<ref>" -> its target taxonomy's id
    planned_targets: dict[str, str] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)

    @property
    def taxonomy(self) -> Taxonomy:
        return self.names.taxonomy

    def drafts(self, items: list[Any]) -> list[OperationDraft]:
        drafts = []
        for index, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                self.problems.append(f"operation {index}: not an object")
        ordered = sorted(
            (item for item in items if isinstance(item, dict)),
            key=lambda item: item["seq"] if isinstance(item.get("seq"), int) else 0,
        )
        for item in ordered:
            label = f"seq {item.get('seq')} ({item.get('op')} {item.get('kind')})"
            try:
                drafts.append(self._draft(item))
            except (ValueError, TypeError, KeyError) as exc:
                self.problems.append(f"{label}: {exc}")
        return drafts

    def _draft(self, item: dict[str, Any]) -> OperationDraft:
        unknown = sorted(set(item) - _OPERATION_KEYS - _EXPORT_ONLY_KEYS)
        if unknown:
            raise ValueError(f"unknown keys {unknown}")
        op = OperationType(item.get("op"))
        kind = OperationKind(item.get("kind"))
        if kind not in DOCUMENT_KINDS:
            raise ValueError(
                f"kind {kind.value!r} is not carried by a proposal document; it carries"
                f" {', '.join(k.value for k in DOCUMENT_KINDS)}"
            )
        if kind in _MAPPING_KINDS and self.mappings is None:
            raise ValueError("this server has no mappings to change")
        fields = item.get("fields") or {}
        if not isinstance(fields, dict):
            raise ValueError("fields is not an object")
        target = item.get("target")
        target_id = None
        if op is OperationType.CREATE:
            if target is not None:
                raise ValueError("a create has no target; its identifier is in fields")
        else:
            if not isinstance(target, str) or not target:
                raise ValueError(f"an {op.value} needs a target, the {kind.value}'s name")
            target_id = self.names.id_of(kind, target)
            planned = self.planned.get((kind, target)) if target_id is None else None
            if planned is not None and op is OperationType.UPDATE and kind is K.CLASS:
                # A class the document creates, updated for its distinguish_from (#1989)
                target_id = planned
            elif planned is not None:
                raise ValueError(
                    f"{target!r} is created earlier in the document; an {op.value} targets"
                    " what is already in the workspace, so put the change in the create"
                    " (only a class's distinguish_from may be updated this way)"
                )
            if target_id is None:
                raise ValueError(f"no {kind.value} {target!r} in {self.taxonomy.identifier!r}")
        resolved = self._fields(kind, op, fields, target_id)
        ref = self._plan(kind, fields, resolved) if op is OperationType.CREATE else None
        replacement = item.get("replacement")
        if replacement is not None:
            replacement = self._reference(kind, replacement, "replacement")
        return OperationDraft(
            seq=item.get("seq"),  # type: ignore[arg-type]  # ProposalService checks it
            op=op,
            kind=kind,
            target_id=target_id,
            ref=ref,
            fields=resolved,
            rationale=item.get("rationale"),
            notes=item.get("notes"),
            evidence=item.get("evidence") or [],
            probability=item.get("probability"),
            claimed_scope=item.get("scope"),
            replacement=replacement,
        )

    def _fields(
        self,
        kind: OperationKind,
        op: OperationType,
        fields: dict[str, Any],
        target_id: str | None,
    ) -> dict[str, Any]:
        """The document's fields as the operation's, names resolved to ids or refs."""
        allowed = OPERATION_FIELDS[kind]
        if op is OperationType.CREATE:
            settable = allowed.create
        elif op is OperationType.MOVE:
            settable = MOVE_FIELDS.get(kind, frozenset())
        else:
            settable = allowed.update
        resolved: dict[str, Any] = {}
        for name, value in fields.items():
            if kind is K.PROPERTY and name == CARDINALITY:
                if not isinstance(value, dict) or not set(value) <= set(CARDINALITY_FIELDS):
                    raise ValueError(
                        f"cardinality must be an object of {', '.join(CARDINALITY_FIELDS)}"
                    )
                for key, cardinality in value.items():
                    if key not in settable:
                        raise ValueError(f"unknown field {CARDINALITY}.{key}")
                    resolved[key] = cardinality
                continue
            internal = _FROM_DOCUMENT[kind].get(name, name)
            if (
                (internal == name and name in _RENAMED[kind])
                or internal == _TAXONOMY_FIELD
                or (kind is K.PROPERTY and name in CARDINALITY_FIELDS)
                or internal not in settable
            ):
                raise ValueError(f"unknown field {name!r}")
            renamed = _RENAMED[kind].get(internal)
            if renamed is not None and renamed.names is not None and value is not None:
                value = self._reference(renamed.names, value, name)
            if internal == "default_value":
                value = _default_text(value)
            if kind is K.CLASS and internal == _DISTINGUISH_FROM and value is not None:
                value = self._distinguish_from(value)
            resolved[internal] = value
        if kind is K.SCHEME and op is OperationType.CREATE:
            resolved[_TAXONOMY_FIELD] = self.taxonomy.id
        if kind in _MAPPING_KINDS and (_PARAMS in resolved or _SETTINGS in resolved):
            self._resolve_rule_names(kind, resolved, target_id)
        return resolved

    def _distinguish_from(self, entries: Any) -> list[dict[str, Any]]:
        """A class's distinguish_from, each entry's class named by identifier resolved."""
        if not isinstance(entries, list) or not all(
            isinstance(entry, dict) and set(entry) <= {"class", "when"} for entry in entries
        ):
            raise ValueError('distinguish_from must be a list of {"class", "when"}')
        return [
            {
                "class_id": self._reference(K.CLASS, entry.get("class"), _DISTINGUISH_FROM),
                "when": entry.get("when"),
            }
            for entry in entries
        ]

    def _resolve_rule_names(
        self, kind: OperationKind, resolved: dict[str, Any], target_id: str | None
    ) -> None:
        """A rule's params or a mapping's settings, their names resolved to ids or refs."""
        assert self.mappings is not None
        if kind is K.MAPPING:
            if target_id is not None:
                mapping = self.mappings.get_mapping(target_id)
                target_taxonomy = mapping.target_taxonomy_id if mapping else None
            else:
                target_taxonomy = resolved.get("target_taxonomy_id")
            settings = check_settings(
                resolved[_SETTINGS], resolve_reference=self._name_resolver(target_taxonomy)
            )[0]
            resolved[_SETTINGS] = settings
            return
        rule = self.mappings.get_rule(target_id) if target_id else None
        mapping_id = rule.mapping_id if rule else resolved.get("mapping_id")
        rule_kind = rule.kind if rule else resolved.get("kind")
        if isinstance(mapping_id, str) and mapping_id.startswith("$"):
            target_taxonomy = self.planned_targets.get(mapping_id)
        else:
            mapping = self.mappings.get_mapping(mapping_id) if mapping_id else None
            target_taxonomy = mapping.target_taxonomy_id if mapping else None
        resolved[_PARAMS] = check_params(
            _kind_text(rule_kind),
            resolved[_PARAMS],
            resolve_reference=self._name_resolver(target_taxonomy),
        )[0]

    def _name_resolver(self, target_taxonomy: str | None) -> Callable[[RuleReference], str]:
        """Resolves a rule's names: source side in the document's taxonomy, target in the
        mapping's."""

        def resolve(ref: RuleReference) -> str:
            kind = _REFERENCE_KINDS[ref.kind]
            if ref.side is Side.SOURCE:
                return self._reference(kind, ref.entity_id, ref.role)
            if target_taxonomy is None:
                raise ValueError(f"{ref.role}: the mapping's target taxonomy is unknown")
            names = self.targets.names(target_taxonomy)
            prefix = f"{names.taxonomy.identifier}:"
            found = (
                names.id_of(kind, ref.entity_id[len(prefix) :])
                if ref.entity_id.startswith(prefix)
                else None
            )
            if found is None:
                raise ValueError(
                    f"{ref.role} {ref.entity_id!r} is no {kind.value} of the target taxonomy,"
                    f" named {prefix}<identifier>"
                )
            return found

        return resolve

    def _reference(self, kind: OperationKind, name: Any, field_name: str) -> str:
        """A named entity: an earlier create's "$ref", else the workspace's id."""
        if not isinstance(name, str) or not name:
            raise ValueError(f"{field_name} must name a {kind.value}")
        if kind is K.TAXONOMY:
            taxonomy = find_taxonomy(self.names._repo, name)
            if taxonomy is None:
                raise ValueError(f"{field_name} {name!r} is no taxonomy")
            return taxonomy.id
        found = self.planned.get((kind, name)) or self.names.id_of(kind, name)
        if found is None:
            raise ValueError(
                f"{field_name} {name!r} is no {kind.value} in {self.taxonomy.identifier!r} or"
                " created earlier in the document"
            )
        return found

    def _plan(
        self, kind: OperationKind, fields: dict[str, Any], resolved: dict[str, Any]
    ) -> str | None:
        """Register a create's name so later operations can name it; its ref."""
        identifier = fields.get("identifier")
        if kind is K.MAPPING_RULE:
            mapping = fields.get("mapping")
            if not identifier or not isinstance(mapping, str):
                return None  # only a rule with an identifier can be named before it exists
            name = f"{mapping}/{identifier}"
        elif not isinstance(identifier, str) or not identifier:
            return None  # ProposalService reports a missing identifier where it is required
        elif kind is K.ATTRIBUTE:
            owner = fields.get("class") or fields.get("property")
            name = f"{owner}.{identifier}"
        else:
            name = identifier
        ref = f"{kind.value}:{name}"
        self.planned[(kind, name)] = f"${ref}"
        if kind is K.MAPPING and isinstance(resolved.get("target_taxonomy_id"), str):
            self.planned_targets[f"${ref}"] = resolved["target_taxonomy_id"]
        return ref


def _kind_text(kind: Any) -> str:
    """A rule kind as text, from a RuleKind or a document's string; check_params checks it."""
    return str(getattr(kind, "value", kind))


def _default_text(value: Any) -> Any:
    """An attribute default as Context Studio stores it: text, a number or boolean as JSON."""
    if isinstance(value, (bool, int, float)):
        return json.dumps(value)
    return value


def read_document(
    document: Any,
    repo: OntologyRepository,
    mappings: MappingRepository | None = None,
) -> tuple[Taxonomy, list[OperationDraft], SourceRevision | None]:
    """
    A document's taxonomy, its operations as drafts and its base revision.

    Args:
        mappings: Reads the taxonomy's mappings and rules; without it a mapping
            operation is a problem

    Raises:
        ProposalDocumentError: Listing every problem: the header, an unknown
            taxonomy, and each operation whose kind, fields or names don't hold
    """
    check_document_header(document)
    taxonomy = find_taxonomy(repo, document["taxonomy"])
    if taxonomy is None:
        raise ProposalDocumentError([f"no taxonomy {document['taxonomy']!r}"])
    reader = _Reader(_Names(repo, taxonomy, mappings), _Targets(repo), mappings)
    drafts = reader.drafts(document["operations"])
    revision = None
    if document.get("base_revision") is not None:
        try:
            revision = SourceRevision.from_dict(document["base_revision"])
        except ValueError as exc:
            reader.problems.append(f"base_revision: {exc}")
    if reader.problems:
        raise ProposalDocumentError(reader.problems)
    return taxonomy, drafts, revision


def import_document(
    document: Any,
    proposal_service: ProposalService,
    repo: OntologyRepository,
    source: ProposalSource,
    dry_run: bool = False,
    mappings: MappingRepository | None = None,
) -> ChangeProposal:
    """
    Propose a document's operations as one change proposal on its taxonomy.

    Args:
        source: Recorded on the proposal
        dry_run: Validate only; the proposal comes back unstored
        mappings: Reads the taxonomy's mappings, for mapping operations

    Raises:
        ProposalDocumentError: If the document is malformed or names what isn't there
        ProposalValidationError: If ProposalService finds the operations invalid
    """
    taxonomy, drafts, revision = read_document(document, repo, mappings)
    title = document.get("title")
    return proposal_service.propose(
        taxonomy_id=taxonomy.id,
        title=title if isinstance(title, str) and title else "Proposal document",
        operations=drafts,
        source=source,
        rationale=document.get("rationale"),
        source_detail=document.get("source_detail"),
        dry_run=dry_run,
        source_revision=revision,
    )


# ==================== Export ====================


class _Writer:
    """A proposal's operations in the document's vocabulary."""

    def __init__(
        self,
        names: _Names,
        targets: _Targets,
        mappings: MappingRepository | None,
        proposal: ChangeProposal,
    ) -> None:
        self.names = names
        self.targets = targets
        self.mappings = mappings
        # ids of entities the proposal deleted -> their names, from the deletes' snapshots
        self._deleted: dict[str, str] = {}
        # "$ref" -> the name of what that create made
        self._refs: dict[str, str] = {}
        # A mapping's id or "$ref" -> its target taxonomy's id, for one the
        # proposal creates or deletes
        self._mapping_targets: dict[str, str] = {}
        # Owners first, so an attribute or rule deleted with its owner is named
        owned_last = (K.ATTRIBUTE, K.MAPPING_RULE)
        for operation in sorted(proposal.operations, key=lambda o: (o.kind in owned_last, o.seq)):
            if operation.kind not in DOCUMENT_KINDS:
                continue
            if operation.op is OperationType.DELETE and operation.target_id:
                if operation.kind is K.MAPPING and operation.base.get("target_taxonomy_id"):
                    self._mapping_targets[operation.target_id] = operation.base[
                        "target_taxonomy_id"
                    ]
                try:
                    self._deleted[operation.target_id] = self._snapshot_name(
                        operation.kind, operation.base
                    )
                except ValueError:
                    pass
            if operation.op is OperationType.CREATE and operation.ref:
                fields = {**operation.fields, **(operation.applied_fields or {})}
                if operation.kind is K.MAPPING and fields.get("target_taxonomy_id"):
                    self._mapping_targets[f"${operation.ref}"] = fields["target_taxonomy_id"]
                try:
                    self._refs[f"${operation.ref}"] = self._snapshot_name(operation.kind, fields)
                except ValueError:
                    pass

    def _snapshot_name(self, kind: OperationKind, snapshot: Mapping[str, Any]) -> str:
        """The name of an entity from its fields (a create's, or a delete's snapshot)."""
        identifier = snapshot.get("identifier")
        if kind is K.MAPPING_RULE:
            mapping = self._name(K.MAPPING, str(snapshot.get("mapping_id")))
            return rule_name(
                mapping, str(snapshot.get("kind")), int(snapshot.get("position") or 0), identifier
            )
        if not identifier:
            raise ValueError(f"the {kind.value} has no identifier to name it by")
        if kind is not K.ATTRIBUTE:
            return str(identifier)
        owner = snapshot.get("class_id") or snapshot.get("property_definition_id")
        owner_kind = K.CLASS if snapshot.get("class_id") else K.PROPERTY
        return f"{self._name(owner_kind, str(owner))}.{identifier}"

    def _name(self, kind: OperationKind, value: str) -> str:
        """The name of an entity named by id or "$ref"."""
        if value.startswith("$"):
            found = self._refs.get(value)
        else:
            found = self._deleted.get(value) or self.names.name_of(kind, value)
        if found is None:
            raise ValueError(f"{kind.value} {value} has no identifier to name it by")
        return found

    def operation(
        self, operation: ProposedOperation, decision: ProposalDecision | None
    ) -> dict[str, Any]:
        """
        One operation as the document carries it, with its decision.

        Raises:
            ValueError: If something it names can't be named
        """
        entry: dict[str, Any] = {
            "seq": operation.seq,
            "op": operation.op.value,
            "kind": operation.kind.value,
        }
        if operation.op is not OperationType.CREATE:
            entry["target"] = self._target(operation)
        if operation.fields:
            entry["fields"] = self.fields(operation, operation.fields)
        if operation.proposed_replacement_id:
            entry["replacement"] = self._name(operation.kind, operation.proposed_replacement_id)
        entry["scope"] = operation.scope.value
        for key in ("rationale", "notes", "probability"):
            if getattr(operation, key) is not None:
                entry[key] = getattr(operation, key)
        if operation.evidence:
            entry["evidence"] = list(operation.evidence)
        entry["decision"] = self._decision(operation, decision)
        return entry

    def _target(self, operation: ProposedOperation) -> str:
        """
        The target's name when proposed: before an identifier or position the
        operation changed, and from its snapshot once deleted.
        """
        assert operation.target_id is not None
        if operation.target_id in self._deleted:
            return self._deleted[operation.target_id]
        if operation.kind is K.MAPPING_RULE:
            rule = self.mappings.get_rule(operation.target_id) if self.mappings else None
            if rule is None:
                raise ValueError(f"mapping rule {operation.target_id} is gone")
            current = {
                "mapping_id": rule.mapping_id,
                "kind": rule.kind.value,
                "position": rule.position,
                "identifier": rule.identifier,
            }
            return self._snapshot_name(K.MAPPING_RULE, {**current, **operation.base})
        old = operation.base.get("identifier")
        if old and operation.kind is not K.ATTRIBUTE:
            return str(old)
        name = self._name(operation.kind, operation.target_id)
        new = operation.fields.get("identifier")
        if old and new and name.endswith(f".{new}"):
            # A renamed attribute: its owner's name with the identifier it had
            return f"{name[: -len(new)]}{old}"
        return name

    def fields(self, operation: ProposedOperation, fields: Mapping[str, Any]) -> dict[str, Any]:
        """An operation's fields (or a reviewer's edits of them) in the document's vocabulary."""
        kind = operation.kind
        written: dict[str, Any] = {}
        cardinality: dict[str, Any] = {}
        for name, value in fields.items():
            if name == _TAXONOMY_FIELD and kind is K.SCHEME:
                continue
            if kind is K.PROPERTY and name in CARDINALITY_FIELDS:
                cardinality[name] = value
                continue
            if kind in _MAPPING_KINDS and name in (_PARAMS, _SETTINGS) and value is not None:
                value = self._rule_names(operation, fields, name, value)
            if kind is K.CLASS and name == _DISTINGUISH_FROM and isinstance(value, list):
                value = [self._distinguish_entry(entry) for entry in value]
            renamed = _RENAMED[kind].get(name)
            if renamed is None:
                written[name] = value
                continue
            if renamed.names is not None and isinstance(value, str):
                value = self._name(renamed.names, value)
            written[renamed.name] = value
        if cardinality:
            written[CARDINALITY] = cardinality
        return written

    def _distinguish_entry(self, entry: Mapping[str, Any]) -> dict[str, Any]:
        """
        A distinguish_from entry by identifier. A class deleted since has no name:
        its entry is kept with class null, so the operation still exports.
        """
        try:
            name: str | None = self._name(K.CLASS, str(entry.get("class_id")))
        except ValueError:
            name = None
        return {"class": name, "when": entry.get("when")}

    def _rule_names(
        self, operation: ProposedOperation, fields: Mapping[str, Any], name: str, value: Any
    ) -> Any:
        """A rule's params or a mapping's settings, their ids named."""
        if operation.kind is K.MAPPING:
            mapping_id = operation.target_id
            target = fields.get("target_taxonomy_id") or self._mapping_target(mapping_id)
            return check_settings(value, resolve_reference=self._namer(target))[0]
        rule = (
            self.mappings.get_rule(operation.target_id)
            if self.mappings and operation.target_id
            else None
        )
        base = operation.base
        mapping_id = fields.get("mapping_id") or (rule.mapping_id if rule else None)
        mapping_id = mapping_id or base.get("mapping_id")
        rule_kind = fields.get("kind") or (rule.kind if rule else base.get("kind"))
        target = self._mapping_target(mapping_id)
        return check_params(_kind_text(rule_kind), value, resolve_reference=self._namer(target))[0]

    def _mapping_target(self, mapping_id: str | None) -> str | None:
        if not mapping_id:
            return None
        if mapping_id in self._mapping_targets:
            return self._mapping_targets[mapping_id]
        mapping = self.mappings.get_mapping(mapping_id) if self.mappings else None
        return mapping.target_taxonomy_id if mapping else None

    def _namer(self, target_taxonomy: str | None) -> Callable[[RuleReference], str]:
        def name(ref: RuleReference) -> str:
            kind = _REFERENCE_KINDS[ref.kind]
            if ref.side is Side.SOURCE:
                return self._name(kind, ref.entity_id)
            if target_taxonomy is None:
                raise ValueError(f"{ref.role}: the mapping's target taxonomy is unknown")
            names = self.targets.names(target_taxonomy)
            found = names.name_of(kind, ref.entity_id)
            if found is None:
                raise ValueError(f"{ref.role}: {kind.value} {ref.entity_id} has no identifier")
            return f"{names.taxonomy.identifier}:{found}"

        return name

    def _decision(
        self, operation: ProposedOperation, decision: ProposalDecision | None
    ) -> dict[str, Any]:
        written: dict[str, Any] = {
            "status": operation.status.value,
            "reason": operation.reason,
            "reason_code": operation.reason_code.value if operation.reason_code else None,
            "edits": (
                self.fields(operation, operation.applied_fields)
                if operation.applied_fields is not None
                and operation.status is OperationStatus.APPLIED
                else None
            ),
        }
        if (
            operation.status is OperationStatus.APPLIED
            and operation.op is OperationType.CREATE
            and operation.result_entity_id
        ):
            # The name it was made with, which outlasts the entity if it is deleted since
            made = self._refs.get(f"${operation.ref}") if operation.ref else None
            written["result"] = made or self._name(operation.kind, operation.result_entity_id)
        if operation.status is OperationStatus.APPLIED and operation.resolution is not None:
            resolution = operation.resolution
            written["resolution"] = {
                "strategy": resolution.strategy.value,
                "replacement": (
                    self._name(K.PROPERTY, resolution.replacement_property_id)
                    if resolution.replacement_property_id
                    else None
                ),
            }
        written["decided_at"] = decision.decided_at.isoformat() if decision else None
        written["decided_by"] = decision.decided_by if decision else None
        return written


def export_document(
    proposal: ChangeProposal,
    repo: OntologyRepository,
    decisions: Mapping[str, ProposalDecision] | None = None,
    mappings: MappingRepository | None = None,
) -> dict[str, Any]:
    """
    A proposal as a proposal document, each operation with its decision.

    Args:
        decisions: The operations' recorded decisions, by operation id (for
            decided_at and decided_by)
        mappings: Reads mappings and rules, to name them; without it mapping
            operations are skipped

    Raises:
        ProposalDocumentError: If the proposal's taxonomy is gone or has no identifier
    """
    taxonomy = repo.get_taxonomy(proposal.taxonomy_id)
    if taxonomy is None or not taxonomy.identifier:
        raise ProposalDocumentError(
            [f"taxonomy {proposal.taxonomy_id} is gone or has no identifier to name it by"]
        )
    writer = _Writer(_Names(repo, taxonomy, mappings), _Targets(repo), mappings, proposal)
    operations: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for operation in sorted(proposal.operations, key=lambda o: o.seq):
        where = {"seq": operation.seq, "op": operation.op.value, "kind": operation.kind.value}
        if operation.kind not in DOCUMENT_KINDS:
            reason = f"a proposal document doesn't carry {operation.kind.value}s"
        elif operation.kind in _MAPPING_KINDS and mappings is None:
            reason = "this server reads no mappings"
        else:
            try:
                operations.append(writer.operation(operation, (decisions or {}).get(operation.id)))
                continue
            except ValueError as exc:
                reason = str(exc)
        skipped.append({**where, "reason": reason})
    revision = proposal.source_revision
    landed = proposal.landed
    return {
        "format": PROPOSAL_DOCUMENT_FORMAT,
        "version": PROPOSAL_DOCUMENT_VERSION,
        "taxonomy": taxonomy.identifier,
        "title": proposal.title,
        "rationale": proposal.rationale,
        "source_detail": proposal.source_detail,
        "base_revision": revision.to_dict() if revision else None,
        "proposal_id": proposal.id,
        "status": proposal.status.value,
        "source": proposal.source.value,
        "created_at": proposal.created_at.isoformat(),
        "landed": (
            {"revision": landed.revision.to_dict(), "landed_at": landed.landed_at.isoformat()}
            if landed
            else None
        ),
        "operations": operations,
        "skipped": skipped,
    }
