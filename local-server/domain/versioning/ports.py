"""Port protocols for versioning domain."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Optional, Protocol, Sequence

from domain.versioning.approval_policy import ApprovalPolicy
from domain.versioning.claims import (
    Claim,
    ClaimFilter,
    ClaimTriage,
    ClaimVerdict,
    RetiredClaims,
)
from domain.versioning.entities import ChangeEvent
from domain.versioning.gold import DecisionFilter, ProposalDecision
from domain.versioning.proposals import (
    ChangeProposal,
    Landing,
    OperationCount,
    ProposalFilter,
    ProposalLink,
    PossibleDuplicate,
    ProposalStatus,
    ProposedOperation,
)
from domain.versioning.provenance import EntitySource
from domain.versioning.value_objects import (
    ChangeHistoryResult,
    ChangeOperation,
    SyncResult,
    SyncStatus,
)


class ChangeRepository(Protocol):
    """Port for persisting and querying change events."""

    def record_change(
        self,
        entity_id: str,
        entity_type: str,
        operation: ChangeOperation,
        new_state: dict,
        previous_state: Optional[dict] = None,
        user_id: Optional[str] = None,
        change_reason: Optional[str] = None,
        batch_run_id: Optional[str] = None,
    ) -> str:
        """Record a change event and return its ID."""
        ...

    def get_changes(
        self,
        entity_id: Optional[str] = None,
        since: Optional[datetime] = None,
        batch_run_id: Optional[str] = None,
        limit: Optional[int] = 100,
    ) -> ChangeHistoryResult:
        """Get change events with optional filters, returning paginated results with total count."""
        ...

    def creation_runs(self, entity_ids: Sequence[str]) -> dict[str, Optional[str]]:
        """
        For each of these entities that has a create event, the batch run (a
        proposal's id, an import's) of its earliest one; None when that event
        has no batch run. Entities with no create event are absent. One read.
        """
        ...

    def mark_processed(self, event_ids: list[str]) -> None:
        """
        Mark events as processed.

        Args:
            event_ids: List of event IDs to mark as processed

        Raises:
            VersionNotFoundError: If any event IDs don't exist
        """
        ...

    def get_unprocessed(self, limit: int = 500) -> list[ChangeEvent]:
        """Get unprocessed change events."""
        ...

    def count_unprocessed(self) -> int:
        """Count total unprocessed change events without loading them."""
        ...

    def delete_changes(self, event_ids: list[str]) -> None:
        """
        Delete change events by their IDs (used for rollback on pull failure).

        Args:
            event_ids: List of event IDs to delete

        Raises:
            VersionNotFoundError: If any event IDs don't exist
        """
        ...


class SyncTarget(Protocol):
    """Port for remote synchronization."""

    def push(self, events: Sequence[ChangeEvent]) -> SyncResult:
        """Push change events to remote."""
        ...

    def pull(self, since: Optional[datetime] = None) -> list[ChangeEvent]:
        """Pull change events from remote."""
        ...

    def is_configured(self) -> bool:
        """Check if sync is configured."""
        ...

    def get_sync_status(self) -> SyncStatus:
        """Get the status of remote synchronization."""
        ...


class ChangeProposalRepository(Protocol):
    """Port for storing change proposals and the outcome of each operation."""

    def create(self, proposal: ChangeProposal) -> ChangeProposal:
        """Store a new proposal with its operations; its id becomes a batch run id.

        Raises ValueError if a batch run with that id already exists.
        """
        ...

    def get(self, proposal_id: str) -> Optional[ChangeProposal]:
        """Return the proposal with its operations in seq order, or None."""
        ...

    def get_many(
        self, proposal_ids: Sequence[str], with_operations: bool = True
    ) -> dict[str, ChangeProposal]:
        """Each of these proposals that exists, by id, in one read; operations left out when asked."""
        ...

    def list_proposals(
        self,
        filters: ProposalFilter,
        limit: int = 50,
        offset: int = 0,
        with_operations: bool = True,
    ) -> list[ChangeProposal]:
        """
        Return the proposals the filter passes (ProposalFilter.matches),
        newest first; with_operations False leaves their operations out.
        """
        ...

    def count_proposals(self, filters: ProposalFilter) -> int:
        """Count the proposals the filter passes."""
        ...

    def operation_tallies(self, proposal_ids: Sequence[str]) -> dict[str, list[OperationCount]]:
        """Each proposal's operations counted by op, kind, status and scope, without loading them."""
        ...

    def operation_counts(self, proposal_ids: Sequence[str]) -> dict[str, int]:
        """How many operations each of these proposals has (missing ones are left out)."""
        ...

    def merge_survivors(self) -> dict[str, str]:
        """
        Each individual an applied merge folded into another, by id, with the
        survivor's id: from the merge operations of proposals that still stand
        (not reverted, withdrawn or reversed). A later apply reads it to
        redirect what still names a merged individual.
        """
        ...

    def set_landed(self, proposal_id: str, landed: Optional[Landing]) -> None:
        """Record where the proposal landed, or clear it (None)."""
        ...

    def add_operations(self, proposal_id: str, operations: Sequence[ProposedOperation]) -> None:
        """
        Append operations to a stored proposal, as they are.

        Raises ValueError for an unknown proposal or a seq the proposal already has.
        """
        ...

    def amend_operations(self, proposal_id: str, operations: Sequence[ProposedOperation]) -> None:
        """
        Rewrite stored operations of a proposal, matched by id, with everything
        an amendment can change: op, kind, target, ref, fields, base, rationale,
        notes, evidence, probability, scope, status, reason, alternatives,
        replacement, amended_at and amendments (#1624).

        Raises ValueError for an unknown proposal or operation.
        """
        ...

    def add_link(self, link: ProposalLink) -> None:
        """Record a link between two proposals; the same link again changes nothing."""
        ...

    def links_of(self, proposal_id: str) -> list[ProposalLink]:
        """Every link from or to the proposal, oldest first."""
        ...

    def links_of_many(self, proposal_ids: Sequence[str]) -> dict[str, list[ProposalLink]]:
        """Every link from or to each of these proposals, oldest first, in one read (none: empty list)."""
        ...

    def save_operations(
        self,
        proposal_id: str,
        operations: Sequence[ProposedOperation],
        decisions: Sequence[ProposalDecision] = (),
    ) -> None:
        """Persist the status, result, reason, scope, base and applied fields of these operations.

        The decisions taken on them are recorded with them, in the same commit.

        Raises ValueError for an unknown proposal or operation.
        """
        ...

    def supersede_decisions(self, proposal_id: str, superseded_at: datetime, by: str) -> int:
        """
        Mark the proposal's applied decisions (applied, applied_with_edits) not yet
        superseded as superseded; rejections still stand. Return how many.
        """
        ...

    def supersede_operation_decisions(
        self,
        proposal_id: str,
        operation_ids: Sequence[str],
        superseded_at: datetime,
        by: str,
    ) -> int:
        """
        Mark every decision on these operations not yet superseded as
        superseded, rejections too: the operations were reopened to be decided
        again. Return how many.
        """
        ...

    def set_decision_comparison(self, operation_id: str, comparison: dict[str, Any]) -> None:
        """
        Record a comparison on the operation's standing decision (one decided
        before, then compared). Raises ValueError if it has none.
        """
        ...

    def list_decisions(
        self, filters: DecisionFilter, limit: Optional[int] = None, offset: int = 0
    ) -> list[ProposalDecision]:
        """Decisions matching the filters, oldest first (limit None: all of them)."""
        ...

    def count_decisions(self, filters: DecisionFilter) -> int:
        """Count decisions matching the filters."""
        ...

    def set_status(self, proposal_id: str, status: ProposalStatus) -> None:
        """Persist the proposal's status."""
        ...

    def set_dataset(self, proposal_id: str, dataset_id: Optional[str]) -> None:
        """Persist the dataset its data operations are in (an amendment's first one, #1624)."""
        ...

    def set_summary(self, proposal_id: str, title: str, rationale: Optional[str]) -> None:
        """Persist the proposal's title and rationale, as an amendment restates them (#2077)."""
        ...


class EntitySourceRepository(Protocol):
    """Port for the source passages behind applied entities (see domain.versioning.provenance)."""

    def add(self, sources: Sequence[EntitySource]) -> None:
        """Store these rows."""
        ...

    def list_for_entity(self, entity_id: str) -> list[EntitySource]:
        """The entity's rows, oldest first."""
        ...

    def delete_for_proposal(self, proposal_id: str) -> int:
        """Remove the rows the proposal's operations wrote; return how many."""
        ...

    def delete_for_operations(self, proposal_id: str, seqs: Sequence[int]) -> int:
        """Remove the rows these operations of the proposal wrote; return how many."""
        ...


class ClaimRepository(Protocol):
    """Port for a taxonomy's claims (see domain/versioning/claims.py)."""

    def upsert(self, claims: Sequence[Claim]) -> list[Claim]:
        """
        Add claims, or replace the current ones whose (taxonomy_id, key) already
        exists. A replaced claim keeps its id and created_at. When its text
        changes, one never triaged or judged is rewritten in place; one that was
        is superseded (kept, pointing at the new claim's run) and the new text
        is a new claim under the same key. A note's text and source are stored
        once, with the note. Returns the stored claims, in order.
        """
        ...

    def retire_for_note(
        self,
        taxonomy_id: str,
        note_ref: str,
        keep_keys: Sequence[str] = (),
        superseded_by: Optional[str] = None,
    ) -> RetiredClaims:
        """
        Retire a note's current claims except those with keep_keys: supersede
        the ones triaged, judged or resolved by a proposal, delete the rest.
        """
        ...

    def get(self, claim_id: str) -> Optional[Claim]:
        """A claim by id, or None."""
        ...

    def list_claims(
        self, filters: ClaimFilter, limit: Optional[int] = None, offset: int = 0
    ) -> list[Claim]:
        """Matching claims, oldest first (then by key)."""
        ...

    def count_claims(self, filters: ClaimFilter) -> int:
        """How many claims match."""
        ...

    def save_triage(self, claim_id: str, triage: ClaimTriage) -> None:
        """Set a claim's triage, replacing any earlier one."""
        ...

    def set_verdict(self, claim_id: str, verdict: ClaimVerdict) -> None:
        """Set a claim's verdict, adding it to the claim's verdict history."""
        ...

    def clear_verdict(self, claim_id: str, cleared_by: str) -> None:
        """Clear a claim's verdict, adding the clearing to the claim's verdict history."""
        ...


class ApprovalPolicyRepository(Protocol):
    """Port for each taxonomy's approval policy (at most one per taxonomy)."""

    def get(self, taxonomy_id: str) -> Optional[ApprovalPolicy]:
        """Return the taxonomy's policy, or None if none is set."""
        ...

    def save(self, policy: ApprovalPolicy) -> ApprovalPolicy:
        """Create or replace the policy of policy.taxonomy_id."""
        ...


class ProposalApplyRules(Protocol):
    """
    Rules that some property definitions or predicates are under (e.g. the DR
    spec's relationship types and predicate catalog), whichever proposal changes
    them: property definitions are global, so the target decides, not the
    proposal's taxonomy.

    ProposalService checks a reviewer's edit like any proposed update, then
    asks the rules that govern the operation just before it applies (inside
    the proposal's lock, after earlier operations of the same apply have run).
    The rules may refuse the edit or complete it with fields they derive (e.g.
    an identifier). Unedited creates and updates they govern are checked too,
    as they apply: what was valid when proposed may not be any more, and the
    rules may complete them the same way.
    """

    def governs(self, operation: ProposedOperation, fields: dict[str, Any]) -> bool:
        """
        Whether these rules govern the operation: its target, or what its
        fields point it at.

        Args:
            operation: A property-definition or predicate operation
            fields: The fields it is about to apply (proposed or edited)
        """
        ...

    def prepare(
        self,
        proposal: ChangeProposal,
        operation: ProposedOperation,
        fields: dict[str, Any],
        other_edits: Mapping[str, dict[str, Any]],
    ) -> dict[str, Any]:
        """
        The fields to apply as an update of the operation's target.

        Args:
            proposal: The proposal, with the outcomes of operations applied so far
            operation: The edited operation (an update or delete of its target)
            fields: The reviewer's fields, in the JSON encoding of snapshots
            other_edits: The other edits of the same apply, by operation id

        Raises:
            ValueError: With the reason, when the edit is refused
        """
        ...

    def check(self, operation: ProposedOperation, fields: dict[str, Any]) -> dict[str, Any]:
        """
        Refuse an unedited create or update the rules forbid as it applies now,
        else return the fields to apply: the proposed ones, completed with any
        the rules derive (e.g. a create's external reference).

        Args:
            operation: A property-definition or predicate create or update, applied as
                proposed
            fields: Its fields, with "$ref" values resolved

        Raises:
            ValueError: With the reason, when it is refused
        """
        ...


class PossibleDuplicateFinder(Protocol):
    """Port for finding the individuals of a dataset that individual creates may duplicate."""

    def find(
        self, dataset_id: str, creates: Mapping[str, tuple[str, Sequence[str], Sequence[str]]]
    ) -> dict[str, list[PossibleDuplicate]]:
        """
        The dataset as it is now, searched for what each create may duplicate.

        Args:
            dataset_id: The dataset the creates would go into
            creates: Key (an operation id) -> (title, class ids, the ids of the near
                matches it already offers)

        Returns:
            Key -> its possible duplicates, best match first; a key without any is absent
        """
        ...
