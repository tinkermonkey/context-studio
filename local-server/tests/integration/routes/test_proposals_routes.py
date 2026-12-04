"""
Route tests for the change proposal API (#1356) over real SQLite.

The ProposalService is wired as in app.py: OntologyService with the change
recorder on every ontology event, and a real RevertService.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import json
import logging
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.source_repo import SQLiteSourceRepository
from adapters.persistence.sqlite.transaction import TransactionAbortedError
from adapters.web.proposals_routes import router
from domain.extraction.sources import Source
from domain.ontology.exceptions import EntityNotFoundError
from domain.ontology.services import OntologyService
from domain.ontology.value_objects import SourceRevision
from domain.pipelines.source_proposals import SUPERSEDED_REASON
from domain.versioning.exceptions import RevertRefusedError
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, ProposalSource
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder


@pytest.fixture()
def session_factory():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        yield sessionmaker(bind=engine)
        engine.dispose()


@pytest.fixture()
def ontology(session_factory):
    repo = SQLiteOntologyRepository(session_factory=session_factory)
    change_repo = SQLiteChangeRepository(session_factory=session_factory)
    publisher = InProcessEventPublisher()
    wire_change_recorder(publisher, change_repo)
    service = OntologyService(repo, FakeEmbeddingService(), publisher)
    service.change_repo = change_repo  # handy for assertions
    return service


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
        source_repo=SQLiteSourceRepository(session_factory),
    )
    return TestClient(app)


@pytest.fixture()
def graph(ontology):
    taxonomy = ontology.create_taxonomy(title="House")
    vocab = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Vocabulary")
    room = ontology.create_class(vocab.id, "Room", description="A room")
    den = ontology.create_individual(room.id, "Den")
    for predicate in ("near", "close_to", "adjacent"):
        ontology.create_predicate(taxonomy.id, predicate)
    return {"taxonomy": taxonomy.id, "vocab": vocab.id, "room": room.id, "den": den.id}


def _body(graph, *operations, **extra):
    return {
        "taxonomy_id": graph["taxonomy"],
        "title": "Kits",
        "operations": list(operations),
        **extra,
    }


def _create_kit(seq=1, ref="kit", graph=None):
    return {
        "seq": seq,
        "op": "create",
        "kind": "class",
        "ref": ref,
        "fields": {"concept_scheme_id": graph["vocab"], "title": "Kit"},
        "probability": 0.9,
    }


def _describe_room(graph, seq=2, text="Any room"):
    return {
        "seq": seq,
        "op": "update",
        "kind": "class",
        "target_id": graph["room"],
        "fields": {"description": text},
        "rationale": "clearer",
    }


def _propose(client, graph, *operations, **extra):
    response = client.post("/api/proposals", json=_body(graph, *operations, **extra))
    assert response.status_code == 201, response.text
    return response.json()


def _op_ids(proposal, *seqs):
    by_seq = {o["seq"]: o["id"] for o in proposal["operations"]}
    return [by_seq[s] for s in seqs]


class TestOrigin:
    def test_a_pipeline_runs_proposal_says_which_pipeline_and_version_made_it(self, client, graph):
        origin = {
            "pipeline_type": "individual_extraction",
            "implementation_id": "find_then_type",
            "configuration_ref": "extraction-find-then-type",
            "configuration_version": 2,
            "digest": "0123456789ab",
            "model": "claude-haiku-5-5",
        }
        run = client.app.state.proposal_service.recording({"origin": origin})
        made = run.propose(
            graph["taxonomy"],
            "Extraction: manual",
            [OperationDraft(seq=1, op="delete", kind="individual", target_id=graph["den"])],
            ProposalSource.PIPELINE,
        )

        proposal = client.get(f"/api/proposals/{made.id}").json()
        listed = client.get("/api/proposals").json()["items"]

        assert proposal["origin"] == origin
        assert [p["origin"] for p in listed] == [origin]

    def test_a_proposal_no_run_made_has_none(self, client, graph):
        proposal = _propose(client, graph, _describe_room(graph), source="mcp")

        assert proposal["origin"] is None


class TestPropose:
    def test_creates_an_open_proposal_with_pending_operations(self, client, graph):
        proposal = _propose(
            client,
            graph,
            _create_kit(graph=graph),
            _describe_room(graph),
            rationale="Tools",
            source="mcp",
            source_detail="claude-desktop",
        )
        assert proposal["status"] == "open"
        assert proposal["source"] == "mcp"
        assert proposal["source_detail"] == "claude-desktop"
        create, update = proposal["operations"]
        assert (create["op"], create["kind"], create["scope"], create["status"]) == (
            "create",
            "class",
            "additive",
            "pending",
        )
        assert create["probability"] == 0.9
        assert update["scope"] == "editorial"
        assert update["base"] == {"description": "A room"}
        assert update["stale"] is False

    def test_defaults_to_a_user_proposal(self, client, graph):
        assert _propose(client, graph, _describe_room(graph))["source"] == "user"

    def test_invalid_operations_get_a_422_an_agent_can_act_on(self, client, graph):
        response = client.post(
            "/api/proposals",
            json=_body(
                graph,
                _describe_room(graph, seq=1),
                {"seq": 2, "op": "delete", "kind": "individual", "target_id": "missing"},
                {
                    "seq": 3,
                    "op": "create",
                    "kind": "relationship",
                    "fields": {"source_id": "$nope", "target_id": graph["den"]},
                },
            ),
        )
        assert response.status_code == 422
        detail = response.json()["detail"]
        assert "Invalid change proposal" in detail["message"]
        errors = {e["seq"]: e for e in detail["errors"]}
        assert set(errors) == {2, 3}
        assert errors[2]["code"] == "target_not_found"
        assert errors[3]["code"] == "missing_field"
        assert "property_definition_id" in errors[3]["message"]
        assert client.get("/api/proposals").json()["total"] == 0

    def test_unknown_taxonomy_is_a_proposal_level_error(self, client, graph):
        body = _body(graph, _describe_room(graph))
        body["taxonomy_id"] = "nope"
        response = client.post("/api/proposals", json=body)
        assert response.status_code == 422
        assert response.json()["detail"]["errors"] == [
            {"seq": None, "code": "taxonomy_not_found", "message": "No taxonomy nope"}
        ]

    def test_bad_enum_is_a_request_validation_error(self, client, graph):
        body = _body(graph, {**_describe_room(graph), "kind": "widget"})
        response = client.post("/api/proposals", json=body)
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"][:3] == ["body", "operations", 0]


class TestNotes:
    """Per-operation notes (#1514): stored, read back, kept in gold, never applied."""

    def test_notes_round_trip_and_never_reach_the_entity(self, client, graph, ontology):
        noted = {**_describe_room(graph, seq=1), "notes": "Maintainer: rooms have walls."}
        blank = {**_create_kit(seq=2, graph=graph), "notes": "   "}
        proposal = _propose(client, graph, noted, blank)
        assert [o.get("notes") for o in proposal["operations"]] == [
            "Maintainer: rooms have walls.",
            None,
        ]
        got = client.get(f"/api/proposals/{proposal['id']}").json()
        assert got["operations"][0]["notes"] == "Maintainer: rooms have walls."

        response = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={"operation_ids": _op_ids(proposal, 1)},
        )
        assert response.status_code == 200, response.text
        room = ontology.get_class(graph["room"])
        assert room.description == "Any room"
        assert "Maintainer" not in repr(room)

        [decision] = client.get(f"/api/taxonomies/{graph['taxonomy']}/gold").json()["items"]
        assert decision["proposed"]["notes"] == "Maintainer: rooms have walls."
        assert "notes" not in decision["applied_fields"]

    def test_notes_must_be_text(self, client, graph):
        response = client.post(
            "/api/proposals", json=_body(graph, {**_describe_room(graph), "notes": ["a"]})
        )
        assert response.status_code == 422


class TestRead:
    def test_get_and_list_with_filters(self, client, graph, ontology):
        first = _propose(client, graph, _describe_room(graph), source="mcp")
        other = ontology.create_taxonomy(title="Garden")
        second = client.post(
            "/api/proposals",
            json={
                "taxonomy_id": other.id,
                "title": "Rename",
                "operations": [
                    {
                        "seq": 1,
                        "op": "update",
                        "kind": "taxonomy",
                        "target_id": other.id,
                        "fields": {"title": "Yard"},
                    }
                ],
            },
        ).json()

        got = client.get(f"/api/proposals/{first['id']}")
        assert got.status_code == 200
        assert got.json() == first

        listed = client.get("/api/proposals").json()
        assert listed["total"] == 2
        assert [p["id"] for p in listed["items"]] == [second["id"], first["id"]]
        by_taxonomy = client.get("/api/proposals", params={"taxonomy_id": graph["taxonomy"]})
        assert [p["id"] for p in by_taxonomy.json()["items"]] == [first["id"]]
        by_source = client.get("/api/proposals", params={"source": "mcp"}).json()
        assert [p["id"] for p in by_source["items"]] == [first["id"]]
        assert client.get("/api/proposals", params={"status": "done"}).json()["total"] == 0
        page = client.get("/api/proposals", params={"limit": 1, "offset": 1}).json()
        assert ([p["id"] for p in page["items"]], page["total"]) == ([first["id"]], 2)

    def test_bad_filter_is_422(self, client):
        assert client.get("/api/proposals", params={"status": "maybe"}).status_code == 422

    def test_missing_proposal_is_404(self, client):
        response = client.get("/api/proposals/nope")
        assert response.status_code == 404
        assert "nope" in response.json()["detail"]

    def test_stale_flag_follows_the_target(self, client, graph, ontology):
        proposal = _propose(
            client, graph, _describe_room(graph, seq=1), _create_kit(seq=2, graph=graph)
        )
        ontology.update_class(graph["room"], description="Edited meanwhile")

        operations = client.get(f"/api/proposals/{proposal['id']}").json()["operations"]
        assert [o["stale"] for o in operations] == [True, False]
        listed = client.get("/api/proposals").json()["items"][0]["operations"]
        assert [o["stale"] for o in listed] == [True, False]


class TestApply:
    def test_applies_chosen_operations_and_tags_their_changes(self, client, graph, ontology):
        proposal = _propose(client, graph, _create_kit(seq=1, graph=graph), _describe_room(graph))
        create_id, update_id = _op_ids(proposal, 1, 2)

        response = client.post(
            f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [create_id]}
        )
        assert response.status_code == 200
        body = response.json()
        create, update = body["operations"]
        assert create["status"] == "applied"
        assert ontology.get_class(create["result_entity_id"]).title == "Kit"
        assert update["status"] == "pending"
        assert body["status"] == "open"
        events = ontology.change_repo.get_changes(batch_run_id=proposal["id"], limit=None).events
        assert [e.entity_id for e in events] == [create["result_entity_id"]]

        done = client.post(
            f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [update_id]}
        ).json()
        assert done["status"] == "done"
        assert ontology.get_class(graph["room"]).description == "Any room"

    def test_stale_operation_fails_until_forced(self, client, graph, ontology):
        proposal = _propose(client, graph, _describe_room(graph, seq=1))
        [op_id] = _op_ids(proposal, 1)
        ontology.update_class(graph["room"], description="Edited meanwhile")

        failed = client.post(
            f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [op_id]}
        ).json()["operations"][0]
        assert failed["status"] == "failed"
        assert failed["reason"] == "target_changed: description changed since proposed"
        assert failed["stale"] is True

        forced = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={"operation_ids": [op_id], "force_stale": [op_id]},
        ).json()["operations"][0]
        assert (forced["status"], forced["stale"]) == ("applied", False)
        assert ontology.get_class(graph["room"]).description == "Any room"

    def test_a_relationship_outside_its_types_range_is_flagged_and_fails(
        self, client, graph, ontology
    ):
        place = ontology.create_class(graph["vocab"], "Place")
        garden = ontology.create_individual(place.id, "Garden")
        near = ontology.create_property_definition(
            "near", "near", domain_class_id=graph["room"], range_class_id=graph["room"]
        )
        proposal = _propose(
            client,
            graph,
            {
                "seq": 1,
                "op": "create",
                "kind": "relationship",
                "fields": {
                    "source_id": graph["den"],
                    "target_id": garden.id,
                    "property_definition_id": near.id,
                },
            },
        )
        [operation] = proposal["operations"]
        assert operation["domain_range_mismatch"] == "target is Place, not Room"

        failed = client.post(
            f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [operation["id"]]}
        ).json()["operations"][0]
        assert failed["status"] == "failed"
        assert failed["reason"].startswith("domain_range_mismatch: target is Place, not Room")
        assert ontology.list_relationships(property_id=near.id) == []

    def test_input_errors(self, client, graph):
        proposal = _propose(client, graph, _describe_room(graph, seq=1))
        [op_id] = _op_ids(proposal, 1)
        url = f"/api/proposals/{proposal['id']}/apply"

        assert (
            client.post("/api/proposals/nope/apply", json={"operation_ids": [op_id]}).status_code
            == 404
        )
        assert client.post(url, json={"operation_ids": []}).status_code == 422
        unknown = client.post(url, json={"operation_ids": ["other"]})
        assert unknown.status_code == 422
        assert "other" in unknown.json()["detail"]

        assert client.post(url, json={"operation_ids": [op_id]}).status_code == 200
        again = client.post(url, json={"operation_ids": [op_id]})
        assert again.status_code == 409
        assert "already applied, rejected or withdrawn" in again.json()["detail"]


class TestApplyWithEdits:
    @pytest.fixture()
    def near(self, ontology, graph):
        return ontology.create_property_definition(
            "near", "near", domain_class_id=graph["room"], range_class_id=graph["room"]
        ).id

    def _rename_near(self, near, seq=1):
        return {
            "seq": seq,
            "op": "update",
            "kind": "property",
            "target_id": near,
            "fields": {"identifier": "close_to", "title": "close to"},
        }

    def test_an_edit_applies_instead_and_is_returned(self, client, graph, ontology, near):
        hall = ontology.create_class(graph["vocab"], "Hall").id
        proposal = _propose(client, graph, self._rename_near(near))
        [op_id] = _op_ids(proposal, 1)
        edit = {"title": "next to", "range_class_id": hall}

        response = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={"operation_ids": [op_id], "edits": {op_id: edit}},
        )

        assert response.status_code == 200, response.text
        [op] = response.json()["operations"]
        assert op["status"] == "applied"
        assert op["applied_fields"] == edit
        assert op["fields"] == {"identifier": "close_to", "title": "close to"}
        prop = ontology.get_property_definition(near)
        assert (prop.identifier, prop.title, prop.range_class_id) == ("near", "next to", hall)
        got = client.get(f"/api/proposals/{proposal['id']}").json()["operations"][0]
        assert got["applied_fields"] == edit

    def test_a_reflection_operation_reads_its_plan_and_records_the_chosen_alternative(
        self, client, graph, near
    ):
        plan = {
            "quote": "Sorting answers: ...",
            "entity_id": near,
            "plan_kind": "rename-predicate",
            "p": "0.700",
            "alternatives": "predicate=close_to|0.70",
            "replacement": "Room close_to Room",
            "probabilities": json.dumps(
                {
                    "source_for": {"Room": 0.9, "none": 0.1},
                    "target_for": {"Room": 0.95},
                    "predicate_for": {"close_to": 0.7, "near": 0.2, "adjacent": 0.1},
                }
            ),
            "current": json.dumps({"source": "Room", "predicate": "near", "target": "Room"}),
            "picks": json.dumps(
                {"source_for": "Room", "target_for": "Room", "predicate_for": "close_to"}
            ),
            "class_ids": json.dumps({"Room": graph["room"]}),
        }
        pack = {
            "quote": "Design intent: rooms\n\nRelationship types: near",
            "label": "Evidence pack",
        }
        operation = {**self._rename_near(near), "evidence": [plan, pack], "probability": 0.7}
        proposal = _propose(client, graph, operation)
        [op_id] = _op_ids(proposal, 1)

        reflection = proposal["operations"][0]["reflection"]
        assert reflection["plan_kind"] == "rename-predicate" and reflection["p"] == 0.7
        assert reflection["current"] == {"source": "Room", "predicate": "near", "target": "Room"}
        assert reflection["evidence_pack"] == ["Design intent: rooms", "Relationship types: near"]
        questions = {q["question"]: q["options"] for q in reflection["questions"]}
        assert [o["option"] for o in questions["predicate_for"]] == ["close_to", "near", "adjacent"]
        assert questions["predicate_for"][0]["plan"] and questions["predicate_for"][1]["current"]
        assert questions["source_for"][0] == {
            "option": "Room",
            "probability": 0.9,
            "class_id": graph["room"],
            "current": True,
            "plan": True,
        }
        assert questions["source_for"][1]["class_id"] is None  # none

        alternative = {"predicate_for": "adjacent", "triple": "Room adjacent Room"}
        response = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={
                "operation_ids": [op_id],
                "edits": {op_id: {"canonical_predicate": "adjacent"}},
                "chosen_alternatives": {op_id: alternative},
            },
        )
        assert response.status_code == 200, response.text
        [decision] = client.get(f"/api/taxonomies/{graph['taxonomy']}/gold").json()["items"]
        assert decision["decision"] == "applied_with_edits"
        assert decision["chosen_alternative"] == alternative

    @pytest.mark.parametrize(
        "plan",
        [
            {"plan_kind": "reverse", "probabilities": json.dumps({"predicate_for": {"a": "x"}})},
            {"plan_kind": "reverse", "current": json.dumps({"source": 1, "target": None})},
            {"plan_kind": "reverse", "class_ids": "[1, 2]", "probabilities": "{"},
        ],
        ids=["probability", "triple", "class-ids"],
    )
    def test_malformed_reflection_evidence_never_fails_the_proposal(
        self, client, graph, near, plan
    ):
        operation = {**self._rename_near(near), "evidence": [plan]}
        proposal = _propose(client, graph, operation)

        got = client.get(f"/api/proposals/{proposal['id']}")
        assert got.status_code == 200
        reflection = got.json()["operations"][0]["reflection"]
        assert reflection["plan_kind"] == "reverse" and reflection["current"] is None

    def test_an_unreadable_plan_row_is_left_out(self, client, graph, near, monkeypatch, caplog):
        def broken(evidence):
            raise RuntimeError("boom")

        monkeypatch.setattr("adapters.web.schemas.proposals.reflection_view", broken)
        proposal = _propose(client, graph, self._rename_near(near))
        assert proposal["operations"][0]["reflection"] is None
        assert "Unreadable reflection evidence" in caplog.text

    def test_other_operations_have_no_reflection(self, client, graph, near):
        proposal = _propose(client, graph, self._rename_near(near))
        assert proposal["operations"][0]["reflection"] is None

    def test_unedited_operations_return_null_applied_fields(self, client, graph, near):
        proposal = _propose(client, graph, self._rename_near(near))
        [op_id] = _op_ids(proposal, 1)

        op = client.post(
            f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [op_id]}
        ).json()["operations"][0]

        assert op["status"] == "applied" and op["applied_fields"] is None

    def test_an_invalid_edit_fails_that_operation_in_a_200(self, client, graph, near):
        proposal = _propose(client, graph, self._rename_near(near), _describe_room(graph))
        rename_id, describe_id = _op_ids(proposal, 1, 2)

        response = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={
                "operation_ids": [rename_id, describe_id],
                "edits": {rename_id: {"range_class_id": "nope"}},
            },
        )

        assert response.status_code == 200
        rename, describe = response.json()["operations"]
        assert rename["status"] == "failed"
        assert rename["reason"].startswith("invalid_edit: range_class_id nope")
        assert rename["applied_fields"] is None
        assert describe["status"] == "applied"

    def test_a_misplaced_edit_is_422_and_nothing_applies(self, client, graph, near):
        proposal = _propose(client, graph, self._rename_near(near), _describe_room(graph))
        rename_id, describe_id = _op_ids(proposal, 1, 2)
        url = f"/api/proposals/{proposal['id']}/apply"

        for edits in (
            {describe_id: {"description": "Any"}},  # a class update
            {rename_id: {}},  # empty
            {"other": {"title": "x"}},  # not being applied
        ):
            response = client.post(
                url, json={"operation_ids": [rename_id, describe_id], "edits": edits}
            )
            assert response.status_code == 422, edits
        operations = client.get(f"/api/proposals/{proposal['id']}").json()["operations"]
        assert all(o["status"] == "pending" for o in operations)


class TestReject:
    def test_rejects_chosen_operations_with_a_note(self, client, graph):
        proposal = _propose(client, graph, _create_kit(seq=1, graph=graph), _describe_room(graph))
        [create_id] = _op_ids(proposal, 1)

        body = client.post(
            f"/api/proposals/{proposal['id']}/reject",
            json={"operation_ids": [create_id], "note": "not needed"},
        ).json()
        create, update = body["operations"]
        assert (create["status"], create["reason"]) == ("rejected", "not needed")
        assert update["status"] == "pending"
        assert body["status"] == "open"

    def test_without_ids_rejects_every_pending_and_failed_operation(self, client, graph, ontology):
        proposal = _propose(
            client, graph, _describe_room(graph, seq=1), _create_kit(seq=2, graph=graph)
        )
        update_id, _ = _op_ids(proposal, 1, 2)
        ontology.update_class(graph["room"], description="Edited meanwhile")
        client.post(f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [update_id]})

        body = client.post(f"/api/proposals/{proposal['id']}/reject", json={}).json()
        assert [o["status"] for o in body["operations"]] == ["rejected", "rejected"]
        assert body["status"] == "done"

    def test_decided_operation_is_409(self, client, graph):
        proposal = _propose(client, graph, _describe_room(graph, seq=1))
        ids = _op_ids(proposal, 1)
        client.post(f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": ids})
        response = client.post(
            f"/api/proposals/{proposal['id']}/reject", json={"operation_ids": ids}
        )
        assert response.status_code == 409


class TestRevert:
    def test_revert_undoes_applied_operations_and_closes_the_proposal(
        self, client, graph, ontology
    ):
        proposal = _propose(client, graph, _create_kit(seq=1, graph=graph), _describe_room(graph))
        create_id, _ = _op_ids(proposal, 1, 2)
        applied = client.post(
            f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [create_id]}
        ).json()
        kit_id = applied["operations"][0]["result_entity_id"]

        response = client.post(f"/api/proposals/{proposal['id']}/revert")
        assert response.status_code == 200
        body = response.json()
        assert body["events_reverted"] == 1
        assert body["classes_deleted"] == 1
        assert body["proposal"]["status"] == "reverted"
        assert [o["status"] for o in body["proposal"]["operations"]] == ["applied", "rejected"]
        assert body["proposal"]["operations"][1]["reason"] == "proposal reverted"
        assert ontology._repository.get_class(kit_id) is None

        refused = client.post(
            f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [create_id]}
        )
        assert refused.status_code == 409

    def test_preview_lists_a_later_edit_an_in_place_revert_would_overwrite(
        self, client, graph, ontology
    ):
        proposal = _propose(client, graph, _describe_room(graph, seq=1, text="Any room"))
        url = f"/api/proposals/{proposal['id']}"
        assert client.get(f"{url}/revert/preview").json() == {"overwritten": []}
        client.post(f"{url}/apply", json={"operation_ids": _op_ids(proposal, 1)})
        assert client.get(f"{url}/revert/preview").json() == {"overwritten": []}

        room = ontology._repository.get_class(graph["room"])
        room.description = "Edited by hand"
        ontology._repository.save_class(room)

        response = client.get(f"{url}/revert/preview")

        assert response.status_code == 200, response.text
        [edit] = response.json()["overwritten"]
        assert edit == {
            "entity_id": graph["room"],
            "entity_type": "class",
            "label": room.title,
            "field": "description",
            "applied_value": "Any room",
            "current_value": "Edited by hand",
        }
        # Previewing changes nothing: the proposal is still revertible, and does.
        assert client.get(url).json()["status"] == "done"
        assert client.post(f"{url}/revert").status_code == 200
        assert ontology._repository.get_class(graph["room"]).description != "Edited by hand"

    def test_preview_does_not_flag_references_as_the_apply_recorded_them(
        self, client, graph, ontology
    ):
        """A structured field the proposal set is compared as stored, not by object identity."""
        references = [
            {"source": "wikidata", "identifier": "Q1", "uri": "https://example.org/Q1"},
            {"source": "dbpedia", "identifier": "D1", "uri": None, "metadata": {"k": "v"}},
        ]
        proposal = _propose(
            client,
            graph,
            {
                "seq": 1,
                "op": "update",
                "kind": "class",
                "target_id": graph["room"],
                "fields": {"external_references": references},
                "rationale": "grounded",
            },
        )
        url = f"/api/proposals/{proposal['id']}"
        applied = client.post(f"{url}/apply", json={"operation_ids": _op_ids(proposal, 1)})
        assert applied.status_code == 200, applied.text
        assert [o["status"] for o in applied.json()["operations"]] == ["applied"]

        assert client.get(f"{url}/revert/preview").json() == {"overwritten": []}

        room = ontology._repository.get_class(graph["room"])
        room.external_references = room.external_references[:1]
        ontology._repository.save_class(room)

        [edit] = client.get(f"{url}/revert/preview").json()["overwritten"]
        assert edit["field"] == "external_references"
        assert len(edit["applied_value"]) == 2 and len(edit["current_value"]) == 1

    def test_preview_of_a_missing_proposal_is_404(self, client):
        assert client.get("/api/proposals/nope/revert/preview").status_code == 404

    def test_conflict_is_409_and_names_the_blockers(self, client, graph, ontology):
        proposal = _propose(client, graph, _create_kit(seq=1, graph=graph))
        applied = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={"operation_ids": _op_ids(proposal, 1)},
        ).json()
        kit_id = applied["operations"][0]["result_entity_id"]
        hammer = ontology.create_individual(kit_id, "Hammer")

        response = client.post(f"/api/proposals/{proposal['id']}/revert")
        assert response.status_code == 409
        detail = response.json()["detail"]
        assert "depend on entities it created" in detail["message"]
        assert {"dependent_id": hammer.id, "referenced_id": kit_id} == {
            k: v for k, v in detail["blocking"][0].items() if k != "kind"
        }
        still_open = client.get(f"/api/proposals/{proposal['id']}").json()
        assert still_open["status"] == "done"
        assert ontology.get_class(kit_id).title == "Kit"

    def test_missing_proposal_is_404(self, client):
        assert client.post("/api/proposals/nope/revert").status_code == 404


class TestDecisions:
    """GET /api/proposals/{id}/decisions: DR's decisions file (scripts/export_dr_decisions.py)."""

    def test_one_decision_per_operation_in_seq_order(self, client, graph):
        proposal = _propose(
            client,
            graph,
            _create_kit(seq=1, graph=graph),
            _describe_room(graph, seq=2),
            {
                **_create_kit(seq=3, ref="box", graph=graph),
                "fields": {"concept_scheme_id": graph["vocab"], "title": "Box"},
            },
        )
        create_id, describe_id, other_id = _op_ids(proposal, 1, 2, 3)
        applied = client.post(
            f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [create_id]}
        ).json()
        client.post(
            f"/api/proposals/{proposal['id']}/reject",
            json={"operation_ids": [describe_id], "note": "not now"},
        )

        response = client.get(f"/api/proposals/{proposal['id']}/decisions")

        assert response.status_code == 200
        decisions = response.json()
        decided_at = [d.pop("decided_at") for d in decisions]
        assert [datetime.fromisoformat(d).tzinfo for d in decided_at[:2]] == [timezone.utc] * 2
        assert decided_at[2] is None
        # Exactly the script's shape: no "fields" key on an operation applied as proposed.
        assert decisions == [
            {
                "seq": 1,
                "op_id": create_id,
                "status": "applied",
                "reason": None,
                "result_entity_id": applied["operations"][0]["result_entity_id"],
                "decided_by": "user",
            },
            {
                "seq": 2,
                "op_id": describe_id,
                "status": "rejected",
                "reason": "not now",
                "result_entity_id": None,
                "decided_by": "user",
            },
            {
                "seq": 3,
                "op_id": other_id,
                "status": "pending",
                "reason": None,
                "result_entity_id": None,
                "decided_by": None,
            },
        ]

    def test_an_edited_individual_create_still_exports(self, client, graph, ontology):
        hall = ontology.create_class(graph["vocab"], "Hall", parent_class_id=graph["room"]).id
        study = {
            "seq": 1,
            "op": "create",
            "kind": "individual",
            "fields": {"class_ids": [graph["room"]], "title": "Study"},
        }
        proposal = _propose(client, graph, study, _describe_room(graph))
        study_id, describe_id = _op_ids(proposal, 1, 2)
        client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={"operation_ids": [study_id], "edits": {study_id: {"class_ids": [hall]}}},
        )

        response = client.get(f"/api/proposals/{proposal['id']}/decisions")

        assert response.status_code == 200, response.text
        decisions = response.json()
        assert [(d["seq"], d["status"]) for d in decisions] == [(1, "applied"), (2, "pending")]
        # No DR triple to carry: an edited individual create exports as applied
        assert "fields" not in decisions[0]

    def test_reverted_proposal_is_409(self, client, graph):
        proposal = _propose(client, graph, _create_kit(seq=1, graph=graph))
        client.post(
            f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": _op_ids(proposal, 1)}
        )
        assert client.post(f"/api/proposals/{proposal['id']}/revert").status_code == 200

        response = client.get(f"/api/proposals/{proposal['id']}/decisions")
        assert response.status_code == 409
        assert "reverted" in response.json()["detail"]


class TestGold:
    """GET /api/taxonomies/{id}/gold and its JSONL export."""

    def _decide(self, client, graph):
        proposal = _propose(
            client, graph, _create_kit(seq=1, graph=graph), _describe_room(graph, seq=2)
        )
        create_id, describe_id = _op_ids(proposal, 1, 2)
        client.post(f"/api/proposals/{proposal['id']}/apply", json={"operation_ids": [create_id]})
        client.post(
            f"/api/proposals/{proposal['id']}/reject",
            json={"operation_ids": [describe_id], "note": "not now"},
        )
        return proposal

    def test_lists_each_decision(self, client, graph):
        proposal = self._decide(client, graph)

        response = client.get(f"/api/taxonomies/{graph['taxonomy']}/gold")

        assert response.status_code == 200, response.text
        body = response.json()
        assert (body["total"], body["limit"], body["offset"]) == (2, 50, 0)
        applied, rejected = body["items"]
        assert (applied["seq"], applied["decision"]) == (1, "applied")
        assert applied["decided_by"] == "user"
        assert applied["proposal_id"] == proposal["id"]
        assert applied["kind"] == "class" and applied["op"] == "create"
        assert applied["proposed"]["fields"] == applied["applied_fields"]
        assert (rejected["decision"], rejected["reason"]) == ("rejected", "not now")
        assert rejected["applied_fields"] is None and rejected["superseded_at"] is None

    def test_filters_and_pages(self, client, graph):
        self._decide(client, graph)
        url = f"/api/taxonomies/{graph['taxonomy']}/gold"

        def seqs(**params):
            return [d["seq"] for d in client.get(url, params=params).json()["items"]]

        assert seqs(op="update") == [2]
        assert seqs(kind="class", decision="applied") == [1]
        assert seqs(decided_by="policy") == []
        assert seqs(decided_to="2000-01-01T00:00:00Z") == []
        assert seqs(decided_from="2000-01-01T00:00:00Z") == [1, 2]
        assert seqs(limit=1, offset=1) == [2]
        assert client.get(url, params={"decision": "maybe"}).status_code == 422

    def test_filters_by_proposal(self, client, graph):
        first = self._decide(client, graph)
        second = _propose(client, graph, _describe_room(graph, seq=1, text="Every room"))
        client.post(
            f"/api/proposals/{second['id']}/apply", json={"operation_ids": _op_ids(second, 1)}
        )
        url = f"/api/taxonomies/{graph['taxonomy']}/gold"

        def proposal_ids(**params):
            return [d["proposal_id"] for d in client.get(url, params=params).json()["items"]]

        assert proposal_ids(proposal_id=first["id"]) == [first["id"], first["id"]]
        assert proposal_ids(proposal_id=second["id"]) == [second["id"]]
        assert proposal_ids(proposal_id="nope") == []
        assert client.get(url, params={"proposal_id": first["id"]}).json()["total"] == 2

    def test_a_revert_supersedes(self, client, graph):
        proposal = self._decide(client, graph)
        assert client.post(f"/api/proposals/{proposal['id']}/revert").status_code == 200
        url = f"/api/taxonomies/{graph['taxonomy']}/gold"

        # The rejection still stands; the applied decision is superseded.
        assert [d["decision"] for d in client.get(url).json()["items"]] == ["rejected"]
        items = client.get(url, params={"include_superseded": True}).json()["items"]
        assert [d["superseded_by"] for d in items] == ["user", None]

    def test_exports_jsonl(self, client, graph):
        self._decide(client, graph)

        response = client.get(
            f"/api/taxonomies/{graph['taxonomy']}/gold/export", params={"decision": "rejected"}
        )

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/x-ndjson")
        assert "attachment" in response.headers["content-disposition"]
        lines = response.text.splitlines()
        assert [json.loads(line)["seq"] for line in lines] == [2]
        listed = client.get(
            f"/api/taxonomies/{graph['taxonomy']}/gold", params={"decision": "rejected"}
        ).json()["items"]
        assert [json.loads(line) for line in lines] == listed

    def test_unknown_taxonomy_is_404(self, client):
        assert client.get("/api/taxonomies/nope/gold").status_code == 404
        assert client.get("/api/taxonomies/nope/gold/export").status_code == 404

    def test_an_edit_without_a_dr_relationship_id_is_409(self, client, graph, ontology):
        near = ontology.create_property_definition(
            "near", "near", domain_class_id=graph["room"], range_class_id=graph["room"]
        ).id
        proposal = _propose(
            client,
            graph,
            {
                "seq": 1,
                "op": "update",
                "kind": "property",
                "target_id": near,
                "fields": {"title": "close to"},
            },
        )
        [op_id] = _op_ids(proposal, 1)
        client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={"operation_ids": [op_id], "edits": {op_id: {"title": "next to"}}},
        )

        response = client.get(f"/api/proposals/{proposal['id']}/decisions")
        assert response.status_code == 409
        assert "no DR relationship id" in response.json()["detail"]

    def test_missing_proposal_is_404(self, client):
        assert client.get("/api/proposals/nope/decisions").status_code == 404


class FailingRevertService:
    """A RevertService stand-in that raises the given error."""

    def __init__(self, error):
        self.error = error

    def revert_with_summary(self, run_id, on_reverted=None):
        raise self.error


def _client_reverting_with(session_factory, ontology, error):
    app = FastAPI()
    app.include_router(router)
    app.state.proposal_service = ProposalService(
        SQLiteChangeProposalRepository(session_factory),
        ontology,
        ontology._repository,
        FailingRevertService(error),
    )
    return TestClient(app)


class TestRevertErrors:
    def test_a_refused_revert_is_409_nothing_changed(self, session_factory, ontology, graph):
        message = "Cannot revert batch run x; nothing was changed. event: no state"
        client = _client_reverting_with(session_factory, ontology, RevertRefusedError(message))
        proposal = _propose(client, graph, _describe_room(graph, seq=1))

        response = client.post(f"/api/proposals/{proposal['id']}/revert")

        assert response.status_code == 409
        assert response.json()["detail"] == {"message": message, "blocking": []}
        assert client.get(f"/api/proposals/{proposal['id']}").json()["status"] == "open"

    @pytest.mark.parametrize(
        "error, detail",
        [
            (ValueError("Could not restore field title"), "An unexpected error occurred"),
            (EntityNotFoundError("Class", "gone"), "An unexpected error occurred"),
            (
                TransactionAbortedError("scope rolled back"),
                "The change was rolled back; nothing was changed",
            ),
        ],
    )
    def test_any_other_revert_error_is_a_logged_500(
        self, session_factory, ontology, graph, error, detail, caplog
    ):
        client = _client_reverting_with(session_factory, ontology, error)
        proposal = _propose(client, graph, _describe_room(graph, seq=1))

        with caplog.at_level(logging.ERROR):
            response = client.post(f"/api/proposals/{proposal['id']}/revert")

        assert response.status_code == 500
        assert response.json()["detail"] == detail
        assert str(error) in caplog.text
        assert client.get(f"/api/proposals/{proposal['id']}").json()["status"] == "open"


class TestReviewDecisions:
    """#1609: an edited individual create, a rejection reason code and review time."""

    def _study(self, graph):
        return {
            "seq": 1,
            "op": "create",
            "kind": "individual",
            "fields": {"class_ids": [graph["room"]], "title": "Study"},
        }

    def test_an_individual_create_applies_with_an_edited_class_and_title(
        self, client, graph, ontology
    ):
        hall = ontology.create_class(graph["vocab"], "Hall", parent_class_id=graph["room"]).id
        proposal = _propose(client, graph, self._study(graph))
        [op_id] = _op_ids(proposal, 1)

        response = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={
                "operation_ids": [op_id],
                "edits": {op_id: {"class_ids": [hall], "title": "Library"}},
                "review_ms": {op_id: 2500},
            },
        )

        assert response.status_code == 200, response.text
        [op] = response.json()["operations"]
        assert op["status"] == "applied"
        assert op["applied_fields"] == {"class_ids": [hall], "title": "Library"}
        assert op["reason_code"] is None
        [decision] = client.get(f"/api/taxonomies/{graph['taxonomy']}/gold").json()["items"]
        assert decision["decision"] == "applied_with_edits"
        assert decision["proposed"]["fields"]["class_ids"] == [graph["room"]]
        assert decision["applied_fields"]["class_ids"] == [hall]
        assert (decision["review_ms"], decision["reason_code"]) == (2500, None)

    def test_an_individual_create_edit_of_another_field_is_422(self, client, graph):
        proposal = _propose(client, graph, self._study(graph))
        [op_id] = _op_ids(proposal, 1)

        response = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={"operation_ids": [op_id], "edits": {op_id: {"description": "Quiet"}}},
        )

        assert response.status_code == 422
        assert "title and class_ids" in response.text

    def test_reject_with_a_reason_code_and_review_time(self, client, graph):
        proposal = _propose(client, graph, self._study(graph), _describe_room(graph))
        study_id, describe_id = _op_ids(proposal, 1, 2)

        response = client.post(
            f"/api/proposals/{proposal['id']}/reject",
            json={
                "operation_ids": [study_id, describe_id],
                "note": "a passing mention",
                "reason_code": "mentioned_only",
                "review_ms": {study_id: 800},
            },
        )

        assert response.status_code == 200, response.text
        operations = response.json()["operations"]
        assert [o["reason_code"] for o in operations] == ["mentioned_only"] * 2
        assert [o["reason"] for o in operations] == ["a passing mention"] * 2
        url = f"/api/taxonomies/{graph['taxonomy']}/gold"
        items = client.get(url).json()["items"]
        assert [(d["seq"], d["reason_code"], d["review_ms"]) for d in items] == [
            (1, "mentioned_only", 800),
            (2, "mentioned_only", None),
        ]
        lines = client.get(f"{url}/export").text.splitlines()
        assert [json.loads(line)["reason_code"] for line in lines] == ["mentioned_only"] * 2
        assert [json.loads(line)["review_ms"] for line in lines] == [800, None]

    @pytest.mark.parametrize("code", ["incorrect", "keep_current", "outdated"])
    def test_an_update_is_rejected_with_the_new_reason_codes(self, client, graph, code):
        proposal = _propose(client, graph, _describe_room(graph, seq=1))
        [op_id] = _op_ids(proposal, 1)

        response = client.post(
            f"/api/proposals/{proposal['id']}/reject",
            json={"operation_ids": [op_id], "reason_code": code, "note": "as it stands"},
        )

        assert response.status_code == 200, response.text
        [op] = response.json()["operations"]
        assert (op["status"], op["reason_code"], op["reason"]) == ("rejected", code, "as it stands")
        [decision] = client.get(f"/api/taxonomies/{graph['taxonomy']}/gold").json()["items"]
        assert (decision["decision"], decision["reason_code"]) == ("rejected", code)

    def test_an_unknown_reason_code_is_422(self, client, graph):
        proposal = _propose(client, graph, self._study(graph))

        response = client.post(
            f"/api/proposals/{proposal['id']}/reject",
            json={"operation_ids": _op_ids(proposal, 1), "reason_code": "boring"},
        )

        assert response.status_code == 422
        [op] = client.get(f"/api/proposals/{proposal['id']}").json()["operations"]
        assert op["status"] == "pending"

    @pytest.mark.parametrize("action", ["apply", "reject"])
    def test_a_bad_review_time_is_422(self, client, graph, ontology, action):
        proposal = _propose(client, graph, self._study(graph), _describe_room(graph))
        study_id, describe_id = _op_ids(proposal, 1, 2)
        url = f"/api/proposals/{proposal['id']}/{action}"

        negative = client.post(url, json={"operation_ids": [study_id], "review_ms": {study_id: -1}})
        oversized = client.post(
            url, json={"operation_ids": [study_id], "review_ms": {study_id: 2**63}}
        )
        elsewhere = client.post(
            url, json={"operation_ids": [study_id], "review_ms": {describe_id: 10}}
        )

        assert [r.status_code for r in (negative, oversized, elsewhere)] == [422, 422, 422]
        assert [i.title for i in ontology.list_individuals(limit=None)] == ["Den"]
        operations = client.get(f"/api/proposals/{proposal['id']}").json()["operations"]
        assert all(o["status"] == "pending" for o in operations)


class TestReopen:
    """Changing a decision while the review is open: reopen, then decide again."""

    @pytest.fixture()
    def near(self, ontology, graph):
        return ontology.create_property_definition(
            "near", "near", domain_class_id=graph["room"], range_class_id=graph["room"]
        ).id

    def _study(self, graph):
        return {
            "seq": 1,
            "op": "create",
            "kind": "individual",
            "ref": "study",
            "fields": {"class_ids": [graph["room"]], "title": "Study"},
        }

    def _near_den(self, graph, near):
        return {
            "seq": 2,
            "op": "create",
            "kind": "relationship",
            "fields": {
                "source_id": "$study",
                "target_id": graph["den"],
                "property_definition_id": near,
            },
        }

    def _titles(self, ontology):
        return sorted(i.title for i in ontology.list_individuals(limit=None))

    def test_an_accepted_individual_is_undone_and_accepted_again_with_another_class(
        self, client, graph, ontology
    ):
        hall = ontology.create_class(graph["vocab"], "Hall", parent_class_id=graph["room"]).id
        proposal = _propose(client, graph, self._study(graph))
        [op_id] = _op_ids(proposal, 1)
        url = f"/api/proposals/{proposal['id']}"
        client.post(f"{url}/apply", json={"operation_ids": [op_id]})
        assert self._titles(ontology) == ["Den", "Study"]

        reopened = client.post(f"{url}/reopen", json={"operation_ids": [op_id]})

        assert reopened.status_code == 200, reopened.text
        [op] = reopened.json()["operations"]
        assert (op["status"], op["result_entity_id"]) == ("pending", None)
        assert reopened.json()["status"] == "open"
        assert self._titles(ontology) == ["Den"]

        again = client.post(
            f"{url}/apply",
            json={"operation_ids": [op_id], "edits": {op_id: {"class_ids": [hall]}}},
        )
        [op] = again.json()["operations"]
        assert op["status"] == "applied"
        assert ontology.get_individual(op["result_entity_id"]).class_ids == [hall]
        gold = f"/api/taxonomies/{graph['taxonomy']}/gold"
        [standing] = client.get(gold).json()["items"]
        assert standing["decision"] == "applied_with_edits"
        history = client.get(gold, params={"include_superseded": True}).json()["items"]
        assert [d["decision"] for d in history] == ["applied", "applied_with_edits"]
        assert history[0]["superseded_by"] == "user"

        # Reverting the whole proposal still undoes what stands, and only that.
        assert client.post(f"{url}/revert").status_code == 200
        assert self._titles(ontology) == ["Den"]

    def test_a_rejection_reopens_and_can_be_accepted(self, client, graph, ontology):
        proposal = _propose(client, graph, self._study(graph))
        [op_id] = _op_ids(proposal, 1)
        url = f"/api/proposals/{proposal['id']}"
        client.post(f"{url}/reject", json={"operation_ids": [op_id], "reason_code": "other"})

        assert client.post(f"{url}/reopen", json={"operation_ids": [op_id]}).status_code == 200
        [op] = client.post(f"{url}/apply", json={"operation_ids": [op_id]}).json()["operations"]

        assert op["status"] == "applied" and op["reason_code"] is None
        assert self._titles(ontology) == ["Den", "Study"]

    def test_the_relationships_that_use_it_reopen_with_it(self, client, graph, ontology, near):
        proposal = _propose(client, graph, self._study(graph), self._near_den(graph, near))
        study_id, near_id = _op_ids(proposal, 1, 2)
        url = f"/api/proposals/{proposal['id']}"
        client.post(f"{url}/apply", json={"operation_ids": [study_id, near_id]})
        assert len(ontology.list_relationships(limit=None)) == 1

        response = client.post(f"{url}/reopen", json={"operation_ids": [study_id]})

        assert response.status_code == 200, response.text
        assert [o["status"] for o in response.json()["operations"]] == ["pending", "pending"]
        assert ontology.list_relationships(limit=None) == []
        assert self._titles(ontology) == ["Den"]

    def test_an_undecided_operation_is_409_and_an_unknown_one_422(self, client, graph):
        proposal = _propose(client, graph, self._study(graph))
        url = f"/api/proposals/{proposal['id']}/reopen"

        undecided = client.post(url, json={"operation_ids": _op_ids(proposal, 1)})
        unknown = client.post(url, json={"operation_ids": ["nope"]})

        assert (undecided.status_code, unknown.status_code) == (409, 422)

    def test_a_relationship_accepts_with_another_end(self, client, graph, ontology, near):
        hall = ontology.create_individual(graph["room"], "Hall").id
        proposal = _propose(client, graph, self._study(graph), self._near_den(graph, near))
        study_id, near_id = _op_ids(proposal, 1, 2)
        url = f"/api/proposals/{proposal['id']}"
        client.post(f"{url}/apply", json={"operation_ids": [study_id]})

        response = client.post(
            f"{url}/apply",
            json={"operation_ids": [near_id], "edits": {near_id: {"target_id": hall}}},
        )

        assert response.status_code == 200, response.text
        op = _by_seq(response.json())[2]
        assert op["status"] == "applied", op["reason"]
        assert op["applied_fields"]["target_id"] == hall
        [relationship] = ontology.list_relationships(limit=None)
        assert relationship.target_id == hall


def _by_seq(proposal):
    return {o["seq"]: o for o in proposal["operations"]}


class _ExtractedFromSource:
    """A proposal extracted from a small source, and the body of an element added from it."""

    TEXT = "The Study faces the hall. A Pantry sits off the Den."

    @pytest.fixture()
    def source(self, session_factory, ontology, graph):
        [dataset] = ontology.list_datasets(graph["taxonomy"])
        return SQLiteSourceRepository(session_factory).save(
            Source(
                taxonomy_id=graph["taxonomy"],
                dataset_id=dataset.id,
                kind="text",
                title="Notes",
                text=self.TEXT,
                chars=len(self.TEXT),
                pages=1,
                page_starts=[0],
            )
        )

    def _extracted(self, client, graph, source):
        service = client.app.state.proposal_service
        return service.propose(
            graph["taxonomy"],
            "Extracted",
            [
                OperationDraft(
                    seq=1,
                    op="create",
                    kind="individual",
                    fields={"class_ids": [graph["room"]], "title": "Study"},
                )
            ],
            ProposalSource.PIPELINE,
            client_metadata={"source_id": source.id, "pipeline": "individual_extraction"},
        )

    def _body(self, graph, source, quote="Pantry", **extra):
        start = self.TEXT.index(quote)
        return {
            "title": quote,
            "class_ids": [graph["room"]],
            "passage": {
                "source_id": source.id,
                "start": start,
                "end": start + len(quote),
                "quote": quote,
            },
            **extra,
        }


class TestAddIndividual(_ExtractedFromSource):
    """#1610: POST /api/proposals/{id}/operations adds an element the extraction missed."""

    def test_adds_and_applies_it(self, client, graph, source):
        proposal = self._extracted(client, graph, source)

        response = client.post(
            f"/api/proposals/{proposal.id}/operations",
            json=self._body(graph, source, review_ms=1200),
        )

        assert response.status_code == 201, response.text
        study, pantry = response.json()["operations"]
        assert (pantry["seq"], pantry["status"]) == (2, "applied")
        assert pantry["added_by_reviewer"] is True and study["added_by_reviewer"] is False
        assert pantry["evidence"][0]["quote"] == "Pantry"
        url = f"/api/taxonomies/{graph['taxonomy']}/gold"
        [decision] = client.get(url).json()["items"]
        assert (decision["seq"], decision["added"], decision["review_ms"]) == (2, True, 1200)
        [line] = client.get(f"{url}/export").text.splitlines()
        assert json.loads(line)["added"] is True
        shown = client.get(f"/api/proposals/{proposal.id}").json()["operations"]
        assert [o["added_by_reviewer"] for o in shown] == [False, True]

    def test_unknown_proposal_is_404(self, client, graph, source):
        response = client.post("/api/proposals/nope/operations", json=self._body(graph, source))
        assert response.status_code == 404

    def test_a_proposal_not_from_a_source_is_409(self, client, graph, source):
        proposal = _propose(client, graph, _describe_room(graph, seq=1))

        response = client.post(
            f"/api/proposals/{proposal['id']}/operations", json=self._body(graph, source)
        )

        assert response.status_code == 409

    def test_a_reverted_proposal_is_409(self, client, graph, source):
        proposal = self._extracted(client, graph, source)
        client.post(
            f"/api/proposals/{proposal.id}/apply",
            json={"operation_ids": [proposal.operations[0].id]},
        )
        assert client.post(f"/api/proposals/{proposal.id}/revert").status_code == 200

        response = client.post(
            f"/api/proposals/{proposal.id}/operations", json=self._body(graph, source)
        )

        assert response.status_code == 409

    def test_a_landed_proposal_is_409(self, client, graph, source):
        proposal = self._extracted(client, graph, source)
        service = client.app.state.proposal_service
        service.apply(proposal.id, [proposal.operations[0].id])
        service.mark_landed(proposal.id, SourceRevision(commit="abc123"))

        response = client.post(
            f"/api/proposals/{proposal.id}/operations", json=self._body(graph, source)
        )

        assert response.status_code == 409
        assert len(client.get(f"/api/proposals/{proposal.id}").json()["operations"]) == 1

    def test_a_superseded_proposal_is_409(self, client, graph, source):
        proposal = self._extracted(client, graph, source)
        client.app.state.proposal_service.reject(
            proposal.id,
            [proposal.operations[0].id],
            note=SUPERSEDED_REASON.format("newer"),
            decided_by=None,
        )

        response = client.post(
            f"/api/proposals/{proposal.id}/operations", json=self._body(graph, source)
        )

        assert response.status_code == 409
        assert "superseded" in response.json()["detail"]

    def test_adding_the_same_title_again_is_422(self, client, graph, source):
        proposal = self._extracted(client, graph, source)
        url = f"/api/proposals/{proposal.id}/operations"
        assert client.post(url, json=self._body(graph, source)).status_code == 201

        again = client.post(url, json=self._body(graph, source))

        assert again.status_code == 422
        [error] = again.json()["detail"]["errors"]
        assert error["code"] == "duplicate_title"
        body = client.get(f"/api/proposals/{proposal.id}").json()
        assert len(body["operations"]) == 2 and body["status"] == "open"

    @pytest.mark.parametrize(
        "change",
        [
            {"class_ids": ["nope"]},
            {"class_ids": []},
            {"title": ""},
            {"review_ms": -1},
            {"review_ms": 2**31},
        ],
    )
    def test_a_bad_request_is_422(self, client, graph, source, change):
        proposal = self._extracted(client, graph, source)

        response = client.post(
            f"/api/proposals/{proposal.id}/operations", json={**self._body(graph, source), **change}
        )

        assert response.status_code == 422
        assert len(client.get(f"/api/proposals/{proposal.id}").json()["operations"]) == 1

    def test_a_quote_not_at_its_offsets_is_422(self, client, graph, source):
        proposal = self._extracted(client, graph, source)
        body = self._body(graph, source)
        body["passage"]["quote"] = "Larder"

        response = client.post(f"/api/proposals/{proposal.id}/operations", json=body)

        assert response.status_code == 422
        [error] = response.json()["detail"]["errors"]
        assert (error["seq"], error["code"]) == (2, "quote_mismatch")


class TestGoldCheckReview(_ExtractedFromSource):
    """#1613: client_metadata on create, and review annotations on decisions."""

    ORIGIN = {
        "pipeline_type": "individual_extraction",
        "implementation_id": "gold_check",
        "configuration_ref": "gold",
        "configuration_version": 1,
        "digest": "0123456789ab",
    }

    def _study_body(self, graph, **extra):
        study = {
            "seq": 1,
            "op": "create",
            "kind": "individual",
            "ref": "study",
            "fields": {"class_ids": [graph["room"]], "title": "Study"},
        }
        return _body(graph, study, source="pipeline", **extra)

    def test_create_keeps_client_metadata(self, client, graph, source):
        metadata = {"source_id": source.id, "origin": self.ORIGIN, "gold_check": {"split": "dev"}}

        response = client.post(
            "/api/proposals", json=self._study_body(graph, client_metadata=metadata)
        )

        assert response.status_code == 201, response.text
        body = response.json()
        assert body["client_metadata"] == metadata
        assert body["origin"]["implementation_id"] == "gold_check"

    @pytest.mark.parametrize(
        "metadata",
        [{"source_id": "nope"}, {"origin": {"pipeline_type": "x"}}, ["not", "an", "object"]],
    )
    def test_create_with_bad_client_metadata_is_422(self, client, graph, source, metadata):
        response = client.post(
            "/api/proposals", json=self._study_body(graph, client_metadata=metadata)
        )

        assert response.status_code == 422
        assert client.get("/api/proposals").json()["total"] == 0

    def test_apply_reject_and_add_record_annotations(self, client, graph, source, ontology):
        hall = ontology.create_class(graph["vocab"], "Hall", parent_class_id=graph["room"]).id
        proposal = _propose(client, graph, _create_kit(seq=1, graph=graph), _describe_room(graph))
        kit_id, describe_id = _op_ids(proposal, 1, 2)
        extracted = self._extracted(client, graph, source)

        applied = client.post(
            f"/api/proposals/{proposal['id']}/apply",
            json={
                "operation_ids": [kit_id],
                "annotations": {kit_id: {"tier": "core", "also_defensible": [hall]}},
            },
        )
        rejected = client.post(
            f"/api/proposals/{proposal['id']}/reject",
            json={
                "operation_ids": [describe_id],
                "annotations": {describe_id: {"tier": "supporting"}},
            },
        )
        added = client.post(
            f"/api/proposals/{extracted.id}/operations",
            json=self._body(graph, source, annotation={"tier": "core"}),
        )

        assert [r.status_code for r in (applied, rejected, added)] == [200, 200, 201]
        url = f"/api/taxonomies/{graph['taxonomy']}/gold"
        notes = [d["annotations"] for d in client.get(url).json()["items"]]
        assert notes == [
            {"tier": "core", "also_defensible": [hall]},
            {"tier": "supporting"},
            {"tier": "core"},
        ]
        exported = [
            json.loads(line)["annotations"]
            for line in client.get(f"{url}/export").text.splitlines()
        ]
        assert exported == notes

    @pytest.mark.parametrize(
        "annotation",
        [{"tier": "central"}, {"rank": 1}, {"also_defensible": ["nope"]}],
    )
    def test_a_bad_annotation_is_422(self, client, graph, source, annotation):
        proposal = _propose(client, graph, _create_kit(seq=1, graph=graph))
        [kit_id] = _op_ids(proposal, 1)

        for action in ("apply", "reject"):
            response = client.post(
                f"/api/proposals/{proposal['id']}/{action}",
                json={"operation_ids": [kit_id], "annotations": {kit_id: annotation}},
            )
            assert response.status_code == 422, (action, response.text)
        [op] = client.get(f"/api/proposals/{proposal['id']}").json()["operations"]
        assert op["status"] == "pending"

    @pytest.mark.parametrize(
        "key", ["run_id", "pipeline", "pages", "extraction_id", "extraction_started_at", "partial"]
    )
    def test_create_cant_set_what_an_extraction_run_records(self, client, graph, source, key):
        metadata = {"source_id": source.id, key: "individual_extraction"}

        response = client.post(
            "/api/proposals", json=self._study_body(graph, client_metadata=metadata)
        )

        assert response.status_code == 422
        assert key in response.text
        assert client.get("/api/proposals").json()["total"] == 0


class TestListByImplementation:
    """#1614: GET /api/proposals?implementation_id= lists the proposals its runs made."""

    def _made_by(self, client, graph, implementation_id, title):
        origin = {
            "pipeline_type": "individual_extraction",
            "implementation_id": implementation_id,
            "configuration_ref": "gold",
            "configuration_version": 1,
            "digest": "0123456789ab",
        }
        return _propose(
            client,
            graph,
            _describe_room(graph, seq=1, text=title),
            source="pipeline",
            client_metadata={"origin": origin},
        )

    def test_filter_total_and_paging(self, client, graph):
        first = self._made_by(client, graph, "gold_check", "First")
        self._made_by(client, graph, "single_call", "Other")
        _propose(client, graph, _create_kit(seq=1, graph=graph))
        second = self._made_by(client, graph, "gold_check", "Second")

        listed = client.get("/api/proposals", params={"implementation_id": "gold_check"}).json()
        page = client.get(
            "/api/proposals", params={"implementation_id": "gold_check", "limit": 1, "offset": 1}
        ).json()

        assert [p["id"] for p in listed["items"]] == [second["id"], first["id"]]
        assert listed["total"] == 2
        assert [p["id"] for p in page["items"]] == [first["id"]]
        assert (page["total"], page["limit"], page["offset"]) == (2, 1, 1)
        assert client.get("/api/proposals").json()["total"] == 4
        none = client.get("/api/proposals", params={"implementation_id": "nope"}).json()
        assert (none["items"], none["total"]) == ([], 0)


class TestListFiltersAndSummary:
    """#1626: pipeline_type in the query, and the summary form with counts only."""

    def _made_by(self, client, graph, pipeline_type, title):
        origin = {
            "pipeline_type": pipeline_type,
            "implementation_id": "single_call",
            "configuration_ref": "default",
            "configuration_version": 1,
            "digest": "0123456789ab",
        }
        return _propose(
            client,
            graph,
            _describe_room(graph, seq=1, text=title),
            source="pipeline",
            client_metadata={"origin": origin},
        )

    def test_filter_by_pipeline_type_with_a_correct_total(self, client, graph):
        made = self._made_by(client, graph, "individual_extraction", "Mine")
        self._made_by(client, graph, "schema_extraction", "Other")

        listed = client.get(
            "/api/proposals", params={"pipeline_type": "individual_extraction"}
        ).json()

        assert [p["id"] for p in listed["items"]] == [made["id"]]
        assert listed["total"] == 1

    def test_the_summary_form_has_counts_and_no_operations(self, client, graph):
        made = self._made_by(client, graph, "individual_extraction", "Mine")
        expected = [
            {
                "op": "update",
                "kind": "class",
                "status": made["operations"][0]["status"],
                "scope": made["operations"][0]["scope"],
                "count": 1,
            }
        ]

        summary = client.get("/api/proposals", params={"fields": "summary"}).json()
        full = client.get("/api/proposals").json()

        (item,) = summary["items"]
        assert (item["id"], item["operations"], item["counts"]) == (made["id"], [], expected)
        assert item["origin"]["pipeline_type"] == "individual_extraction"
        assert full["items"][0]["counts"] == expected
        assert len(full["items"][0]["operations"]) == 1
        assert client.get("/api/proposals", params={"fields": "nope"}).status_code == 422


class TestSplitIndividual(_ExtractedFromSource):
    """#1679: POST /api/proposals/{id}/split splits an element into one per part."""

    def _extracted_with_link(self, client, ontology, graph, source):
        """ "Study and Pantry" (seq 1), near the Den (seq 2)."""
        near = ontology.create_property_definition(
            "near", "near", domain_class_id=graph["room"], range_class_id=graph["room"]
        )
        start = self.TEXT.index("Study")
        quote = {"source_id": source.id, "start": start, "end": start + 5, "quote": "Study"}
        return client.app.state.proposal_service.propose(
            graph["taxonomy"],
            "Extracted",
            [
                OperationDraft(
                    seq=1,
                    op="create",
                    kind="individual",
                    ref="both",
                    fields={"class_ids": [graph["room"]], "title": "Study and Pantry"},
                    evidence=[quote],
                ),
                OperationDraft(
                    seq=2,
                    op="create",
                    kind="relationship",
                    fields={
                        "property_definition_id": near.id,
                        "source_id": "$both",
                        "target_id": graph["den"],
                    },
                ),
            ],
            ProposalSource.PIPELINE,
            client_metadata={"source_id": source.id, "pipeline": "individual_extraction"},
        )

    def test_splits_applies_the_parts_and_carries_the_relationship(
        self, client, ontology, graph, source
    ):
        proposal = self._extracted_with_link(client, ontology, graph, source)
        [element, link] = proposal.operations

        response = client.post(
            f"/api/proposals/{proposal.id}/split",
            json={
                "operation_id": element.id,
                "parts": ["Study", "Pantry"],
                "carry": {link.id: [1]},
                "review_ms": 2500,
            },
        )

        assert response.status_code == 201, response.text
        ops = _by_seq(response.json())
        assert (ops[1]["status"], ops[1]["reason_code"]) == ("rejected", "split")
        assert (ops[2]["status"], ops[2]["reason_code"]) == ("rejected", "split")
        study, pantry, carried = ops[3], ops[4], ops[5]
        assert [study["fields"]["title"], pantry["fields"]["title"]] == ["Study", "Pantry"]
        assert all(p["status"] == "applied" and p["added_by_reviewer"] for p in (study, pantry))
        assert study["split_from"] == pantry["split_from"] == element.id
        assert study["evidence"][0]["quote"] == "Study"
        assert carried["status"] == "pending" and carried["split_from"] == link.id
        assert carried["fields"]["source_id"] == f"${pantry['ref']}"
        url = f"/api/taxonomies/{graph['taxonomy']}/gold"
        decisions = {d["seq"]: d for d in client.get(url).json()["items"]}
        assert sorted(decisions) == [1, 3, 4]
        assert (decisions[1]["reason_code"], decisions[1]["review_ms"]) == ("split", 2500)
        assert decisions[3]["added"] and decisions[3]["proposed"]["split_from"] == element.id

        applied = client.post(
            f"/api/proposals/{proposal.id}/apply", json={"operation_ids": [carried["id"]]}
        )
        assert _by_seq(applied.json())[5]["status"] == "applied"
        [relationship] = ontology.list_relationships(limit=None)
        assert relationship.source_id == pantry["result_entity_id"]

    def test_reopening_the_element_undoes_the_split(self, client, ontology, graph, source):
        proposal = self._extracted_with_link(client, ontology, graph, source)
        [element, link] = proposal.operations
        split = client.post(
            f"/api/proposals/{proposal.id}/split",
            json={"operation_id": element.id, "parts": ["Study", "Pantry"]},
        ).json()
        carried = [o["id"] for o in split["operations"] if o["split_from"] == link.id]
        client.post(f"/api/proposals/{proposal.id}/apply", json={"operation_ids": carried})
        assert len(ontology.list_relationships(limit=None)) == 2

        response = client.post(
            f"/api/proposals/{proposal.id}/reopen", json={"operation_ids": [element.id]}
        )

        assert response.status_code == 200, response.text
        ops = _by_seq(response.json())
        assert [ops[s]["status"] for s in (1, 2)] == ["pending", "pending"]
        assert {ops[s]["status"] for s in (3, 4, 5, 6)} == {"withdrawn"}
        titles = {i.title for i in ontology.list_individuals(class_id=graph["room"], limit=None)}
        assert titles == {"Den"}
        assert ontology.list_relationships(limit=None) == []
        url = f"/api/taxonomies/{graph['taxonomy']}/gold"
        assert client.get(url).json()["items"] == []

    def test_a_plain_reject_as_split_is_422(self, client, ontology, graph, source):
        proposal = self._extracted_with_link(client, ontology, graph, source)

        response = client.post(
            f"/api/proposals/{proposal.id}/reject",
            json={"operation_ids": [proposal.operations[0].id], "reason_code": "split"},
        )

        assert response.status_code == 422

    @pytest.mark.parametrize(
        "change",
        [
            {"parts": ["Study"]},
            {"parts": ["Study", ""]},
            {"parts": ["Study", "Study"]},
            {"parts": ["Study", "Den"]},
            {"carry": {"nope": [0]}},
            {"operation_id": "nope"},
        ],
    )
    def test_a_bad_split_is_422_and_changes_nothing(self, client, ontology, graph, source, change):
        proposal = self._extracted_with_link(client, ontology, graph, source)
        body = {"operation_id": proposal.operations[0].id, "parts": ["Study", "Pantry"], **change}

        response = client.post(f"/api/proposals/{proposal.id}/split", json=body)

        assert response.status_code == 422, response.text
        shown = client.get(f"/api/proposals/{proposal.id}").json()["operations"]
        assert [o["status"] for o in shown] == ["pending", "pending"]

    def test_a_decided_element_is_409(self, client, ontology, graph, source):
        proposal = self._extracted_with_link(client, ontology, graph, source)
        element = proposal.operations[0]
        client.post(
            f"/api/proposals/{proposal.id}/reject",
            json={"operation_ids": [element.id], "reason_code": "other"},
        )

        response = client.post(
            f"/api/proposals/{proposal.id}/split",
            json={"operation_id": element.id, "parts": ["Study", "Pantry"]},
        )

        assert response.status_code == 409


class TestListSearch:
    """#1800: q matches words in the title and rationale, and the start of an id."""

    def _made(self, client, graph, title, rationale=None):
        return _propose(
            client,
            graph,
            _describe_room(graph, seq=1),
            **{"title": title, "rationale": rationale},
        )

    def _ids(self, client, q):
        listed = client.get("/api/proposals", params={"q": q, "fields": "summary"}).json()
        return [p["id"] for p in listed["items"]], listed["total"]

    def test_words_match_the_title_or_rationale_in_any_case(self, client, graph):
        glossary = self._made(client, graph, "Add Glossary terms")
        reasoned = self._made(client, graph, "Rename", "so the glossary reads better")
        self._made(client, graph, "Unrelated")

        ids, total = self._ids(client, "GLOSSARY")
        assert (sorted(ids), total) == (sorted([glossary["id"], reasoned["id"]]), 2)
        assert self._ids(client, "glossary terms") == ([glossary["id"]], 1)
        assert self._ids(client, "glossary nothing") == ([], 0)

    def test_the_start_of_an_id_matches_when_the_text_looks_like_one(self, client, graph):
        made = self._made(client, graph, "Add terms")
        self._made(client, graph, "Other")
        short = made["id"][:8]

        assert self._ids(client, short) == ([made["id"]], 1)
        assert self._ids(client, short.upper()) == ([made["id"]], 1)
        assert self._ids(client, made["id"]) == ([made["id"]], 1)

    def test_text_that_isnt_hex_never_matches_an_id(self, client, graph):
        made = self._made(client, graph, "Add terms")

        assert self._ids(client, made["id"][:3]) == ([], 0)
        assert self._ids(client, "zz" + made["id"][:8]) == ([], 0)

    def test_wildcards_in_the_text_are_literal(self, client, graph):
        self._made(client, graph, "Add terms")

        assert self._ids(client, "%")[1] == 0
        assert self._ids(client, "_dd")[1] == 0

    def test_blank_text_lists_everything(self, client, graph):
        self._made(client, graph, "Add terms")

        assert self._ids(client, "  ")[1] == 1
