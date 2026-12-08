"""
Agreeing with a claim split from your own decision reason (#2023), and listing
claims by proposal, through the claims routes on real SQLite.
"""

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.web.claims_routes import router
from domain.versioning.claims import Claim, ClaimService, ClaimTriage, NoteSource
from domain.versioning.gold import DecisionFilter
from domain.versioning.proposals import OperationDraft, ProposalSource
from tests.integration.chat.conftest import (  # noqa: F401 - shared fixtures
    OPERATION_ID,
    SERVICE_CLASS_ID,
    TAXONOMY_ID,
    dr_workspace,
    proposals,
)

REASON = "Business services are not renamed this way."
OPERATION_NOTE = "The operation lacks an HTTP method."


def claim_from(note_ref, source, text, note_text):
    return Claim(
        taxonomy_id=TAXONOMY_ID,
        key=f"{note_ref}#1",
        text=text,
        note_ref=note_ref,
        note_source=source,
        note_text=note_text,
    )


@pytest.fixture
def world(dr_workspace, proposals):
    """A proposal whose second operation the person rejected, with a claim from each note."""
    proposal = proposals.service.propose(
        TAXONOMY_ID,
        "Enrich the API layer",
        [
            OperationDraft(
                seq=1,
                op="update",
                kind="class",
                target_id=OPERATION_ID,
                fields={"description": "One callable operation of an API"},
                notes=OPERATION_NOTE,
            ),
            OperationDraft(
                seq=2,
                op="update",
                kind="class",
                target_id=SERVICE_CLASS_ID,
                fields={"title": "Service"},
            ),
        ],
        source=ProposalSource.MCP,
    )
    proposal = proposals.service.reject(proposal.id, [proposal.operations[1].id], REASON)
    decision = proposals.service.list_decisions(
        DecisionFilter(taxonomy_id=TAXONOMY_ID, proposal_id=proposal.id)
    )[0]
    claims = ClaimService(
        SQLiteClaimRepository(dr_workspace.session_factory), dr_workspace.repository
    )
    claims.submit(
        TAXONOMY_ID,
        [
            claim_from(
                f"op:{proposal.operations[0].id}",
                NoteSource.MAINTAINER,
                "operation has no HTTP method",
                OPERATION_NOTE,
            ),
            claim_from(
                f"decision:{decision.id}",
                NoteSource.REVIEWER,
                "business_service should not be renamed",
                REASON,
            ),
            claim_from(
                "api.operation", NoteSource.MAINTAINER, "a client's claim", "a client's note"
            ),
        ],
    )
    app = FastAPI()
    app.include_router(router)
    app.state.claim_service = claims
    return SimpleNamespace(client=TestClient(app), proposal=proposal, claims=claims)


def claims_of(world, **params):
    """The taxonomy's claims by the kind of note each came from (op, decision, or the ref)."""
    response = world.client.get(f"/api/taxonomies/{TAXONOMY_ID}/claims", params=params)
    assert response.status_code == 200
    return {c["note_ref"].split(":")[0]: c for c in response.json()["items"]}


def test_claims_are_listed_by_the_proposal_their_note_came_from(world):
    by_note = claims_of(world, proposal_id=world.proposal.id)
    assert set(by_note) == {"op", "decision"}
    assert {c["note_proposal_id"] for c in by_note.values()} == {world.proposal.id}
    assert by_note["decision"]["note_decided_by"] == "user"
    assert by_note["op"]["note_decided_by"] is None
    assert len(claims_of(world)) == 3
    assert claims_of(world, proposal_id="another-proposal") == {}


def triage(world, claim_id, **fields):
    world.claims.save_triage(claim_id, ClaimTriage(model="clef", **fields))


def test_agreeing_records_the_triage_with_the_reason_as_written(world):
    claim = claims_of(world, proposal_id=world.proposal.id)["decision"]
    assert claim["verdict"] is None
    triage(
        world,
        claim["id"],
        validity="works_as_designed",
        category="naming",
        severity=1,
        fix_scope=2,
    )

    response = world.client.post(f"/api/claims/{claim['id']}/agree")

    assert response.status_code == 200
    verdict = response.json()["verdict"]
    assert verdict["validity"] == "works_as_designed"
    assert (verdict["category"], verdict["severity"], verdict["fix_scope"]) == ("naming", 1, 2)
    assert (verdict["rationale"], verdict["adjudicated_by"]) == (REASON, "user")
    assert response.json()["state"] == "not_a_defect"


def test_agreeing_follows_a_real_defect_triage(world):
    claim = claims_of(world, proposal_id=world.proposal.id)["decision"]
    triage(world, claim["id"], validity="real_defect")

    response = world.client.post(f"/api/claims/{claim['id']}/agree")

    assert response.status_code == 200
    assert response.json()["verdict"]["validity"] == "real_defect"
    assert response.json()["state"] == "judged"


def test_agreeing_is_refused_for_an_untriaged_claim(world):
    claim = claims_of(world, proposal_id=world.proposal.id)["decision"]

    response = world.client.post(f"/api/claims/{claim['id']}/agree")

    assert response.status_code == 422
    assert "triage it first" in response.json()["detail"]
    assert world.client.get(f"/api/claims/{claim['id']}").json()["verdict"] is None


def test_agreeing_is_refused_for_a_claim_from_another_note(world):
    by_note = claims_of(world)
    for note in ("op", "api.operation"):
        claim_id = by_note[note]["id"]
        triage(world, claim_id, validity="real_defect")
        response = world.client.post(f"/api/claims/{claim_id}/agree")
        assert response.status_code == 422
        assert "decision reason" in response.json()["detail"]
        assert world.client.get(f"/api/claims/{claim_id}").json()["verdict"] is None
    assert world.client.post("/api/claims/missing/agree").status_code == 404
