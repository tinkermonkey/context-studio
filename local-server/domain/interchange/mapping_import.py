"""
Plan a bundle's `mappings` section (v2) as proposal operations of kinds
`mapping` and `mapping_rule` on the bundle's taxonomy (#1756).

The inverse of `domain.interchange.mapping_export`: a name in a rule is an
entity's identifier, behind the target taxonomy's identifier on the target side
(`c4:person`). Source names resolve in the bundle's own taxonomy, including what
the same plan creates (a "$ref"); target names resolve in the target taxonomy,
which must already be in the workspace. A name that resolves to nothing refuses
the bundle, with every such name listed against its mapping and rule: a rule is
never dropped.

Matching on a re-import. A mapping is matched on its identifier, a rule on its
identifier when it has one (and the stored rule is of the same kind), else on its
kind and params; what is the same plans nothing, so a bundle that matches the
workspace plans no operation. A stored rule of a bundled mapping that the bundle
no longer lists is planned as a delete (breaking, as other deletes are); a
bundled rule's place among the rules of its kind is a move when it differs. A
stored mapping the bundle doesn't list is left alone, as a predicate is: a bundle
doesn't retire a mapping. A mapping's target taxonomy can't change: that is a new
mapping.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

from domain.interchange.errors import BundleError
from domain.mapping.entities import Mapping, MappingRule
from domain.mapping.ports import MappingRepository
from domain.mapping.rules import check_params, check_settings
from domain.mapping.value_objects import Curation, EntityKind, RuleKind, RuleReference, Side
from domain.ontology.entities import Class, Taxonomy
from domain.ontology.ports import OntologyRepository
from domain.ontology.value_objects import validate_identifier
from domain.versioning.proposals import OperationDraft, OperationKind, OperationType

K, T = OperationKind, OperationType


@dataclass
class SourceNames:
    """
    What the bundle's own plan resolves the source taxonomy's names to.

    Attributes:
        taxonomy_id: The bundle's taxonomy, or None when the import would create it
        classes: Each bundled class's identifier to its id, or "$ref" when planned as a create
        properties: The same for relationship types
        predicates: The same for the taxonomy's predicates the bundle lists
        created: The refs (without "$") of every create the plan makes, for the
            attributes it adds ("attribute:<owner>/<identifier>")
    """

    taxonomy_id: str | None
    classes: dict[str, str]
    properties: dict[str, str]
    predicates: dict[str, str]
    created: set[str]


@dataclass
class MappingOperations:
    """
    The operations a bundle's mappings plan, by when they apply: `early` before
    the plan's creates (a stale rule leaves before what it names can go),
    `creates` after the entities they name exist (a mapping, its rules and the
    moves among a mapping's rules, in the order they apply), `updates` after.
    """

    early: list[OperationDraft] = field(default_factory=list)
    creates: list[OperationDraft] = field(default_factory=list)
    updates: list[OperationDraft] = field(default_factory=list)


@dataclass
class _BundledRule:
    kind: RuleKind
    label: str
    params: dict[str, Any]
    identifier: str | None
    description: str | None
    curation: dict[str, Any]


def _same(a: Any, b: Any) -> bool:
    """Whether two JSON values are equal and of the same types throughout (True is not 1)."""
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


class MappingImporter:
    """Plans the mappings a bundle carries against the mappings the workspace holds."""

    def __init__(
        self,
        ontology: OntologyRepository,
        mappings: MappingRepository,
        taxonomy_identifier: str,
        names: SourceNames,
        record: Callable[[str, str], None],
        deleted: Callable[[str], None],
    ) -> None:
        """
        Args:
            ontology: Reads the entities the names resolve to
            mappings: Reads the stored mappings and rules
            taxonomy_identifier: The bundle's taxonomy
            names: What the plan's source names resolve to
            record: Counts an outcome ("created", "updated", "unchanged", "deleted")
                for a kind of entity ("mapping" or "mapping_rule")
            deleted: Describes a delete the plan makes
        """
        self._ontology = ontology
        self._mappings = mappings
        self._taxonomy_identifier = taxonomy_identifier
        self._names = names
        self._record = record
        self._deleted = deleted
        self._problems: list[str] = []

    # ----------------------------------------------------------------- plan

    def plan(self, specs: list[dict[str, Any]]) -> MappingOperations:
        """
        The operations that make the workspace's mappings match the bundle's.

        Raises:
            BundleError: if a mapping is malformed, its target taxonomy is not in
                the workspace, or a name in a rule resolves to nothing
        """
        if not isinstance(specs, list) or not all(isinstance(s, dict) for s in specs):
            raise BundleError("mappings must be a list of mappings")
        targets = self._targets(specs)
        out = MappingOperations()
        seen: set[str] = set()
        for spec in specs:
            identifier = self._identifier(spec)
            if identifier in seen:
                raise BundleError(f"The bundle lists mapping {identifier!r} twice")
            seen.add(identifier)
            self._plan_mapping(identifier, spec, targets[str(spec["target"])], out)
        if self._problems:
            raise BundleError(
                "The bundle's mappings name entities that do not resolve:\n  "
                + "\n  ".join(self._problems)
            )
        return out

    def _identifier(self, spec: dict[str, Any]) -> str:
        try:
            identifier = validate_identifier(spec.get("identifier"))  # type: ignore[arg-type]
        except ValueError as exc:
            raise BundleError(f"A mapping's identifier is not valid: {exc}") from exc
        if not spec.get("title") or not str(spec["title"]).strip():
            raise BundleError(f"Mapping {identifier!r} needs a title")
        return identifier

    def _targets(self, specs: list[dict[str, Any]]) -> dict[str, Taxonomy]:
        """Each named target taxonomy; refuses the bundle when one is not in the workspace."""
        found: dict[str, Taxonomy] = {}
        missing: list[str] = []
        for spec in specs:
            name = spec.get("target")
            if not isinstance(name, str) or not name:
                raise BundleError(f"Mapping {spec.get('identifier')!r} needs a target taxonomy")
            if name in found or name in missing:
                continue
            taxonomy = self._ontology.get_by_identifier(name)
            if isinstance(taxonomy, Taxonomy):
                found[name] = taxonomy
            else:
                missing.append(name)
        if missing:
            raise BundleError(
                "The bundle's mappings map onto taxonomy "
                + ", ".join(repr(name) for name in missing)
                + (" which is" if len(missing) == 1 else " which are")
                + " not in the workspace; import the target taxonomy's bundle first"
            )
        for name in found:
            if name == self._taxonomy_identifier:
                raise BundleError(
                    f"A mapping can't map taxonomy {name!r} onto itself: its source and target"
                    " taxonomies must differ"
                )
        return found

    def _plan_mapping(
        self, identifier: str, spec: dict[str, Any], target: Taxonomy, out: MappingOperations
    ) -> None:
        resolver = _Resolver(self, identifier, target)
        try:
            settings = check_settings(
                spec.get("settings") or {}, resolve_reference=resolver.resolve_in("settings")
            )[0]
        except ValueError as exc:
            self._problems.append(f"mapping {identifier!r}: {exc}")
            settings = {}
        rules = self._bundled_rules(identifier, spec.get("rules") or [], resolver)
        existing = self._stored(identifier)
        if existing is not None and existing.target_taxonomy_id != target.id:
            raise BundleError(
                f"Mapping {identifier!r} is stored onto another taxonomy than {target.identifier!r};"
                " a mapping's target taxonomy can't change, so name the new mapping differently"
            )
        title, description = str(spec["title"]), spec.get("description") or None
        if existing is None:
            ref = f"mapping:{identifier}"
            out.creates.append(
                OperationDraft(
                    seq=0,
                    op=T.CREATE,
                    kind=K.MAPPING,
                    ref=ref,
                    fields={
                        name: value
                        for name, value in {
                            "identifier": identifier,
                            "title": title,
                            "description": description,
                            "target_taxonomy_id": target.id,
                            "settings": settings or None,
                        }.items()
                        if value is not None
                    },
                )
            )
            self._record("mapping", "created")
            self._create_rules(f"${ref}", rules, out)
            return
        changed = {
            name: want if want != "" else None
            for name, (have, want) in {
                "title": (existing.title, title),
                "description": (existing.description or "", description or ""),
            }.items()
            if have != want
        }
        if not _same(existing.settings, settings):
            changed["settings"] = settings
        if changed:
            out.updates.append(
                OperationDraft(
                    seq=0, op=T.UPDATE, kind=K.MAPPING, target_id=existing.id, fields=changed
                )
            )
        rule_changes = self._plan_rules(existing, rules, out)
        self._record("mapping", "updated" if changed or rule_changes else "unchanged")

    def _stored(self, identifier: str) -> Mapping | None:
        taxonomy_id = self._names.taxonomy_id
        if taxonomy_id is None:
            return None
        return next(
            (
                m
                for m in self._mappings.list_mappings(taxonomy_id)
                if m.source_taxonomy_id == taxonomy_id and m.identifier == identifier
            ),
            None,
        )

    # ---------------------------------------------------------------- rules

    def _bundled_rules(self, mapping: str, specs: Any, resolver: "_Resolver") -> list[_BundledRule]:
        """The bundle's rules with their names resolved, in the order the bundle gives them."""
        if not isinstance(specs, list):
            raise BundleError(f"Mapping {mapping!r}: rules must be a list")
        rules: list[_BundledRule] = []
        counts: dict[str, int] = {}
        identifiers: set[str] = set()
        for spec in specs:
            if not isinstance(spec, dict):
                raise BundleError(f"Mapping {mapping!r}: a rule must be an object")
            kind_name = str(spec.get("kind"))
            counts[kind_name] = counts.get(kind_name, 0) + 1
            identifier = spec.get("identifier") or None
            label = (
                f"{kind_name} rule {identifier!r}"
                if identifier
                else f"{kind_name} rule #{counts[kind_name]}"
            )
            if identifier:
                if identifier in identifiers:
                    raise BundleError(f"Mapping {mapping!r} lists a rule {identifier!r} twice")
                identifiers.add(identifier)
            try:
                kind = RuleKind(kind_name)
                params = check_params(
                    kind, spec.get("params"), resolve_reference=resolver.resolve_in(label)
                )[0]
                curation = Curation.from_json(spec.get("curation"))
            except ValueError as exc:
                self._problems.append(f"mapping {mapping!r} {label}: {exc}")
                continue
            rules.append(
                _BundledRule(
                    kind=kind,
                    label=label,
                    params=params,
                    identifier=identifier,
                    description=spec.get("description") or None,
                    curation=curation.to_json() if curation else {},
                )
            )
        return rules

    @staticmethod
    def _rule_fields(rule: _BundledRule) -> dict[str, Any]:
        fields = {
            "kind": rule.kind.value,
            "params": rule.params,
            "identifier": rule.identifier,
            "description": rule.description,
            "curation": rule.curation or None,
        }
        return {name: value for name, value in fields.items() if value is not None}

    def _create_rules(
        self, mapping_id: str, rules: list[_BundledRule], out: MappingOperations
    ) -> None:
        """Every rule of a mapping that doesn't exist yet, each after those of its kind before it."""
        placed: dict[RuleKind, int] = {}
        for rule in rules:
            position = placed.get(rule.kind, 0)
            placed[rule.kind] = position + 1
            out.creates.append(
                OperationDraft(
                    seq=0,
                    op=T.CREATE,
                    kind=K.MAPPING_RULE,
                    fields={
                        "mapping_id": mapping_id,
                        "position": position,
                        **self._rule_fields(rule),
                    },
                )
            )
            self._record("mapping_rule", "created")

    def _plan_rules(
        self, mapping: Mapping, rules: list[_BundledRule], out: MappingOperations
    ) -> bool:
        """
        The creates, updates, moves and deletes that make a stored mapping's
        rules the bundle's; returns whether any rule changes.
        """
        stored = self._mappings.list_rules(mapping.id)
        matched = _match(rules, stored)
        holders = {r.identifier: r for r in stored if r.identifier}
        for index, rule in enumerate(rules):
            holder = holders.get(rule.identifier) if rule.identifier else None
            if holder is not None and matched.get(index) is not holder:
                # A proposal checks an identifier against the stored rules, so one a
                # rule being replaced still holds can't be given to another rule.
                raise BundleError(
                    f"Mapping {mapping.identifier!r} {rule.label}: a stored {holder.kind.value}"
                    f" rule already has the identifier {rule.identifier!r}; a rule can't change"
                    " kind under the same identifier, so give the new rule another identifier"
                )
        used = {rule.id for rule in matched.values()}
        changed = False
        for old in stored:
            if old.id in used:
                continue
            out.early.append(
                OperationDraft(seq=0, op=T.DELETE, kind=K.MAPPING_RULE, target_id=old.id)
            )
            self._record("mapping_rule", "deleted")
            self._deleted(
                f"MappingRule {old.identifier or old.kind.value} #{old.position + 1}"
                f" of mapping {mapping.identifier!r}"
            )
            changed = True
        touched: set[str] = set()
        for index, rule in enumerate(rules):
            found = matched.get(index)
            if found is None:
                continue
            fields = _rule_changes(found, rule)
            if fields:
                out.updates.append(
                    OperationDraft(
                        seq=0, op=T.UPDATE, kind=K.MAPPING_RULE, target_id=found.id, fields=fields
                    )
                )
                touched.add(found.id)
        # Walk each kind in the bundle's order, so a position is settled before the next is
        # placed: creates and moves are valid whatever the rules before them were.
        for kind in RuleKind:
            current = [r.id for r in stored if r.kind is kind and r.id in used]
            for position, (index, rule) in enumerate(
                (i, r) for i, r in enumerate(rules) if r.kind is kind
            ):
                placed = matched.get(index)
                if placed is None:
                    current.insert(position, "")
                    out.creates.append(
                        OperationDraft(
                            seq=0,
                            op=T.CREATE,
                            kind=K.MAPPING_RULE,
                            fields={
                                "mapping_id": mapping.id,
                                "position": position,
                                **self._rule_fields(rule),
                            },
                        )
                    )
                    self._record("mapping_rule", "created")
                    changed = True
                elif current[position] != placed.id:
                    current.remove(placed.id)
                    current.insert(position, placed.id)
                    out.creates.append(
                        OperationDraft(
                            seq=0,
                            op=T.MOVE,
                            kind=K.MAPPING_RULE,
                            target_id=placed.id,
                            fields={"position": position},
                        )
                    )
                    touched.add(placed.id)
        for _ in touched:
            self._record("mapping_rule", "updated")
        for kept in matched.values():
            if kept.id not in touched:
                self._record("mapping_rule", "unchanged")
        return changed or bool(touched)

    # ------------------------------------------------------------- resolving

    def problem(self, message: str) -> None:
        self._problems.append(message)


def _match(rules: list[_BundledRule], stored: list[MappingRule]) -> dict[int, MappingRule]:
    """
    The stored rule each bundled rule is (by index): by identifier when it has one
    and the stored rule is of its kind, else by kind and params.
    """
    matched: dict[int, MappingRule] = {}
    used: set[str] = set()
    by_identifier = {r.identifier: r for r in stored if r.identifier}
    for index, rule in enumerate(rules):
        old = by_identifier.get(rule.identifier) if rule.identifier else None
        if old is not None and old.kind is rule.kind:
            matched[index] = old
            used.add(old.id)
    for index, rule in enumerate(rules):
        if index in matched:
            continue
        old = next(
            (
                r
                for r in stored
                if r.id not in used and r.kind is rule.kind and _same(r.params, rule.params)
            ),
            None,
        )
        if old is not None:
            matched[index] = old
            used.add(old.id)
    return matched


def _rule_changes(old: MappingRule, rule: _BundledRule) -> dict[str, Any]:
    """The fields of a stored rule that differ from the bundled one (a cleared one as None)."""
    changes: dict[str, Any] = {}
    if not _same(old.params, rule.params):
        changes["params"] = rule.params
    if (old.identifier or "") != (rule.identifier or ""):
        changes["identifier"] = rule.identifier
    if (old.description or "") != (rule.description or ""):
        changes["description"] = rule.description
    if not _same(old.curation.to_json() if old.curation else {}, rule.curation):
        changes["curation"] = rule.curation or None
    return changes


class _Resolver:
    """Resolves the names in one mapping's rules to entity ids, noting each one that fails."""

    def __init__(self, importer: MappingImporter, mapping: str, target: Taxonomy) -> None:
        self._importer = importer
        self._ontology = importer._ontology
        self._names = importer._names
        self._mapping = mapping
        self._target = target

    def resolve_in(self, label: str) -> Callable[[RuleReference], str]:
        """A resolver for the references of one rule (or `settings`)."""
        where = f"mapping {self._mapping!r}" + ("" if label == "settings" else f" {label}")

        def resolve(ref: RuleReference) -> str:
            found = self._find(ref)
            if found is None:
                side = "target" if ref.side is Side.TARGET else "source"
                taxonomy = (
                    self._target.identifier
                    if ref.side is Side.TARGET
                    else self._importer._taxonomy_identifier
                )
                self._importer.problem(
                    f"{where}: {ref.role} {ref.entity_id!r} is no {ref.kind.value} of the"
                    f" {side} taxonomy {taxonomy!r}"
                )
                return ref.entity_id
            return found

        return resolve

    def _find(self, ref: RuleReference) -> str | None:
        name = ref.entity_id
        if ref.side is Side.TARGET:
            prefix = f"{self._target.identifier}:"
            if not name.startswith(prefix):
                return None
            return self._lookup(ref.kind, name[len(prefix) :], self._target.id, None)
        return self._lookup(ref.kind, name, self._names.taxonomy_id, self._names)

    def _lookup(
        self, kind: EntityKind, name: str, taxonomy_id: str | None, planned: SourceNames | None
    ) -> str | None:
        repo = self._ontology
        if kind is EntityKind.CLASS:
            return self._class(name, taxonomy_id, planned)
        if kind is EntityKind.PREDICATE:
            if planned and name in planned.predicates:
                return planned.predicates[name]
            found = repo.get_predicate_by_identifier(taxonomy_id, name) if taxonomy_id else None
            return found.id if found else None
        if kind is EntityKind.PROPERTY:
            return self._property(name, planned)
        owner, dot, attribute = name.partition(".")
        if not dot or not attribute:
            return None
        class_id = self._class(owner, taxonomy_id, planned)
        property_id = None if class_id else self._property(owner, planned)
        owner_id = class_id or property_id
        if owner_id is None:
            return None
        if not owner_id.startswith("$"):
            attributes = repo.list_attribute_definitions(
                class_id=class_id,
                property_definition_id=property_id,
                limit=None,
            )
            for existing in attributes:
                if existing.identifier == attribute:
                    return existing.id
        created = f"attribute:{owner}/{attribute}"
        if planned and created in planned.created:
            return f"${created}"
        return None

    def _class(self, name: str, taxonomy_id: str | None, planned: SourceNames | None) -> str | None:
        if planned and name in planned.classes:
            return planned.classes[name]
        found = self._ontology.get_by_identifier(name)
        if (
            isinstance(found, Class)
            and taxonomy_id is not None
            and found.taxonomy_id == taxonomy_id
        ):
            return found.id
        return None

    def _property(self, name: str, planned: SourceNames | None) -> str | None:
        if planned and name in planned.properties:
            return planned.properties[name]
        found = self._ontology.get_property_definition_by_identifier(name)
        return found.id if found else None
