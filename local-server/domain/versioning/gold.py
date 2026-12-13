"""
Gold: every reviewer or policy decision on a proposal operation, kept as data.

A decision is recorded when an operation is applied (as proposed or with a
reviewer's edits) or rejected, with when, by whom, the operation as proposed
and what was finally applied. Reverting a proposal supersedes its applied
decisions (kept, marked, not deleted); its rejections still stand. Closing
an operation that nobody judged (a revert rejecting what was still
undecided, a bundle import superseding an older plan) records no decision.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from domain.versioning.proposals import (
    ChangeProposal,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposedOperation,
    RejectionReason,
)

DECIDED_BY_USER = "user"
DECIDED_BY_POLICY = "policy"
# A bundle import applying its non-breaking operations (apply=true).
DECIDED_BY_BUNDLE = "bundle"
# Decisions backfilled from operations decided before decisions were recorded.
DECIDED_BY_UNKNOWN = "unknown"


# The tiers a review annotation can give an element (the extraction benchmark's)
ANNOTATION_TIERS = ("core", "supporting")
# The annotation key a decision's schema change is kept under (#2131)
SCHEMA_CHANGE = "schema_change"
# The keys a review annotation may have
ANNOTATION_KEYS = frozenset({"tier", "also_defensible", SCHEMA_CHANGE})
# The fields a schema change is given with
SCHEMA_CHANGE_FIELDS = frozenset({"text", "affected_ids", "proposed_change", "intended_class"})


@dataclass(frozen=True)
class SchemaChange:
    """
    A reviewer's finding that the schema needs to change for an element (#2131).

    The element is still decided under today's schema (applied as the best
    fit, or rejected); this records what should change and how the element
    would be typed once it has.

    Attributes:
        text: What needs to change, in the reviewer's words
        affected_ids: The classes, predicates or attributes it names, by id or
            identifier (a name that matches nothing is kept as unresolved)
        proposed_change: The change it suggests, if it suggests one
        intended_class: How the element would be typed once the change lands:
            a class by name, which may not exist yet
    """

    text: str
    affected_ids: tuple[str, ...] = ()
    proposed_change: str | None = None
    intended_class: str | None = None

    @classmethod
    def from_json(cls, value: Any) -> SchemaChange:
        """
        A schema change from its JSON form ({text, affected_ids?,
        proposed_change?, intended_class?}); one already parsed is returned as is.

        Raises:
            ValueError: Naming what is wrong
        """
        if isinstance(value, SchemaChange):
            return value
        if not isinstance(value, dict):
            raise ValueError("schema_change must be an object")
        unknown = sorted(set(value) - SCHEMA_CHANGE_FIELDS)
        if unknown:
            raise ValueError(
                "schema_change takes only text, affected_ids, proposed_change and"
                f" intended_class, not {unknown}"
            )
        text = value.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("schema_change needs text: what needs to change")
        affected = value.get("affected_ids") or []
        if not isinstance(affected, list) or not all(
            isinstance(a, str) and a.strip() for a in affected
        ):
            raise ValueError("schema_change.affected_ids must be a list of ids or identifiers")
        for name in ("proposed_change", "intended_class"):
            if value.get(name) is not None and not isinstance(value[name], str):
                raise ValueError(f"schema_change.{name} must be a string")
        return cls(
            text=text.strip(),
            affected_ids=tuple(dict.fromkeys(a.strip() for a in affected)),
            proposed_change=(value.get("proposed_change") or "").strip() or None,
            intended_class=(value.get("intended_class") or "").strip() or None,
        )

    def link(self, claim_id: str, claim_key: str) -> dict[str, Any]:
        """What a decision's annotations keep of it: the claim it is, and the typing."""
        kept: dict[str, Any] = {"claim_id": claim_id, "claim_key": claim_key, "text": self.text}
        if self.intended_class:
            kept["intended_class"] = self.intended_class
        return kept


class DecisionKind(str, Enum):
    """What was decided."""

    APPLIED = "applied"
    REJECTED = "rejected"
    APPLIED_WITH_EDITS = "applied_with_edits"


@dataclass
class ProposalDecision:
    """
    One decision on one proposal operation.

    Attributes:
        operation_id, proposal_id, taxonomy_id: What was decided, where
        seq, kind, op: The operation's position, entity kind and type
        decision: Applied, rejected or applied with edits
        decided_at: When (timezone-aware)
        decided_by: "user", "policy", "bundle", an agent source, or "unknown"
            (backfilled)
        proposed: The operation as proposed (see `proposed_snapshot`)
        applied_fields: The fields finally applied (the edit, if edited); None
            when rejected; empty when a create was matched to an existing
            individual (it applied nothing)
        result_entity_id: The entity created or changed, when applied
        reason: Why (a reject note)
        reason_code: Why a reviewer rejected it, as a code; None otherwise
        review_ms: Milliseconds the reviewer spent on the operation, when the
            client measured it
        resolution: How an applied relationship-type delete resolved the
            relationships still using the type, if it did
        chosen_alternative: The alternative the reviewer chose, when there is one
        probability: The operation's probability, if it had one
        model: The decision model that produced the probability, if one did
        origin: The pipeline that made the proposal and which version of it, with
            the model it ran (ProposalOrigin.to_json()), copied from the proposal
            when the decision was recorded; None for a proposal no pipeline run
            made and for decisions recorded before origins were kept
        superseded_at, superseded_by: Set when a revert undid the (applied) decision
        added: The operation was added by the reviewer (an element the
            extraction missed), not proposed
        annotations: What the reviewer noted for gold beside the decision:
            {tier?: "core" | "supporting", also_defensible?: [class id, ...]
            (classes that would also be right), schema_change?: {claim_id,
            claim_key, text, intended_class?} (the reviewer claim that the
            schema needs to change, and how the element would then be typed,
            #2131)}; None when nothing was noted
        comparison: Set when the decision was taken comparing two proposals of
            the same source (domain.pipelines.proposal_comparison):
            {with_proposal_id, with_operation_id (the other proposal's copy, or
            None), verdict ("kept" | "class_changed" | "not_element", from this
            operation's pipeline's view), sample (a checked agreement),
            bulk ({sample_size, sample_changed} for an accepted rest, else None)}
        id: Unique id
    """

    operation_id: str
    proposal_id: str
    taxonomy_id: str
    seq: int
    kind: OperationKind
    op: OperationType
    decision: DecisionKind
    decided_at: datetime
    decided_by: str
    proposed: dict[str, Any] = field(default_factory=dict)
    applied_fields: dict[str, Any] | None = None
    result_entity_id: str | None = None
    reason: str | None = None
    reason_code: RejectionReason | None = None
    review_ms: int | None = None
    resolution: dict[str, Any] | None = None
    chosen_alternative: dict[str, Any] | None = None
    probability: float | None = None
    model: str | None = None
    origin: dict[str, Any] | None = None
    superseded_at: datetime | None = None
    superseded_by: str | None = None
    added: bool = False
    annotations: dict[str, Any] | None = None
    comparison: dict[str, Any] | None = None
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self) -> None:
        if self.decided_at.tzinfo is None:
            raise ValueError("decided_at must be timezone-aware")
        if self.review_ms is not None and (
            isinstance(self.review_ms, bool)
            or not isinstance(self.review_ms, int)
            or self.review_ms < 0
        ):
            raise ValueError("review_ms must be a non-negative integer")
        if not self.decided_by:
            raise ValueError("A decision needs decided_by")


def proposed_snapshot(operation: ProposedOperation) -> dict[str, Any]:
    """The operation as proposed, before any reviewer edit or apply changed it."""
    return {
        "seq": operation.seq,
        "op": operation.op.value,
        "kind": operation.kind.value,
        "target_id": operation.target_id,
        "ref": operation.ref,
        "fields": dict(operation.fields),
        "base": dict(operation.base),
        "rationale": operation.rationale,
        "notes": operation.notes,
        "evidence": list(operation.evidence),
        "probability": operation.probability,
        "scope": operation.scope.value,
        "proposed_replacement_id": operation.proposed_replacement_id,
        "alternatives": [dict(a) for a in operation.alternatives],
        "text_edits": {name: list(edits) for name, edits in operation.text_edits.items()},
        "split_from": operation.split_from,
    }


def decision_of(
    proposal: ChangeProposal,
    operation: ProposedOperation,
    decided_by: str,
    decided_at: datetime,
    proposed: dict[str, Any] | None = None,
    chosen_alternative: dict[str, Any] | None = None,
    review_ms: int | None = None,
    annotations: dict[str, Any] | None = None,
    comparison: dict[str, Any] | None = None,
) -> ProposalDecision:
    """
    The decision an applied or rejected operation records.

    Args:
        proposed: The operation as proposed, taken before applying it (an edit
            rewrites its base); defaults to a snapshot of it as it is now
        chosen_alternative: The alternative the reviewer chose, when there is one
        review_ms: Milliseconds the reviewer spent on it, when measured
        annotations: What the reviewer noted for gold, if anything
        comparison: How the decision was taken comparing two proposals, if it was

    Raises:
        ValueError: If the operation is neither applied nor rejected
    """
    if operation.status is OperationStatus.REJECTED:
        decision, applied = DecisionKind.REJECTED, None
    elif operation.status is OperationStatus.APPLIED:
        edited = operation.applied_fields is not None
        decision = DecisionKind.APPLIED_WITH_EDITS if edited else DecisionKind.APPLIED
        applied = dict(operation.applied_fields if edited else operation.fields)  # type: ignore[arg-type]
        if operation.matched:
            applied = {}
    else:
        raise ValueError(f"seq {operation.seq} is {operation.status.value}, not decided")
    origin = proposal.origin
    return ProposalDecision(
        operation_id=operation.id,
        proposal_id=proposal.id,
        taxonomy_id=proposal.taxonomy_id,
        seq=operation.seq,
        kind=operation.kind,
        op=operation.op,
        decision=decision,
        decided_at=decided_at,
        decided_by=decided_by,
        proposed=proposed if proposed is not None else proposed_snapshot(operation),
        applied_fields=applied,
        # A rejection as a duplicate keeps the individual its copy landed as.
        result_entity_id=(
            operation.result_entity_id
            if operation.status is OperationStatus.APPLIED
            or operation.reason_code is RejectionReason.DUPLICATE
            else None
        ),
        reason=operation.reason,
        reason_code=(
            operation.reason_code if operation.status is OperationStatus.REJECTED else None
        ),
        review_ms=review_ms,
        resolution=operation.resolution.to_json() if operation.resolution else None,
        chosen_alternative=dict(chosen_alternative) if chosen_alternative is not None else None,
        probability=operation.probability,
        origin=origin.to_json() if origin else None,
        added=operation.added_by_reviewer,
        annotations=dict(annotations) if annotations else None,
        comparison=dict(comparison) if comparison else None,
    )


def by_operation(decisions: list[ProposalDecision]) -> dict[str, ProposalDecision]:
    """Operation id -> its latest decision, of decisions listed oldest first."""
    return {d.operation_id: d for d in decisions}


@dataclass(frozen=True)
class DecisionFilter:
    """
    Which decisions to list; None leaves a filter out.

    Attributes:
        decided_from: Decided at or after (inclusive)
        decided_to: Decided before (exclusive)
        include_superseded: Also decisions a revert superseded
        operation_ids: Only the decisions on these operations
    """

    taxonomy_id: str | None = None
    proposal_id: str | None = None
    operation_ids: tuple[str, ...] | None = None
    kind: OperationKind | None = None
    op: OperationType | None = None
    decision: DecisionKind | None = None
    decided_by: str | None = None
    decided_from: datetime | None = None
    decided_to: datetime | None = None
    include_superseded: bool = False
