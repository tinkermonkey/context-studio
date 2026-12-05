"""
Route tests (#1995): POST /api/proposals/{id}/why turns a reviewer's why on an
extracted individual into a new proposal for review.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.web.proposals_routes import router as proposals_router
from domain.versioning.proposals import OperationDraft, ProposalSource
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.review_why import ReviewWhyService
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
    app.state.proposal_service = world.service
    app.state.review_why_service = ReviewWhyService(world.service, world.litmus, world.repo)
    return TestClient(app)


@pytest.fixture()
def extraction(world):
    return world.service.propose(
        world.dr.id,
        "Extract the edit check",
        [
            OperationDraft(
                0,
                T.CREATE,
                K.INDIVIDUAL,
                fields={"title": "Outage", "class_ids": [world.assessment.id]},
                evidence=[{"quote": "An outage would take it offline."}],
            )
        ],
        ProposalSource.PIPELINE,
    )


def test_a_why_lands_as_a_proposal_for_review(client, world, extraction):
    response = client.post(
        f"/api/proposals/{extraction.id}/why",
        json={
            "operation_id": extraction.operations[0].id,
            "should_be": "class",
            "class_id": world.risk.id,
            "reason": "It names a harm",
        },
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["id"] != extraction.id
    assert body["taxonomy_id"] == world.dr.id
    assert [o["kind"] for o in body["operations"]] == [
        "litmus_test",
        "litmus_attachment",
        "litmus_attachment",
        "litmus_example",
    ]
    assert {o["status"] for o in body["operations"]} == {"pending"}
    example = body["operations"][-1]["fields"]
    assert example["snippet"] == "An outage would take it offline."
    assert example["origin"] == "reviewer"


def test_a_why_that_doesnt_fit_is_a_422(client, world, extraction):
    response = client.post(
        f"/api/proposals/{extraction.id}/why",
        json={
            "operation_id": extraction.operations[0].id,
            "should_be": "class",
            "class_id": world.assessment.id,
            "reason": "Same class",
        },
    )

    assert response.status_code == 422
    assert "proposed as" in response.json()["detail"]


def test_an_unknown_operation_is_a_422(client, extraction):
    response = client.post(
        f"/api/proposals/{extraction.id}/why",
        json={"operation_id": "nope", "should_be": "none", "reason": "Not there"},
    )

    assert response.status_code == 422


def test_an_unknown_proposal_is_a_404(client):
    response = client.post(
        "/api/proposals/nope/why",
        json={"operation_id": "x", "should_be": "none", "reason": "Not there"},
    )

    assert response.status_code == 404


def test_a_blank_reason_is_refused(client, extraction):
    response = client.post(
        f"/api/proposals/{extraction.id}/why",
        json={"operation_id": extraction.operations[0].id, "should_be": "none", "reason": ""},
    )

    assert response.status_code == 422
