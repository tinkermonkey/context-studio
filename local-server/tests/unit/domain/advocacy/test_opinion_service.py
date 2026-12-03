"""
Unit tests (#1778): advocates' opinions on fake ports. An opinion records the
state of what it was given on and the advocate's version; staleness is worked
out on read: amending an operation makes its opinions stale and leaves the
other operations' current, and editing the advocate makes its opinions stale.
"""

from dataclasses import replace
from datetime import datetime, timezone

import pytest

from domain.advocacy.entities import Advocate
from domain.advocacy.exceptions import AdvocateNotFoundError, OperationNotInProposalError
from domain.advocacy.opinions import (
    AS_PROPOSED,
    AdvocateOpinion,
    OpinionService,
    StaleReason,
    Stance,
    operation_state,
    proposal_state,
)
from domain.versioning.exceptions import ChangeProposalNotFoundError
from domain.versioning.proposals import (
    ChangeProposal,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposalSource,
    ProposedOperation,
)


class FakeOpinions:
    def __init__(self) -> None:
        self.rows: list[AdvocateOpinion] = []

    def save_opinion(self, opinion: AdvocateOpinion) -> AdvocateOpinion:
        self.rows.append(replace(opinion))
        return replace(opinion)

    def list_opinions(self, proposal_id, operation_id=None):
        return [
            replace(o)
            for o in self.rows
            if o.proposal_id == proposal_id
            and (operation_id is None or o.operation_id == operation_id)
        ]


class FakeAdvocates:
    def __init__(self, *advocates: Advocate) -> None:
        self.rows = {a.id: a for a in advocates}

    def get(self, advocate_id):
        return self.rows.get(advocate_id)


class FakeProposals:
    def __init__(self, *proposals: ChangeProposal) -> None:
        self.rows = {p.id: p for p in proposals}

    def get(self, proposal_id):
        return self.rows.get(proposal_id)


def _operation(seq: int) -> ProposedOperation:
    return ProposedOperation(
        seq=seq,
        op=OperationType.UPDATE,
        kind=OperationKind.CLASS,
        target_id=f"class-{seq}",
        fields={"description": f"text {seq}"},
    )


@pytest.fixture
def advocate():
    return Advocate(id="a1", name="Senior Ontologist", constituent="maintainers", perspective="p")


@pytest.fixture
def proposal():
    return ChangeProposal(
        id="p1",
        taxonomy_id="t1",
        title="Describe classes",
        source=ProposalSource.MCP,
        operations=[_operation(1), _operation(2)],
        created_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def service(advocate, proposal):
    return OpinionService(
        FakeOpinions(), FakeAdvocates(advocate), FakeProposals(proposal)  # type: ignore[arg-type]
    )


def _amend(proposal: ChangeProposal, seq: int) -> None:
    proposal.operations[seq - 1].amended_at = datetime.now(timezone.utc)


def test_an_opinion_records_the_operation_and_the_advocate_as_they_are(service, advocate, proposal):
    opinion = service.record(
        "p1", "a1", "run-1", "concern", " Too broad. ", seq=2, cited_ids=["x", "x", "y"]
    )
    assert opinion.operation_id == proposal.operations[1].id
    assert opinion.seq == 2
    assert opinion.stance is Stance.CONCERN
    assert opinion.rationale == "Too broad."
    assert opinion.cited_ids == ["x", "y"]
    assert (opinion.advocate_version, opinion.advocate_digest) == (1, advocate.digest)
    assert opinion.operation_state == AS_PROPOSED


def test_an_opinion_on_the_whole_proposal_records_its_state(service, proposal):
    opinion = service.record("p1", "a1", "run-1", "support", "Good.")
    assert (opinion.operation_id, opinion.seq) == (None, None)
    assert opinion.operation_state == proposal_state(proposal)


def test_amending_an_operation_makes_its_opinions_stale_and_no_others(service, proposal):
    service.record("p1", "a1", "run-1", "support", "Good.", seq=1)
    service.record("p1", "a1", "run-1", "support", "Good.", seq=2)
    service.record("p1", "a1", "run-1", "support", "Good.")
    _amend(proposal, 1)
    reasons = {a.opinion.seq: a.stale_reasons for a in service.opinions("p1")}
    assert reasons == {
        1: (StaleReason.OPERATION_AMENDED,),
        2: (),
        None: (StaleReason.PROPOSAL_CHANGED,),
    }
    assert [a.stale for a in service.opinions("p1", seq=2)] == [False]


def test_an_opinion_on_a_withdrawn_operation_is_stale(service, proposal):
    service.record("p1", "a1", "run-1", "support", "Good.", seq=2)
    proposal.operations[1].status = OperationStatus.WITHDRAWN
    [assessed] = service.opinions("p1", seq=2)
    assert assessed.stale_reasons == (StaleReason.OPERATION_WITHDRAWN,)


def test_a_decision_leaves_opinions_current(service, proposal):
    service.record("p1", "a1", "run-1", "support", "Good.", seq=1)
    service.record("p1", "a1", "run-1", "support", "Good.")
    proposal.operations[0].status = OperationStatus.APPLIED
    assert not any(a.stale for a in service.opinions("p1"))


def test_a_reviewer_addition_makes_whole_proposal_opinions_stale(service, proposal):
    service.record("p1", "a1", "run-1", "support", "Good.", seq=1)
    service.record("p1", "a1", "run-1", "support", "Good.")
    proposal.operations.append(replace(_operation(3), added_by_reviewer=True))
    reasons = {a.opinion.seq: a.stale_reasons for a in service.opinions("p1")}
    assert reasons == {1: (), None: (StaleReason.PROPOSAL_CHANGED,)}


def test_a_revert_leaves_opinions_current(service, proposal):
    # A revert rejects what it hadn't applied: decisions, not changes
    service.record("p1", "a1", "run-1", "support", "Good.", seq=2)
    service.record("p1", "a1", "run-1", "support", "Good.")
    proposal.operations[0].status = OperationStatus.APPLIED
    proposal.operations[1].status = OperationStatus.REJECTED
    assert not any(a.stale for a in service.opinions("p1"))


def test_editing_the_advocate_makes_its_opinions_stale(service, advocate, proposal):
    service.record("p1", "a1", "run-1", "support", "Good.", seq=1)
    advocate.edit(perspective="Cares about definitions.")
    _amend(proposal, 1)
    [assessed] = service.opinions("p1")
    assert assessed.stale_reasons == (
        StaleReason.OPERATION_AMENDED,
        StaleReason.ADVOCATE_EDITED,
    )


def test_operation_state_moves_with_each_amendment():
    operation = _operation(1)
    assert operation_state(operation) == AS_PROPOSED
    operation.amended_at = datetime(2026, 12, 3, tzinfo=timezone.utc)
    first = operation_state(operation)
    operation.amended_at = datetime(2026, 12, 4, tzinfo=timezone.utc)
    assert operation_state(operation) not in (AS_PROPOSED, first)


def test_record_refuses_what_is_not_there(service):
    with pytest.raises(ChangeProposalNotFoundError):
        service.record("nope", "a1", "run-1", "support", "Good.")
    with pytest.raises(AdvocateNotFoundError):
        service.record("p1", "nobody", "run-1", "support", "Good.")
    with pytest.raises(OperationNotInProposalError):
        service.record("p1", "a1", "run-1", "support", "Good.", seq=9)
    with pytest.raises(OperationNotInProposalError):
        service.opinions("p1", seq=9)


@pytest.mark.parametrize(
    "fields",
    [
        {"stance": "maybe"},
        {"rationale": "  "},
        {"operation_id": "op-1"},  # no seq
        {"seq": 1},  # no operation_id
    ],
)
def test_an_opinion_refuses_bad_fields(fields):
    base = dict(
        proposal_id="p1",
        advocate_id="a1",
        advocate_version=1,
        advocate_digest="d",
        run_id="r",
        stance="support",
        rationale="Good.",
        operation_state=AS_PROPOSED,
    )
    with pytest.raises(ValueError):
        AdvocateOpinion(**{**base, **fields})
