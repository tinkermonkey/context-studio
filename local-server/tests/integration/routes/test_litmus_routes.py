"""
Route and tool tests (#1993): a person proposes a litmus test with its
attachments and examples over REST, applies it, and reads it back over
GET /api/litmus-tests and through the read tools agents use.
"""

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.chat.litmus_tools import GetLitmusTestTool, ListLitmusTestsTool
from adapters.web.litmus_routes import router as litmus_router
from adapters.web.proposals_routes import router as proposals_router
from tests.integration.versioning.test_litmus_proposals import (  # noqa: F401 - fixtures
    World,
    session_factory,
)


@pytest.fixture()
def world(session_factory):  # noqa: F811
    return World(session_factory)


@pytest.fixture()
def client(world):
    app = FastAPI()
    app.include_router(proposals_router)
    app.include_router(litmus_router)
    app.state.proposal_service = world.service
    app.state.litmus_service = world.litmus
    return TestClient(app)


def _operations(world):
    return [
        {
            "seq": 1,
            "op": "create",
            "kind": "litmus_test",
            "ref": "harm",
            "fields": {
                "identifier": "names_a_possible_harm",
                "question": "Does the text name something that could go wrong?",
            },
        },
        {
            "seq": 2,
            "op": "create",
            "kind": "litmus_attachment",
            "fields": {
                "test_id": "$harm",
                "entity_kind": "class",
                "entity_id": world.risk.id,
                "polarity": "toward",
            },
        },
        {
            "seq": 3,
            "op": "create",
            "kind": "litmus_attachment",
            "fields": {
                "test_id": "$harm",
                "entity_kind": "class",
                "entity_id": world.assessment.id,
                "polarity": "away",
            },
        },
        {
            "seq": 4,
            "op": "create",
            "kind": "litmus_example",
            "fields": {
                "test_id": "$harm",
                "snippet": "A regional outage could take the service down for hours.",
                "expected_answer": True,
                "reason": "It names a harm that might happen.",
            },
        },
    ]


def _proposed_and_applied(world, client):
    proposed = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.dr.id,
            "title": "Risk or assessment",
            "source": "user",
            "operations": _operations(world),
        },
    )
    assert proposed.status_code == 201, proposed.text
    body = proposed.json()
    applied = client.post(
        f"/api/proposals/{body['id']}/apply",
        json={"operation_ids": [o["id"] for o in body["operations"]]},
    )
    assert applied.status_code == 200, applied.text
    operations = applied.json()["operations"]
    assert {o["status"] for o in operations} == {"applied"}
    return operations[0]["result_entity_id"]


def test_a_test_is_proposed_applied_and_read_back_over_the_api(world, client):
    test_id = _proposed_and_applied(world, client)

    listed = client.get("/api/litmus-tests", params={"taxonomy_id": world.dr.id})
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 1
    (summary,) = listed.json()["items"]
    assert (summary["id"], summary["state"], summary["example_count"]) == (test_id, "draft", 1)
    assert "examples" not in summary

    by_entity = client.get("/api/litmus-tests", params={"entity_id": world.assessment.id})
    assert [t["id"] for t in by_entity.json()["items"]] == [test_id]
    assert client.get("/api/litmus-tests", params={"taxonomy_id": world.c4.id}).json() == {
        "items": [],
        "total": 0,
    }

    shown = client.get(f"/api/litmus-tests/{test_id}")
    assert shown.status_code == 200, shown.text
    test = shown.json()
    assert test["identifier"] == "names_a_possible_harm"
    assert test["measured_agreement"] is None
    assert sorted((a["title"], a["polarity"], a["found"]) for a in test["attachments"]) == [
        ("Assessment", "away", True),
        ("Risk", "toward", True),
    ]
    (example,) = test["examples"]
    assert (example["expected_answer"], example["origin"]) == (True, "draft")


def test_an_unknown_test_is_404(client):
    response = client.get("/api/litmus-tests/nope")
    assert response.status_code == 404
    assert response.json()["detail"] == "Litmus test not found"


def test_a_proposed_kept_test_is_422(world, client):
    operations = _operations(world)[:1]
    operations[0]["fields"]["state"] = "kept"
    response = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.dr.id,
            "title": "Kept",
            "source": "user",
            "operations": operations,
        },
    )
    assert response.status_code == 422, response.text
    assert {e["seq"] for e in response.json()["detail"]["errors"]} == {1}


def test_the_read_tools_show_what_the_api_shows(world, client):
    test_id = _proposed_and_applied(world, client)

    listed = json.loads(ListLitmusTestsTool(world.litmus).run({"entity_id": world.risk.id}).content)
    assert [t["id"] for t in listed["items"]] == [test_id]

    stamps = ("created_at", "last_modified")
    shown = json.loads(GetLitmusTestTool(world.litmus).run({"test_id": test_id}).content)
    over_api = client.get(f"/api/litmus-tests/{test_id}").json()
    assert {k: v for k, v in shown.items() if k not in stamps} == {
        k: v for k, v in over_api.items() if k not in stamps
    }

    missing = GetLitmusTestTool(world.litmus).run({"test_id": "nope"})
    assert missing.is_error and missing.summary == "Litmus test not found"
