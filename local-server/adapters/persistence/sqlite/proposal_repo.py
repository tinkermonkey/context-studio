"""
SQLite repository for change proposals (ChangeProposalRepository port).

A proposal is stored as a ``batch_runs`` row (run_type ``proposal``) joined to
``change_proposals``, with its operations in ``proposal_operations``. Using the
batch run id as the proposal id is what lets change events of applied
operations be tagged with it and reverted with the run.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import uuid4

from sqlalchemy import and_, func, not_, or_
from sqlalchemy.orm import Session

from adapters.persistence.sqlite.models import (
    BatchRun,
    ChangeEvent,
    ChangeProposalRun,
    ProposalDecisionRecord,
    ProposalLinkRecord,
    ProposalOperation,
)
from adapters.persistence.sqlite.transaction import SessionFactory
from domain.ontology.value_objects import SourceRevision
from domain.versioning.bundle_import import MATCHED_PREFIX, SUPERSEDED_PREFIX
from domain.versioning.gold import (
    DECIDED_BY_UNKNOWN,
    DecisionFilter,
    DecisionKind,
    ProposalDecision,
    decision_of,
)
from domain.versioning.proposal_service import REVERTED_REASON
from domain.versioning.proposals import (
    ChangeProposal,
    ChangeScope,
    InUseResolution,
    Landing,
    OperationCount,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposalFilter,
    ProposalLink,
    ProposalLinkKind,
    ProposalSource,
    ProposalStatus,
    ProposedOperation,
    RejectionReason,
    TypeChange,
    id_prefix_of,
    query_words,
)
from domain.versioning.provenance import SOURCE_ID


class SQLiteChangeProposalRepository:
    """ChangeProposalRepository over local.db."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def create(self, proposal: ChangeProposal) -> ChangeProposal:
        with self._session_factory() as session:
            if session.get(BatchRun, proposal.id) is not None:
                raise ValueError(f"Proposal {proposal.id} already exists")
            session.add(
                ChangeProposalRun(
                    id=proposal.id,
                    # SQLite keeps the wall-clock time and drops the offset; store UTC.
                    created_at=proposal.created_at.astimezone(timezone.utc),
                    status=proposal.status.value,
                    affected_entity_ids=[],
                    taxonomy_id=proposal.taxonomy_id,
                    title=proposal.title,
                    rationale=proposal.rationale,
                    source=proposal.source.value,
                    source_detail=proposal.source_detail,
                    source_revision=(
                        proposal.source_revision.to_dict() if proposal.source_revision else None
                    ),
                    landed=proposal.landed.to_dict() if proposal.landed else None,
                    client_metadata=proposal.client_metadata,
                    dataset_id=proposal.dataset_id,
                    review_only=proposal.review_only,
                )
            )
            session.flush()
            for operation in proposal.operations:
                session.add(_operation_to_orm(proposal.id, operation))
            session.commit()
        return self.get(proposal.id)  # type: ignore[return-value]

    def get(self, proposal_id: str) -> Optional[ChangeProposal]:
        with self._session_factory() as session:
            run = session.get(ChangeProposalRun, proposal_id)
            if run is None:
                return None
            return _to_domain(run, _operations(session, [proposal_id]).get(proposal_id, []))

    def get_many(
        self, proposal_ids: Sequence[str], with_operations: bool = True
    ) -> dict[str, ChangeProposal]:
        if not proposal_ids:
            return {}
        with self._session_factory() as session:
            runs = (
                session.query(ChangeProposalRun)
                .filter(ChangeProposalRun.id.in_(list(proposal_ids)))
                .all()
            )
            operations = _operations(session, [str(r.id) for r in runs]) if with_operations else {}
            return {str(run.id): _to_domain(run, operations.get(str(run.id), [])) for run in runs}

    def list_proposals(
        self,
        filters: ProposalFilter,
        limit: int = 50,
        offset: int = 0,
        with_operations: bool = True,
    ) -> list[ChangeProposal]:
        with self._session_factory() as session:
            runs = (
                _filtered(session, filters)
                .order_by(ChangeProposalRun.created_at.desc(), ChangeProposalRun.id.desc())
                .offset(offset)
                .limit(limit)
                .all()
            )
            operations = _operations(session, [r.id for r in runs]) if with_operations else {}
            return [_to_domain(run, operations.get(run.id, [])) for run in runs]

    def count_proposals(self, filters: ProposalFilter) -> int:
        with self._session_factory() as session:
            return _filtered(session, filters).count()

    def operation_tallies(self, proposal_ids: Sequence[str]) -> dict[str, list[OperationCount]]:
        tallies: dict[str, list[OperationCount]] = {}
        if not proposal_ids:
            return tallies
        model = ProposalOperation
        with self._session_factory() as session:
            rows = (
                session.query(
                    model.proposal_id,
                    model.op,
                    model.kind,
                    model.status,
                    model.scope,
                    func.count(model.id),
                )
                .filter(model.proposal_id.in_(list(proposal_ids)))
                .group_by(model.proposal_id, model.op, model.kind, model.status, model.scope)
                .order_by(model.proposal_id, func.min(model.seq))
            )
            for proposal_id, op, kind, status, scope, count in rows:
                tallies.setdefault(proposal_id, []).append(
                    OperationCount(
                        op=OperationType(op),
                        kind=OperationKind(kind),
                        status=OperationStatus(status),
                        scope=ChangeScope(scope),
                        count=count,
                    )
                )
        return tallies

    def operation_counts(self, proposal_ids: Sequence[str]) -> dict[str, int]:
        if not proposal_ids:
            return {}
        with self._session_factory() as session:
            rows = (
                session.query(ProposalOperation.proposal_id, func.count(ProposalOperation.id))
                .filter(ProposalOperation.proposal_id.in_(list(proposal_ids)))
                .group_by(ProposalOperation.proposal_id)
                .all()
            )
            return {proposal_id: count for proposal_id, count in rows}

    def merge_survivors(self) -> dict[str, str]:
        standing = [ProposalStatus.OPEN.value, ProposalStatus.DONE.value]
        with self._session_factory() as session:
            rows = (
                session.query(ProposalOperation.fields, ProposalOperation.result_entity_id)
                .join(ChangeProposalRun, ChangeProposalRun.id == ProposalOperation.proposal_id)
                .filter(
                    ProposalOperation.op == OperationType.MERGE.value,
                    ProposalOperation.status == OperationStatus.APPLIED.value,
                    ChangeProposalRun.status.in_(standing),
                )
                .order_by(ChangeProposalRun.created_at, ProposalOperation.seq)
                .all()
            )
        return {
            merged_id: survivor_id
            for fields, survivor_id in rows
            if survivor_id
            for merged_id in (fields or {}).get("merged_ids") or []
        }

    def set_landed(self, proposal_id: str, landed: Optional[Landing]) -> None:
        with self._session_factory() as session:
            proposal = session.get(ChangeProposalRun, proposal_id)
            if proposal is None:
                raise ValueError(f"No proposal {proposal_id}")
            proposal.landed = landed.to_dict() if landed else None
            session.commit()

    def add_operations(self, proposal_id: str, operations: Sequence[ProposedOperation]) -> None:
        with self._session_factory() as session:
            if session.get(ChangeProposalRun, proposal_id) is None:
                raise ValueError(f"No proposal {proposal_id}")
            seqs = [o.seq for o in operations]
            taken = (
                session.query(ProposalOperation.seq)
                .filter(
                    ProposalOperation.proposal_id == proposal_id,
                    ProposalOperation.seq.in_(seqs),
                )
                .all()
            )
            if taken:
                raise ValueError(
                    f"Proposal {proposal_id} already has seq {sorted(s for (s,) in taken)}"
                )
            for operation in operations:
                session.add(_operation_to_orm(proposal_id, operation))
            session.commit()

    def amend_operations(self, proposal_id: str, operations: Sequence[ProposedOperation]) -> None:
        with self._session_factory() as session:
            if session.get(ChangeProposalRun, proposal_id) is None:
                raise ValueError(f"No proposal {proposal_id}")
            rows = {
                str(row.id): row
                for row in session.query(ProposalOperation).filter(
                    ProposalOperation.proposal_id == proposal_id,
                    ProposalOperation.id.in_([o.id for o in operations]),
                )
            }
            missing = [o.id for o in operations if o.id not in rows]
            if missing:
                raise ValueError(f"Proposal {proposal_id} has no operations {missing}")
            kept = {"id", "proposal_id", "seq"}
            for operation in operations:
                amended = _operation_to_orm(proposal_id, operation)
                row = rows[operation.id]
                for column in ProposalOperation.__table__.columns:
                    if column.key not in kept:
                        setattr(row, column.key, getattr(amended, column.key))
            session.commit()

    def add_link(self, link: ProposalLink) -> None:
        with self._session_factory() as session:
            exists = (
                session.query(ProposalLinkRecord.id)
                .filter(
                    ProposalLinkRecord.source_proposal_id == link.source_proposal_id,
                    ProposalLinkRecord.kind == link.kind.value,
                    ProposalLinkRecord.target_proposal_id == link.target_proposal_id,
                )
                .first()
            )
            if exists is None:
                session.add(
                    ProposalLinkRecord(
                        id=str(uuid4()),
                        source_proposal_id=link.source_proposal_id,
                        kind=link.kind.value,
                        target_proposal_id=link.target_proposal_id,
                        created_at=link.created_at,
                        note=link.note,
                    )
                )
                session.commit()

    def links_of_many(self, proposal_ids: Sequence[str]) -> dict[str, list[ProposalLink]]:
        found: dict[str, list[ProposalLink]] = {i: [] for i in proposal_ids}
        if not proposal_ids:
            return found
        ids = list(proposal_ids)
        with self._session_factory() as session:
            rows = (
                session.query(ProposalLinkRecord)
                .filter(
                    or_(
                        ProposalLinkRecord.source_proposal_id.in_(ids),
                        ProposalLinkRecord.target_proposal_id.in_(ids),
                    )
                )
                .order_by(ProposalLinkRecord.created_at, ProposalLinkRecord.id)
                .all()
            )
            for row in rows:
                link = _link_to_domain(row)
                for end in {link.source_proposal_id, link.target_proposal_id}:
                    if end in found:
                        found[end].append(link)
        return found

    def links_of(self, proposal_id: str) -> list[ProposalLink]:
        with self._session_factory() as session:
            rows = (
                session.query(ProposalLinkRecord)
                .filter(
                    or_(
                        ProposalLinkRecord.source_proposal_id == proposal_id,
                        ProposalLinkRecord.target_proposal_id == proposal_id,
                    )
                )
                .order_by(ProposalLinkRecord.created_at, ProposalLinkRecord.id)
                .all()
            )
            return [_link_to_domain(row) for row in rows]

    def save_operations(
        self,
        proposal_id: str,
        operations: Sequence[ProposedOperation],
        decisions: Sequence[ProposalDecision] = (),
    ) -> None:
        with self._session_factory() as session:
            if session.get(ChangeProposalRun, proposal_id) is None:
                raise ValueError(f"No proposal {proposal_id}")
            rows = {
                str(row.id): row
                for row in session.query(ProposalOperation).filter(
                    ProposalOperation.proposal_id == proposal_id,
                    ProposalOperation.id.in_([o.id for o in operations]),
                )
            }
            missing = [o.id for o in operations if o.id not in rows]
            if missing:
                raise ValueError(f"Proposal {proposal_id} has no operations {missing}")
            for operation in operations:
                row = rows[operation.id]
                row.status = operation.status.value
                row.result_entity_id = operation.result_entity_id
                row.reason = operation.reason
                row.reason_code = _reason_code(operation.reason_code)
                row.scope = operation.scope.value
                row.applied_fields = operation.applied_fields
                row.resolution = _resolution_json(operation)
                row.type_change = _type_change_json(operation)
                row.base = dict(operation.base)
                if operation.text_edits:
                    # Applying anchored edits records the text they made (#1630).
                    row.fields = dict(operation.fields)
            session.flush()
            for decision in decisions:
                session.add(_decision_to_orm(decision))
            session.commit()

    def set_decision_comparison(self, operation_id: str, comparison: dict) -> None:
        with self._session_factory() as session:
            row = (
                session.query(ProposalDecisionRecord)
                .filter(
                    ProposalDecisionRecord.operation_id == operation_id,
                    ProposalDecisionRecord.superseded_at.is_(None),
                )
                .order_by(ProposalDecisionRecord.decided_at.desc())
                .first()
            )
            if row is None:
                raise ValueError(f"Operation {operation_id} has no standing decision")
            row.comparison = dict(comparison)
            session.commit()

    def set_decision_annotations(self, decision_id: str, annotations: Optional[dict]) -> None:
        with self._session_factory() as session:
            row = session.get(ProposalDecisionRecord, str(decision_id))
            if row is None:
                raise ValueError(f"No decision {decision_id}")
            row.annotations = dict(annotations) if annotations else None
            session.commit()

    def supersede_decisions(self, proposal_id: str, superseded_at: datetime, by: str) -> int:
        with self._session_factory() as session:
            count = (
                session.query(ProposalDecisionRecord)
                .filter(
                    ProposalDecisionRecord.proposal_id == proposal_id,
                    ProposalDecisionRecord.superseded_at.is_(None),
                    ProposalDecisionRecord.decision != DecisionKind.REJECTED.value,
                )
                .update(
                    {
                        ProposalDecisionRecord.superseded_at: superseded_at.astimezone(
                            timezone.utc
                        ),
                        ProposalDecisionRecord.superseded_by: by,
                    },
                    synchronize_session=False,
                )
            )
            session.commit()
            return count

    def supersede_operation_decisions(
        self,
        proposal_id: str,
        operation_ids: Sequence[str],
        superseded_at: datetime,
        by: str,
    ) -> int:
        if not operation_ids:
            return 0
        with self._session_factory() as session:
            count = (
                session.query(ProposalDecisionRecord)
                .filter(
                    ProposalDecisionRecord.proposal_id == proposal_id,
                    ProposalDecisionRecord.operation_id.in_(list(operation_ids)),
                    ProposalDecisionRecord.superseded_at.is_(None),
                )
                .update(
                    {
                        ProposalDecisionRecord.superseded_at: superseded_at.astimezone(
                            timezone.utc
                        ),
                        ProposalDecisionRecord.superseded_by: by,
                    },
                    synchronize_session=False,
                )
            )
            session.commit()
            return count

    def list_decisions(
        self, filters: DecisionFilter, limit: Optional[int] = None, offset: int = 0
    ) -> list[ProposalDecision]:
        with self._session_factory() as session:
            query = _filtered_decisions(session, filters).order_by(
                ProposalDecisionRecord.decided_at,
                ProposalDecisionRecord.proposal_id,
                ProposalDecisionRecord.seq,
            )
            if offset:
                query = query.offset(offset)
            if limit is not None:
                query = query.limit(limit)
            return [_decision_to_domain(row) for row in query]

    def count_decisions(self, filters: DecisionFilter) -> int:
        with self._session_factory() as session:
            return _filtered_decisions(session, filters).count()

    def backfill_decisions(self) -> int:
        """
        Record a decision for every applied or rejected operation without one:
        those decided before decisions were recorded. Idempotent.

        decided_by is "unknown"; decided_at is when the operation's change was
        made (the first change event of the proposal's run for its entity), else
        when it was proposed. A reverted proposal's applied decisions are
        superseded at its run's last change event (the revert's), else at
        decided_at; its rejections still stand. Rejections nobody judged (by a
        revert, or a bundle import superseding an older plan) are left out, as
        they are when made now; that filter runs in SQL, so the rows it skips
        for good are never loaded.

        Returns:
            How many decisions were recorded
        """
        with self._session_factory() as session:
            decided = session.query(ProposalDecisionRecord.operation_id)
            rows = (
                session.query(ProposalOperation)
                .join(ChangeProposalRun, ChangeProposalRun.id == ProposalOperation.proposal_id)
                .filter(
                    ProposalOperation.status.in_(
                        [OperationStatus.APPLIED.value, OperationStatus.REJECTED.value]
                    ),
                    ProposalOperation.id.not_in(decided),
                    not_(_unjudged_rejection()),
                )
                .order_by(ProposalOperation.proposal_id, ProposalOperation.seq)
                .all()
            )
            proposals: dict[str, ChangeProposal] = {}
            for row in rows:
                proposal_id: str = row.proposal_id
                if proposal_id not in proposals:
                    run = session.get(ChangeProposalRun, proposal_id)
                    proposals[proposal_id] = _to_domain(run, [])
                proposal = proposals[proposal_id]
                operation = _operation_to_domain(row)
                decided_at = proposal.created_at
                if operation.status is OperationStatus.APPLIED and operation.result_entity_id:
                    first = (
                        session.query(func.min(ChangeEvent.timestamp))
                        .filter(
                            ChangeEvent.batch_run_id == proposal_id,
                            ChangeEvent.entity_id == operation.result_entity_id,
                        )
                        .scalar()
                    )
                    decided_at = _utc(first) or decided_at
                decision = decision_of(proposal, operation, DECIDED_BY_UNKNOWN, decided_at)
                if (
                    proposal.status is ProposalStatus.REVERTED
                    and decision.decision is not DecisionKind.REJECTED
                ):
                    last = (
                        session.query(func.max(ChangeEvent.timestamp))
                        .filter(ChangeEvent.batch_run_id == proposal_id)
                        .scalar()
                    )
                    decision.superseded_at = max(_utc(last) or decided_at, decided_at)
                    decision.superseded_by = DECIDED_BY_UNKNOWN
                session.add(_decision_to_orm(decision))
            session.commit()
            return len(rows)

    def set_status(self, proposal_id: str, status: ProposalStatus) -> None:
        with self._session_factory() as session:
            run = session.get(ChangeProposalRun, proposal_id)
            if run is None:
                raise ValueError(f"No proposal {proposal_id}")
            run.status = status.value
            session.commit()

    def set_dataset(self, proposal_id: str, dataset_id: Optional[str]) -> None:
        with self._session_factory() as session:
            run = session.get(ChangeProposalRun, proposal_id)
            if run is None:
                raise ValueError(f"No proposal {proposal_id}")
            run.dataset_id = dataset_id
            session.commit()

    def set_summary(self, proposal_id: str, title: str, rationale: Optional[str]) -> None:
        with self._session_factory() as session:
            run = session.get(ChangeProposalRun, proposal_id)
            if run is None:
                raise ValueError(f"No proposal {proposal_id}")
            run.title = title
            run.rationale = rationale
            session.commit()


def _unjudged_rejection():
    """
    SQL for a rejection nobody judged: a revert's of what was undecided (a
    reverted proposal, rejected as "proposal reverted"), or a new bundle
    import's of an earlier import's (a bundle proposal, rejected as superseded).
    Needs ProposalOperation joined to ChangeProposalRun.
    """
    reason = func.coalesce(ProposalOperation.reason, "")
    return and_(
        ProposalOperation.status == OperationStatus.REJECTED.value,
        or_(
            and_(
                ChangeProposalRun.status == ProposalStatus.REVERTED.value,
                reason == REVERTED_REASON,
            ),
            and_(
                ChangeProposalRun.source == ProposalSource.BUNDLE.value,
                or_(
                    reason.startswith(SUPERSEDED_PREFIX, autoescape=True),
                    reason.startswith(MATCHED_PREFIX, autoescape=True),
                ),
            ),
        ),
    )


def _utc(value: Optional[datetime]) -> Optional[datetime]:
    """A stored datetime as UTC (SQLite keeps the wall-clock time and drops the zone)."""
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _filtered_decisions(session: Session, filters: DecisionFilter):
    model = ProposalDecisionRecord
    query = session.query(model)
    for column, value in (
        (model.taxonomy_id, filters.taxonomy_id),
        (model.proposal_id, filters.proposal_id),
        (model.kind, filters.kind.value if filters.kind else None),
        (model.op, filters.op.value if filters.op else None),
        (model.decision, filters.decision.value if filters.decision else None),
        (model.decided_by, filters.decided_by),
    ):
        if value is not None:
            query = query.filter(column == value)
    if filters.operation_ids is not None:
        query = query.filter(model.operation_id.in_(list(filters.operation_ids)))
    if filters.decided_from is not None:
        query = query.filter(model.decided_at >= _stored(filters.decided_from))
    if filters.decided_to is not None:
        query = query.filter(model.decided_at < _stored(filters.decided_to))
    if not filters.include_superseded:
        query = query.filter(model.superseded_at.is_(None))
    return query


def _stored(value: datetime) -> datetime:
    """A datetime as stored: UTC (a naive one is taken as UTC already)."""
    return value.astimezone(timezone.utc) if value.tzinfo is not None else value


def _decision_to_orm(decision: ProposalDecision) -> ProposalDecisionRecord:
    return ProposalDecisionRecord(
        id=decision.id,
        operation_id=decision.operation_id,
        proposal_id=decision.proposal_id,
        taxonomy_id=decision.taxonomy_id,
        seq=decision.seq,
        kind=decision.kind.value,
        op=decision.op.value,
        decision=decision.decision.value,
        decided_at=_stored(decision.decided_at),
        decided_by=decision.decided_by,
        proposed=dict(decision.proposed),
        applied_fields=(
            dict(decision.applied_fields) if decision.applied_fields is not None else None
        ),
        result_entity_id=decision.result_entity_id,
        reason=decision.reason,
        reason_code=_reason_code(decision.reason_code),
        review_ms=decision.review_ms,
        resolution=dict(decision.resolution) if decision.resolution is not None else None,
        chosen_alternative=(
            dict(decision.chosen_alternative) if decision.chosen_alternative is not None else None
        ),
        probability=decision.probability,
        model=decision.model,
        origin=dict(decision.origin) if decision.origin is not None else None,
        superseded_at=_stored(decision.superseded_at) if decision.superseded_at else None,
        superseded_by=decision.superseded_by,
        added=decision.added,
        annotations=dict(decision.annotations) if decision.annotations is not None else None,
        comparison=dict(decision.comparison) if decision.comparison is not None else None,
    )


def _decision_to_domain(row: ProposalDecisionRecord) -> ProposalDecision:
    return ProposalDecision(
        id=row.id,
        operation_id=row.operation_id,
        proposal_id=row.proposal_id,
        taxonomy_id=row.taxonomy_id,
        seq=row.seq,
        kind=OperationKind(row.kind),
        op=OperationType(row.op),
        decision=DecisionKind(row.decision),
        decided_at=_utc(row.decided_at),  # type: ignore[arg-type]
        decided_by=row.decided_by,
        proposed=dict(row.proposed or {}),
        applied_fields=dict(row.applied_fields) if row.applied_fields is not None else None,
        result_entity_id=row.result_entity_id,
        reason=row.reason,
        reason_code=RejectionReason(row.reason_code) if row.reason_code else None,
        review_ms=row.review_ms,
        resolution=dict(row.resolution) if row.resolution is not None else None,
        chosen_alternative=(
            dict(row.chosen_alternative) if row.chosen_alternative is not None else None
        ),
        probability=row.probability,
        model=row.model,
        origin=dict(row.origin) if row.origin is not None else None,
        superseded_at=_utc(row.superseded_at),
        superseded_by=row.superseded_by,
        added=bool(row.added),
        annotations=dict(row.annotations) if row.annotations is not None else None,
        comparison=dict(row.comparison) if row.comparison is not None else None,
    )


def _filtered(session: Session, filters: ProposalFilter):
    """The proposals the filter passes: ProposalFilter.matches, as a query (so totals are right)."""
    run = ChangeProposalRun
    query = session.query(run)
    metadata = run.client_metadata
    for column, value in (
        (run.taxonomy_id, filters.taxonomy_id),
        (run.status, filters.status.value if filters.status else None),
        (run.source, filters.source.value if filters.source else None),
        (run.dataset_id, filters.dataset_id),
        (func.json_extract(metadata, "$.origin.implementation_id"), filters.implementation_id),
        (func.json_extract(metadata, "$.origin.pipeline_type"), filters.pipeline_type),
        (func.json_extract(metadata, f"$.{SOURCE_ID}"), filters.source_id),
    ):
        if value is not None:
            query = query.filter(column == value)
    if filters.query and filters.query.strip():
        query = query.filter(_matches_query(run, filters.query))
    if filters.target_ids is not None:
        undecided = (
            session.query(ProposalOperation.id)
            .filter(
                ProposalOperation.proposal_id == run.id,
                ProposalOperation.target_id.in_(sorted(filters.target_ids)),
                ProposalOperation.status.in_(
                    [OperationStatus.PENDING.value, OperationStatus.FAILED.value]
                ),
            )
            .exists()
        )
        query = query.filter(undecided)
    if filters.landed is True:
        query = query.filter(run.landed.isnot(None))
    elif filters.landed is False:
        # Only what a client can land (ChangeProposal.has_something_to_land, #1634)
        applied = (
            session.query(ProposalOperation.id)
            .filter(
                ProposalOperation.proposal_id == run.id,
                ProposalOperation.status == OperationStatus.APPLIED.value,
            )
            .exists()
        )
        query = query.filter(
            run.landed.is_(None),
            run.source != ProposalSource.BUNDLE.value,
            run.dataset_id.is_(None),
            applied,
        )
    return query


def _like(word: str) -> str:
    """A LIKE pattern for text anywhere in a column, with its wildcards escaped."""
    escaped = word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _matches_query(run, query: str):
    """ProposalFilter.query as a clause: every word in the title or rationale, or the id's start."""
    words = and_(
        *(
            or_(
                run.title.ilike(_like(word), escape="\\"),
                run.rationale.ilike(_like(word), escape="\\"),
            )
            for word in query_words(query)
        )
    )
    prefix = id_prefix_of(query)
    if prefix is None:
        return words
    return or_(words, func.lower(run.id).like(prefix + "%"))


def _operations(session: Session, proposal_ids: list[str]) -> dict[str, list[ProposedOperation]]:
    found: dict[str, list[ProposedOperation]] = {}
    if not proposal_ids:
        return found
    rows = (
        session.query(ProposalOperation)
        .filter(ProposalOperation.proposal_id.in_(proposal_ids))
        .order_by(ProposalOperation.proposal_id, ProposalOperation.seq)
    )
    for row in rows:
        found.setdefault(row.proposal_id, []).append(_operation_to_domain(row))
    return found


def _operation_to_orm(proposal_id: str, operation: ProposedOperation) -> ProposalOperation:
    return ProposalOperation(
        id=operation.id,
        proposal_id=proposal_id,
        seq=operation.seq,
        op=operation.op.value,
        kind=operation.kind.value,
        target_id=operation.target_id,
        ref=operation.ref,
        fields=dict(operation.fields),
        base=dict(operation.base),
        rationale=operation.rationale,
        notes=operation.notes,
        evidence=list(operation.evidence),
        probability=operation.probability,
        scope=operation.scope.value,
        status=operation.status.value,
        result_entity_id=operation.result_entity_id,
        reason=operation.reason,
        reason_code=_reason_code(operation.reason_code),
        applied_fields=operation.applied_fields,
        resolution=_resolution_json(operation),
        proposed_replacement_id=operation.proposed_replacement_id,
        type_change=_type_change_json(operation),
        alternatives=[dict(a) for a in operation.alternatives],
        added_by_reviewer=operation.added_by_reviewer,
        amended_at=operation.amended_at,
        amendments=[dict(a) for a in operation.amendments],
        text_edits={name: list(edits) for name, edits in operation.text_edits.items()},
        resolves_claim_ids=list(operation.resolves_claim_ids),
        split_from=operation.split_from,
        bulk=dict(operation.bulk) if operation.bulk else None,
    )


def _reason_code(code: Optional[RejectionReason]) -> Optional[str]:
    return code.value if code is not None else None


def _resolution_json(operation: ProposedOperation) -> Optional[dict]:
    return operation.resolution.to_json() if operation.resolution is not None else None


def _type_change_json(operation: ProposedOperation) -> Optional[dict]:
    return operation.type_change.to_json() if operation.type_change is not None else None


def _operation_to_domain(row: ProposalOperation) -> ProposedOperation:
    return ProposedOperation(
        id=row.id,
        seq=row.seq,
        op=OperationType(row.op),
        kind=OperationKind(row.kind),
        target_id=row.target_id,
        ref=row.ref,
        fields=dict(row.fields or {}),
        base=dict(row.base or {}),
        rationale=row.rationale,
        notes=row.notes,
        evidence=list(row.evidence or []),
        probability=row.probability,
        scope=ChangeScope(row.scope),
        status=OperationStatus(row.status),
        result_entity_id=row.result_entity_id,
        reason=row.reason,
        reason_code=RejectionReason(row.reason_code) if row.reason_code else None,
        applied_fields=dict(row.applied_fields) if row.applied_fields is not None else None,
        resolution=(
            InUseResolution.from_json(dict(row.resolution)) if row.resolution is not None else None
        ),
        proposed_replacement_id=row.proposed_replacement_id,
        type_change=(
            TypeChange.from_json(dict(row.type_change)) if row.type_change is not None else None
        ),
        alternatives=[dict(a) for a in row.alternatives or []],
        added_by_reviewer=bool(row.added_by_reviewer),
        amended_at=row.amended_at,
        amendments=[dict(a) for a in row.amendments or []],
        text_edits=dict(row.text_edits or {}),
        resolves_claim_ids=list(row.resolves_claim_ids or []),
        split_from=row.split_from,
        bulk=dict(row.bulk) if row.bulk else None,
    )


def _link_to_domain(row: ProposalLinkRecord) -> ProposalLink:
    return ProposalLink(
        source_proposal_id=row.source_proposal_id,
        kind=ProposalLinkKind(row.kind),
        target_proposal_id=row.target_proposal_id,
        created_at=row.created_at,
        note=row.note,
    )


def _to_domain(run: ChangeProposalRun, operations: list[ProposedOperation]) -> ChangeProposal:
    created_at = run.created_at
    if created_at is not None and created_at.tzinfo is None:  # stored as UTC, zone dropped
        created_at = created_at.replace(tzinfo=timezone.utc)
    return ChangeProposal(
        id=run.id,
        taxonomy_id=run.taxonomy_id,
        title=run.title,
        rationale=run.rationale,
        source=ProposalSource(run.source),
        source_detail=run.source_detail,
        created_at=created_at,
        status=ProposalStatus(run.status),
        operations=operations,
        source_revision=(
            SourceRevision.from_dict(run.source_revision) if run.source_revision else None
        ),
        landed=Landing.from_dict(run.landed) if run.landed else None,
        client_metadata=dict(run.client_metadata or {}),
        dataset_id=run.dataset_id,
        review_only=bool(run.review_only),
    )
