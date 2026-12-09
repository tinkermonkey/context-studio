"""
Integration test (#1365): relationship attributes changed through a proposal on
real SQLite are recorded with their old and new values, and reverting the
proposal restores them atomically.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from domain.versioning.proposals import OperationDraft, OperationKind as K
from domain.versioning.proposals import OperationStatus, ProposalSource
from domain.versioning.proposals import OperationType as T
from tests.integration.versioning.test_proposal_service import parts, session_factory  # noqa: F401
from tests.utils.reverted_proposals import revert


def test_relationship_attribute_changes_revert_atomically(parts):  # noqa: F811
    """An attributes update, a create with attributes and a delete all revert."""
    ontology, repo, change_repo, service = parts
    taxonomy = ontology.create_taxonomy(title="House")
    kinds = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Kinds")
    activity = ontology.create_class(kinds.id, "Activity")
    resource = ontology.create_class(kinds.id, "Resource")
    requires = ontology.create_property_definition("requires", "requires")
    for name, datatype in (("quantity", "number"), ("unit", "string"), ("optional", "boolean")):
        ontology.create_attribute_definition(
            None, name, name, datatype, property_definition_id=requires.id
        )
    hang = ontology.create_individual(activity.id, "Hang a picture")
    hooks = ontology.create_individual(resource.id, "Picture hooks")
    hammer = ontology.create_individual(resource.id, "Hammer")
    level = ontology.create_individual(resource.id, "Level")
    to_hooks = ontology.create_relationship(
        hang.id, hooks.id, requires.id, attributes={"quantity": 2, "unit": "each"}
    )
    to_level = ontology.create_relationship(
        hang.id, level.id, requires.id, attributes={"optional": True}
    )

    proposal = service.propose(
        taxonomy.id,
        "Kit",
        [
            OperationDraft(
                1, T.UPDATE, K.RELATIONSHIP, to_hooks.id, fields={"attributes": {"quantity": 3}}
            ),
            OperationDraft(
                2,
                T.CREATE,
                K.RELATIONSHIP,
                fields={
                    "source_id": hang.id,
                    "target_id": hammer.id,
                    "property_definition_id": requires.id,
                    "attributes": {"quantity": 1},
                },
            ),
            OperationDraft(3, T.DELETE, K.RELATIONSHIP, to_level.id),
        ],
        ProposalSource.BUNDLE,
    )
    applied = service.apply(proposal.id, [o.id for o in proposal.operations])
    assert [o.status for o in applied.operations] == [OperationStatus.APPLIED] * 3
    assert repo.get_relationship(to_hooks.id).attributes == {"quantity": 3}
    events = change_repo.get_changes(batch_run_id=proposal.id, limit=None).events
    [update] = [e for e in events if e.entity_id == to_hooks.id]
    assert update.previous_state == {"attributes": {"quantity": 2, "unit": "each"}}
    assert update.new_state == {"attributes": {"quantity": 3}}
    [created] = [e for e in events if e.entity_id == applied.operations[1].result_entity_id]
    assert created.new_state["attributes"] == {"quantity": 1}

    revert(service, proposal.id)

    assert repo.get_relationship(to_hooks.id).attributes == {"quantity": 2, "unit": "each"}
    assert repo.get_relationship(to_level.id).attributes == {"optional": True}
    assert repo.list_relationships(source_id=hang.id, target_id=hammer.id, limit=None) == []


def test_a_relationship_moves_to_other_ends_that_fit_and_back(parts):  # noqa: F811
    """#2078: a move keeps the relationship's id; a misfit or a duplicate fails."""
    ontology, repo, _, service = parts
    taxonomy = ontology.create_taxonomy(title="House")
    kinds = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Kinds")
    activity = ontology.create_class(kinds.id, "Activity")
    resource = ontology.create_class(kinds.id, "Resource")
    requires = ontology.create_property_definition(
        "requires", "requires", domain_class_id=activity.id, range_class_id=resource.id
    )
    hang = ontology.create_individual(activity.id, "Hang a picture")
    hooks = ontology.create_individual(resource.id, "Picture hooks")
    hammer = ontology.create_individual(resource.id, "Hammer")
    to_hooks = ontology.create_relationship(hang.id, hooks.id, requires.id)
    ontology.create_relationship(hang.id, hammer.id, requires.id)

    proposal = service.propose(
        taxonomy.id,
        "Moves",
        [
            # the triple is there already
            OperationDraft(1, T.MOVE, K.RELATIONSHIP, to_hooks.id, fields={"target_id": hammer.id}),
            # a resource can't require
            OperationDraft(2, T.MOVE, K.RELATIONSHIP, to_hooks.id, fields={"source_id": hammer.id}),
        ],
        ProposalSource.BUNDLE,
    )
    duplicate, misfit = service.apply(proposal.id, [o.id for o in proposal.operations]).operations
    assert (duplicate.status, misfit.status) == (OperationStatus.FAILED, OperationStatus.FAILED)
    assert "already there" in duplicate.reason

    level = ontology.create_individual(resource.id, "Level")
    moved = service.propose(
        taxonomy.id,
        "Move",
        [OperationDraft(1, T.MOVE, K.RELATIONSHIP, to_hooks.id, fields={"target_id": level.id})],
        ProposalSource.BUNDLE,
    )
    [operation] = service.apply(moved.id, [moved.operations[0].id]).operations
    assert operation.status is OperationStatus.APPLIED, operation.reason
    assert repo.get_relationship(to_hooks.id).target_id == level.id

    revert(service, moved.id)

    assert repo.get_relationship(to_hooks.id).target_id == hooks.id
