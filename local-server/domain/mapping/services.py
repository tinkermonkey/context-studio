"""
MappingService: the write path for mappings and their rules.

Every write checks what a rule names against the two taxonomies (the entity
exists, is of the kind the rule says, and sits on its side), stores it, and
publishes an event the change recorder turns into a change event. Proposals
apply mapping operations through it under their run id, so reverting the run
undoes them like any other change.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Collection, Iterable
from uuid import uuid4

from domain.mapping.check import MappingCheck, MappingProblem, ProblemKind
from domain.mapping.choices import Choice, MappingChoices, SideChoices
from domain.mapping.entities import Mapping, MappingRule
from domain.mapping.events import (
    MappingCreated,
    MappingDeleted,
    MappingRuleCreated,
    MappingRuleDeleted,
    MappingRuleUpdated,
    MappingUpdated,
)
from domain.mapping.exceptions import InvalidMappingRuleError, MappingNotFoundError
from domain.mapping.fixes import suggest_fixes
from domain.mapping.in_use import MappingUse
from domain.mapping.rules import check_params, check_settings
from domain.mapping.value_objects import Curation, EntityKind, RuleKind, RuleReference, Side
from domain.ontology.snapshots import entity_snapshot

if TYPE_CHECKING:
    from domain.mapping.ports import MappingRepository
    from domain.ontology.ports import OntologyRepository
    from domain.ports import EventPublisher

# A "$name" id: an entity an earlier create of the same proposal makes, checked
# once it exists (see domain.versioning.proposal_service)
_REF_PREFIX = "$"

_MAPPING_FIELDS = frozenset({"title", "description", "settings"})
_RULE_FIELDS = frozenset({"params", "identifier", "description", "curation"})


class MappingService:
    """Create, change and delete mappings and their rules."""

    def __init__(
        self,
        mappings: MappingRepository,
        ontology: OntologyRepository,
        event_publisher: EventPublisher | None = None,
    ) -> None:
        """
        Args:
            mappings: Stores mappings, rules and their references
            ontology: Reads the taxonomies' entities a rule names
            event_publisher: Receives an event for every write (the change
                recorder subscribes to them); without one nothing is recorded
        """
        self._mappings = mappings
        self._ontology = ontology
        self._events = event_publisher

    # ----------------------------------------------------------------- reads

    def get_mapping(self, mapping_id: str) -> Mapping | None:
        return self._mappings.get_mapping(mapping_id)

    def list_mappings(self, taxonomy_id: str | None = None) -> list[Mapping]:
        """Every mapping, or those from or to one taxonomy."""
        return self._mappings.list_mappings(taxonomy_id)

    def get_rule(self, rule_id: str) -> MappingRule | None:
        return self._mappings.get_rule(rule_id)

    def list_rules(self, mapping_id: str) -> list[MappingRule]:
        return self._mappings.list_rules(mapping_id)

    def get_taxonomy(self, taxonomy_id: str) -> Any:
        """A mapping's source or target taxonomy; None when it is gone."""
        return self._ontology.get_taxonomy(taxonomy_id)

    def referenced_entity(self, ref: RuleReference) -> Any:
        """The entity a reference names, as its kind; None when there is none."""
        return self._entity(ref.kind, ref.entity_id)[0]

    # ---------------------------------------------------------------- checks

    def reference_problems(
        self, source_taxonomy_id: str, target_taxonomy_id: str, refs: Iterable[RuleReference]
    ) -> list[str]:
        """
        What is wrong with the entities a rule or a mapping's settings name: one
        line per reference that names no entity of its kind, or one in the wrong
        taxonomy, and per guard value its attribute doesn't allow. A "$name"
        reference (an entity the same proposal creates) is skipped.
        """
        return [
            message
            for _, _, message in self._reference_issues(
                source_taxonomy_id, target_taxonomy_id, refs
            )
        ]

    def _reference_issues(
        self, source_taxonomy_id: str, target_taxonomy_id: str, refs: Iterable[RuleReference]
    ) -> list[tuple[ProblemKind, RuleReference, str]]:
        """`reference_problems` with what kind of problem each is and the reference it is in."""
        problems: list[tuple[ProblemKind, RuleReference, str]] = []
        for ref in refs:
            if ref.entity_id.startswith(_REF_PREFIX):
                continue
            taxonomy_id = source_taxonomy_id if ref.side is Side.SOURCE else target_taxonomy_id
            found, taxonomies = self._entity(ref.kind, ref.entity_id)
            label = f"{ref.role} {ref.entity_id}"
            if found is None:
                message = f"{label} is not an existing {ref.kind.value}"
                problems.append((ProblemKind.BROKEN_REFERENCE, ref, message))
                continue
            if taxonomy_id not in taxonomies:
                message = f"{label} is not in the {ref.side.value} taxonomy {taxonomy_id}"
                problems.append((ProblemKind.BROKEN_REFERENCE, ref, message))
                continue
            allowed = getattr(found, "allowed_values", None) if ref.values else None
            if allowed:
                unknown = [value for value in ref.values if value not in allowed]
                if unknown:
                    message = (
                        f"{label} doesn't allow {', '.join(unknown)}"
                        f" (it allows {', '.join(allowed)})"
                    )
                    problems.append((ProblemKind.GUARD_VALUE_NOT_ALLOWED, ref, message))
        return problems

    # -------------------------------------------------------- what names what

    def uses_of(
        self, entity_id: str, removed_values: Collection[str] | None = None
    ) -> list[MappingUse]:
        """
        Where mappings name an entity, on either side and in any mapping: rules
        by mapping and position, then mapping settings.

        Args:
            entity_id: The entity (a class, predicate, relationship type or attribute)
            removed_values: Given, only the guards that test one of these values of
                the attribute, for a change that stops it allowing them
        """
        uses: list[MappingUse] = []
        owners: dict[str, tuple[Mapping, str | None]] = {}

        def owner(mapping_id: str) -> tuple[Mapping, str | None] | None:
            if mapping_id not in owners:
                mapping = self._mappings.get_mapping(mapping_id)
                if mapping is None:
                    return None
                taxonomy = self._ontology.get_taxonomy(mapping.source_taxonomy_id)
                owners[mapping_id] = (mapping, getattr(taxonomy, "title", None))
            return owners[mapping_id]

        kinds = list(RuleKind)
        rules = sorted(
            self._mappings.rules_referencing(entity_id),
            key=lambda r: (r.mapping_id, kinds.index(r.kind), r.position),
        )
        for rule in rules:
            found = owner(rule.mapping_id)
            if found is None:
                continue
            mapping, title = found
            for ref in rule.references:
                if ref.entity_id != entity_id:
                    continue
                detail = None
                if removed_values is not None:
                    gone = [v for v in ref.values if v in removed_values]
                    if not gone:
                        continue
                    detail = f"its guard tests {', '.join(gone)}"
                uses.append(_use(mapping, title, rule, ref, detail))
        if removed_values is None:
            for mapping in self._mappings.mappings_referencing(entity_id):
                found = owner(mapping.id)
                title = found[1] if found else None
                for ref in mapping.references:
                    if ref.entity_id == entity_id:
                        uses.append(_use(mapping, title, None, ref, None))
        return uses

    def check_mapping(self, mapping_id: str) -> MappingCheck:
        """
        What is wrong with a mapping that proposals didn't catch: broken
        references, guard values the attribute no longer allows, and element
        rules an earlier unguarded rule for the same class makes unreachable.
        Each broken reference and disallowed guard value carries the fixes that
        would stop the rule (or the settings) naming it (`suggest_fixes`).

        Raises:
            MappingNotFoundError: if there is no such mapping
        """
        mapping = self._mapping(mapping_id)
        rules = self._mappings.list_rules(mapping_id)
        source, target = mapping.source_taxonomy_id, mapping.target_taxonomy_id
        title = getattr(self._ontology.get_taxonomy(source), "title", None)
        problems = self._problems(
            mapping, title, None, self._reference_issues(source, target, mapping.references)
        )
        for rule in rules:
            issues = self._reference_issues(source, target, rule.references)
            problems.extend(self._problems(mapping, title, rule, issues))
        problems.extend(_unreachable_rules(rules))
        return MappingCheck(mapping_id=mapping_id, rules_checked=len(rules), problems=problems)

    def _problems(
        self,
        mapping: Mapping,
        owner_title: str | None,
        rule: MappingRule | None,
        issues: list[tuple[ProblemKind, RuleReference, str]],
    ) -> list[MappingProblem]:
        """
        One rule's (or the settings') reference problems, each with its suggested
        fixes. The fixes for a broken reference leave out every entity the rule
        names that is broken, so none puts another broken one back.
        """
        broken = {r.entity_id for k, r, _ in issues if k is ProblemKind.BROKEN_REFERENCE}
        current = rule.params if rule is not None else mapping.settings
        problems = []
        for kind, ref, message in issues:
            use = _use(mapping, owner_title, rule, ref, None)
            if kind is ProblemKind.GUARD_VALUE_NOT_ALLOWED:
                found = self._entity(ref.kind, ref.entity_id)[0]
                allowed = getattr(found, "allowed_values", None) or []
                unknown = [v for v in ref.values if v not in allowed]
                fixes = suggest_fixes(use, current, set(), removed_values=unknown)
            else:
                fixes = suggest_fixes(use, current, broken)
            problems.append(
                MappingProblem(
                    kind=kind,
                    message=message,
                    rule_id=rule.id if rule else None,
                    rule_kind=rule.kind if rule else None,
                    rule_identifier=rule.identifier if rule else None,
                    rule_position=rule.position if rule else None,
                    role=ref.role,
                    entity_id=ref.entity_id,
                    suggested_fixes=tuple(fixes),
                )
            )
        return problems

    def choices(self, mapping_id: str) -> MappingChoices:
        """
        What the mapping's source and target taxonomies offer its rules: their
        classes, predicates, relationship types and attributes, for a person
        picking what a rule names.

        Raises:
            MappingNotFoundError: if there is no such mapping
        """
        mapping = self._mapping(mapping_id)
        return MappingChoices(
            mapping_id=mapping_id,
            source=self._side_choices(mapping.source_taxonomy_id),
            target=self._side_choices(mapping.target_taxonomy_id),
        )

    def _side_choices(self, taxonomy_id: str) -> SideChoices:
        """
        One taxonomy's choices. A relationship type is in it as `_entity` reads
        it: its predicate, or one of its ends, is in the taxonomy.
        """
        repo = self._ontology
        classes = repo.list_classes(taxonomy_id=taxonomy_id, limit=None)
        predicates = repo.list_predicates(taxonomy_id)
        class_ids = {c.id for c in classes}
        predicate_ids = {p.id for p in predicates}
        relationship_types = [
            prop
            for prop in repo.list_property_definitions(limit=None)
            if prop.predicate_id in predicate_ids
            or prop.domain_class_id in class_ids
            or prop.range_class_id in class_ids
        ]
        attributes: list[Choice] = []
        for cls in classes:
            for attr in repo.list_attribute_definitions(class_id=cls.id, limit=None):
                attributes.append(_attribute_choice(attr, cls.id, cls.title))
        for prop in relationship_types:
            edge = repo.list_attribute_definitions(property_definition_id=prop.id, limit=None)
            attributes.extend(_attribute_choice(attr, prop.id, prop.title) for attr in edge)
        return SideChoices(
            taxonomy_id=taxonomy_id,
            classes=_by_title(Choice(c.id, c.title, c.identifier) for c in classes),
            predicates=_by_title(
                Choice(p.id, p.title or p.identifier, p.identifier) for p in predicates
            ),
            relationship_types=_by_title(
                Choice(p.id, p.title, p.identifier) for p in relationship_types
            ),
            attributes=sorted(attributes, key=lambda a: (a.title.lower(), a.owner_title or "")),
        )

    def _entity(self, kind: EntityKind, entity_id: str) -> tuple[Any, set[str]]:
        """The entity an id names as `kind`, and the taxonomies it is in."""
        repo = self._ontology
        if kind is EntityKind.CLASS:
            cls = repo.get_class(entity_id)
            return cls, {cls.taxonomy_id} if cls else set()
        if kind is EntityKind.PREDICATE:
            predicate = repo.get_predicate(entity_id)
            return predicate, {predicate.taxonomy_id} if predicate else set()
        if kind is EntityKind.PROPERTY:
            prop = repo.get_property_definition(entity_id)
            if prop is None:
                return None, set()
            # A relationship type is global; it is in the taxonomies of its ends and predicate.
            return prop, self._taxonomies_of(prop)
        attribute = repo.get_attribute_definition(entity_id)
        if attribute is None:
            return None, set()
        if attribute.class_id:
            cls = repo.get_class(attribute.class_id)
            return attribute, {cls.taxonomy_id} if cls else set()
        prop = repo.get_property_definition(attribute.property_definition_id or "")
        return attribute, self._taxonomies_of(prop) if prop else set()

    def _taxonomies_of(self, prop: Any) -> set[str]:
        found: set[str] = set()
        for class_id in (prop.domain_class_id, prop.range_class_id):
            cls = self._ontology.get_class(class_id) if class_id else None
            if cls is not None:
                found.add(cls.taxonomy_id)
        predicate = self._ontology.get_predicate(prop.predicate_id) if prop.predicate_id else None
        if predicate is not None:
            found.add(predicate.taxonomy_id)
        return found

    def _check_refs(self, mapping: Mapping, refs: Iterable[RuleReference]) -> None:
        problems = self.reference_problems(
            mapping.source_taxonomy_id, mapping.target_taxonomy_id, refs
        )
        if problems:
            raise InvalidMappingRuleError("; ".join(problems))

    def _mapping(self, mapping_id: str) -> Mapping:
        mapping = self._mappings.get_mapping(mapping_id)
        if mapping is None:
            raise MappingNotFoundError(f"No mapping {mapping_id}")
        return mapping

    def _rule(self, rule_id: str) -> MappingRule:
        rule = self._mappings.get_rule(rule_id)
        if rule is None:
            raise MappingNotFoundError(f"No mapping rule {rule_id}")
        return rule

    # -------------------------------------------------------------- mappings

    def create_mapping(
        self,
        *,
        source_taxonomy_id: str,
        target_taxonomy_id: str,
        identifier: str,
        title: str,
        description: str | None = None,
        settings: dict[str, Any] | None = None,
        mapping_id: str | None = None,
    ) -> Mapping:
        """Create a mapping from one taxonomy to another."""
        for taxonomy_id in (source_taxonomy_id, target_taxonomy_id):
            if self._ontology.get_taxonomy(taxonomy_id) is None:
                raise InvalidMappingRuleError(f"No taxonomy {taxonomy_id}")
        kwargs: dict[str, Any] = {"id": mapping_id} if mapping_id else {"id": _new_id()}
        mapping = Mapping(
            **kwargs,
            identifier=identifier,
            title=title,
            source_taxonomy_id=source_taxonomy_id,
            target_taxonomy_id=target_taxonomy_id,
            description=description,
            settings=dict(settings or {}),
        )
        self._check_refs(mapping, mapping.references)
        saved = self._mappings.save_mapping(mapping)
        self._publish(MappingCreated(mapping_id=saved.id, snapshot=entity_snapshot(saved)))
        return saved

    def update_mapping(self, mapping_id: str, **changes: Any) -> Mapping:
        """Change a mapping's title, description or settings."""
        unknown = sorted(set(changes) - _MAPPING_FIELDS)
        if unknown:
            raise InvalidMappingRuleError(f"A mapping update can't set {unknown}")
        mapping = self._mapping(mapping_id)
        before = entity_snapshot(mapping)
        if "settings" in changes:
            settings, refs = check_settings(changes["settings"] or {})
            self._check_refs(mapping, refs)
            changes["settings"] = settings
        for name, value in changes.items():
            setattr(mapping, name, value)
        mapping.__post_init__()
        saved = self._mappings.save_mapping(mapping)
        self._publish_update(MappingUpdated, "mapping_id", saved, before, changes)
        return saved

    def delete_mapping(self, mapping_id: str) -> None:
        """Delete a mapping: its rules first (each recorded), then the mapping."""
        mapping = self._mapping(mapping_id)
        for rule in reversed(self._mappings.list_rules(mapping_id)):
            self.delete_rule(rule.id)
        self._mappings.delete_mapping(mapping_id)
        self._publish(MappingDeleted(mapping_id=mapping_id, snapshot=entity_snapshot(mapping)))

    # ----------------------------------------------------------------- rules

    def create_rule(
        self,
        *,
        mapping_id: str,
        kind: RuleKind | str,
        params: dict[str, Any],
        position: int | None = None,
        identifier: str | None = None,
        description: str | None = None,
        curation: Curation | dict[str, Any] | None = None,
        rule_id: str | None = None,
    ) -> MappingRule:
        """
        Add a rule to a mapping, at `position` among the rules of its kind (the
        ones from there on move down one), or after them when none is given.
        """
        mapping = self._mapping(mapping_id)
        rule_kind = _kind(kind)
        siblings = self._siblings(mapping_id, rule_kind)
        at = len(siblings) if position is None else position
        if isinstance(at, bool) or not isinstance(at, int) or not 0 <= at <= len(siblings):
            raise InvalidMappingRuleError(
                f"position must be an integer from 0 to {len(siblings)} (the {rule_kind.value}"
                f" rules there are now)"
            )
        rule = MappingRule(
            id=rule_id or _new_id(),
            mapping_id=mapping_id,
            kind=rule_kind,
            position=at,
            params=params,
            identifier=identifier,
            description=description,
            curation=_curation(curation),
        )
        self._check_refs(mapping, rule.references)
        saved = self._mappings.save_rule(rule)
        self._publish(MappingRuleCreated(rule_id=saved.id, snapshot=entity_snapshot(saved)))
        self._renumber(siblings[at:], start=at + 1)
        return saved

    def update_rule(self, rule_id: str, **changes: Any) -> MappingRule:
        """Change a rule's params, identifier, description or curation."""
        unknown = sorted(set(changes) - _RULE_FIELDS)
        if unknown:
            raise InvalidMappingRuleError(
                f"A rule update can't set {unknown}; move it to change its position"
            )
        rule = self._rule(rule_id)
        before = entity_snapshot(rule)
        if "params" in changes:
            params, refs = check_params(rule.kind, changes["params"])
            self._check_refs(self._mapping(rule.mapping_id), refs)
            changes["params"] = params
        if "curation" in changes:
            changes["curation"] = _curation(changes["curation"])
        for name, value in changes.items():
            setattr(rule, name, value)
        rule.__post_init__()
        saved = self._mappings.save_rule(rule)
        self._publish_update(MappingRuleUpdated, "rule_id", saved, before, changes)
        return saved

    def move_rule(self, rule_id: str, position: int) -> MappingRule:
        """
        Put a rule at `position` among its mapping's rules of the same kind;
        the others keep their order around it, renumbered from 0.
        """
        rule = self._rule(rule_id)
        siblings = [r for r in self._siblings(rule.mapping_id, rule.kind) if r.id != rule.id]
        if (
            isinstance(position, bool)
            or not isinstance(position, int)
            or not 0 <= position <= len(siblings)
        ):
            raise InvalidMappingRuleError(f"position must be an integer from 0 to {len(siblings)}")
        siblings.insert(position, rule)
        self._renumber(siblings, start=0)
        return self._rule(rule_id)

    def delete_rule(self, rule_id: str) -> None:
        """Delete a rule; the rules after it in its kind move up one."""
        rule = self._rule(rule_id)
        self._mappings.delete_rule(rule_id)
        self._publish(MappingRuleDeleted(rule_id=rule_id, snapshot=entity_snapshot(rule)))
        self._renumber(self._siblings(rule.mapping_id, rule.kind), start=0)

    def _siblings(self, mapping_id: str, kind: RuleKind) -> list[MappingRule]:
        return [r for r in self._mappings.list_rules(mapping_id) if r.kind is kind]

    def _renumber(self, rules: list[MappingRule], start: int) -> None:
        """Give each rule the position after the one before, recording each change."""
        for offset, rule in enumerate(rules):
            position = start + offset
            if rule.position == position:
                continue
            before = entity_snapshot(rule)
            rule.position = position
            saved = self._mappings.save_rule(rule)
            self._publish_update(
                MappingRuleUpdated, "rule_id", saved, before, {"position": position}
            )

    # ---------------------------------------------------------------- events

    def _publish(self, event: Any) -> None:
        if self._events is not None:
            self._events.publish(event)

    def _publish_update(
        self,
        event_type: type,
        id_field: str,
        saved: Any,
        before: dict[str, Any],
        changes: dict[str, Any],
    ) -> None:
        after = entity_snapshot(saved)
        names = [name for name in changes if before.get(name) != after.get(name)]
        if not names:
            return
        self._publish(
            event_type(
                **{id_field: saved.id},
                old_values={name: before.get(name) for name in names},
                new_values={name: after.get(name) for name in names},
            )
        )


def _use(
    mapping: Mapping,
    owner_title: str | None,
    rule: MappingRule | None,
    ref: RuleReference,
    detail: str | None,
) -> MappingUse:
    return MappingUse(
        mapping_id=mapping.id,
        mapping_identifier=mapping.identifier,
        mapping_title=mapping.title,
        owner_taxonomy_id=mapping.source_taxonomy_id,
        owner_taxonomy_title=owner_title,
        rule_id=rule.id if rule else None,
        rule_kind=rule.kind if rule else None,
        rule_identifier=rule.identifier if rule else None,
        rule_position=rule.position if rule else None,
        role=ref.role,
        side=ref.side,
        entity_kind=ref.kind,
        entity_id=ref.entity_id,
        detail=detail,
    )


def _attribute_choice(attr: Any, owner_id: str, owner_title: str | None) -> Choice:
    return Choice(
        id=attr.id,
        title=attr.title or attr.identifier,
        identifier=attr.identifier,
        owner_id=owner_id,
        owner_title=owner_title,
        allowed_values=tuple(attr.allowed_values or ()),
    )


def _by_title(choices: Iterable[Choice]) -> list[Choice]:
    return sorted(choices, key=lambda c: c.title.lower())


def _unreachable_rules(rules: list[MappingRule]) -> list[MappingProblem]:
    """
    The element rules that never apply: element rules are first match wins, so
    one after an unguarded rule for the same source class is shadowed by it.
    """
    unguarded: dict[str, MappingRule] = {}
    problems: list[MappingProblem] = []
    for rule in (r for r in rules if r.kind is RuleKind.ELEMENT):
        source_class = rule.params.get("source_class")
        if not isinstance(source_class, str):
            continue
        earlier = unguarded.get(source_class)
        if earlier is not None:
            message = (
                f"element rule #{rule.position + 1} for class {source_class} never applies:"
                f" element rule #{earlier.position + 1} ({earlier.id}) matches every element"
                " of that class first"
            )
            problems.append(
                MappingProblem(
                    kind=ProblemKind.UNREACHABLE_RULE,
                    message=message,
                    rule_id=rule.id,
                    rule_kind=rule.kind,
                    rule_identifier=rule.identifier,
                    rule_position=rule.position,
                    role="source_class",
                    entity_id=source_class,
                    shadowed_by_rule_id=earlier.id,
                )
            )
        elif rule.params.get("when") is None:
            unguarded[source_class] = rule
    return problems


def _kind(kind: RuleKind | str) -> RuleKind:
    try:
        return RuleKind(kind)
    except ValueError as exc:
        raise InvalidMappingRuleError(
            f"Unknown rule kind {kind!r}; one of {', '.join(k.value for k in RuleKind)}"
        ) from exc


def _curation(value: Curation | dict[str, Any] | None) -> Curation | None:
    if value is None or isinstance(value, Curation):
        return value
    try:
        return Curation.from_json(value)
    except (TypeError, ValueError) as exc:
        raise InvalidMappingRuleError(str(exc)) from exc


def _new_id() -> str:
    return str(uuid4())
