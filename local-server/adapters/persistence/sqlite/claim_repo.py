"""SQLite repository for claims (ClaimRepository port)."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any, Optional, Sequence

from sqlalchemy import and_, exists, func, literal, not_, or_, select, true
from sqlalchemy.orm import Query, Session

from adapters.persistence.sqlite.models import (
    ChangeProposalRun,
    ClaimRecord,
    ProposalDecisionRecord,
    ProposalOperation,
)
from adapters.persistence.sqlite.transaction import SessionFactory
from domain.versioning.claims import (
    Claim,
    ClaimFilter,
    ClaimState,
    ClaimTriage,
    ClaimVerdict,
    Validity,
)


def _utc(value: datetime) -> datetime:
    """SQLite drops the zone; every stored time is UTC."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def triage_to_json(triage: ClaimTriage) -> dict[str, Any]:
    """A triage as stored: enums as values, the time as ISO 8601."""
    data = asdict(triage)
    data["validity"] = triage.validity.value
    data["triaged_at"] = triage.triaged_at.isoformat()
    return data


def triage_from_json(data: dict[str, Any]) -> ClaimTriage:
    return ClaimTriage(**{**data, "triaged_at": datetime.fromisoformat(data["triaged_at"])})


def verdict_to_json(verdict: ClaimVerdict) -> dict[str, Any]:
    """A verdict as stored: enums as values, the time as ISO 8601."""
    data = asdict(verdict)
    data["validity"] = verdict.validity.value
    data["adjudicated_at"] = verdict.adjudicated_at.isoformat()
    return data


def verdict_from_json(data: dict[str, Any]) -> ClaimVerdict:
    return ClaimVerdict(
        **{**data, "adjudicated_at": datetime.fromisoformat(data["adjudicated_at"])}
    )


# Proposal statuses (ProposalStatus) whose applied operations no longer stand
_UNDONE_PROPOSALS = ("reverted", "withdrawn", "reversed")


def _applied_namings():
    """
    One row per (applied operation, claim it names): the operation's id and
    proposal, and the claim id. A claim is resolved while such a row names it,
    so a pending, rejected or withdrawn operation leaves it open, and so does
    an applied one whose proposal was later reverted, withdrawn or reversed.
    """
    names = func.json_each(ProposalOperation.resolves_claim_ids).table_valued("value")
    return (
        select(
            ProposalOperation.id.label("operation_id"),
            ProposalOperation.proposal_id.label("proposal_id"),
            names.c.value.label("claim_id"),
        )
        .select_from(ProposalOperation)
        .join(names, true())
        .join(ChangeProposalRun, ChangeProposalRun.id == ProposalOperation.proposal_id)
        .where(
            ProposalOperation.status == "applied",
            ChangeProposalRun.status.notin_(_UNDONE_PROPOSALS),
        )
    )


def _resolvers(session: Session, claim_ids: Sequence[str]) -> dict[str, tuple[str, str]]:
    """Claim id -> (operation id, proposal id) of the applied operation that names it."""
    namings = _applied_namings().subquery()
    rows = session.execute(
        select(namings.c.claim_id, namings.c.operation_id, namings.c.proposal_id)
        .where(namings.c.claim_id.in_(list(claim_ids)))
        .order_by(namings.c.operation_id)
    )
    found: dict[str, tuple[str, str]] = {}
    for claim_id, operation_id, proposal_id in rows:
        found.setdefault(str(claim_id), (str(operation_id), str(proposal_id)))
    return found


OPERATION_NOTE_PREFIX = "op:"
DECISION_NOTE_PREFIX = "decision:"


def _note_origins(
    session: Session, note_refs: Sequence[str]
) -> dict[str, tuple[str, Optional[str]]]:
    """
    Note ref -> (proposal id, who decided) for the notes that came from a
    proposal: an operation's maintainer note ("op:<operation id>", no decider)
    or a decision's reason ("decision:<decision id>").
    """
    origins: dict[str, tuple[str, Optional[str]]] = {}
    operations = {
        r[len(OPERATION_NOTE_PREFIX) :]: r for r in note_refs if r.startswith(OPERATION_NOTE_PREFIX)
    }
    if operations:
        for operation_id, proposal_id in session.execute(
            select(ProposalOperation.id, ProposalOperation.proposal_id).where(
                ProposalOperation.id.in_(list(operations))
            )
        ):
            origins[operations[str(operation_id)]] = (str(proposal_id), None)
    decisions = {
        r[len(DECISION_NOTE_PREFIX) :]: r for r in note_refs if r.startswith(DECISION_NOTE_PREFIX)
    }
    if decisions:
        for decision_id, proposal_id, decided_by in session.execute(
            select(
                ProposalDecisionRecord.id,
                ProposalDecisionRecord.proposal_id,
                ProposalDecisionRecord.decided_by,
            ).where(ProposalDecisionRecord.id.in_(list(decisions)))
        ):
            origins[decisions[str(decision_id)]] = (str(proposal_id), str(decided_by))
    return origins


def _read(session: Session, rows: Sequence[ClaimRecord]) -> list[Claim]:
    """The claims of these rows, with what is derived when a claim is read."""
    resolvers = _resolvers(session, [str(row.id) for row in rows])
    origins = _note_origins(session, [str(row.note_ref) for row in rows])
    return [
        _to_domain(row, resolvers.get(str(row.id)), origins.get(str(row.note_ref))) for row in rows
    ]


def _to_domain(
    row: ClaimRecord,
    resolver: Optional[tuple[str, str]] = None,
    origin: Optional[tuple[str, Optional[str]]] = None,
) -> Claim:
    return Claim(
        id=str(row.id),
        taxonomy_id=str(row.taxonomy_id),
        key=str(row.key),
        text=str(row.text),
        note_ref=str(row.note_ref),
        note_source=row.note_source,  # type: ignore[arg-type]
        note_text=row.note_text,
        subject_id=row.subject_id,
        category_hint=row.category_hint,
        affected_ids=list(row.affected_ids or []),
        unresolved_refs=list(row.unresolved_refs or []),
        proposed_change=row.proposed_change,
        source_run_id=row.source_run_id,
        triage=triage_from_json(row.triage) if row.triage else None,
        verdict=verdict_from_json(row.verdict) if row.verdict else None,
        resolved_by_operation_id=resolver[0] if resolver else None,
        resolved_by_proposal_id=resolver[1] if resolver else None,
        note_proposal_id=origin[0] if origin else None,
        note_decided_by=origin[1] if origin else None,
        created_at=_utc(row.created_at),
        updated_at=_utc(row.updated_at),
    )


def _content(claim: Claim) -> dict[str, Any]:
    """The fields a re-submitted claim replaces."""
    return {
        "text": claim.text,
        "note_ref": claim.note_ref,
        "note_source": claim.note_source.value,
        "note_text": claim.note_text,
        "subject_id": claim.subject_id,
        "category_hint": claim.category_hint,
        "affected_ids": list(claim.affected_ids),
        "unresolved_refs": list(claim.unresolved_refs),
        "proposed_change": claim.proposed_change,
        "source_run_id": claim.source_run_id,
    }


class SQLiteClaimRepository:
    """ClaimRepository over local.db's claims table."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def upsert(self, claims: Sequence[Claim]) -> list[Claim]:
        now = datetime.now(timezone.utc)
        with self._session_factory() as session:
            ids = []
            for claim in claims:
                row = (
                    session.query(ClaimRecord)
                    .filter_by(taxonomy_id=claim.taxonomy_id, key=claim.key)
                    .one_or_none()
                )
                if row is None:
                    row = ClaimRecord(
                        id=claim.id,
                        taxonomy_id=claim.taxonomy_id,
                        key=claim.key,
                        triage=triage_to_json(claim.triage) if claim.triage else None,
                        verdict=verdict_to_json(claim.verdict) if claim.verdict else None,
                        created_at=claim.created_at,
                        updated_at=now,
                        **_content(claim),
                    )
                    session.add(row)
                else:
                    if row.text != claim.text:
                        # Answers about the old wording don't hold for the new one
                        row.triage = None
                        row.verdict = None
                    for name, value in _content(claim).items():
                        setattr(row, name, value)
                    row.updated_at = now
                ids.append(str(row.id))
            session.commit()
            rows = {
                str(r.id): r for r in session.query(ClaimRecord).filter(ClaimRecord.id.in_(ids))
            }
            return _read(session, [rows[i] for i in ids])

    def delete_for_note(
        self, taxonomy_id: str, note_ref: str, keep_keys: Sequence[str] = ()
    ) -> int:
        with self._session_factory() as session:
            query = session.query(ClaimRecord).filter_by(
                taxonomy_id=str(taxonomy_id), note_ref=note_ref
            )
            if keep_keys:
                query = query.filter(ClaimRecord.key.notin_(list(keep_keys)))
            deleted = query.delete(synchronize_session=False)
            session.commit()
            return int(deleted)

    def get(self, claim_id: str) -> Optional[Claim]:
        with self._session_factory() as session:
            row = session.get(ClaimRecord, str(claim_id))
            if row is None:
                return None
            return _read(session, [row])[0]

    def list_claims(
        self, filters: ClaimFilter, limit: Optional[int] = None, offset: int = 0
    ) -> list[Claim]:
        with self._session_factory() as session:
            query = self._filtered(session, filters).order_by(
                ClaimRecord.created_at, ClaimRecord.key
            )
            if offset:
                query = query.offset(offset)
            if limit is not None:
                query = query.limit(limit)
            return _read(session, list(query))

    def count_claims(self, filters: ClaimFilter) -> int:
        with self._session_factory() as session:
            return int(self._filtered(session, filters).with_entities(func.count()).scalar())

    def save_triage(self, claim_id: str, triage: ClaimTriage) -> None:
        self._set(claim_id, triage=triage_to_json(triage))

    def set_verdict(self, claim_id: str, verdict: Optional[ClaimVerdict]) -> None:
        self._set(claim_id, verdict=verdict_to_json(verdict) if verdict else None)

    def _set(self, claim_id: str, **values: Any) -> None:
        with self._session_factory() as session:
            row = session.get(ClaimRecord, str(claim_id))
            if row is None:
                return
            for name, value in values.items():
                setattr(row, name, value)
            row.updated_at = datetime.now(timezone.utc)
            session.commit()

    @staticmethod
    def _filtered(session: Session, filters: ClaimFilter) -> Query:
        query = session.query(ClaimRecord).filter(
            ClaimRecord.taxonomy_id == str(filters.taxonomy_id)
        )
        if filters.subject_id is not None:
            query = query.filter(ClaimRecord.subject_id == str(filters.subject_id))
        if filters.note_ref is not None:
            query = query.filter(ClaimRecord.note_ref == filters.note_ref)
        if filters.proposal_id is not None:
            proposal_id = str(filters.proposal_id)
            query = query.filter(
                or_(
                    ClaimRecord.note_ref.in_(
                        select(literal(OPERATION_NOTE_PREFIX) + ProposalOperation.id).where(
                            ProposalOperation.proposal_id == proposal_id
                        )
                    ),
                    ClaimRecord.note_ref.in_(
                        select(literal(DECISION_NOTE_PREFIX) + ProposalDecisionRecord.id).where(
                            ProposalDecisionRecord.proposal_id == proposal_id
                        )
                    ),
                )
            )
        if filters.keys is not None:
            query = query.filter(ClaimRecord.key.in_(filters.keys))
        if filters.triaged is not None:
            query = query.filter(
                ClaimRecord.triage.isnot(None) if filters.triaged else ClaimRecord.triage.is_(None)
            )
        if filters.has_verdict is not None:
            query = query.filter(
                ClaimRecord.verdict.isnot(None)
                if filters.has_verdict
                else ClaimRecord.verdict.is_(None)
            )
        if filters.validity is not None:
            query = query.filter(
                func.json_extract(ClaimRecord.triage, "$.validity") == filters.validity.value
            )
        if filters.state is not None:
            query = query.filter(_in_state(filters.state))
        return query


def _in_state(state: ClaimState):
    """The condition for a claim's derived state (see ClaimState)."""
    namings = _applied_namings().subquery()
    resolved = exists().where(namings.c.claim_id == ClaimRecord.id)
    judged_not_a_defect = and_(
        ClaimRecord.verdict.isnot(None),
        func.json_extract(ClaimRecord.verdict, "$.validity") != Validity.REAL_DEFECT.value,
    )
    if state is ClaimState.RESOLVED:
        return resolved
    if state is ClaimState.NOT_A_DEFECT:
        return and_(not_(resolved), judged_not_a_defect)
    return and_(not_(resolved), not_(judged_not_a_defect))
