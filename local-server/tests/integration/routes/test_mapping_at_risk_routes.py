"""
Route tests (#1868): GET /api/mappings/{id}/at-risk lists the rules (and settings)
of a mapping that an open proposal's pending or failed delete, or allowed-value
removal, would orphan, each with its proposal and operation.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.web.mapping_routes import router as mapping_router
from domain.versioning.proposals import OperationDraft
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from tests.integration.versioning.test_mapping_proposals import (  # noqa: F401 - fixtures
    World,
    session_factory,
)


@pytest.fixture()
def world(session_factory):  # noqa: F811
    return World(session_factory)


@pytest.fixture()
def client(world):
    app = FastAPI()
    app.include_router(mapping_router)
    app.state.mapping_service = world.mappings
    app.state.proposal_service = world.service
    return TestClient(app)


def delete(seq, kind, target_id):
    return OperationDraft(seq, T.DELETE, kind, target_id=target_id)


def at_risk(client, mapping_id):
    response = client.get(f"/api/mappings/{mapping_id}/at-risk")
    assert response.status_code == 200, response.text
    return response.json()


def test_a_pending_delete_flags_the_rules_that_name_it(world, client):
    mapping, rules = world.a_mapping()
    proposal = world.propose(delete(1, K.CLASS, world.persona.id))

    body = at_risk(client, mapping.id)
    assert body["mapping_id"] == mapping.id and body["total"] == 1
    risk = body["risks"][0]
    assert risk["proposal_id"] == proposal.id and risk["proposal_title"] == "C4 mapping"
    assert risk["taxonomy_id"] == world.dr.id
    assert (risk["seq"], risk["op"], risk["kind"], risk["status"]) == (
        1,
        "delete",
        "class",
        "pending",
    )
    assert risk["target_id"] == world.persona.id and risk["target_title"] == "Persona"
    assert risk["operation_id"] == proposal.operations[0].id
    assert risk["use"]["rule_id"] == rules[0].id and risk["use"]["role"] == "source_class"
    assert risk["use"]["fixed_by_seq"] is None
    # The fixes go in that proposal (the rule is on its taxonomy), ahead of the delete
    fixes = risk["use"]["suggested_fixes"]
    assert fixes and all(f["in_this_proposal"] for f in fixes)
    assert {f["operation"]["seq"] for f in fixes} == {0}


def test_an_allowed_value_removal_and_a_class_delete_with_its_attributes(world, client):
    mapping, rules = world.a_mapping()
    narrowed = world.propose(
        OperationDraft(
            1,
            T.UPDATE,
            K.ATTRIBUTE,
            target_id=world.actor_type.id,
            fields={"allowed_values": ["system"]},
        )
    )
    dropped = world.propose(delete(1, K.CLASS, world.actor.id))

    risks = at_risk(client, mapping.id)["risks"]
    # Newest proposal first: the class delete names the rule by its class and its attribute
    assert [(r["proposal_id"], r["use"]["entity_id"]) for r in risks] == [
        (dropped.id, world.actor.id),
        (dropped.id, world.actor_type.id),
        (narrowed.id, world.actor_type.id),
    ]
    assert {r["use"]["rule_id"] for r in risks} == {rules[1].id}
    assert risks[2]["use"]["detail"] == "its guard tests human"


def test_a_failed_operation_counts_and_another_mapping_is_left_out(world, client):
    mapping, rules = world.a_mapping()
    other = world.propose(
        world.mapping_draft(ref="other", identifier="other", title="Other"),
        world.rule_draft(2, world.element(world.persona.id, world.external.id), mapping="$other"),
    )
    world.apply_all(other)
    proposal = world.propose(delete(1, K.CLASS, world.persona.id))
    failed = world.apply_all(proposal)
    assert failed.operations[0].status.value == "failed"

    risks = at_risk(client, mapping.id)["risks"]
    assert [(r["status"], r["use"]["rule_id"]) for r in risks] == [("failed", rules[0].id)]
    assert all(r["use"]["mapping_id"] == mapping.id for r in risks)


def test_a_closed_proposal_and_an_unrelated_delete_are_left_out(world, client):
    mapping, _ = world.a_mapping()
    world.propose(delete(1, K.PREDICATE, world.serves.id))
    withdrawn = world.propose(delete(1, K.CLASS, world.persona.id))
    world.service.withdraw(withdrawn.id)

    assert at_risk(client, mapping.id) == {"mapping_id": mapping.id, "risks": [], "total": 0}


def test_a_fix_in_the_same_proposal_is_marked(world, client):
    mapping, rules = world.a_mapping()
    world.propose(
        delete(1, K.MAPPING_RULE, rules[0].id),
        delete(2, K.CLASS, world.persona.id),
    )

    risks = at_risk(client, mapping.id)["risks"]
    assert [(r["seq"], r["use"]["fixed_by_seq"]) for r in risks] == [(2, 1)]
    assert risks[0]["use"]["suggested_fixes"] == []


def test_an_unknown_mapping(client):
    assert client.get("/api/mappings/nope/at-risk").status_code == 404
