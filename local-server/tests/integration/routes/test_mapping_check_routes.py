"""
Route and tool tests (#1753): GET /api/mappings/{id}/check and the check_mapping
tool report what is wrong with a mapping, and a delete that would orphan a rule
shows mapping_in_use (the rules and the order to fix them in) on the proposal
over REST and from propose_changes.
"""

import asyncio
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.chat.mapping_tools import build_mapping_tools
from adapters.chat.proposal_tools import ProposeChangesTool
from adapters.web.mapping_routes import router as mapping_router
from adapters.web.proposals_routes import router as proposal_router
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
    app.include_router(mapping_router)
    app.include_router(proposal_router)
    app.state.mapping_service = world.mappings
    app.state.proposal_service = world.service
    return TestClient(app)


def call(world, **args):
    tool = {t.spec.name: t for t in build_mapping_tools(world.mappings)}["check_mapping"]
    outcome = asyncio.run(tool.execute(args))
    return outcome, json.loads(outcome.content)


def break_the_mapping(world):
    """Direct writes that proposals would have flagged: a class gone, a guard value gone."""
    world.repo.delete_class(world.persona.id)
    world.ontology.update_attribute_definition(world.actor_type.id, allowed_values=["system"])


def test_check_over_rest_reports_each_kind_of_problem(world, client):
    mapping, rules = world.a_mapping()
    world.mappings.create_rule(
        mapping_id=mapping.id,
        kind="element",
        params=world.element(world.actor.id, world.external.id),
    )
    world.mappings.create_rule(
        mapping_id=mapping.id,
        kind="element",
        params=world.element(world.actor.id, world.person.id),
    )
    break_the_mapping(world)

    response = client.get(f"/api/mappings/{mapping.id}/check")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is False and body["rules_checked"] == 4
    assert [(p["kind"], p["rule_id"]) for p in body["problems"]] == [
        ("broken_reference", rules[0].id),
        ("guard_value_not_allowed", rules[1].id),
        ("unreachable_rule", body["problems"][2]["rule_id"]),
    ]
    unreachable = body["problems"][2]
    assert unreachable["shadowed_by_rule_id"] is not None
    assert unreachable["rule_kind"] == "element" and unreachable["role"] == "source_class"


def test_check_over_rest_for_a_sound_mapping_and_a_missing_one(world, client):
    mapping, _ = world.a_mapping()
    sound = client.get(f"/api/mappings/{mapping.id}/check").json()
    assert sound == {"mapping_id": mapping.id, "rules_checked": 2, "ok": True, "problems": []}
    assert client.get("/api/mappings/nope/check").status_code == 404


def test_the_check_mapping_tool_returns_the_same_report(world, client):
    mapping, _ = world.a_mapping()
    break_the_mapping(world)
    outcome, report = call(world, mapping_id=mapping.id)
    assert report == client.get(f"/api/mappings/{mapping.id}/check").json()
    assert "2 problem(s)" in outcome.summary

    missing, _ = call(world, mapping_id="nope")
    assert "No mapping found with id 'nope'" in missing.content


def test_the_tool_for_a_sound_mapping(world):
    mapping, _ = world.a_mapping()
    outcome, report = call(world, mapping_id=mapping.id)
    assert report["ok"] is True and "no problems" in outcome.summary


def test_a_delete_a_rule_names_shows_mapping_in_use_over_rest(world, client):
    mapping, rules = world.a_mapping()
    created = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.c4.id,
            "title": "Drop Person",
            "operations": [
                {"seq": 1, "op": "delete", "kind": "class", "target_id": world.person.id}
            ],
        },
    )
    assert created.status_code == 201, created.text
    proposal = created.json()
    in_use = proposal["operations"][0]["mapping_in_use"]
    assert {u["rule_id"] for u in in_use["uses"]} == {r.id for r in rules}
    assert {u["owner_taxonomy_title"] for u in in_use["uses"]} == {"DR spec"}
    assert in_use["order"][0].startswith("Propose the fix on taxonomy DR spec")
    assert in_use["order"][-1].startswith("Then apply this operation again")

    applied = client.post(
        f"/api/proposals/{proposal['id']}/apply",
        json={"operation_ids": [proposal["operations"][0]["id"]]},
    )
    assert applied.status_code == 200, applied.text
    operation = applied.json()["operations"][0]
    assert operation["status"] == "failed"
    assert operation["reason"].startswith("mapping_in_use: ")
    assert operation["mapping_in_use"]["uses"]


def test_propose_changes_dry_run_says_what_it_would_refuse(world):
    world.a_mapping()
    outcome = ProposeChangesTool(world.service, ProposalSource.MCP).run(
        {
            "taxonomy_id": world.c4.id,
            "title": "Drop Person",
            "dry_run": True,
            "operations": [
                {"seq": 1, "op": "delete", "kind": "class", "target_id": world.person.id}
            ],
        }
    )
    payload = json.loads(outcome.content)
    operation = payload["operations"][0]
    assert operation["auto_apply"] is False
    assert operation["mapping_in_use"]["order"][0].startswith("Propose the fix on taxonomy")
    assert "mapping_in_use" in payload["next"]
