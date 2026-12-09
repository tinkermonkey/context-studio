"""Unit tests for planning a reversal from change events (#1667)."""

import os
import sys

sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)

from datetime import datetime, timezone
from itertools import count

import pytest

from domain.versioning.proposals import (
    OperationKind,
    OperationType,
    ProposedOperation,
    ChangeScope,
)
from domain.versioning.proposal_service import DATA_FIELD, OPERATION_FIELDS
from domain.versioning.entities import ChangeEvent
from domain.versioning.reversal import plan_reversal
from domain.versioning.value_objects import ChangeOperation

_ids = count(1)


def _event(entity_id, entity_type, operation, new_state=None, previous_state=None):
    return ChangeEvent(
        id=f"e{next(_ids)}",
        entity_id=entity_id,
        entity_type=entity_type,
        operation=operation,
        new_state=new_state or {},
        previous_state=previous_state,
        timestamp=datetime.now(timezone.utc),
    )


def _plan(events, entities):
    """The plan for events (newest first) when `entities` are what exists now."""
    return plan_reversal(
        events,
        lambda kind, entity_id: entities.get((kind.value, entity_id)),
        DATA_FIELD,
        lambda kind: OPERATION_FIELDS[kind].update,
    )


def test_a_create_is_deleted_with_its_current_fields_as_the_base():
    now = {"id": "c1", "title": "Kit"}
    plan = _plan(
        [_event("c1", "class", ChangeOperation.CREATE, {"title": "Kit"})], {("class", "c1"): now}
    )

    [operation] = plan.operations
    assert (operation.seq, operation.op, operation.kind) == (
        1,
        OperationType.DELETE,
        OperationKind.CLASS,
    )
    assert (operation.target_id, operation.base) == ("c1", now)
    assert operation.scope is ChangeScope.BREAKING
    assert (plan.skipped, plan.unplanned) == (0, [])


def test_a_delete_is_restored_with_the_snapshots_id_and_fields():
    snapshot = {"id": "c1", "title": "Kit", "concept_scheme_id": "s1", "embedding": [0.1]}
    plan = _plan([_event("c1", "class", ChangeOperation.DELETE, previous_state=snapshot)], {})

    [operation] = plan.operations
    assert operation.restore
    assert (operation.op, operation.target_id) == (OperationType.CREATE, "c1")
    assert operation.fields == {"id": "c1", "title": "Kit", "concept_scheme_id": "s1"}


def test_an_update_is_set_back_to_its_previous_values_over_the_current_ones():
    plan = _plan(
        [
            _event(
                "c1",
                "class",
                ChangeOperation.UPDATE,
                {"description": "B"},
                {"description": "A"},
            )
        ],
        {("class", "c1"): {"id": "c1", "description": "B"}},
    )

    [operation] = plan.operations
    assert operation.op is OperationType.UPDATE
    assert operation.fields == {"description": "A"}
    assert operation.base == {"description": "B"}
    assert operation.scope is ChangeScope.EDITORIAL


def test_operations_run_newest_event_first_and_are_numbered_from_one():
    events = [
        _event("r1", "relationship", ChangeOperation.CREATE, {}),
        _event("c1", "class", ChangeOperation.CREATE, {}),
    ]
    entities = {("relationship", "r1"): {"id": "r1"}, ("class", "c1"): {"id": "c1"}}

    plan = _plan(events, entities)

    assert [(o.seq, o.kind) for o in plan.operations] == [
        (1, OperationKind.RELATIONSHIP),
        (2, OperationKind.CLASS),
    ]


def test_a_class_move_is_a_move_and_the_rest_of_an_update_an_update():
    event = _event(
        "c1",
        "class",
        ChangeOperation.UPDATE,
        {"parent_class_id": "p2", "description": "B"},
        {"parent_class_id": "p1", "description": "A"},
    )
    now = {"id": "c1", "parent_class_id": "p2", "description": "B"}

    plan = _plan([event], {("class", "c1"): now})

    moved, updated = plan.operations
    assert (moved.op, moved.fields, moved.base) == (
        OperationType.MOVE,
        {"parent_class_id": "p1"},
        {"parent_class_id": "p2"},
    )
    assert (updated.op, updated.fields) == (OperationType.UPDATE, {"description": "A"})


def test_attribute_values_an_update_added_are_removed_and_changed_ones_set_back():
    event = _event(
        "i1",
        "individual",
        ChangeOperation.UPDATE,
        {
            "data_properties": [
                {"property_identifier": "colour", "value": "red", "datatype": None},
                {"property_identifier": "size", "value": 3, "datatype": None},
            ]
        },
        {"data_properties": [{"property_identifier": "colour", "value": "blue", "datatype": None}]},
    )
    now = {
        "id": "i1",
        "data_properties": [
            {"property_identifier": "colour", "value": "red", "datatype": None},
            {"property_identifier": "size", "value": 3, "datatype": None},
        ],
    }

    plan = _plan([event], {("individual", "i1"): now})

    [operation] = plan.operations
    assert operation.fields == {DATA_FIELD: {"size": None, "colour": "blue"}}
    assert operation.base == {DATA_FIELD: {"size": 3, "colour": "red"}}


def test_a_cascaded_delete_restores_the_values_the_run_found_not_the_ones_it_set():
    """
    The run updated relationship r1's attributes, then deleted individual i1,
    which cascaded to r1 with a snapshot holding the new attributes.
    """
    events = [
        _event("i1", "individual", ChangeOperation.DELETE, previous_state={"id": "i1"}),
        _event(
            "r1",
            "relationship",
            ChangeOperation.DELETE,
            previous_state={"id": "r1", "attributes": {"since": "2026"}, "source_id": "i1"},
        ),
        _event(
            "r1",
            "relationship",
            ChangeOperation.UPDATE,
            {"attributes": {"since": "2026"}},
            {"attributes": {"since": "2020"}},
        ),
    ]

    plan = _plan(events, {})

    restore_i, restore_r = plan.operations
    assert (restore_i.target_id, restore_r.target_id) == ("i1", "r1")
    assert restore_r.fields == {"id": "r1", "attributes": {"since": "2020"}, "source_id": "i1"}
    assert plan.skipped == 1  # the update: there is nothing left to set back


def test_several_updates_before_a_delete_set_the_oldest_values_back():
    events = [
        _event("c1", "class", ChangeOperation.DELETE, previous_state={"id": "c1", "title": "C"}),
        _event("c1", "class", ChangeOperation.UPDATE, {"title": "C"}, {"title": "B"}),
        _event("c1", "class", ChangeOperation.UPDATE, {"title": "B"}, {"title": "A"}),
    ]

    [restore] = _plan(events, {}).operations

    assert restore.fields["title"] == "A"


def test_updates_of_other_entities_do_not_leak_into_a_restore():
    events = [
        _event("c1", "class", ChangeOperation.DELETE, previous_state={"id": "c1", "title": "C"}),
        _event("c2", "class", ChangeOperation.UPDATE, {"title": "Y"}, {"title": "X"}),
    ]

    [restore] = _plan(events, {("class", "c2"): {"id": "c2", "title": "Y"}}).operations[:1]

    assert restore.fields == {"id": "c1", "title": "C"}


def test_what_is_already_undone_or_gone_is_skipped_not_planned():
    events = [
        _event("gone", "class", ChangeOperation.CREATE, {}),
        _event("back", "class", ChangeOperation.DELETE, previous_state={"id": "back"}),
        _event("same", "class", ChangeOperation.UPDATE, {"description": "B"}, {"description": "A"}),
    ]
    entities = {("class", "back"): {"id": "back"}, ("class", "same"): {"description": "A"}}

    plan = _plan(events, entities)

    assert plan.operations == []
    assert (plan.skipped, plan.unplanned) == (3, [])


def test_an_entity_the_run_made_and_deleted_again_is_left_alone():
    events = [
        _event("k", "class", ChangeOperation.DELETE, previous_state={"id": "k", "title": "Kit"}),
        _event("k", "class", ChangeOperation.UPDATE, {"description": "B"}, {"description": "A"}),
        _event("k", "class", ChangeOperation.CREATE, {"title": "Kit"}),
    ]

    plan = _plan(events, {})

    assert plan.operations == []
    assert plan.skipped == 3


def test_an_update_of_an_entity_the_run_made_is_left_to_its_deletion():
    events = [
        _event("k", "class", ChangeOperation.UPDATE, {"description": "B"}, {"description": "A"}),
        _event("k", "class", ChangeOperation.CREATE, {"title": "Kit"}),
    ]

    plan = _plan(events, {("class", "k"): {"id": "k", "description": "B"}})

    assert [o.op for o in plan.operations] == [OperationType.DELETE]
    assert plan.skipped == 1


@pytest.mark.parametrize(
    "event, reason",
    [
        (
            _event("x", "extraction_thing", ChangeOperation.CREATE, {}),
            "not a proposal's to change",
        ),
        (_event("c1", "class", ChangeOperation.DELETE), "no snapshot to restore"),
        (
            _event("c1", "class", ChangeOperation.UPDATE, {"version": 2, "nope": 1}, {"nope": 0}),
            "can't set nope",
        ),
        (
            _event(
                "r1",
                "relationship",
                ChangeOperation.UPDATE,
                {"property_definition_id": "p2"},
                {"property_definition_id": "p1"},
            ),
            "can't set property_definition_id",
        ),
    ],
)
def test_an_event_no_proposal_can_undo_is_listed_not_dropped(event, reason):
    entities = {("class", "c1"): {"id": "c1"}, ("relationship", "r1"): {"id": "r1"}}
    if event.entity_id == "c1" and event.operation == ChangeOperation.DELETE:
        entities = {}

    plan = _plan([event], entities)

    assert plan.operations == []
    [problem] = plan.unplanned
    assert reason in problem


def test_only_a_reversal_creates_with_a_target_id():
    assert ProposedOperation(
        seq=1, op=OperationType.CREATE, kind=OperationKind.CLASS, target_id="c1"
    ).restore
    assert not ProposedOperation(seq=1, op=OperationType.CREATE, kind=OperationKind.CLASS).restore
    with pytest.raises(ValueError, match="takes no ref"):
        ProposedOperation(
            seq=1, op=OperationType.CREATE, kind=OperationKind.CLASS, target_id="c1", ref="kit"
        )


@pytest.mark.parametrize("kind", ["class", "attribute_definition", "predicate"])
def test_a_rename_is_set_back_to_its_old_identifier(kind):
    """#1893: identifier is an updatable field of a class, attribute and predicate."""
    plan = _plan(
        [_event("x1", kind, ChangeOperation.UPDATE, {"identifier": "new"}, {"identifier": "old"})],
        {
            (k.value, "x1"): {"id": "x1", "identifier": "new"}
            for k in (OperationKind.CLASS, OperationKind.ATTRIBUTE, OperationKind.PREDICATE)
        },
    )

    [operation] = plan.operations
    assert operation.op is OperationType.UPDATE
    assert operation.fields == {"identifier": "old"}


@pytest.mark.parametrize(
    "entity_type, kind",
    [
        ("mapping", OperationKind.MAPPING),
        ("mapping_rule", OperationKind.MAPPING_RULE),
        ("litmus_test", OperationKind.LITMUS_TEST),
        ("litmus_attachment", OperationKind.LITMUS_ATTACHMENT),
        ("litmus_example", OperationKind.LITMUS_EXAMPLE),
    ],
)
def test_what_other_contexts_own_is_reversed_too(entity_type, kind):
    """#2078: a mapping's or a litmus test's changes are undone like an entity's."""
    plan = _plan(
        [_event("m1", entity_type, ChangeOperation.CREATE, {"identifier": "m"})],
        {(kind.value, "m1"): {"id": "m1", "identifier": "m"}},
    )

    [operation] = plan.operations
    assert (operation.op, operation.kind, operation.target_id) == (
        OperationType.DELETE,
        kind,
        "m1",
    )
    assert plan.unplanned == []


def test_a_relationship_type_gets_its_predicate_back_by_name():
    """predicate_id follows canonical_predicate: setting the name back is enough."""
    event = _event(
        "p1",
        "property_definition",
        ChangeOperation.UPDATE,
        {"canonical_predicate": "beside", "predicate_id": "q2"},
        {"canonical_predicate": "near", "predicate_id": "q1"},
    )
    now = {"id": "p1", "canonical_predicate": "beside", "predicate_id": "q2"}

    plan = _plan([event], {("property", "p1"): now})

    [operation] = plan.operations
    assert operation.fields == {"canonical_predicate": "near"}
    assert plan.unplanned == []


def test_a_relationship_moved_is_moved_back():
    event = _event(
        "r1", "relationship", ChangeOperation.UPDATE, {"source_id": "b"}, {"source_id": "a"}
    )
    now = {"id": "r1", "source_id": "b", "target_id": "c", "property_definition_id": "p1"}

    [operation] = _plan([event], {("relationship", "r1"): now}).operations

    assert (operation.op, operation.fields, operation.base) == (
        OperationType.MOVE,
        {"source_id": "a"},
        {"source_id": "b"},
    )


def test_a_move_that_needs_a_restore_runs_after_it():
    """A rule's delete closes the gap it leaves: its sibling moves back once it is back."""
    snapshot = {"id": "r0", "mapping_id": "m1", "position": 0, "kind": "element"}
    events = [
        _event("r1", "mapping_rule", ChangeOperation.UPDATE, {"position": 0}, {"position": 1}),
        _event("r0", "mapping_rule", ChangeOperation.DELETE, previous_state=snapshot),
    ]
    now = {("mapping_rule", "r1"): {"id": "r1", "position": 0}}

    plan = _plan(events, now)

    assert [(o.seq, o.op, o.target_id) for o in plan.operations] == [
        (1, OperationType.CREATE, "r0"),
        (2, OperationType.MOVE, "r1"),
    ]


def test_a_reversed_types_relationships_are_swapped_back_by_the_type_alone():
    """Setting a type's domain and range back swaps its relationships' ends back."""
    pair = {"domain_class_id": "A", "range_class_id": "B"}
    swapped = {"domain_class_id": "B", "range_class_id": "A"}
    mirror = {"id": "r2", "source_id": "y", "target_id": "x", "property_definition_id": "p1"}
    events = [
        _event("r2", "relationship", ChangeOperation.CREATE, {"source_id": "x"}),
        _event(
            "r1",
            "relationship",
            ChangeOperation.UPDATE,
            {"source_id": "y", "target_id": "x"},
            {"source_id": "x", "target_id": "y"},
        ),
        _event(
            "r2",
            "relationship",
            ChangeOperation.DELETE,
            previous_state={**mirror, "source_id": "x", "target_id": "y"},
        ),
        _event("p1", "property_definition", ChangeOperation.UPDATE, swapped, pair),
    ]
    now = {
        ("property", "p1"): {"id": "p1", **swapped},
        ("relationship", "r1"): {
            "id": "r1",
            "source_id": "y",
            "target_id": "x",
            "property_definition_id": "p1",
        },
        ("relationship", "r2"): mirror,
    }

    plan = _plan(events, now)

    [operation] = plan.operations
    assert (operation.op, operation.kind, operation.fields) == (
        OperationType.UPDATE,
        OperationKind.PROPERTY,
        pair,
    )
    assert plan.skipped == 3
