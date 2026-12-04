"""
RevertService for the Versioning context.

Walks change_events for a given batch_run_id in reverse and applies the inverse of each event.
Already-reverted events are skipped (idempotent). Emits new change_events tagged with
the originating batch_run_id for auditability.
"""

from __future__ import annotations

import logging
from contextlib import nullcontext
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Collection, Optional

from domain.ontology.attribute_values import move_attribute_values
from domain.ontology.datasets import resolve_dataset_id
from domain.ontology.entities import Class, Individual, PropertyDefinition
from domain.ontology.events import GraphInvalidated
from domain.ontology.ports import EntityReference
from domain.ontology.snapshots import entity_field_names, entity_from_snapshot, entity_snapshot
from domain.ontology.value_objects import DataPropertyValue, DataType, ExternalReference
from domain.versioning.exceptions import RevertConflictError, RevertRefusedError
from domain.versioning.value_objects import ChangeOperation

if TYPE_CHECKING:
    from domain.litmus.ports import LitmusRepository
    from domain.mapping.ports import MappingRepository
    from domain.ontology.ports import (
        IndividualVectorIndex,
        OntologyRepository,
        SchemaVectorIndex,
    )
    from domain.ports import EventPublisher, TransactionScope
    from domain.versioning.ports import ChangeRepository

_logger = logging.getLogger(__name__)

# Entity types other contexts own (see EntityStore): their identifiers are unique
# within their owner (a mapping's source taxonomy, a litmus test's taxonomy), not
# in the ontology's namespace
_OWN_NAMESPACE_TYPES = frozenset(
    {"mapping", "mapping_rule", "litmus_test", "litmus_attachment", "litmus_example"}
)


@dataclass(frozen=True)
class EntityStore:
    """
    How a revert reads, saves and deletes one entity type another context owns
    (a mapping, a litmus test), rebuilt from its snapshot like an ontology entity.
    """

    get: Callable[[str], Any]
    save: Callable[[Any], Any]
    delete: Callable[[str], bool]


def _mentions(values, entity_id: str) -> bool:
    """Whether any of these field values is, or is a list containing, the entity id."""
    return any(
        value == entity_id or (isinstance(value, list) and entity_id in value) for value in values
    )


class RevertService:
    """
    Reverts the effects of a batch run by inverting change events.

    Given a batch_run_id, walks change_events for that batch in reverse and applies
    the inverse of each event. Already-reverted events are skipped (idempotent), as
    are events that only record the run's output (an extraction run's
    extraction_result). Emits new change_events tagged with the originating
    batch_run_id for auditability, and invalidates the graph caches when anything
    changed.
    """

    def __init__(
        self,
        change_repo: ChangeRepository,
        ontology_repo: OntologyRepository,
        schema_index: SchemaVectorIndex | None = None,
        individual_index: IndividualVectorIndex | None = None,
        event_publisher: EventPublisher | None = None,
        transaction_scope: TransactionScope | None = None,
        mapping_repo: MappingRepository | None = None,
        litmus_repo: LitmusRepository | None = None,
    ) -> None:
        """
        Initialize the RevertService.

        Args:
            change_repo: Repository for persisting and retrieving change events
            ontology_repo: Repository for ontology entities
            schema_index: Optional schema vector index, re-synced for every class,
                property definition and individual the revert restores or modifies
            individual_index: Optional recognition index, re-synced for every
                individual the revert restores or modifies and cleared for every
                individual it deletes
            event_publisher: Optional publisher; GraphInvalidated is published for
                every taxonomy whenever the revert changes anything
            transaction_scope: Makes the revert atomic: every inverse and the
                change events recording them commit together, or none do. Both
                repositories must take part in it. Without one, a revert that
                fails partway keeps what it already undid.
            mapping_repo: Mappings and their rules (#1752), for runs that
                changed them; without it a run's mapping events can't be undone
            litmus_repo: Litmus tests, their attachments and examples (#1993),
                for runs that changed them; without it a run's litmus events
                can't be undone
        """
        self._change_repo = change_repo
        self._ontology_repo = ontology_repo
        self._schema_index = schema_index
        self._individual_index = individual_index
        self._event_publisher = event_publisher
        self._transaction_scope = transaction_scope
        self._mapping_repo = mapping_repo
        self._litmus_repo = litmus_repo
        # Entity types other contexts own, each with the store a revert uses
        self._stores: dict[str, EntityStore] = {}
        if mapping_repo is not None:
            self._stores["mapping"] = EntityStore(
                mapping_repo.get_mapping, mapping_repo.save_mapping, mapping_repo.delete_mapping
            )
            self._stores["mapping_rule"] = EntityStore(
                mapping_repo.get_rule, mapping_repo.save_rule, mapping_repo.delete_rule
            )
        if litmus_repo is not None:
            self._stores["litmus_test"] = EntityStore(
                litmus_repo.get_test, litmus_repo.save_test, litmus_repo.delete_test
            )
            self._stores["litmus_attachment"] = EntityStore(
                litmus_repo.get_attachment,
                litmus_repo.save_attachment,
                litmus_repo.delete_attachment,
            )
            self._stores["litmus_example"] = EntityStore(
                litmus_repo.get_example, litmus_repo.save_example, litmus_repo.delete_example
            )

    def revert(self, batch_run_id: str) -> int:
        """
        Revert all changes made by a specific batch run.

        Walks the change_events for the given batch_run_id in reverse chronological order
        and applies the inverse of each operation. Already-reverted events are skipped.

        Args:
            batch_run_id: ID of the batch run to revert

        Returns:
            Count of events successfully reverted

        Raises:
            ValueError: If batch_run_id is empty, or an event can't be undone; nothing
                is changed
            RevertConflictError: If entities outside the run depend on entities it
                created; nothing is changed
        """
        result = self.revert_with_summary(batch_run_id)
        return result.events_reverted

    def revert_with_summary(
        self,
        batch_run_id: str,
        on_reverted: Callable[[RevertResult], None] | None = None,
        entity_ids: Collection[str] | None = None,
    ) -> RevertResult:
        """
        Revert all changes made by a specific batch run and return detailed summary.

        Walks the change_events for the given batch_run_id in reverse chronological order
        and applies the inverse of each operation. Already-reverted events are skipped.

        Args:
            batch_run_id: ID of the batch run to revert
            on_reverted: Called with the result once every inverse is applied, inside
                the same transaction, for the caller's own bookkeeping writes (a
                proposal's status, say); if it raises, the whole revert rolls back
            entity_ids: Undo only the run's events on these entities (one
                proposal operation's, say), leaving the rest of the run as it is.
                Anything else still pointing at an entity whose create is undone,
                the run's own entities included, refuses the revert as an outside
                dependent would. A later revert of the whole run skips what this
                one undid.

        Returns:
            RevertResult with event count and detailed breakdown by entity type

        Raises:
            ValueError: If batch_run_id is empty
            RevertRefusedError: If an event can't be undone (no previous state, an
                unknown field, no snapshot); nothing is changed
            RevertConflictError: If entities outside the run depend on entities it
                created; nothing is changed
        """
        if not batch_run_id:
            raise ValueError("batch_run_id is required for revert")

        reverted_count = 0
        summary = {
            "classes_deleted": 0,
            "individuals_deleted": 0,
            "relationships_deleted": 0,
            "properties_deleted": 0,
            "taxonomies_deleted": 0,
            "concept_schemes_deleted": 0,
            "entities_restored": 0,
        }
        touched: dict[str, str] = {}
        pending: list = []
        committed = False

        scope = self._transaction_scope.atomic() if self._transaction_scope else nullcontext()
        try:
            with scope:
                # Filter by batch_run_id at query level to avoid memory overhead
                events_result = self._change_repo.get_changes(batch_run_id=batch_run_id, limit=None)
                events = list(events_result.events)

                if not events:
                    _logger.info(f"No events found for batch run {batch_run_id}")
                pending = [
                    event
                    for event in events
                    if self._normalize_entity_type(event.entity_type) not in self._RECORD_ONLY_TYPES
                    and not self._should_skip_revert(event, events)
                    and (entity_ids is None or event.entity_id in entity_ids)
                ]
                self._check_restorable(batch_run_id, pending)
                self._check_no_outside_dependents(batch_run_id, pending)

                # get_changes returns newest first, which is the order to undo in: a
                # relationship is removed before the property it uses, and chained
                # updates unwind back to the oldest previous state.
                for event in pending:
                    try:
                        if self._apply_inverse(event, batch_run_id):
                            reverted_count += 1
                            self._update_summary(event, summary)
                            touched[event.entity_id] = self._normalize_entity_type(
                                event.entity_type
                            )
                    except Exception as exc:
                        _logger.error(
                            f"Failed to revert event {event.id} for entity {event.entity_id} "
                            f"after undoing {reverted_count} events"
                            + (
                                "; the revert is rolled back."
                                if self._transaction_scope
                                else "; those stay undone."
                            ),
                            exc_info=exc,
                        )
                        raise

                result = RevertResult(
                    run_id=batch_run_id,
                    events_reverted=reverted_count,
                    classes_deleted=summary["classes_deleted"],
                    individuals_deleted=summary["individuals_deleted"],
                    relationships_deleted=summary["relationships_deleted"],
                    properties_deleted=summary["properties_deleted"],
                    taxonomies_deleted=summary["taxonomies_deleted"],
                    concept_schemes_deleted=summary["concept_schemes_deleted"],
                    entities_restored=summary["entities_restored"],
                )
                if on_reverted is not None:
                    on_reverted(result)
            committed = True
        finally:
            # Index writes and graph invalidation stay out of the transaction, after
            # the commit. In a transaction scope a failed revert changed nothing, so
            # there is nothing to follow; without one each inverse is committed as it
            # is applied, so they follow even a revert that failed partway.
            if committed or self._transaction_scope is None:
                for entity_id, entity_type in touched.items():
                    self._sync_indexes(entity_id, entity_type)
                if reverted_count:
                    self._invalidate_graphs(pending)

        _logger.info(f"Reverted {reverted_count} events for batch run {batch_run_id}")
        return result

    def reversible_events(self, batch_run_id: str) -> list:
        """
        The run's change events that a revert would still undo, newest first:
        the ones recording its output, revert events and events already
        reverted are left out.
        """
        events = list(self._change_repo.get_changes(batch_run_id=batch_run_id, limit=None).events)
        return [
            event
            for event in events
            if self._normalize_entity_type(event.entity_type) not in self._RECORD_ONLY_TYPES
            and not self._should_skip_revert(event, events)
        ]

    def _identifier_holder(self, entity_type: str, snapshot: dict) -> Any:
        """
        The entity that holds the identifier a snapshot would give back, in the
        namespace the identifier is unique in: a predicate's within its
        taxonomy, an attribute's within its owner (a class or a relationship
        type), a taxonomy's, scheme's, class's or relationship type's across the
        workspace. None when it is free, or the kind has no identifier.
        """
        identifier = snapshot.get("identifier")
        if not identifier:
            return None
        repo = self._ontology_repo
        if entity_type == "predicate":
            taxonomy_id = snapshot.get("taxonomy_id")
            return (
                repo.get_predicate_by_identifier(taxonomy_id, identifier) if taxonomy_id else None
            )
        if entity_type == "attribute_definition":
            if not (snapshot.get("class_id") or snapshot.get("property_definition_id")):
                return None
            siblings = repo.list_attribute_definitions(
                class_id=snapshot.get("class_id"),
                property_definition_id=snapshot.get("property_definition_id"),
                limit=None,
            )
            return next((a for a in siblings if a.identifier == identifier), None)
        if entity_type in ("taxonomy", "concept_scheme", "class", "property_definition"):
            return repo.get_property_definition_by_identifier(identifier) or repo.get_by_identifier(
                identifier
            )
        return None

    def restore(self, entity_type: str, entity_id: str, snapshot: dict, batch_run_id: str) -> str:
        """
        Recreate a deleted entity with its old id from its snapshot, as part of
        a run (a reversal proposal's restore, #1667): the change is recorded
        under the run, so reverting that run deletes the entity again.

        Returns:
            The entity id

        Raises:
            ValueError: If the id is taken, or the snapshot can't rebuild the entity
        """
        entity_type = self._normalize_entity_type(entity_type)
        if self._exists(entity_id, entity_type):
            raise ValueError(f"{entity_type} {entity_id} exists; its id is not free to restore")
        holder = self._identifier_holder(entity_type, snapshot)
        if holder is not None and holder.id != entity_id:
            raise ValueError(
                f"The identifier '{snapshot['identifier']}' of {entity_type} {entity_id} is now"
                f" used by {holder.id}; it can't be restored"
            )
        dataset_id = snapshot.get("dataset_id")
        if dataset_id and self._ontology_repo.get_dataset(dataset_id) is None:
            raise ValueError(f"The dataset {dataset_id} of {entity_type} {entity_id} was deleted")
        self._inverse_delete(entity_id, entity_type, snapshot)
        self._change_repo.record_change(
            entity_id=entity_id,
            entity_type=entity_type,
            operation=ChangeOperation.CREATE,
            new_state={"id": entity_id, "restored": True},
            change_reason="Restored by a reversal proposal",
            batch_run_id=batch_run_id,
        )
        self._sync_indexes(entity_id, entity_type)
        self._invalidate_graphs([])
        return entity_id

    def preview(self, batch_run_id: str) -> list[OverwrittenEdit]:
        """
        The edits made since the run applied that reverting it in place would overwrite.

        For each entity the run updated, a field whose current value differs from
        the value the run's newest update gave it was edited afterwards, and the
        revert restores the run's previous value over it. Entities the run
        created are left out (the revert deletes them), and so are the run's
        creates and deletes themselves. Read-only; nothing is changed.

        Args:
            batch_run_id: ID of the batch run a revert would undo

        Returns:
            One entry per entity and field, in the order the entities were updated

        Raises:
            ValueError: If batch_run_id is empty
        """
        if not batch_run_id:
            raise ValueError("batch_run_id is required for revert")
        pending = self.reversible_events(batch_run_id)
        created = {
            event.entity_id for event in pending if event.operation == ChangeOperation.CREATE
        }
        # Newest first: the first value seen for a field is the one the run left.
        applied: dict[tuple[str, str], dict[str, Any]] = {}
        for event in pending:
            if event.operation != ChangeOperation.UPDATE or event.entity_id in created:
                continue
            entity_type = self._normalize_entity_type(event.entity_type)
            fields_left = applied.setdefault((event.entity_id, entity_type), {})
            for name, value in (event.new_state or {}).items():
                fields_left.setdefault(name, value)

        overwritten: list[OverwrittenEdit] = []
        for (entity_id, entity_type), values in reversed(list(applied.items())):
            entity = self._current_entity(entity_id, entity_type)
            if entity is None:
                continue
            current = entity_snapshot(entity)
            label = current.get("title") or current.get("identifier") or entity_id
            overwritten.extend(
                OverwrittenEdit(
                    entity_id=entity_id,
                    entity_type=entity_type,
                    label=str(label),
                    field=name,
                    applied_value=value,
                    current_value=current[name],
                )
                for name, value in values.items()
                if name in current and current[name] != value
            )
        return overwritten

    def _current_entity(self, entity_id: str, entity_type: str) -> Any:
        """The entity as it is now, or None when it no longer exists."""
        getter = {
            "taxonomy": self._ontology_repo.get_taxonomy,
            "concept_scheme": self._ontology_repo.get_concept_scheme,
            "class": self._ontology_repo.get_class,
            "individual": self._ontology_repo.get_individual,
            "relationship": self._ontology_repo.get_relationship,
            "property_definition": self._ontology_repo.get_property_definition,
            "attribute_definition": self._ontology_repo.get_attribute_definition,
            "predicate": self._ontology_repo.get_predicate,
            **self._store_getters(),
        }.get(entity_type)
        return getter(entity_id) if getter is not None else None

    def _store_getters(self) -> dict[str, Callable[[str], Any]]:
        """Getters for the entity types other contexts own (see EntityStore)."""
        return {entity_type: store.get for entity_type, store in self._stores.items()}

    def _should_skip_revert(self, event, all_events) -> bool:
        """
        Check if an event should be skipped during revert.

        Revert events themselves are skipped. An original event is skipped when a
        revert event names it (``_reverted_from_<run>:<event id>``). Older revert
        events carry no event id; one of those only covers original events recorded
        before it, so re-applying a run after a revert (which records new events on
        the same entities) and reverting again still undoes the new events.
        """
        if self._REVERT_MARKER in (event.change_reason or ""):
            return True

        inverse_op = self._inverse_operation(event.operation)
        normalized_entity_type = self._normalize_entity_type(event.entity_type)

        for existing_event in all_events:
            reason = existing_event.change_reason or ""
            if (
                self._REVERT_MARKER not in reason
                or existing_event.entity_id != event.entity_id
                or existing_event.operation != inverse_op
                or self._normalize_entity_type(existing_event.entity_type) != normalized_entity_type
            ):
                continue
            reverted_event_id = self._reverted_event_id(reason)
            if reverted_event_id is not None:
                if reverted_event_id == event.id:
                    return True
            elif existing_event.timestamp >= event.timestamp:
                return True

        return False

    def _check_restorable(self, batch_run_id: str, pending: list) -> None:
        """
        Refuse the revert, before changing anything, if an event can't be undone.

        Every event must name a known ontology entity type, an update needs its
        previous state, naming only fields of its entity, and a delete needs a
        snapshot complete enough to rebuild the entity. Checking up front keeps a
        bad event from stopping the revert partway through the run.

        Raises:
            RevertRefusedError: listing each event that can't be undone
        """
        problems = []
        for event in pending:
            entity_type = self._normalize_entity_type(event.entity_type)
            label = f"{entity_type} {event.entity_id} (event {event.id})"
            try:
                field_names = entity_field_names(entity_type)
            except ValueError:
                problems.append(f"{label}: unknown entity type")
                continue
            if event.operation == ChangeOperation.UPDATE:
                if not event.previous_state:
                    problems.append(f"{label}: no previous state")
                    continue
                unknown = sorted(set(event.previous_state) - field_names)
                if unknown:
                    problems.append(f"{label}: unknown fields {unknown}")
            elif event.operation == ChangeOperation.DELETE:
                snapshot = self._deleted_state(event)
                if not snapshot:
                    problems.append(f"{label}: no snapshot of the deleted entity")
                    continue
                try:
                    entity = entity_from_snapshot(entity_type, snapshot, event.entity_id)
                except ValueError as exc:
                    problems.append(f"{label}: {exc}")
                    continue
                dataset_id = getattr(entity, "dataset_id", None)
                if dataset_id is not None and self._ontology_repo.get_dataset(dataset_id) is None:
                    problems.append(
                        f"{label}: its dataset {dataset_id} was deleted, so it can't be restored"
                    )
        problems.extend(self._identifier_problems(pending))
        if problems:
            raise RevertRefusedError(
                f"Cannot revert batch run {batch_run_id}; nothing was changed. "
                + "; ".join(problems)
            )

    def _identifier_problems(self, pending: list) -> list[str]:
        """
        Identifiers the revert gives back must be free when it gives them back:
        an entity's old identifier, or a deleted entity's. Walked in
        the order the inverses run, so a holder only counts as gone once the
        revert has deleted it or given it another identifier.
        """
        holder_of: dict[str, str | None] = {}  # identifier -> holder, as the walk changes it
        identifier_of: dict[str, str | None] = {}  # entity -> its identifier, likewise

        def holder(identifier: str) -> str | None:
            if identifier not in holder_of:
                found = self._ontology_repo.get_property_definition_by_identifier(
                    identifier
                ) or self._ontology_repo.get_by_identifier(identifier)
                holder_of[identifier] = found.id if found is not None else None
            return holder_of[identifier]

        def current_identifier(entity_id: str, entity_type: str) -> str | None:
            if entity_id not in identifier_of:
                getter = {
                    "property_definition": self._ontology_repo.get_property_definition,
                    "taxonomy": self._ontology_repo.get_taxonomy,
                    "concept_scheme": self._ontology_repo.get_concept_scheme,
                    "class": self._ontology_repo.get_class,
                }.get(entity_type)
                entity = getter(entity_id) if getter is not None else None
                identifier_of[entity_id] = getattr(entity, "identifier", None)
            return identifier_of[entity_id]

        def release(entity_id: str, entity_type: str) -> None:
            old = current_identifier(entity_id, entity_type)
            if old is not None and holder(old) == entity_id:
                holder_of[old] = None
            identifier_of[entity_id] = None

        problems = []
        for event in pending:  # the order the inverses run
            entity_type = self._normalize_entity_type(event.entity_type)
            if entity_type in _OWN_NAMESPACE_TYPES:
                # Their identifiers are unique within their owner, not in the
                # ontology's namespace: a mapping "c4" may sit beside a taxonomy "c4".
                problem = self._owned_slot_problem(event, entity_type)
                if problem:
                    problems.append(problem)
                continue
            if entity_type in ("attribute_definition", "predicate"):
                # Unique within their owner or catalog, not the ontology's namespace
                problem = self._scoped_identifier_problem(event, entity_type)
                if problem:
                    problems.append(problem)
                continue
            if event.operation == ChangeOperation.CREATE:
                release(event.entity_id, entity_type)
                continue
            if event.operation == ChangeOperation.UPDATE:
                # Any kind: taxonomy, scheme, class and property identifiers share one namespace.
                identifier = (event.previous_state or {}).get("identifier")
            elif event.operation == ChangeOperation.DELETE:
                identifier = self._deleted_state(event).get("identifier")
            else:
                continue
            if not identifier:
                continue
            held_by = holder(identifier)
            if held_by is not None and held_by != event.entity_id:
                problems.append(
                    f"{event.entity_id}: identifier '{identifier}' is held by {held_by} "
                    "when the revert would give it back"
                )
            release(event.entity_id, entity_type)
            holder_of[identifier] = event.entity_id
            identifier_of[event.entity_id] = identifier
        return problems

    def _owned_slot_problem(self, event: Any, entity_type: str) -> str | None:
        """
        What another context owns is unique within its owner: a mapping's
        identifier in its source taxonomy, a rule's in its mapping, a litmus
        test's in its taxonomy, and a test sits on an entity once. Restoring
        one after its delete, or giving back the key a change took from it,
        must find that key free (as things stand: another change the same
        revert undoes isn't followed).
        """
        slot = self._unique_slots().get(entity_type)
        if slot is None:
            return None
        keys, siblings = slot
        if event.operation == ChangeOperation.DELETE:
            scope = self._deleted_state(event)
        elif event.operation == ChangeOperation.UPDATE and set(keys) & set(
            event.previous_state or {}
        ):
            current = self._store(entity_type).get(event.entity_id)
            scope = {
                **(entity_snapshot(current) if current is not None else {}),
                **(event.previous_state or {}),
            }
        else:
            return None
        owner, value = (scope.get(key) for key in keys)
        if not owner or not value:
            return None
        held_by = next(
            (
                e.id
                for e in siblings(owner)
                if getattr(e, keys[1]) == value and e.id != event.entity_id
            ),
            None,
        )
        if held_by is None:
            return None
        return (
            f"{event.entity_id}: {entity_type.replace('_', ' ')} {keys[1]} '{value}' in"
            f" {owner} is taken by {held_by} when the revert would give it back"
        )

    def _unique_slots(
        self,
    ) -> dict[str, tuple[tuple[str, str], Callable[[str], list[Any]]]]:
        """Per entity type another context owns: its (owner, unique) fields and its siblings."""
        slots: dict[str, tuple[tuple[str, str], Callable[[str], list[Any]]]] = {}
        mappings, litmus = self._mapping_repo, self._litmus_repo
        if mappings is not None:
            slots["mapping"] = (
                ("source_taxonomy_id", "identifier"),
                lambda taxonomy_id: [
                    m
                    for m in mappings.list_mappings(taxonomy_id)
                    if m.source_taxonomy_id == taxonomy_id
                ],
            )
            slots["mapping_rule"] = (("mapping_id", "identifier"), mappings.list_rules)
        if litmus is not None:
            slots["litmus_test"] = (
                ("taxonomy_id", "identifier"),
                lambda taxonomy_id: list(litmus.list_tests(taxonomy_id=taxonomy_id)),
            )
            slots["litmus_attachment"] = (("test_id", "entity_id"), litmus.list_attachments)
        return slots

    def _scoped_identifier_problem(self, event: Any, entity_type: str) -> str | None:
        """
        An attribute's or predicate's identifier, given back by reverting its
        rename or restoring it after its delete, must be free among its owner's
        attributes or its taxonomy's predicates (as they stand: another rename
        the same revert undoes isn't followed).
        """
        repo = self._ontology_repo
        if event.operation == ChangeOperation.UPDATE:
            identifier = (event.previous_state or {}).get("identifier")
            current = (
                repo.get_predicate(event.entity_id)
                if entity_type == "predicate"
                else repo.get_attribute_definition(event.entity_id)
            )
            scope = entity_snapshot(current) if current is not None else None
        elif event.operation == ChangeOperation.DELETE:
            scope = self._deleted_state(event)
            identifier = scope.get("identifier")
        else:
            return None
        if not identifier or not scope:
            return None
        holder: Any = None
        if entity_type == "predicate":
            if scope.get("taxonomy_id"):
                holder = repo.get_predicate_by_identifier(scope["taxonomy_id"], identifier)
        elif scope.get("class_id") or scope.get("property_definition_id"):
            holder = next(
                (
                    a
                    for a in repo.list_attribute_definitions(
                        class_id=scope.get("class_id") or None,
                        property_definition_id=(
                            None if scope.get("class_id") else scope.get("property_definition_id")
                        ),
                        limit=None,
                    )
                    if a.identifier == identifier
                ),
                None,
            )
        if holder is None or holder.id == event.entity_id:
            return None
        return (
            f"{event.entity_id}: identifier '{identifier}' is held by {holder.id} "
            "when the revert would give it back"
        )

    def _check_no_outside_dependents(self, batch_run_id: str, pending: list) -> None:
        """
        Refuse the revert if it would delete entities that others depend on.

        Undoing a CREATE deletes the entity, and the database's foreign keys then
        CASCADE, SET NULL or RESTRICT every row that references it. Rows created by
        this same run are fine (the revert removes them too). Anything else, such as
        individuals another run typed into a class this run created, would be
        silently deleted or detached, so nothing is changed and the conflict is raised.

        Raises:
            RevertConflictError: listing each dependent outside the run
        """
        deleted_ids = {
            event.entity_id for event in pending if event.operation == ChangeOperation.CREATE
        }
        if not deleted_ids:
            return
        outside: dict[str, list] = {}
        for ref in [
            *self._ontology_repo.find_references(sorted(deleted_ids)),
            *self._mapping_references(deleted_ids),
            *self._litmus_references(deleted_ids),
        ]:
            if ref.dependent_id not in deleted_ids:
                outside.setdefault(ref.referenced_id, []).append(ref)

        # Walk the events in the order their inverses run (newest first). When a
        # create is reached its entity gets deleted, so by then nothing may point
        # at it: neither an outside dependent that the updates undone so far
        # haven't detached, nor anything the revert itself has put back (fields
        # restored by an undone update, an entity recreated from its snapshot).
        restored: dict[str, dict] = {}  # entity -> fields the undone updates put back
        restored_type: dict[str, str] = {}
        gone: set[str] = set()  # run-created entities deleted so far
        blocking: list[tuple[str, str, str]] = []
        for event in pending:
            entity_type = self._normalize_entity_type(event.entity_type)
            if event.operation == ChangeOperation.UPDATE and event.previous_state:
                # Undoing an update of an entity that is gone (and not recreated
                # earlier in the revert) changes nothing, so it puts nothing back.
                if event.entity_id not in restored and not self._exists(
                    event.entity_id, entity_type
                ):
                    continue
                restored.setdefault(event.entity_id, {}).update(event.previous_state)
                restored_type[event.entity_id] = entity_type
            elif event.operation == ChangeOperation.DELETE:
                snapshot = dict(self._deleted_state(event))
                snapshot.pop("id", None)
                if entity_type == "class":
                    snapshot.pop("taxonomy_id", None)  # follows the scheme when restored
                restored[event.entity_id] = snapshot
                restored_type[event.entity_id] = entity_type
            elif event.operation == ChangeOperation.CREATE:
                created = event.entity_id
                for ref in outside.pop(created, []):
                    if self._still_references(ref, restored):
                        blocking.append((ref.dependent_kind, ref.dependent_id, ref.referenced_id))
                for holder, fields in restored.items():
                    if holder == created or holder in gone:
                        continue
                    if _mentions(fields.values(), created):
                        entry = (restored_type[holder], holder, created)
                        if entry not in blocking:
                            blocking.append(entry)
                gone.add(created)
        if blocking:
            raise RevertConflictError(batch_run_id, blocking)

    def _mapping_references(self, entity_ids: Collection[str]) -> list[EntityReference]:
        """
        What deleting these entities would cascade into in the mapping context:
        a mapping's rules, and the mappings from or to a taxonomy.
        """
        repo = self._mapping_repo
        if repo is None:
            return []
        found: list[EntityReference] = []
        for entity_id in sorted(entity_ids):
            if repo.get_mapping(entity_id) is not None:
                found += [
                    EntityReference(entity_id, rule.id, "mapping_rule")
                    for rule in repo.list_rules(entity_id)
                ]
            elif self._ontology_repo.get_taxonomy(entity_id) is not None:
                found += [
                    EntityReference(entity_id, mapping.id, "mapping")
                    for mapping in repo.list_mappings(entity_id)
                ]
        return found

    def _litmus_references(self, entity_ids: Collection[str]) -> list[EntityReference]:
        """
        What deleting these entities would cascade into, or orphan, in the
        litmus context: a test's attachments and examples, a taxonomy's tests,
        and the attachments on a class, predicate, individual or relationship.
        """
        repo = self._litmus_repo
        if repo is None:
            return []
        found: list[EntityReference] = []
        for entity_id in sorted(entity_ids):
            if repo.get_test(entity_id) is not None:
                found += [
                    EntityReference(entity_id, a.id, "litmus_attachment")
                    for a in repo.list_attachments(entity_id)
                ]
                found += [
                    EntityReference(entity_id, e.id, "litmus_example")
                    for e in repo.list_examples(entity_id)
                ]
                continue
            found += [
                EntityReference(entity_id, test.id, "litmus_test")
                for test in repo.list_tests(taxonomy_id=entity_id)
            ]
            for test in repo.list_tests(entity_id=entity_id):
                found += [
                    EntityReference(entity_id, a.id, "litmus_attachment")
                    for a in repo.list_attachments(test.id)
                    if a.entity_id == entity_id
                ]
        return found

    def _exists(self, entity_id: str, entity_type: str) -> bool:
        return self._current_entity(entity_id, entity_type) is not None

    def _still_references(self, ref, restored: dict[str, dict]) -> bool:
        """
        Whether the dependent still points at the referenced entity once the
        updates in `restored` are undone. A run that typed an existing individual
        into a class it created, say, takes that membership away again first.

        A class's taxonomy_id follows its scheme: undoing a scheme's move takes
        the scheme's classes back with it.
        """
        getter = {
            "taxonomy": self._ontology_repo.get_taxonomy,
            "concept_scheme": self._ontology_repo.get_concept_scheme,
            "class": self._ontology_repo.get_class,
            "individual": self._ontology_repo.get_individual,
            "property_definition": self._ontology_repo.get_property_definition,
            "attribute_definition": self._ontology_repo.get_attribute_definition,
            **self._store_getters(),
        }.get(ref.dependent_kind)
        entity = getter(ref.dependent_id) if getter is not None else None
        if entity is None:
            return True
        state = {**entity_snapshot(entity), **restored.get(ref.dependent_id, {})}
        if ref.dependent_kind == "class":
            scheme_id = state.get("concept_scheme_id")
            scheme_fields = restored.get(scheme_id, {}) if scheme_id is not None else {}
            if "taxonomy_id" in scheme_fields:
                state["taxonomy_id"] = scheme_fields["taxonomy_id"]
        state.pop("id", None)
        return _mentions(state.values(), ref.referenced_id)

    def _sync_indexes(self, entity_id: str, entity_type: str) -> None:
        """
        Bring the vector indexes in line with an entity's state after the revert.

        The revert writes through the repository, which stores text but not the
        embeddings derived from it, so (as OntologyService does after its writes)
        each surviving class, property definition and individual is re-embedded
        from its current title/description, and a deleted individual is dropped
        from the recognition index. Called once per entity after all its events
        are undone, so the final state is what gets indexed.

        Best-effort with the same contract as OntologyService's index sync: a
        failure is logged and does not fail the already-applied revert; the
        entity is unsearchable until the next reindex.
        """
        try:
            entity: Individual | Class | PropertyDefinition | None
            if entity_type == "individual":
                individual = self._ontology_repo.get_individual(entity_id)
                if individual is None:
                    if self._individual_index is not None:
                        self._individual_index.remove_individual(entity_id)
                    return
                if self._individual_index is not None:
                    self._individual_index.index_individual(
                        entity_id, individual.title, individual.description
                    )
                entity = individual
            elif entity_type == "class":
                entity = self._ontology_repo.get_class(entity_id)
            elif entity_type == "property_definition":
                entity = self._ontology_repo.get_property_definition(entity_id)
            else:
                return
            if entity is not None and self._schema_index is not None:
                self._schema_index.index_entity(entity_id, entity.title, entity.description)
        except Exception:  # noqa: BLE001 - index sync must not fail the revert
            _logger.error(
                "Vector index sync failed for %s %s after revert; not searchable until reindex.",
                entity_type,
                entity_id,
                exc_info=True,
            )

    def _invalidate_graphs(self, reverted: list) -> None:
        """
        Publish GraphInvalidated for every taxonomy after a revert that changed something.

        Every taxonomy is invalidated rather than only the ones the reverted
        entities belong to: working out an entity's taxonomy after the revert has
        deleted it (and maybe the class it hung off) would mean reading each
        entity before undoing it, and a property definition need not belong to
        any taxonomy yet its relationships appear in every graph. The graph and
        RDF caches are rebuilt for the whole workspace on any GraphInvalidated
        anyway, and a workspace has few taxonomies. Taxonomies the reverted
        events name are included too, so one the revert deleted (or a scheme's
        old home) is invalidated as well.
        """
        if self._event_publisher is None:
            return
        taxonomy_ids = {t.id for t in self._ontology_repo.list_taxonomies(limit=None)}
        for event in reverted:
            if self._normalize_entity_type(event.entity_type) == "taxonomy":
                taxonomy_ids.add(event.entity_id)
            for state in (event.previous_state, event.new_state):
                if (state or {}).get("taxonomy_id"):
                    taxonomy_ids.add(state["taxonomy_id"])
        for taxonomy_id in sorted(taxonomy_ids):
            failures = self._event_publisher.publish(
                GraphInvalidated(taxonomy_id=taxonomy_id, reason="batch_run_reverted")
            )
            if failures:
                _logger.warning(
                    "Event handlers failed for GraphInvalidated (taxonomy_id=%s): %s. "
                    "Graph caches may be stale until the next invalidation.",
                    taxonomy_id,
                    ", ".join(name for name, _ in failures),
                )

    # Entity types whose change events record a run's output rather than an
    # ontology entity. An extraction run's only event is an extraction_result
    # CREATE naming the run itself; the run record is history, so a revert
    # leaves it in place.
    _RECORD_ONLY_TYPES = frozenset({"extraction_result"})

    _REVERT_MARKER = "_reverted_"

    @staticmethod
    def _revert_reason(batch_run_id: str, event_id: str) -> str:
        """change_reason for the inverse of ``event_id`` recorded by a revert of a run."""
        return f"_reverted_from_{batch_run_id}:{event_id}"

    @staticmethod
    def _reverted_event_id(change_reason: str) -> str | None:
        """The original event id a revert's change_reason names, or None for older reverts."""
        _, sep, event_id = change_reason.rpartition(":")
        return event_id if sep and event_id else None

    def _apply_inverse(self, event, batch_run_id: str) -> bool:
        """
        Apply the inverse operation for a change event.

        Returns:
            True if applied, False if skipped due to missing entity
        """
        entity_id = event.entity_id
        entity_type = self._normalize_entity_type(event.entity_type)
        operation = event.operation

        try:
            operation_applied = False
            if operation == ChangeOperation.CREATE:
                self._refuse_if_referenced(batch_run_id, entity_id)
                operation_applied = self._inverse_create(entity_id, entity_type)
            elif operation == ChangeOperation.UPDATE:
                operation_applied = self._inverse_update(
                    entity_id, entity_type, event.previous_state
                )
            elif operation == ChangeOperation.DELETE:
                operation_applied = self._inverse_delete(
                    entity_id, entity_type, self._deleted_state(event)
                )

            if operation_applied:
                self._change_repo.record_change(
                    entity_id=entity_id,
                    entity_type=event.entity_type,
                    operation=self._inverse_operation(operation),
                    new_state={},
                    previous_state=(
                        self._deleted_state(event)
                        if operation == ChangeOperation.DELETE
                        else event.new_state
                    ),
                    change_reason=self._revert_reason(batch_run_id, event.id),
                    batch_run_id=batch_run_id,
                )
            return operation_applied
        except Exception as exc:
            _logger.error(
                f"Failed to revert event {event.id} for entity {entity_id}: {exc}",
                exc_info=exc,
            )
            raise

    @staticmethod
    def _deleted_state(event) -> dict:
        """
        Return the snapshot of a deleted entity.

        The ChangeEventRecorder stores a deletion's full snapshot in
        ``previous_state`` (``new_state`` is empty); older or hand-recorded events
        carry it in ``new_state``.
        """
        return event.new_state or event.previous_state or {}

    def _refuse_if_referenced(self, batch_run_id: str, entity_id: str) -> None:
        """
        Right before undoing a create, nothing may point at the entity any more:
        inverses run newest first, so whatever the run made or changed to point
        at it has been undone already, and anything still pointing at it is
        outside the run. Deleting it would cascade into that, so the revert is
        refused (and, in a transaction scope, rolled back).
        """
        refs = [
            *self._ontology_repo.find_references([entity_id]),
            *self._mapping_references([entity_id]),
            *self._litmus_references([entity_id]),
        ]
        if refs:
            raise RevertConflictError(
                batch_run_id, [(r.dependent_kind, r.dependent_id, r.referenced_id) for r in refs]
            )

    def _with_scheme_taxonomy(self, cls):
        """A class's taxonomy_id follows its scheme as it stands now, not as recorded."""
        scheme = self._ontology_repo.get_concept_scheme(cls.concept_scheme_id)
        if scheme is not None:
            cls.taxonomy_id = scheme.taxonomy_id
        return cls

    def _inverse_create(self, entity_id: str, entity_type: str) -> bool:
        """
        Inverse of CREATE: delete the entity.

        Returns:
            True if the entity was found and deleted, False if entity no longer exists
        """
        if entity_type == "taxonomy":
            tax = self._ontology_repo.get_taxonomy(entity_id)
            if tax:
                self._ontology_repo.delete_taxonomy(entity_id)
                return True
        elif entity_type == "concept_scheme":
            scheme = self._ontology_repo.get_concept_scheme(entity_id)
            if scheme:
                self._ontology_repo.delete_concept_scheme(entity_id)
                return True
        elif entity_type == "class":
            cls = self._ontology_repo.get_class(entity_id)
            if cls:
                self._ontology_repo.delete_class(entity_id)
                return True
        elif entity_type == "individual":
            ind = self._ontology_repo.get_individual(entity_id)
            if ind:
                self._ontology_repo.delete_individual(entity_id)
                return True
        elif entity_type == "relationship":
            rel = self._ontology_repo.get_relationship(entity_id)
            if rel:
                self._ontology_repo.delete_relationship(entity_id)
                return True
        elif entity_type == "property_definition":
            prop = self._ontology_repo.get_property_definition(entity_id)
            if prop:
                self._ontology_repo.delete_property_definition(entity_id)
                return True
        elif entity_type == "attribute_definition":
            if self._ontology_repo.get_attribute_definition(entity_id):
                self._ontology_repo.delete_attribute_definition(entity_id)
                return True
        elif entity_type == "predicate":
            if self._ontology_repo.get_predicate(entity_id):
                self._ontology_repo.delete_predicate(entity_id)
                return True
        elif entity_type in _OWN_NAMESPACE_TYPES:
            return self._store(entity_type).delete(entity_id)
        else:
            raise ValueError(f"Unknown entity type for create revert: {entity_type}")
        return False

    def _inverse_update(
        self, entity_id: str, entity_type: str, previous_state: Optional[dict]
    ) -> bool:
        """
        Inverse of UPDATE: restore previous state.

        Returns:
            True if the entity was found and restored, False if entity no longer exists
        """
        if not previous_state:
            raise ValueError(
                f"Cannot revert UPDATE for {entity_type} {entity_id}: "
                "previous_state is missing from change event"
            )

        if entity_type == "taxonomy":
            tax = self._ontology_repo.get_taxonomy(entity_id)
            if tax:
                self._restore_entity_state(tax, previous_state)
                self._ontology_repo.save_taxonomy(tax)
                return True
        elif entity_type == "concept_scheme":
            scheme = self._ontology_repo.get_concept_scheme(entity_id)
            if scheme:
                self._restore_entity_state(scheme, previous_state)
                self._ontology_repo.save_concept_scheme(scheme)
                return True
        elif entity_type == "class":
            cls = self._ontology_repo.get_class(entity_id)
            if cls:
                self._restore_entity_state(cls, previous_state)
                self._ontology_repo.save_class(self._with_scheme_taxonomy(cls))
                return True
        elif entity_type == "individual":
            ind = self._ontology_repo.get_individual(entity_id)
            if ind:
                self._restore_entity_state(ind, previous_state)
                self._ontology_repo.save_individual(ind)
                return True
        elif entity_type == "relationship":
            rel = self._ontology_repo.get_relationship(entity_id)
            if rel:
                self._restore_entity_state(rel, previous_state)
                self._ontology_repo.save_relationship(rel)
                return True
        elif entity_type == "property_definition":
            prop = self._ontology_repo.get_property_definition(entity_id)
            if prop:
                current_predicate = prop.predicate_id
                self._restore_entity_state(prop, previous_state)
                if "predicate_id" not in previous_state and "canonical_predicate" in previous_state:
                    # Recorded before predicates had ids: find it by identifier in
                    # the taxonomy of the type's current predicate.
                    prop.predicate_id = self._predicate_named(
                        previous_state["canonical_predicate"], current_predicate
                    )
                self._ontology_repo.save_property_definition(prop)
                return True
        elif entity_type == "attribute_definition":
            attr = self._ontology_repo.get_attribute_definition(entity_id)
            if attr:
                renamed_from = attr.identifier
                self._restore_entity_state(attr, previous_state)
                self._ontology_repo.save_attribute_definition(attr)
                if attr.identifier != renamed_from:
                    # A rename moved its stored values: move them back
                    move_attribute_values(self._ontology_repo, attr, renamed_from)
                return True
        elif entity_type == "predicate":
            predicate = self._ontology_repo.get_predicate(entity_id)
            if predicate:
                self._restore_entity_state(predicate, previous_state)
                self._ontology_repo.save_predicate(predicate)
                return True
        elif entity_type in _OWN_NAMESPACE_TYPES:
            current = self._store(entity_type).get(entity_id)
            if current is not None:
                # Rebuilt through the entity, so restored fields are checked
                state = {**entity_snapshot(current), **previous_state}
                self._store(entity_type).save(entity_from_snapshot(entity_type, state, entity_id))
                return True
        else:
            raise ValueError(f"Unknown entity type for update revert: {entity_type}")
        return False

    def _predicate_named(self, identifier: Any, beside: str | None) -> str | None:
        """The id of the predicate `identifier` in the taxonomy of predicate `beside`."""
        current = self._ontology_repo.get_predicate(beside) if beside else None
        if current is None or not isinstance(identifier, str):
            return beside
        found = self._ontology_repo.get_predicate_by_identifier(current.taxonomy_id, identifier)
        return found.id if found else beside

    def _inverse_delete(self, entity_id: str, entity_type: str, snapshot: dict) -> bool:
        """
        Inverse of DELETE: recreate the entity, with the same id, from its snapshot.

        Returns:
            True if the entity was successfully recreated

        Raises:
            ValueError: If the snapshot is missing, or too incomplete to rebuild
                the entity (e.g. an older minimal snapshot without class_ids)
        """
        if not snapshot:
            raise ValueError(
                f"Cannot revert DELETE for {entity_type} {entity_id}: "
                "no snapshot of the deleted entity in the change event"
            )
        if entity_type in _OWN_NAMESPACE_TYPES:
            self._store(entity_type).save(entity_from_snapshot(entity_type, snapshot, entity_id))
            return True
        savers: dict[str, Callable[[Any], Any]] = {
            "taxonomy": self._ontology_repo.save_taxonomy,
            "concept_scheme": self._ontology_repo.save_concept_scheme,
            "class": self._ontology_repo.save_class,
            "individual": self._ontology_repo.save_individual,
            "relationship": self._ontology_repo.save_relationship,
            "property_definition": self._ontology_repo.save_property_definition,
            "attribute_definition": self._ontology_repo.save_attribute_definition,
            "predicate": self._ontology_repo.save_predicate,
        }
        save = savers.get(entity_type)
        if save is None:
            raise ValueError(f"Unknown entity type for delete revert: {entity_type}")
        try:
            entity = entity_from_snapshot(entity_type, snapshot, entity_id)
            if entity_type == "class":
                entity = self._with_scheme_taxonomy(entity)
            elif entity_type == "individual" and entity.dataset_id is None:
                entity = self._with_default_dataset(entity)
            save(entity)
            return True
        except Exception as exc:
            _logger.error(f"Failed to recreate {entity_type} {entity_id}: {exc}", exc_info=exc)
            raise

    def _store(self, entity_type: str) -> EntityStore:
        store = self._stores.get(entity_type)
        if store is None:
            raise ValueError(f"Can't revert a {entity_type}: this server has no store for it")
        return store

    def _with_default_dataset(self, individual: Individual) -> Individual:
        """
        Give an individual from a snapshot taken before datasets existed the
        dataset its taxonomy uses by default.
        """
        first_class = self._ontology_repo.get_class(individual.class_ids[0])
        if first_class is not None:  # else saving it refuses the missing class
            individual.dataset_id = resolve_dataset_id(self._ontology_repo, first_class.taxonomy_id)
        return individual

    def _restore_entity_state(self, entity, state: dict) -> None:
        """Restore an entity's fields from a previous state dict."""
        for key, value in state.items():
            if not hasattr(entity, key):
                raise ValueError(f"Entity {type(entity).__name__} has no field {key}")
            if key == "external_references":
                # Change events carry references as JSON dicts (see ClassUpdated).
                value = [ExternalReference.from_dict(ref) for ref in value or []]
            elif key == "data_properties":
                # And attribute values too (see IndividualUpdated).
                value = [DataPropertyValue(**item) for item in value or []]
            elif key == "datatype" and value is not None:
                # An attribute's datatype is stored in the change event as its plain value.
                value = DataType(value)
            try:
                setattr(entity, key, value)
            except Exception as exc:
                entity_type = type(entity).__name__
                raise ValueError(f"Could not restore field {key} on {entity_type}: {exc}") from exc

    @staticmethod
    def _normalize_entity_type(entity_type: str) -> str:
        """Normalize entity type to lowercase snake_case for comparison."""
        if not entity_type:
            return entity_type
        normalized = entity_type.lower()
        normalized = normalized.replace("conceptscheme", "concept_scheme")
        normalized = normalized.replace("propertydefinition", "property_definition")
        normalized = normalized.replace("attributedefinition", "attribute_definition")
        return normalized

    @staticmethod
    def _inverse_operation(operation: ChangeOperation) -> ChangeOperation:
        """Return the inverse operation."""
        if operation == ChangeOperation.CREATE:
            return ChangeOperation.DELETE
        elif operation == ChangeOperation.DELETE:
            return ChangeOperation.CREATE
        else:
            return ChangeOperation.UPDATE

    @staticmethod
    def _update_summary(event, summary: dict) -> None:
        """Update summary counts based on the event being reverted."""
        entity_type = RevertService._normalize_entity_type(event.entity_type)
        operation = event.operation

        if operation == ChangeOperation.CREATE:
            if entity_type == "taxonomy":
                summary["taxonomies_deleted"] += 1
            elif entity_type == "concept_scheme":
                summary["concept_schemes_deleted"] += 1
            elif entity_type == "class":
                summary["classes_deleted"] += 1
            elif entity_type == "individual":
                summary["individuals_deleted"] += 1
            elif entity_type == "relationship":
                summary["relationships_deleted"] += 1
            elif entity_type == "property_definition":
                summary["properties_deleted"] += 1
        elif operation == ChangeOperation.DELETE:
            summary["entities_restored"] += 1
        elif operation == ChangeOperation.UPDATE:
            summary["entities_restored"] += 1


@dataclass
class RevertResult:
    """Result of a revert operation with detailed summary."""

    run_id: str
    events_reverted: int
    classes_deleted: int = 0
    individuals_deleted: int = 0
    relationships_deleted: int = 0
    properties_deleted: int = 0
    taxonomies_deleted: int = 0
    concept_schemes_deleted: int = 0
    entities_restored: int = 0


@dataclass
class OverwrittenEdit:
    """A field edited after a run applied it, which reverting the run in place would overwrite."""

    entity_id: str
    entity_type: str
    label: str
    field: str
    applied_value: Any
    current_value: Any
