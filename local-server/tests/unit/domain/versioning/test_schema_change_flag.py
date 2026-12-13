"""
Unit tests (#2131): a review can conclude that the schema needs to change. The
element is still decided under today's schema; the finding is a reviewer claim
on the taxonomy, linked from the decision, and stays linked when the operation
is decided again.
"""

import pytest

from domain.versioning.claims import (
    ClaimFilter,
    ClaimService,
    NoteSource,
    decision_note_ref,
    schema_change_key,
)
from domain.versioning.exceptions import ChangeProposalStateError
from domain.versioning.gold import SCHEMA_CHANGE, DecisionFilter, SchemaChange
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, ProposalSource
from tests.fakes.fake_claim_repository import FakeClaimRepository
from tests.fakes.fake_entity_source_repository import FakeEntitySourceRepository
from tests.unit.domain.versioning.test_proposal_service import (  # noqa: F401 - fixtures
    K,
    T,
    graph,
    ontology,
    proposals,
    publisher,
    repo,
    reverter,
)

PASSAGE = {"source_id": "src-notes", "page": 1, "start": 0, "end": 5, "quote": "Study"}
CHANGE = {
    "text": "A study is a room for work; Room can't say that",
    "affected_ids": ["Room", "Workspace"],
    "proposed_change": "Add Workspace under Room",
    "intended_class": "Workspace",
}


@pytest.fixture()
def claims():
    return FakeClaimRepository()


@pytest.fixture()
def service(proposals, ontology, repo, reverter, claims):
    return ProposalService(
        proposals,
        ontology,
        repo,
        reverter,
        entity_sources=FakeEntitySourceRepository(),
        claims=claims,
    )


def propose_study(service, graph):
    draft = OperationDraft(
        seq=1,
        op=T.CREATE,
        kind=K.INDIVIDUAL,
        ref="study",
        fields={"class_ids": [graph["room"]], "title": "Study"},
        evidence=[PASSAGE],
    )
    proposal = service.propose(graph["taxonomy"], "Extracted", [draft], ProposalSource.PIPELINE)
    return proposal, proposal.operations[0]


def standing(proposals, proposal_id):
    return proposals.list_decisions(DecisionFilter(proposal_id=proposal_id))


def schema_claims(claims, graph):
    return [
        c
        for c in claims.list_claims(ClaimFilter(taxonomy_id=graph["taxonomy"]), None, 0)
        if c.key.endswith("#schema")
    ]


class TestFlagWithTheDecision:
    def test_applying_with_a_schema_change_records_a_reviewer_claim(
        self, service, graph, proposals, claims
    ):
        proposal, op = propose_study(service, graph)
        change = {**CHANGE, "affected_ids": [graph["room"], "Workspace"]}

        service.apply(proposal.id, [op.id], annotations={op.id: {SCHEMA_CHANGE: change}})

        [decision] = standing(proposals, proposal.id)
        [claim] = schema_claims(claims, graph)
        assert claim.key == schema_change_key(decision.id)
        assert claim.note_ref == decision_note_ref(decision.id)
        assert claim.note_source is NoteSource.REVIEWER
        assert claim.text == CHANGE["text"]
        assert claim.proposed_change == "Add Workspace under Room"
        assert claim.affected_ids == [graph["room"]]
        assert claim.unresolved_refs == ["Workspace"]
        assert decision.annotations[SCHEMA_CHANGE] == {
            "claim_id": claim.id,
            "claim_key": claim.key,
            "text": CHANGE["text"],
            "intended_class": "Workspace",
        }

    def test_the_element_is_still_decided_under_todays_schema(self, service, graph, proposals):
        proposal, op = propose_study(service, graph)

        applied = service.apply(
            proposal.id, [op.id], annotations={op.id: {SCHEMA_CHANGE: CHANGE, "tier": "core"}}
        )

        assert applied.operations[0].result_entity_id is not None
        [decision] = standing(proposals, proposal.id)
        assert decision.annotations["tier"] == "core"

    def test_rejecting_with_a_schema_change_records_it_too(self, service, graph, proposals, claims):
        proposal, op = propose_study(service, graph)

        service.reject(proposal.id, [op.id], "no fit", annotations={op.id: {SCHEMA_CHANGE: CHANGE}})

        [decision] = standing(proposals, proposal.id)
        [claim] = schema_claims(claims, graph)
        assert decision.annotations[SCHEMA_CHANGE]["claim_id"] == claim.id

    def test_a_schema_change_without_text_is_refused(self, service, graph):
        proposal, op = propose_study(service, graph)

        with pytest.raises(ValueError, match="text"):
            service.apply(proposal.id, [op.id], annotations={op.id: {SCHEMA_CHANGE: {}}})


class TestFlagADecidedOperation:
    def test_flagging_after_the_decision_links_it(self, service, graph, proposals, claims):
        proposal, op = propose_study(service, graph)
        service.apply(proposal.id, [op.id], annotations={op.id: {"tier": "core"}})

        flagged = service.flag_schema_change(proposal.id, op.id, SchemaChange.from_json(CHANGE))

        [decision] = standing(proposals, proposal.id)
        [claim] = schema_claims(claims, graph)
        assert decision.annotations == flagged.annotations
        assert decision.annotations["tier"] == "core"
        assert decision.annotations[SCHEMA_CHANGE]["claim_id"] == claim.id

    def test_flagging_again_replaces_the_text_on_the_same_claim(self, service, graph, claims):
        proposal, op = propose_study(service, graph)
        service.apply(proposal.id, [op.id])
        service.flag_schema_change(proposal.id, op.id, SchemaChange.from_json(CHANGE))

        service.flag_schema_change(proposal.id, op.id, SchemaChange(text="Needs a Study class"))

        [claim] = schema_claims(claims, graph)
        assert claim.text == "Needs a Study class"

    def test_an_undecided_operation_is_a_state_error(self, service, graph):
        proposal, op = propose_study(service, graph)

        with pytest.raises(ChangeProposalStateError, match="not decided"):
            service.flag_schema_change(proposal.id, op.id, SchemaChange(text="x"))

    def test_an_unknown_operation_is_a_value_error(self, service, graph):
        proposal, _ = propose_study(service, graph)

        with pytest.raises(ValueError, match="no operation"):
            service.flag_schema_change(proposal.id, "nope", SchemaChange(text="x"))

    def test_without_claims_it_is_a_state_error(self, proposals, ontology, repo, reverter, graph):
        service = ProposalService(
            proposals, ontology, repo, reverter, entity_sources=FakeEntitySourceRepository()
        )
        proposal, op = propose_study(service, graph)
        service.apply(proposal.id, [op.id])

        with pytest.raises(ChangeProposalStateError, match="claims"):
            service.flag_schema_change(proposal.id, op.id, SchemaChange(text="x"))


class TestCarriedForward:
    def test_deciding_again_after_a_reopen_keeps_the_flag(self, service, graph, proposals, claims):
        proposal, op = propose_study(service, graph)
        service.apply(proposal.id, [op.id], annotations={op.id: {SCHEMA_CHANGE: CHANGE}})
        [first] = standing(proposals, proposal.id)

        service.reopen(proposal.id, [op.id])
        service.reject(proposal.id, [op.id], "not a room after all")

        [again] = standing(proposals, proposal.id)
        assert again.id != first.id
        assert again.annotations[SCHEMA_CHANGE] == first.annotations[SCHEMA_CHANGE]
        assert len(schema_claims(claims, graph)) == 1

    def test_a_new_flag_given_with_the_new_decision_wins(self, service, graph, proposals, claims):
        proposal, op = propose_study(service, graph)
        service.apply(proposal.id, [op.id], annotations={op.id: {SCHEMA_CHANGE: CHANGE}})
        service.reopen(proposal.id, [op.id])

        # Another class: the stub reverter leaves the first Study in place.
        service.apply(
            proposal.id,
            [op.id],
            edits={op.id: {"class_ids": [graph["kitchen"]]}},
            annotations={op.id: {SCHEMA_CHANGE: {"text": "Another"}}},
        )

        [again] = standing(proposals, proposal.id)
        assert again.annotations[SCHEMA_CHANGE]["text"] == "Another"
        assert again.annotations[SCHEMA_CHANGE]["claim_key"] == schema_change_key(again.id)


class TestReSplit:
    def test_retiring_a_decision_notes_claims_keeps_its_schema_change(
        self, service, graph, proposals, claims, repo
    ):
        proposal, op = propose_study(service, graph)
        service.apply(proposal.id, [op.id], annotations={op.id: {SCHEMA_CHANGE: CHANGE}})
        [decision] = standing(proposals, proposal.id)

        ClaimService(claims, repo).retire_note_claims(
            graph["taxonomy"], decision_note_ref(decision.id)
        )

        assert len(schema_claims(claims, graph)) == 1


class TestWhoseClaim:
    """The claim's note source follows who flagged it: a person or an agent."""

    def test_an_agent_decision_makes_an_agent_claim_naming_it(
        self, service, graph, proposals, claims
    ):
        proposal, op = propose_study(service, graph)

        service.apply(
            proposal.id,
            [op.id],
            decided_by="mcp",
            annotations={op.id: {SCHEMA_CHANGE: CHANGE}},
        )

        [claim] = schema_claims(claims, graph)
        assert claim.note_source is NoteSource.AGENT
        assert claim.note_agent == "mcp"

    def test_an_agent_flag_on_a_persons_decision_is_the_agents_claim(
        self, service, graph, proposals, claims
    ):
        proposal, op = propose_study(service, graph)
        service.apply(proposal.id, [op.id])

        service.flag_schema_change(
            proposal.id, op.id, SchemaChange.from_json(CHANGE), flagged_by="Claude Code"
        )

        [claim] = schema_claims(claims, graph)
        assert claim.note_source is NoteSource.AGENT
        assert claim.note_agent == "Claude Code"

    def test_a_persons_flag_is_a_reviewer_claim(self, service, graph, proposals, claims):
        proposal, op = propose_study(service, graph)
        service.reject(proposal.id, [op.id], "no fit", decided_by="mcp")

        service.flag_schema_change(proposal.id, op.id, SchemaChange.from_json(CHANGE))

        [claim] = schema_claims(claims, graph)
        assert claim.note_source is NoteSource.REVIEWER
        assert claim.note_agent is None
