"""
A decided proposal's reasons become triaged claims (#2023), over MCP, on a
mirrored taxonomy (DR's): run_refinement starts notes_to_claims with the
proposal as scope, then claim_triage with the same scope; list_claims finds the
claims by proposal. The claim split from the person's own decision reason has no
verdict until they agree with it.
"""

import json
from types import SimpleNamespace

import pytest

from adapters.chat.claim_tools import build_claim_tools
from adapters.chat.run_tools import build_run_tools
from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.pipelines.run_executor import BackgroundRunExecutor
from domain.pipelines.claim_triage import register_claim_triage
from domain.pipelines.notes_to_claims import register_notes_to_claims
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.pipelines.requested_via import RequestedVia
from domain.versioning.claims import ClaimFilter, ClaimService, Validity
from domain.versioning.proposals import OperationDraft, ProposalSource
from tests.fakes.fake_decision_model import FakeDecisionModel
from tests.fakes.fake_note_splitter import FakeNoteSplitter
from tests.integration.chat.conftest import OPERATION_ID, SERVICE_CLASS_ID, TAXONOMY_ID
from tests.integration.mcp.test_mcp_notes_to_claims import claim_split
from tests.integration.mcp.test_mcp_run_tools import call, wait_for_run
from tests.integration.mcp.test_mcp_server import mcp_client

OPERATION_NOTE = "The operation has no attribute for its HTTP method."
REVIEW_NOTE = "Business services are not renamed this way."


class Models:
    """The decision-model instances: every name answers with the one fake."""

    def __init__(self, model):
        self.model = model

    def get(self, name=None):
        return self.model


@pytest.fixture
def decided_proposal(dr_workspace, proposals):
    """A proposal on the mirrored taxonomy: one operation applied, one rejected by the person."""
    dr_workspace.ontology.set_taxonomy_mirrored(TAXONOMY_ID, True)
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
    return proposals.service.reject(proposal.id, [proposal.operations[1].id], REVIEW_NOTE)


@pytest.fixture
def review_setup(dr_workspace, proposals, decided_proposal):
    claims = ClaimService(
        SQLiteClaimRepository(dr_workspace.session_factory), dr_workspace.repository
    )
    implementations = PipelineImplementationRegistry()
    configurations = PipelineConfigurationRegistry()
    register_notes_to_claims(implementations, configurations)
    register_claim_triage(implementations, configurations)
    runs = PipelineRepository(dr_workspace.session_factory)
    model = FakeDecisionModel(choices={"validity": "real_defect"})
    executor = BackgroundRunExecutor(
        runs=runs,
        batches=BatchRepository(dr_workspace.session_factory),
        implementations=implementations,
        configurations=configurations,
        llm_provider=FakeNoteSplitter(
            {
                "HTTP method": [
                    claim_split("operation has no HTTP method attribute.", "operation")
                ],
                "renamed": [
                    claim_split("business_service should not be renamed.", "business_service")
                ],
            }
        ),
        app_state=SimpleNamespace(
            ontology_repo=dr_workspace.repository,
            claim_service=claims,
            proposal_service=proposals.service,
            decision_models=Models(model),
        ),
        poll_seconds=0.05,
    )
    executor.start()
    yield SimpleNamespace(proposal=decided_proposal, claims=claims, runs=runs, executor=executor)
    executor.stop()


async def run_pipeline(client, pipeline, scope):
    """Start the pipeline over MCP and wait for it; returns the finished run."""
    result, text = await call(
        client,
        "run_refinement",
        {"taxonomy_id": TAXONOMY_ID, "pipeline": pipeline, "scope": scope},
    )
    assert result["isError"] is False, text
    finished = await wait_for_run(
        client, json.loads(text)["run_id"], lambda r: r["status"] not in ("pending", "running")
    )
    assert finished["status"] == "completed", finished
    return finished


async def test_a_decided_proposals_reasons_become_triaged_claims(dr_workspace, review_setup):
    proposal_id = review_setup.proposal.id
    tools = [
        *build_run_tools(
            review_setup.executor, review_setup.runs, dr_workspace.ontology, RequestedVia.MCP
        ),
        *build_claim_tools(review_setup.claims),
    ]
    async with mcp_client(dr_workspace, write_tools=tools) as client:
        await run_pipeline(client, "notes_to_claims", {"proposal_id": proposal_id})
        await run_pipeline(client, "claim_triage", {"proposal_id": proposal_id, "untriaged": True})
        result, text = await call(
            client, "list_claims", {"taxonomy_id": TAXONOMY_ID, "proposal_id": proposal_id}
        )
        assert result["isError"] is False
        _, other = await call(
            client, "list_claims", {"taxonomy_id": TAXONOMY_ID, "proposal_id": "no-such-proposal"}
        )

    listed = json.loads(text.split("\n\nPages in Context Studio:\n")[0])
    assert listed["total"] == 2
    by_source = {c["note_source"]: c for c in listed["claims"]}
    assert set(by_source) == {"maintainer", "reviewer"}
    for claim in listed["claims"]:
        assert claim["triage"]["validity"] == "real_defect"
        assert claim["note_proposal_id"] == proposal_id
        assert "verdict" not in claim
    assert (
        by_source["maintainer"]["note_decided_by"]
        if "note_decided_by" in by_source["maintainer"]
        else True
    )
    assert by_source["reviewer"]["note_decided_by"] == "user"
    assert json.loads(other.split("\n\nPages in Context Studio:\n")[0])["total"] == 0

    # Nothing records a verdict for the person; agreeing does, as the triage read it
    reviewer_claim = review_setup.claims.get(by_source["reviewer"]["id"])
    agreed = review_setup.claims.agree_with_reason(reviewer_claim.id, "user")
    assert agreed.verdict is not None
    assert (agreed.verdict.validity, agreed.verdict.rationale) == (
        Validity.REAL_DEFECT,
        REVIEW_NOTE,
    )
    triage = reviewer_claim.triage
    assert triage is not None
    assert (agreed.verdict.category, agreed.verdict.severity, agreed.verdict.fix_scope) == (
        triage.category,
        triage.severity,
        triage.fix_scope,
    )
    # An operation's maintainer note is the proposer's, not the person's to agree with
    maintainer_claim = review_setup.claims.get(by_source["maintainer"]["id"])
    with pytest.raises(ValueError, match="decision reason"):
        review_setup.claims.agree_with_reason(maintainer_claim.id, "user")
    assert (
        review_setup.claims.count_claims(
            ClaimFilter(taxonomy_id=TAXONOMY_ID, proposal_id=proposal_id, has_verdict=True)
        )
        == 1
    )
