"""
Route tests (#2067): a pending individual create shows what it may duplicate in
its dataset as it is now, an apply still creates it and shows the same, and a
create that clashes on its title names the clashing individual so the reviewer
can use it. Over real SQLite, wired as in app.py.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.web.proposals_routes import router
from domain.pipelines.individual_extraction.possible_duplicates import IndividualDuplicateFinder
from domain.versioning.proposal_service import ProposalService
from domain.versioning.revert_service import RevertService
from tests.integration.routes.test_proposals_routes import (  # noqa: F401 - fixtures
    graph,
    ontology,
    session_factory,
)


@pytest.fixture()
def client(session_factory, ontology):
    repo = ontology._repository
    app = FastAPI()
    app.include_router(router)
    app.state.proposal_service = ProposalService(
        SQLiteChangeProposalRepository(session_factory),
        ontology,
        repo,
        RevertService(change_repo=ontology.change_repo, ontology_repo=repo),
        duplicates=IndividualDuplicateFinder(repo, changes=ontology.change_repo),
    )
    return TestClient(app)


def create_individual(graph, title, seq=1, ref="study"):
    return {
        "seq": seq,
        "op": "create",
        "kind": "individual",
        "ref": ref,
        "fields": {"title": title, "class_ids": [graph["room"]]},
    }


def propose(client, graph, *operations, title="Extracted"):
    response = client.post(
        "/api/proposals",
        json={"taxonomy_id": graph["taxonomy"], "title": title, "operations": list(operations)},
    )
    assert response.status_code == 201, response.text
    return response.json()


def apply(client, proposal, operation, **extra):
    response = client.post(
        f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [operation], **extra}
    )
    assert response.status_code == 200, response.text
    return response.json()["operations"][0]


class TestReading:
    def test_a_create_is_flagged_once_another_proposal_lands_a_match(self, client, graph):
        first = propose(client, graph, create_individual(graph, "Study"), title="First")
        second = propose(client, graph, create_individual(graph, "Study "), title="Second")
        assert (
            client.get(f"/api/proposals/{second['id']}").json()["operations"][0][
                "possible_duplicates"
            ]
            == []
        )

        landed = apply(client, first, first["operations"][0]["id"])

        [flag] = client.get(f"/api/proposals/{second['id']}").json()["operations"][0][
            "possible_duplicates"
        ]
        assert flag["individual_id"] == landed["result_entity_id"]
        assert (flag["matched_by"], flag["same_class"], flag["offered"]) == ("title", True, False)
        assert flag["class_titles"] == ["Room"]
        assert (flag["proposal_id"], flag["proposal_title"]) == (first["id"], "First")

    def test_a_decided_create_has_none(self, client, graph):
        proposal = propose(client, graph, create_individual(graph, "Den"))
        operation = proposal["operations"][0]
        client.post(
            f"/api/proposals/{proposal['id']}/reject", json={"operation_ids": [operation["id"]]}
        )

        read = client.get(f"/api/proposals/{proposal['id']}").json()["operations"][0]

        assert (read["status"], read["possible_duplicates"]) == ("rejected", [])

    def test_the_list_leaves_them_out_to_stay_cheap(self, client, graph):
        propose(client, graph, create_individual(graph, "Den "))

        [item] = client.get("/api/proposals").json()["items"]

        assert item["operations"][0]["possible_duplicates"] == []


class TestHintsNeverFailAReadOrApply:
    def test_a_get_still_answers_when_the_finder_raises(self, client, graph):
        proposal = propose(client, graph, create_individual(graph, "Den"))

        def broken(dataset_id, creates):
            raise RuntimeError("index offline")

        client.app.state.proposal_service._duplicates.find = broken

        response = client.get(f"/api/proposals/{proposal['id']}")

        assert response.status_code == 200
        assert response.json()["operations"][0]["possible_duplicates"] == []

    def test_the_change_history_names_the_proposal_in_one_read(self, ontology, graph):
        runs = ontology.change_repo.creation_runs([graph["den"], "no-such-id"])

        assert list(runs) == [graph["den"]]


class TestApplying:
    def test_a_create_nobody_matched_still_applies_and_lists_what_it_may_duplicate(
        self, client, graph
    ):
        proposal = propose(client, graph, create_individual(graph, "den "))

        applied = apply(client, proposal, proposal["operations"][0]["id"])

        # "den " is not "Den" to the clash check, so it applies; the flag says it may be one
        assert applied["status"] == "applied"
        assert applied["result_entity_id"] != graph["den"]
        [flag] = applied["possible_duplicates"]
        assert (flag["individual_id"], flag["matched_by"]) == (graph["den"], "title")

    def test_a_title_clash_fails_and_names_the_individual_to_use_instead(self, client, graph):
        proposal = propose(client, graph, create_individual(graph, "Study"))
        other = propose(client, graph, create_individual(graph, "Study"), title="Other")
        landed = apply(client, other, other["operations"][0]["id"])

        failed = apply(client, proposal, proposal["operations"][0]["id"])

        assert failed["status"] == "failed"
        [flag] = failed["possible_duplicates"]
        assert (flag["individual_id"], flag["same_class"]) == (landed["result_entity_id"], True)

        used = apply(
            client,
            proposal,
            proposal["operations"][0]["id"],
            chosen_alternatives={
                proposal["operations"][0]["id"]: {
                    "kind": "existing",
                    "entity_id": flag["individual_id"],
                }
            },
        )
        assert (used["status"], used["matched"], used["result_entity_id"]) == (
            "applied",
            True,
            landed["result_entity_id"],
        )


class TestMerge:
    """A merge of individuals goes through REST like any other operation (#2068)."""

    def test_a_merge_is_proposed_applied_and_leaves_its_labels(self, client, graph, ontology):
        twin = ontology.create_individual(graph["room"], "The den")
        merge = {
            "seq": 1,
            "op": "merge",
            "kind": "individual",
            "target_id": graph["den"],
            "fields": {"merged_ids": [twin.id]},
            "rationale": "One room",
        }

        proposal = propose(client, graph, merge, title="Merge the den")

        [operation] = proposal["operations"]
        assert (operation["op"], operation["scope"], operation["status"]) == (
            "merge",
            "breaking",
            "pending",
        )
        assert operation["fields"] == {"merged_ids": [twin.id]}
        applied = apply(client, proposal, operation["id"])
        assert (applied["status"], applied["result_entity_id"]) == ("applied", graph["den"])
        assert ontology.get_individual(graph["den"]).alternative_labels == ["The den"]
        assert ontology._repository.get_individual(twin.id) is None

    def test_a_merge_naming_a_missing_individual_is_refused(self, client, graph):
        response = client.post(
            "/api/proposals",
            json={
                "taxonomy_id": graph["taxonomy"],
                "title": "Merge",
                "operations": [
                    {
                        "seq": 1,
                        "op": "merge",
                        "kind": "individual",
                        "target_id": graph["den"],
                        "fields": {"merged_ids": ["nope"]},
                    }
                ],
            },
        )

        assert response.status_code == 422
        assert "nope" in response.text
