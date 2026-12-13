"""
Route tests (#2076): an unknown query parameter is refused, the list filter is
named as it is queried, an operation's seq defaults to its position, a create
returns its review link, and a short proposal id resolves. Over real SQLite.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.web.proposals_routes import router
from adapters.web.query_params import refuse_unknown_query_params
from domain.versioning.proposal_service import ProposalService
from domain.versioning.revert_service import RevertService
from tests.integration.routes.test_proposals_routes import (  # noqa: F401 - fixtures
    graph,
    ontology,
    session_factory,
)

UI = "http://localhost:3100"


@pytest.fixture()
def client(session_factory, ontology):
    repo = ontology._repository
    app = FastAPI(dependencies=[Depends(refuse_unknown_query_params)])
    app.include_router(router)
    app.state.proposal_service = ProposalService(
        SQLiteChangeProposalRepository(session_factory),
        ontology,
        repo,
        RevertService(change_repo=ontology.change_repo, ontology_repo=repo),
    )
    app.state.ui_base_url = UI
    return TestClient(app)


def operation(graph, title, **extra):
    return {
        "op": "create",
        "kind": "class",
        "ref": title.lower(),
        "fields": {"title": title, "concept_scheme_id": graph["vocab"]},
        **extra,
    }


def create(client, graph, *operations, **extra):
    return client.post(
        "/api/proposals",
        json={
            "taxonomy_id": graph["taxonomy"],
            "title": "Rooms",
            "operations": list(operations),
            **extra,
        },
    )


class TestUnknownQueryParameters:
    def test_a_misspelt_filter_is_refused_and_names_the_accepted_ones(self, client):
        response = client.get("/api/proposals", params={"proposal_status": "open"})

        assert response.status_code == 422
        problem = response.json()["detail"][0]
        assert problem["loc"] == ["query", "proposal_status"]
        assert "status" in problem["msg"]

    def test_every_unknown_parameter_is_named(self, client):
        response = client.get("/api/proposals", params={"a": "1", "b": "2", "limit": "5"})

        assert [d["loc"][1] for d in response.json()["detail"]] == ["a", "b"]

    def test_the_lists_filters_still_pass(self, client, graph):
        create(client, graph, operation(graph, "Hall"))

        response = client.get(
            "/api/proposals",
            params={
                "taxonomy_id": graph["taxonomy"],
                "status": "open",
                "source": "user",
                "fields": "summary",
                "limit": 10,
                "offset": 0,
                "q": "rooms",
            },
        )

        assert response.status_code == 200
        assert response.json()["total"] == 1

    def test_the_status_filter_filters(self, client, graph):
        create(client, graph, operation(graph, "Hall"))

        assert client.get("/api/proposals", params={"status": "done"}).json()["total"] == 0
        assert client.get("/api/proposals", params={"status": "open"}).json()["total"] == 1

    def test_a_dry_run_flag_passes_on_create(self, client, graph):
        response = create(client, graph, operation(graph, "Hall", seq=1))
        assert response.status_code == 201
        response = client.post(
            "/api/proposals",
            params={"dry_run": "true"},
            json={
                "taxonomy_id": graph["taxonomy"],
                "title": "Rooms",
                "operations": [operation(graph, "Den", seq=1)],
            },
        )
        assert response.status_code == 200

    def test_a_parameter_a_dependency_declares_passes(self, client, graph):
        # decisions use a helper dependency's own query parameters
        proposal = create(client, graph, operation(graph, "Hall")).json()
        response = client.get(f"/api/proposals/{proposal['id']}")
        assert response.status_code == 200
        assert client.get(f"/api/proposals/{proposal['id']}", params={"x": 1}).status_code == 422


class TestCreate:
    def test_operations_without_a_seq_are_numbered_from_one(self, client, graph):
        response = create(client, graph, operation(graph, "Hall"), operation(graph, "Den"))

        assert response.status_code == 201, response.text
        assert [o["seq"] for o in response.json()["operations"]] == [1, 2]

    def test_a_given_seq_is_kept(self, client, graph):
        response = create(
            client, graph, operation(graph, "Hall", seq=5), operation(graph, "Den", seq=9)
        )

        assert [o["seq"] for o in response.json()["operations"]] == [5, 9]

    def test_it_returns_its_review_link(self, client, graph):
        proposal = create(client, graph, operation(graph, "Hall")).json()

        assert proposal["review_url"] == f"{UI}/app/proposals/{proposal['id']}"
        # only the create answer carries it
        assert client.get(f"/api/proposals/{proposal['id']}").json()["review_url"] is None

    def test_a_dry_run_has_no_link(self, client, graph):
        response = client.post(
            "/api/proposals",
            params={"dry_run": "true"},
            json={
                "taxonomy_id": graph["taxonomy"],
                "title": "Rooms",
                "operations": [operation(graph, "Hall")],
            },
        )

        assert response.json()["review_url"] is None

    def test_no_link_when_the_ui_url_is_off(self, client, graph):
        client.app.state.ui_base_url = None

        assert create(client, graph, operation(graph, "Hall")).json()["review_url"] is None

    def test_an_amend_still_needs_the_seq(self, client, graph):
        proposal = create(client, graph, operation(graph, "Hall")).json()

        response = client.post(
            f"/api/proposals/{proposal['id']}/amend", json={"add": [operation(graph, "Den")]}
        )

        assert response.status_code == 422


class TestShortId:
    def test_the_first_characters_find_the_proposal(self, client, graph):
        proposal = create(client, graph, operation(graph, "Hall")).json()

        response = client.get(f"/api/proposals/{proposal['id'][:8]}")

        assert response.status_code == 200
        assert response.json()["id"] == proposal["id"]

    def test_an_unknown_one_says_to_pass_the_full_id(self, client):
        response = client.get("/api/proposals/ffffffff")

        assert response.status_code == 404
        assert "full id" in response.json()["detail"]
        assert "list_proposals" in response.json()["detail"]
