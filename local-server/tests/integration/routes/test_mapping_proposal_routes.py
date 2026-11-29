"""
Route and tool tests (#1752): an agent proposes a C4 rule change through the
propose_changes tool, a person decides it over REST, applying it changes the
stored rule, and reverting the proposal undoes it. Refusals come back as 422
by seq (REST) or stored false (the tool).
"""

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.chat.proposal_tools import GetProposalTool, ProposeChangesTool
from adapters.web.proposals_routes import router
from domain.versioning.proposals import ProposalSource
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
    app.include_router(router)
    app.state.proposal_service = world.service
    return TestClient(app)


def _rule_update(seq, rule_id, params):
    return {
        "seq": seq,
        "op": "update",
        "kind": "mapping_rule",
        "target_id": rule_id,
        "fields": {"params": params},
    }


def test_an_agent_proposes_a_rule_change_a_person_applies_and_reverts_it(world, client):
    _, rules = world.a_mapping()
    rule = rules[1]
    params = {**rule.params, "target_class": world.external.id}
    outcome = ProposeChangesTool(world.service, ProposalSource.MCP).run(
        {
            "taxonomy_id": world.dr.id,
            "title": "Non-human actors are external systems",
            "operations": [_rule_update(1, rule.id, params)],
        }
    )
    payload = json.loads(outcome.content)
    assert payload["stored"] is True, payload
    proposal_id = payload["id"]
    assert payload["operations"][0]["scope"] == "breaking"

    shown = json.loads(
        GetProposalTool(world.service, ProposalSource.MCP).run({"id": proposal_id}).content
    )
    operation = shown["operations"][0]
    assert (operation["kind"], operation["fields"]) == ("mapping_rule", {"params": params})

    applied = client.post(
        f"/api/proposals/{proposal_id}/apply", json={"operation_ids": [operation["id"]]}
    )
    assert applied.status_code == 200, applied.text
    assert applied.json()["operations"][0]["status"] == "applied"
    assert world.mapping_repo.get_rule(rule.id).params == params

    reverted = client.post(f"/api/proposals/{proposal_id}/revert")
    assert reverted.status_code == 200, reverted.text
    assert world.mapping_repo.get_rule(rule.id).params == rule.params


def test_a_rule_create_over_rest(world, client):
    mapping, _ = world.a_mapping()
    response = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.dr.id,
            "title": "Personas are people",
            "source": "user",
            "operations": [
                {
                    "seq": 1,
                    "op": "create",
                    "kind": "mapping_rule",
                    "fields": {
                        "mapping_id": mapping.id,
                        "kind": "identity",
                        "params": {"predicate": world.serves.id, "target_class": world.person.id},
                    },
                }
            ],
        },
    )
    assert response.status_code == 201, response.text
    (operation,) = response.json()["operations"]
    assert operation["scope"] == "additive"
    client.post(
        f"/api/proposals/{response.json()['id']}/reject",
        json={"operation_ids": [operation["id"]], "note": "not yet"},
    )
    assert [r.kind.value for r in world.mapping_repo.list_rules(mapping.id)] == [
        "element",
        "element",
    ]


def test_refusals_are_422_by_seq(world, client):
    mapping, rules = world.a_mapping()
    response = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.dr.id,
            "title": "Wrong side",
            "source": "user",
            "operations": [
                _rule_update(1, rules[0].id, {**rules[0].params, "source_class": world.person.id}),
                {
                    "seq": 2,
                    "op": "move",
                    "kind": "mapping",
                    "target_id": mapping.id,
                    "fields": {"title": "x"},
                },
            ],
        },
    )
    assert response.status_code == 422, response.text
    codes = {(e["seq"], e["code"]) for e in response.json()["detail"]["errors"]}
    assert codes == {(1, "invalid_reference"), (2, "invalid")}


def test_the_tool_refuses_a_rule_on_another_taxonomys_mapping(world):
    _, rules = world.a_mapping()
    outcome = ProposeChangesTool(world.service, ProposalSource.MCP).run(
        {
            "taxonomy_id": world.c4.id,
            "title": "Wrong taxonomy",
            "operations": [
                {"seq": 1, "op": "delete", "kind": "mapping_rule", "target_id": rules[0].id}
            ],
        }
    )
    payload = json.loads(outcome.content)
    assert payload["stored"] is False
    assert payload["operations"][0]["code"] == "wrong_taxonomy"


def test_the_tool_description_says_how_to_write_a_rule():
    description = ProposeChangesTool.description
    assert "Kind mapping_rule" in description
    assert "- mapping_rule: create kind*, mapping_id*, params*" in description
