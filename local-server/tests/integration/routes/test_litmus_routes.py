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
from domain.litmus.measurement import LitmusMeasurement
from domain.litmus.value_objects import KeepRule
from tests.fakes.fake_decision_model import FakeDecisionModel, FakeDecisionModels
from tests.integration.versioning.test_litmus_proposals import (  # noqa: F401 - fixtures
    World,
    session_factory,
)


@pytest.fixture()
def world(session_factory):  # noqa: F811
    world = World(session_factory)
    # Answers yes to the harm examples (by snippet), no to the rest
    world.clef = FakeDecisionModel("clef", p_yes={"litmus": 0.1}, p_yes_by_state={}, cost_usd=0.001)
    world.down = FakeDecisionModel("down", fail=True)
    world.decision_models = FakeDecisionModels(world.clef, world.down)
    return world


@pytest.fixture()
def client(world):
    app = FastAPI()
    app.include_router(proposals_router)
    app.include_router(litmus_router)
    app.state.proposal_service = world.service
    app.state.litmus_service = world.litmus
    app.state.litmus_measurement = LitmusMeasurement(
        world.litmus, world.decision_models, KeepRule(min_agreement=0.85, min_examples=10)
    )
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


# ---------------------------------------------------------------- measuring (#1994)

HARMS = [f"Outage number {n} could take the service down." for n in range(8)]
NOT_HARMS = [f"Review {n} rated the design as sound." for n in range(4)]


def _with_twelve_examples(world, client):
    """The proposed test, with 12 examples in all: 9 expecting yes, 3 no."""
    test_id = _proposed_and_applied(world, client)
    _add_eleven_examples(world, test_id)
    return test_id


def _add_eleven_examples(world, test_id):
    for snippet in HARMS:
        world.litmus.create_example(
            test_id=test_id, snippet=snippet, expected_answer=True, reason="A harm."
        )
    for snippet in NOT_HARMS[:3]:
        world.litmus.create_example(
            test_id=test_id, snippet=snippet, expected_answer=False, reason="No harm."
        )


def test_measuring_keeps_a_test_that_agrees_and_records_the_change(world, client):
    test_id = _with_twelve_examples(world, client)
    seeded = "A regional outage could take the service down for hours."
    world.clef._p_yes_by_state.update({s: 0.92 for s in [*HARMS, seeded]})

    response = client.post(f"/api/litmus-tests/{test_id}/measure")

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["agreement"], body["examples"], body["decision_model"]) == (1.0, 12, "clef")
    assert body["test"]["state"] == "kept"
    assert body["test"]["measured_agreement"] == 1.0
    assert body["keep_rule"] == {"min_agreement": 0.85, "min_examples": 10}
    assert body["cost_usd"] == pytest.approx(0.012)
    assert len(body["answers"]) == 12 and all(a["agrees"] for a in body["answers"])

    shown = client.get(f"/api/litmus-tests/{test_id}").json()
    assert (shown["state"], shown["measured_examples"]) == ("kept", 12)
    # Recorded as a change to the test, outside any proposal run
    events = world.changes.get_changes(entity_id=test_id).events
    measured = [e for e in events if e.new_state.get("measured_examples") == 12]
    assert len(measured) == 1
    assert measured[0].new_state["state"] == "kept"
    assert measured[0].batch_run_id is None


def test_measuring_below_the_bar_leaves_a_draft_and_shows_the_disagreements(world, client):
    test_id = _with_twelve_examples(world, client)
    # The model says no to everything: the 9 harms disagree

    body = client.post(f"/api/litmus-tests/{test_id}/measure", json={}).json()

    assert body["test"]["state"] == "draft"
    assert body["agreement"] == pytest.approx(3 / 12)
    assert sum(not a["agrees"] for a in body["answers"]) == 9


def test_measure_refusals(world, client):
    test_id = _proposed_and_applied(world, client)
    world.litmus.delete_example(world.litmus.list_examples(test_id)[0].id)

    assert client.post("/api/litmus-tests/nope/measure").status_code == 404
    no_examples = client.post(f"/api/litmus-tests/{test_id}/measure")
    assert no_examples.status_code == 422
    assert "no examples" in no_examples.json()["detail"]

    _add_eleven_examples(world, test_id)
    unknown = client.post(f"/api/litmus-tests/{test_id}/measure", json={"decision_model": "x"})
    assert unknown.status_code == 422
    down = client.post(f"/api/litmus-tests/{test_id}/measure", json={"decision_model": "down"})
    assert down.status_code == 503
    assert client.get(f"/api/litmus-tests/{test_id}").json()["measured_agreement"] is None
