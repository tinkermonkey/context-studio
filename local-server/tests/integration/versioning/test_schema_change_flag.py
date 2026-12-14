"""
Integration tests (#2131): flagging that the schema needs to change, over the
REST route and the MCP tool, on real SQLite. The claim and the decision's link
to it are written together, and a re-split of the decision's reason keeps the
claim.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import json
import tempfile
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from adapters.chat.proposal_tools import FlagSchemaChangeTool
from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from adapters.web.proposals_routes import router
from domain.ontology.services import OntologyService
from domain.versioning.claims import ClaimFilter, ClaimService, NoteSource, decision_note_ref
from domain.versioning.gold import SCHEMA_CHANGE, DecisionFilter
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.proposals import ProposalSource
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder


@pytest.fixture()
def parts():
    """Wired as in app.py: proposals and claims share one session factory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        shared = SharedSessionFactory(sessionmaker(bind=engine))
        ontology_repo = SQLiteOntologyRepository(session_factory=shared)
        change_repo = SQLiteChangeRepository(session_factory=shared)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, change_repo)
        ontology = OntologyService(ontology_repo, FakeEmbeddingService(), publisher)
        claims_repo = SQLiteClaimRepository(shared)
        service = ProposalService(
            SQLiteChangeProposalRepository(shared),
            ontology,
            ontology_repo,
            RevertService(
                change_repo=change_repo,
                ontology_repo=ontology_repo,
                transaction_scope=SqliteTransactionScope(shared),
            ),
            transaction_scope=SqliteTransactionScope(shared),
            claims=claims_repo,
        )
        yield ontology, service, ClaimService(claims_repo, ontology_repo)
        engine.dispose()


@pytest.fixture()
def house(parts):
    ontology = parts[0]
    taxonomy = ontology.create_taxonomy(title="House")
    vocab = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Vocabulary")
    room = ontology.create_class(vocab.id, "Room", description="A room")
    return {"taxonomy": taxonomy.id, "vocab": vocab.id, "room": room.id}


@pytest.fixture()
def client(parts):
    app = FastAPI()
    app.include_router(router)
    app.state.proposal_service = parts[1]
    return TestClient(app)


def propose(service, house):
    return service.propose(
        house["taxonomy"],
        "Kits",
        [
            OperationDraft(
                1, T.CREATE, K.CLASS, fields={"concept_scheme_id": house["vocab"], "title": "Kit"}
            ),
            OperationDraft(2, T.UPDATE, K.CLASS, house["room"], fields={"description": "Any"}),
        ],
        ProposalSource.MCP,
    )


def schema_claims(claim_service, house):
    return [
        c
        for c in claim_service.list_claims(ClaimFilter(taxonomy_id=house["taxonomy"]))
        if c.key.endswith("#schema")
    ]


def standing(service, proposal_id):
    return service.list_decisions(DecisionFilter(proposal_id=proposal_id))


class TestRoute:
    def test_flagging_a_decided_operation_records_the_claim_and_link(self, parts, house, client):
        _, service, claim_service = parts
        proposal = propose(service, house)
        room_op = proposal.operations[1]
        service.reject(proposal.id, [room_op.id], "no", annotations={room_op.id: {"tier": "core"}})

        response = client.post(
            f"/api/proposals/{proposal.id}/operations/{room_op.id}/schema-change",
            json={
                "text": "Room needs a purpose attribute",
                "affected_ids": [house["room"]],
                "intended_class": "Room",
            },
        )

        assert response.status_code == 200, response.text
        [claim] = schema_claims(claim_service, house)
        assert claim.note_source is NoteSource.REVIEWER
        assert claim.subject_id == house["room"]
        assert response.json()["annotations"] == {
            "tier": "core",
            SCHEMA_CHANGE: {
                "claim_id": claim.id,
                "claim_key": claim.key,
                "text": "Room needs a purpose attribute",
                "intended_class": "Room",
            },
        }
        [decision] = standing(service, proposal.id)
        assert decision.annotations == response.json()["annotations"]

    def test_an_undecided_operation_is_409(self, parts, house, client):
        proposal = propose(parts[1], house)

        response = client.post(
            f"/api/proposals/{proposal.id}/operations/{proposal.operations[0].id}/schema-change",
            json={"text": "x"},
        )

        assert response.status_code == 409

    def test_an_unknown_operation_is_422_and_unknown_proposal_404(self, parts, house, client):
        proposal = propose(parts[1], house)

        unknown_op = client.post(
            f"/api/proposals/{proposal.id}/operations/nope/schema-change", json={"text": "x"}
        )
        unknown_proposal = client.post(
            "/api/proposals/nope/operations/nope/schema-change", json={"text": "x"}
        )

        assert unknown_op.status_code == 422
        assert unknown_proposal.status_code == 404

    @pytest.mark.parametrize("body", [{}, {"text": ""}, {"text": "x", "rank": 1}])
    def test_a_bad_body_is_422(self, parts, house, client, body):
        proposal = propose(parts[1], house)
        op = proposal.operations[0]
        parts[1].apply(proposal.id, [op.id])

        response = client.post(
            f"/api/proposals/{proposal.id}/operations/{op.id}/schema-change", json=body
        )

        assert response.status_code == 422

    def test_applying_with_a_schema_change_annotation(self, parts, house, client):
        _, service, claim_service = parts
        proposal = propose(service, house)
        op = proposal.operations[0]

        response = client.post(
            f"/api/proposals/{proposal.id}/apply",
            json={
                "operation_ids": [op.id],
                "annotations": {op.id: {"schema_change": {"text": "Kits need a scheme"}}},
            },
        )

        assert response.status_code == 200, response.text
        [claim] = schema_claims(claim_service, house)
        [decision] = standing(service, proposal.id)
        assert decision.annotations[SCHEMA_CHANGE]["claim_id"] == claim.id


class TestTool:
    def test_the_tool_flags_by_seq(self, parts, house):
        _, service, claim_service = parts
        proposal = propose(service, house)
        service.apply(proposal.id, [proposal.operations[0].id])
        tool = FlagSchemaChangeTool(service, ProposalSource.MCP)

        outcome = tool._run_safely(
            {
                "proposal_id": proposal.id,
                "seq": 1,
                "text": "Kits are equipment, not rooms",
                "affected": ["Equipment"],
                "intended_class": "Equipment",
            }
        )

        assert not outcome.is_error, outcome.content
        [claim] = schema_claims(claim_service, house)
        assert claim.unresolved_refs == ["Equipment"]
        assert json.loads(outcome.content)["schema_change"]["claim_id"] == claim.id
        assert claim.note_source is NoteSource.AGENT
        assert claim.note_agent == "mcp"

    def test_the_tool_names_the_agent_it_is_given(self, parts, house):
        _, service, claim_service = parts
        proposal = propose(service, house)
        service.apply(proposal.id, [proposal.operations[0].id])
        tool = FlagSchemaChangeTool(service, ProposalSource.MCP)

        outcome = tool._run_safely(
            {
                "proposal_id": proposal.id,
                "seq": 1,
                "text": "Kits are equipment",
                "agent": "Claude Code",
            }
        )

        assert not outcome.is_error, outcome.content
        [claim] = schema_claims(claim_service, house)
        assert claim.note_source is NoteSource.AGENT
        assert claim.note_agent == "Claude Code"

    def test_an_undecided_operation_is_an_error_outcome(self, parts, house):
        proposal = propose(parts[1], house)
        tool = FlagSchemaChangeTool(parts[1], ProposalSource.MCP)

        outcome = tool._run_safely({"proposal_id": proposal.id, "seq": 1, "text": "x"})

        assert outcome.is_error and "not decided" in outcome.content

    def test_an_unknown_seq_is_an_argument_error(self, parts, house):
        proposal = propose(parts[1], house)
        tool = FlagSchemaChangeTool(parts[1], ProposalSource.MCP)

        outcome = tool._run_safely({"proposal_id": proposal.id, "seq": 9, "text": "x"})

        assert outcome.is_error and "Invalid arguments" in outcome.content


def test_a_re_split_of_the_reason_keeps_the_schema_change(parts, house):
    _, service, claim_service = parts
    proposal = propose(service, house)
    op = proposal.operations[0]
    service.reject(
        proposal.id, [op.id], "Too vague", annotations={op.id: {SCHEMA_CHANGE: {"text": "Kits?"}}}
    )
    [decision] = standing(service, proposal.id)

    claim_service.retire_note_claims(house["taxonomy"], decision_note_ref(decision.id))

    [claim] = schema_claims(claim_service, house)
    assert claim.note_text == "Too vague"
