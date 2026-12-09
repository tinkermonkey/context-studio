"""
Reverting a proposal in tests (#2078). Reverting proposes its reversal
(`revert`); a proposal reverted in place, as one could be before, keeps the
reverted status (`reverted_before_2078`); and the run-level undo that
withdrawing and reopening use is `undo_run`.
"""

from typing import Any

from domain.versioning.proposal_service import REVERTED_REASON, ProposalService
from domain.versioning.proposals import ChangeProposal, OperationStatus, ProposalStatus


def reverted_before_2078(service: ProposalService, proposal_id: str) -> None:
    """
    Leave the stored proposal as an in-place revert did: its undecided
    operations rejected as "proposal reverted", and its status reverted.
    """
    proposal = service.get(proposal_id)
    undecided = proposal.pending
    for operation in undecided:
        operation.status = OperationStatus.REJECTED
        operation.reason = REVERTED_REASON
    if undecided:
        service._proposals.save_operations(proposal_id, undecided)
    service._proposals.set_status(proposal_id, ProposalStatus.REVERTED)


def revert(service: ProposalService, proposal_id: str) -> ChangeProposal:
    """
    Revert a decided proposal the only way there is (#2078): propose its
    reversal and apply every operation of it. Returns the reversal.
    """
    reversal = service.propose_reversal(proposal_id)
    return service.apply(reversal.id, [o.id for o in reversal.operations])


def undo_run(service: ProposalService, proposal_id: str) -> int:
    """
    Undo what a proposal's run applied, in one transaction, as withdrawing it
    or reopening an operation does (RevertService.revert): the number of
    events undone. The proposal itself is left as it was.
    """
    return service._revert.revert(proposal_id)


def revert_over_api(client: Any, proposal_id: str) -> dict[str, Any]:
    """
    `revert` over the REST API: POST its reversal, then apply every operation
    of it. Returns the decided reversal as the API gives it.
    """
    created = client.post(f"/api/proposals/{proposal_id}/reversal")
    assert created.status_code == 201, created.text
    reversal = created.json()
    applied = client.post(
        f"/api/proposals/{reversal['id']}/apply",
        json={"operation_ids": [o["id"] for o in reversal["operations"]]},
    )
    assert applied.status_code == 200, applied.text
    return applied.json()
