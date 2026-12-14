"""
Route tests for #1468 over real SQLite: a proposal deletes or moves every
individual of a class with one bulk filter; each expanded operation is stored
with its filter and read back with the class titles.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import json  # noqa: E402

import pytest  # noqa: E402

from adapters.chat.proposal_tools import AmendProposalTool, ProposeChangesTool  # noqa: E402
from domain.versioning.proposals import ProposalSource  # noqa: E402
from tests.integration.routes.test_approval_policy_routes import (  # noqa: E402, F401 - fixtures
    client,
    house,
    ontology,
    session_factory,
)


@pytest.fixture()
def rooms(ontology, house):
    """The house's Place holds Attic, Cellar and Porch; House activity holds Cleaning."""
    cellar = ontology.create_individual(house["place"], "Cellar")
    porch = ontology.create_individual(house["place"], "Porch")
    cleaning = ontology.create_individual(house["activity"], "Cleaning")
    return {"cellar": cellar.id, "porch": porch.id, "cleaning": cleaning.id}


def _create(client, house, **body):
    response = client.post(
        "/api/proposals",
        json={"taxonomy_id": house["taxonomy"], "title": "Bulk", "source": "mcp", **body},
    )
    return response


def _delete_places(house, **extra):
    return {"op": "delete", "class_id": house["place"], **extra}


class TestCreate:
    def test_a_delete_filter_is_stored_and_read_back_with_its_group(self, client, house, rooms):
        response = _create(client, house, bulk=[_delete_places(house)])

        assert response.status_code == 201, response.text
        proposal = response.json()
        assert [o["op"] for o in proposal["operations"]] == ["delete"] * 3
        assert {o["bulk"]["class_title"] for o in proposal["operations"]} == {"Place"}
        assert {o["bulk"]["op"] for o in proposal["operations"]} == {"delete"}
        stored = client.get(f"/api/proposals/{proposal['id']}").json()
        assert [o["bulk"] for o in stored["operations"]] == [
            o["bulk"] for o in proposal["operations"]
        ]
        assert stored["operations"][0]["bulk"]["dataset_id"] == proposal["dataset_id"]

    def test_a_move_filter_names_both_classes(self, client, house, rooms):
        response = _create(
            client,
            house,
            bulk=[{"op": "move", "class_id": house["place"], "to_class_id": house["activity"]}],
        )

        assert response.status_code == 201, response.text
        operation = response.json()["operations"][0]
        assert operation["op"] == "update"
        assert operation["fields"] == {"class_ids": [house["activity"]]}
        assert operation["bulk"]["class_title"] == "Place"
        assert operation["bulk"]["to_class_title"] == "House activity"

    def test_explicit_operations_and_a_filter_share_one_proposal(self, client, house, rooms):
        response = _create(
            client,
            house,
            operations=[
                {
                    "op": "update",
                    "kind": "individual",
                    "target_id": rooms["cleaning"],
                    "fields": {"description": "Weekly"},
                }
            ],
            bulk=[_delete_places(house)],
        )

        operations = response.json()["operations"]
        assert [o["seq"] for o in operations] == [1, 2, 3, 4]
        assert operations[0]["bulk"] is None

    def test_an_explicit_operation_on_a_covered_individual_is_a_422(self, client, house, rooms):
        response = _create(
            client,
            house,
            operations=[
                {
                    "seq": 1,
                    "op": "update",
                    "kind": "individual",
                    "target_id": rooms["cellar"],
                    "fields": {"description": "Damp"},
                }
            ],
            bulk=[_delete_places(house)],
        )

        assert response.status_code == 422
        [error] = response.json()["detail"]["errors"]
        assert (error["seq"], error["code"]) == (1, "conflicting_op")

    def test_a_filter_that_matches_nothing_is_a_422(self, client, house, ontology):
        extra = ontology.create_class(
            ontology.list_concept_schemes(taxonomy_id=house["taxonomy"])[0].id,
            "Garden",
            identifier="garden",
        )

        response = _create(client, house, bulk=[{"op": "delete", "class_id": extra.id}])

        assert response.status_code == 422
        assert response.json()["detail"]["errors"][0]["code"] == "bulk_empty"

    def test_a_dry_run_stores_nothing(self, client, house, rooms):
        response = client.post(
            "/api/proposals",
            params={"dry_run": "true"},
            json={
                "taxonomy_id": house["taxonomy"],
                "title": "Bulk",
                "source": "mcp",
                "bulk": [_delete_places(house)],
            },
        )

        assert response.status_code == 200, response.text
        assert len(response.json()["operations"]) == 3
        assert client.get("/api/proposals").json()["total"] == 0

    def test_a_request_with_neither_is_a_422(self, client, house):
        assert _create(client, house).status_code == 422

    def test_applying_the_expanded_operations_deletes_the_individuals(
        self, client, house, rooms, ontology
    ):
        proposal = _create(client, house, bulk=[_delete_places(house)]).json()

        applied = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={"operation_ids": [o["id"] for o in proposal["operations"]]},
        )

        assert applied.status_code == 200, applied.text
        assert ontology.list_individuals(class_id=house["place"]) == []


class TestAmend:
    def test_add_bulk_expands_after_the_proposals_seqs(self, client, house, rooms):
        proposal = _create(
            client,
            house,
            operations=[
                {
                    "seq": 4,
                    "op": "update",
                    "kind": "individual",
                    "target_id": rooms["cleaning"],
                    "fields": {"description": "Weekly"},
                }
            ],
        ).json()

        response = client.post(
            f"/api/proposals/{proposal['id']}/amend", json={"add_bulk": [_delete_places(house)]}
        )

        assert response.status_code == 200, response.text
        operations = response.json()["operations"]
        assert sorted(o["seq"] for o in operations) == [4, 5, 6, 7]
        assert {o["bulk"]["class_title"] for o in operations if o["bulk"]} == {"Place"}

    def test_replacing_an_operation_takes_it_out_of_the_group(self, client, house, rooms):
        proposal = _create(client, house, bulk=[_delete_places(house)]).json()
        first = proposal["operations"][0]

        response = client.post(
            f"/api/proposals/{proposal['id']}/amend",
            json={
                "replace": [
                    {
                        "seq": first["seq"],
                        "op": "update",
                        "kind": "individual",
                        "target_id": first["target_id"],
                        "fields": {"description": "Kept after all"},
                    }
                ]
            },
        )

        operations = {o["seq"]: o for o in response.json()["operations"]}
        assert operations[first["seq"]]["bulk"] is None
        assert sum(1 for o in operations.values() if o["bulk"]) == 2


class TestTools:
    def test_propose_changes_takes_a_filter(self, client, house, rooms):
        service = client.app.state.proposal_service

        outcome = ProposeChangesTool(service, ProposalSource.MCP).run(
            {
                "taxonomy_id": house["taxonomy"],
                "title": "Clear the places",
                "bulk": [_delete_places(house, rationale="No longer tracked")],
            }
        )

        result = json.loads(outcome.content)
        assert result["stored"] is True
        assert len(result["operations"]) == 3
        stored = client.get(f"/api/proposals/{result['id']}").json()
        assert {o["rationale"] for o in stored["operations"]} == {"No longer tracked"}

    def test_amend_proposal_takes_a_filter_and_says_why_it_is_refused(self, client, house, rooms):
        service = client.app.state.proposal_service
        proposal = _create(
            client,
            house,
            operations=[
                {
                    "seq": 1,
                    "op": "update",
                    "kind": "individual",
                    "target_id": rooms["cellar"],
                    "fields": {"description": "Damp"},
                }
            ],
        ).json()

        refused = json.loads(
            AmendProposalTool(service, ProposalSource.MCP)
            .run({"proposal_id": proposal["id"], "add_bulk": [_delete_places(house)]})
            .content
        )
        # Leave the Cellar to the filter: replace its update with the others'
        amended = AmendProposalTool(service, ProposalSource.MCP).run(
            {"proposal_id": proposal["id"], "remove": [1], "add_bulk": [_delete_places(house)]}
        )

        assert refused["amended"] is False
        assert refused["errors"][0]["code"] == "conflicting_op"
        assert amended.is_error is False
        stored = client.get(f"/api/proposals/{proposal['id']}").json()
        live = [o for o in stored["operations"] if o["status"] != "withdrawn"]
        assert [o["op"] for o in live] == ["delete"] * 3
