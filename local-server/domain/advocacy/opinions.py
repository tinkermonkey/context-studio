"""
Advocate opinions on a change proposal, and when they go stale (#1778).

An opinion is advice only: recording one writes no decision and touches no
operation. It keeps the state of what it was given on (operation_state) and the
version of the advocate that gave it, and staleness is worked out on read from
those, never stored:

- the operation was amended since (or, for an opinion on the whole proposal,
  any of its operations was amended, added or removed: by its proposer, or
  by a reviewer's split or added element), or
- the operation was withdrawn (removed by its proposer, or the proposal
  withdrawn), or
- the advocate's persona was edited since.

Decisions don't make an opinion stale: applying or rejecting an operation,
or reverting the proposal (which rejects what it hadn't applied), leaves it
current. Stale opinions are kept and shown as stale.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, Any, Mapping, Sequence
from uuid import uuid4

from domain.advocacy.entities import Advocate
from domain.advocacy.exceptions import AdvocateNotFoundError, OperationNotInProposalError
from domain.versioning.exceptions import ChangeProposalNotFoundError
from domain.versioning.proposals import ChangeProposal, OperationStatus, ProposedOperation

if TYPE_CHECKING:
    from domain.advocacy.ports import AdvocateOpinionRepository, AdvocateRepository
    from domain.versioning.ports import ChangeProposalRepository

logger = logging.getLogger(__name__)

# operation_state of an operation never amended
AS_PROPOSED = "as-proposed"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Stance(str, Enum):
    """What an advocate thinks of the change."""

    SUPPORT = "support"
    OPPOSE = "oppose"
    CONCERN = "concern"
    NO_VIEW = "no_view"


class StaleReason(str, Enum):
    """Why an opinion no longer speaks to what is there."""

    OPERATION_AMENDED = "operation_amended"
    OPERATION_WITHDRAWN = "operation_withdrawn"
    PROPOSAL_CHANGED = "proposal_changed"
    ADVOCATE_EDITED = "advocate_edited"


def operation_state(operation: ProposedOperation) -> str:
    """
    The state of an operation an opinion records: when its proposer last
    amended it, or AS_PROPOSED. Every amendment sets amended_at anew, so the
    state moves with every amendment and only then.
    """
    if operation.amended_at is None:
        return AS_PROPOSED
    return operation.amended_at.isoformat()


def proposal_state(proposal: ChangeProposal) -> str:
    """
    The state of a whole proposal an opinion on it records: a digest of each
    operation it still proposes (id and state), so amending, adding or
    removing any of them moves it, a reviewer's split or added element
    included. Decisions on operations don't.
    """
    parts = sorted(
        (o.id, operation_state(o))
        for o in proposal.operations
        if o.status is not OperationStatus.WITHDRAWN
    )
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


@dataclass(frozen=True)
class ToolCall:
    """
    One lookup an advocate made while forming its opinions (#1782).

    Attributes:
        name: The tool it called (search_entities, get_entity, ...)
        input: The arguments it called it with
        summary: What the tool answered, in one line
        is_error: Whether the call failed (an unknown id, an entity outside
            the taxonomy, bad arguments)
    """

    name: str
    input: Mapping[str, Any]
    summary: str = ""
    is_error: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "input": dict(self.input),
            "summary": self.summary,
            "is_error": self.is_error,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ToolCall":
        return cls(
            name=str(data.get("name", "")),
            input=dict(data.get("input") or {}),
            summary=str(data.get("summary") or ""),
            is_error=bool(data.get("is_error", False)),
        )


@dataclass
class AdvocateOpinion:
    """
    One advocate's opinion on one operation of a proposal, or on the whole
    proposal (operation_id and seq both None).

    Attributes:
        id: Unique id
        proposal_id: The proposal
        operation_id, seq: The operation; both None for the whole proposal
        advocate_id, advocate_version: The advocate and the version of its
            persona that gave it (kept in its history)
        advocate_digest: That version's digest
        run_id: The run that asked for it
        stance: Support, oppose, concern or no view
        rationale: Why, in words
        cited_ids: Entity ids it cites
        suggested_change: A change it suggests, in words; None when none
        tool_calls: The lookups the advocate made while forming the answer
            this opinion is part of, in order (every opinion of that answer
            carries them); empty when it was asked without tools
        operation_state: The state of what it was given on (operation_state or
            proposal_state)
        created_at: When it was given
    """

    proposal_id: str
    advocate_id: str
    advocate_version: int
    advocate_digest: str
    run_id: str
    stance: Stance
    rationale: str
    operation_state: str
    operation_id: str | None = None
    seq: int | None = None
    cited_ids: list[str] = field(default_factory=list)
    suggested_change: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    created_at: datetime = field(default_factory=_now)
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self) -> None:
        self.stance = Stance(self.stance)
        if (self.operation_id is None) != (self.seq is None):
            raise ValueError("An opinion names its operation by both id and seq, or neither")
        if not isinstance(self.rationale, str) or not self.rationale.strip():
            raise ValueError("An opinion needs a rationale")
        self.rationale = self.rationale.strip()
        if self.suggested_change is not None:
            self.suggested_change = self.suggested_change.strip() or None
        self.cited_ids = list(dict.fromkeys(str(i) for i in self.cited_ids))


@dataclass(frozen=True)
class AssessedOpinion:
    """An opinion with why it is stale, worked out against what is there now."""

    opinion: AdvocateOpinion
    stale_reasons: tuple[StaleReason, ...] = ()

    @property
    def stale(self) -> bool:
        return bool(self.stale_reasons)


class OpinionService:
    """Records advocates' opinions on proposals and reads them, stale ones marked."""

    def __init__(
        self,
        opinions: AdvocateOpinionRepository,
        advocates: AdvocateRepository,
        proposals: ChangeProposalRepository,
    ) -> None:
        self._opinions = opinions
        self._advocates = advocates
        self._proposals = proposals

    def record(
        self,
        proposal_id: str,
        advocate_id: str,
        run_id: str,
        stance: Stance | str,
        rationale: str,
        *,
        seq: int | None = None,
        cited_ids: Sequence[str] = (),
        suggested_change: str | None = None,
        tool_calls: Sequence[ToolCall] = (),
        advocate_as_asked: Advocate | None = None,
        proposal_as_asked: ChangeProposal | None = None,
    ) -> AdvocateOpinion:
        """
        Record an advocate's opinion on an operation (by seq) or, with no seq,
        on the whole proposal. Writes nothing else.

        The opinion is stamped with the persona and the operation as the
        advocate was given them: advocate_as_asked and proposal_as_asked when
        a run read them earlier (so an edit or an amendment made while it ran
        reads as stale), else as they are now.

        Raises:
            ChangeProposalNotFoundError: if there is no such proposal
            OperationNotInProposalError: if the proposal has no such seq
            AdvocateNotFoundError: if there is no such advocate
            ValueError: if the stance or rationale is invalid
        """
        proposal = self._proposal(proposal_id)
        advocate = self._advocates.get(advocate_id)
        if advocate is None:
            raise AdvocateNotFoundError(advocate_id)
        operation = None
        if seq is not None:
            operation = next((o for o in proposal.operations if o.seq == seq), None)
            if operation is None:
                raise OperationNotInProposalError(proposal_id, seq)
        if advocate_as_asked is not None and advocate_as_asked.id == advocate.id:
            advocate = advocate_as_asked
        asked = proposal_as_asked if proposal_as_asked is not None else proposal
        if asked.id != proposal.id:
            asked = proposal
        asked_operation = operation
        if operation is not None:
            asked_operation = next((o for o in asked.operations if o.id == operation.id), operation)
        opinion = self._opinions.save_opinion(
            AdvocateOpinion(
                proposal_id=proposal.id,
                operation_id=operation.id if operation else None,
                seq=operation.seq if operation else None,
                advocate_id=advocate.id,
                advocate_version=advocate.version,
                advocate_digest=advocate.digest,
                run_id=run_id,
                stance=Stance(stance),
                rationale=rationale,
                cited_ids=list(cited_ids),
                suggested_change=suggested_change,
                tool_calls=list(tool_calls),
                operation_state=(
                    operation_state(asked_operation) if asked_operation else proposal_state(asked)
                ),
            )
        )
        logger.info(
            "Opinion %s recorded: advocate %s v%d, proposal %s, seq %s, %s",
            opinion.id,
            opinion.advocate_id,
            opinion.advocate_version,
            opinion.proposal_id,
            opinion.seq,
            opinion.stance.value,
        )
        return opinion

    def opinions(self, proposal_id: str, seq: int | None = None) -> list[AssessedOpinion]:
        """
        A proposal's opinions, or one operation's (by seq), oldest first, each
        with why it is stale.

        Raises:
            ChangeProposalNotFoundError: if there is no such proposal
            OperationNotInProposalError: if the proposal has no such seq
        """
        proposal = self._proposal(proposal_id)
        operations = {o.id: o for o in proposal.operations}
        operation_id = None
        if seq is not None:
            operation_id = next((o.id for o in proposal.operations if o.seq == seq), None)
            if operation_id is None:
                raise OperationNotInProposalError(proposal_id, seq)
        opinions = self._opinions.list_opinions(proposal_id, operation_id)
        versions: dict[str, int | None] = {}
        for opinion in opinions:
            if opinion.advocate_id not in versions:
                advocate = self._advocates.get(opinion.advocate_id)
                versions[opinion.advocate_id] = advocate.version if advocate else None
        whole = proposal_state(proposal)
        return [
            AssessedOpinion(
                opinion,
                _stale_reasons(opinion, operations, whole, versions[opinion.advocate_id]),
            )
            for opinion in opinions
        ]

    def _proposal(self, proposal_id: str) -> ChangeProposal:
        proposal = self._proposals.get(proposal_id)
        if proposal is None:
            raise ChangeProposalNotFoundError(proposal_id)
        return proposal


def _stale_reasons(
    opinion: AdvocateOpinion,
    operations: dict[str, ProposedOperation],
    whole_state: str,
    advocate_version: int | None,
) -> tuple[StaleReason, ...]:
    reasons: list[StaleReason] = []
    if opinion.operation_id is None:
        if opinion.operation_state != whole_state:
            reasons.append(StaleReason.PROPOSAL_CHANGED)
    else:
        operation = operations.get(opinion.operation_id)
        if operation is None or operation.status is OperationStatus.WITHDRAWN:
            reasons.append(StaleReason.OPERATION_WITHDRAWN)
        elif opinion.operation_state != operation_state(operation):
            reasons.append(StaleReason.OPERATION_AMENDED)
    if advocate_version is not None and advocate_version != opinion.advocate_version:
        reasons.append(StaleReason.ADVOCATE_EDITED)
    return tuple(reasons)
