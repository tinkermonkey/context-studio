"""SQLite repository for claims (ClaimRepository port)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Optional, Sequence
from uuid import uuid4

from sqlalchemy import and_, exists, func, literal, not_, or_, select, true
from sqlalchemy.orm import Query, Session

from adapters.persistence.sqlite.models import (
    AdvocateOpinionRecord,
    ChangeProposalRun,
    ClaimNoteRecord,
    ClaimRecord,
    ClaimVerdictRecord,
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
    ClaimVerdictEntry,
    NoteSource,
    RetiredClaims,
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
OPINION_NOTE_PREFIX = "opinion:"


@dataclass(frozen=True)
class NoteOrigin:
    """
    Where a note came from, when it came from a proposal: the proposal, who
    decided (a decision's reason) and the advocate and persona version (an
    advocate's opinion).
    """

    proposal_id: str
    decided_by: Optional[str] = None
    advocate_id: Optional[str] = None
    advocate_version: Optional[int] = None


def _note_origins(session: Session, note_refs: Sequence[str]) -> dict[str, NoteOrigin]:
    """
    Note ref -> where it came from, for the notes that came from a proposal: an
    operation's maintainer note ("op:<operation id>"), a decision's reason
    ("decision:<decision id>") or an advocate's opinion ("opinion:<opinion id>").
    """
    origins: dict[str, NoteOrigin] = {}
    operations = {
        r[len(OPERATION_NOTE_PREFIX) :]: r for r in note_refs if r.startswith(OPERATION_NOTE_PREFIX)
    }
    if operations:
        for operation_id, proposal_id in session.execute(
            select(ProposalOperation.id, ProposalOperation.proposal_id).where(
                ProposalOperation.id.in_(list(operations))
            )
        ):
            origins[operations[str(operation_id)]] = NoteOrigin(str(proposal_id))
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
            origins[decisions[str(decision_id)]] = NoteOrigin(str(proposal_id), str(decided_by))
    opinions = {
        r[len(OPINION_NOTE_PREFIX) :]: r for r in note_refs if r.startswith(OPINION_NOTE_PREFIX)
    }
    if opinions:
        for opinion_id, proposal_id, advocate_id, advocate_version in session.execute(
            select(
                AdvocateOpinionRecord.id,
                AdvocateOpinionRecord.proposal_id,
                AdvocateOpinionRecord.advocate_id,
                AdvocateOpinionRecord.advocate_version,
            ).where(AdvocateOpinionRecord.id.in_(list(opinions)))
        ):
            origins[opinions[str(opinion_id)]] = NoteOrigin(
                str(proposal_id),
                advocate_id=str(advocate_id),
                advocate_version=int(advocate_version),
            )
    return origins


def _history(session: Session, claim_ids: Sequence[str]) -> dict[str, list[ClaimVerdictEntry]]:
    """Claim id -> the verdicts given on it and the clearings of them, oldest first."""
    history: dict[str, list[ClaimVerdictEntry]] = {}
    rows = session.query(ClaimVerdictRecord).filter(
        ClaimVerdictRecord.claim_id.in_(list(claim_ids))
    )
    for row in rows.order_by(ClaimVerdictRecord.id):
        history.setdefault(str(row.claim_id), []).append(
            ClaimVerdictEntry(
                validity=Validity(row.validity) if row.validity else None,
                adjudicated_by=str(row.adjudicated_by),
                adjudicated_at=_utc(row.adjudicated_at),
                rationale=str(row.rationale),
                category=row.category,
                severity=row.severity,
                fix_scope=row.fix_scope,
            )
        )
    return history


def _read(session: Session, rows: Sequence[ClaimRecord]) -> list[Claim]:
    """The claims of these rows, with their notes and what is derived when a claim is read."""
    claim_ids = [str(row.id) for row in rows]
    notes = {
        str(n.id): n
        for n in session.query(ClaimNoteRecord).filter(
            ClaimNoteRecord.id.in_({str(row.note_id) for row in rows})
        )
    }
    resolvers = _resolvers(session, claim_ids)
    history = _history(session, claim_ids)
    origins = _note_origins(session, [str(n.ref) for n in notes.values()])
    return [
        _to_domain(
            row,
            notes[str(row.note_id)],
            history.get(str(row.id), []),
            resolvers.get(str(row.id)),
            origins.get(str(notes[str(row.note_id)].ref)),
        )
        for row in rows
    ]


def _to_domain(
    row: ClaimRecord,
    note: ClaimNoteRecord,
    history: list[ClaimVerdictEntry],
    resolver: Optional[tuple[str, str]] = None,
    origin: Optional[NoteOrigin] = None,
) -> Claim:
    return Claim(
        id=str(row.id),
        taxonomy_id=str(row.taxonomy_id),
        key=str(row.key),
        text=str(row.text),
        note_ref=str(note.ref),
        note_source=NoteSource(note.source),
        note_text=note.text,
        note_agent=note.agent,
        subject_id=row.subject_id,
        category_hint=row.category_hint,
        affected_ids=list(row.affected_ids or []),
        unresolved_refs=list(row.unresolved_refs or []),
        proposed_change=row.proposed_change,
        source_run_id=row.source_run_id,
        triage=triage_from_json(row.triage) if row.triage else None,
        verdict=verdict_from_json(row.verdict) if row.verdict else None,
        verdict_history=history,
        superseded_at=_utc(row.superseded_at) if row.superseded_at else None,
        superseded_by=row.superseded_by,
        resolved_by_operation_id=resolver[0] if resolver else None,
        resolved_by_proposal_id=resolver[1] if resolver else None,
        note_proposal_id=origin.proposal_id if origin else None,
        note_decided_by=origin.decided_by if origin else None,
        note_advocate_id=origin.advocate_id if origin else None,
        note_advocate_version=origin.advocate_version if origin else None,
        created_at=_utc(row.created_at),
        updated_at=_utc(row.updated_at),
    )


def _content(claim: Claim) -> dict[str, Any]:
    """The fields a re-submitted claim replaces."""
    return {
        "text": claim.text,
        "subject_id": claim.subject_id,
        "category_hint": claim.category_hint,
        "affected_ids": list(claim.affected_ids),
        "unresolved_refs": list(claim.unresolved_refs),
        "proposed_change": claim.proposed_change,
        "source_run_id": claim.source_run_id,
    }


def _note_for(session: Session, claim: Claim, now: datetime) -> ClaimNoteRecord:
    """
    The claim's note, created on first use. A claim that carries the note's
    text or source updates it: the note is stored once, so its claims share it.
    """
    note = (
        session.query(ClaimNoteRecord)
        .filter_by(taxonomy_id=claim.taxonomy_id, ref=claim.note_ref)
        .one_or_none()
    )
    if note is None:
        note = ClaimNoteRecord(
            id=str(uuid4()),
            taxonomy_id=claim.taxonomy_id,
            ref=claim.note_ref,
            source=claim.note_source.value,
            agent=claim.note_agent,
            text=claim.note_text,
            created_at=now,
            updated_at=now,
        )
        session.add(note)
        session.flush()
        return note
    if claim.note_text is not None and note.text != claim.note_text:
        note.text = claim.note_text
        note.updated_at = now
    if note.source != claim.note_source.value or note.agent != claim.note_agent:
        note.source = claim.note_source.value
        note.agent = claim.note_agent
        note.updated_at = now
    return note


def _log_entry(session: Session, claim_id: str, entry: ClaimVerdictEntry) -> None:
    """Add a verdict history entry as it is (a restored claim keeps its history)."""
    session.add(
        ClaimVerdictRecord(
            claim_id=claim_id,
            validity=entry.validity.value if entry.validity else None,
            category=entry.category,
            severity=entry.severity,
            fix_scope=entry.fix_scope,
            rationale=entry.rationale,
            adjudicated_by=entry.adjudicated_by,
            adjudicated_at=entry.adjudicated_at,
        )
    )


def _log_verdict(
    session: Session, claim_id: str, verdict: Optional[ClaimVerdict], cleared_by: str = ""
) -> None:
    """Add a line to a claim's verdict history: the verdict, or (None) its clearing."""
    session.add(
        ClaimVerdictRecord(
            claim_id=claim_id,
            validity=verdict.validity.value if verdict else None,
            category=verdict.category if verdict else None,
            severity=verdict.severity if verdict else None,
            fix_scope=verdict.fix_scope if verdict else None,
            rationale=verdict.rationale if verdict else "",
            adjudicated_by=verdict.adjudicated_by if verdict else cleared_by,
            adjudicated_at=verdict.adjudicated_at if verdict else datetime.now(timezone.utc),
        )
    )


def _supersede(row: ClaimRecord, superseded_by: Optional[str], now: datetime) -> None:
    row.superseded_at = now
    row.superseded_by = superseded_by
    row.updated_at = now


def _is_answered(session: Session, row: ClaimRecord) -> bool:
    """
    Whether a claim was triaged, judged (a verdict given and since cleared
    counts) or resolved by a proposal: what a claim keeps, as a superseded one,
    when its note is split again.
    """
    return (
        row.triage is not None
        or row.verdict is not None
        or session.query(ClaimVerdictRecord).filter_by(claim_id=str(row.id)).first() is not None
        or str(row.id) in _resolvers(session, [str(row.id)])
    )


def _log_new_claim(session: Session, row: ClaimRecord, claim: Claim) -> None:
    """A new claim's verdict history: the one it carries, else its verdict as the first line."""
    if claim.verdict_history:
        for entry in claim.verdict_history:
            _log_entry(session, str(row.id), entry)
    elif claim.verdict:
        _log_verdict(session, str(row.id), claim.verdict)


def _restore_superseded(
    session: Session, claim: Claim, note: ClaimNoteRecord, now: datetime
) -> str:
    """
    Store a claim that was superseded elsewhere (an export read back in), with its
    verdict and history, unless this taxonomy already has that superseded claim.
    Returns its id.
    """
    existing = (
        session.query(ClaimRecord)
        .filter_by(taxonomy_id=claim.taxonomy_id, key=claim.key, text=claim.text)
        .filter(ClaimRecord.superseded_at == claim.superseded_at)
        .first()
    )
    if existing is not None:
        return str(existing.id)
    taken = session.get(ClaimRecord, claim.id) is not None
    row = ClaimRecord(
        id=str(uuid4()) if taken else claim.id,
        taxonomy_id=claim.taxonomy_id,
        key=claim.key,
        note_id=note.id,
        triage=triage_to_json(claim.triage) if claim.triage else None,
        verdict=verdict_to_json(claim.verdict) if claim.verdict else None,
        superseded_at=claim.superseded_at,
        superseded_by=claim.superseded_by,
        created_at=claim.created_at,
        updated_at=now,
        **_content(claim),
    )
    session.add(row)
    session.flush()
    _log_new_claim(session, row, claim)
    return str(row.id)


class SQLiteClaimRepository:
    """ClaimRepository over local.db's claims, claim_notes and claim_verdicts tables."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def upsert(self, claims: Sequence[Claim]) -> list[Claim]:
        now = datetime.now(timezone.utc)
        with self._session_factory() as session:
            ids = []
            for claim in claims:
                note = _note_for(session, claim, now)
                if claim.superseded_at is not None:
                    ids.append(_restore_superseded(session, claim, note, now))
                    continue
                row = (
                    session.query(ClaimRecord)
                    .filter_by(taxonomy_id=claim.taxonomy_id, key=claim.key)
                    .filter(ClaimRecord.superseded_at.is_(None))
                    .one_or_none()
                )
                if row is not None and row.text != claim.text and _is_answered(session, row):
                    # Answers about the old wording don't hold for the new one, but they stay
                    _supersede(row, claim.source_run_id, now)
                    session.flush()
                    row = None
                if row is None:
                    taken = session.get(ClaimRecord, claim.id) is not None
                    row = ClaimRecord(
                        id=str(uuid4()) if taken else claim.id,
                        taxonomy_id=claim.taxonomy_id,
                        key=claim.key,
                        note_id=note.id,
                        triage=triage_to_json(claim.triage) if claim.triage else None,
                        verdict=verdict_to_json(claim.verdict) if claim.verdict else None,
                        created_at=claim.created_at,
                        updated_at=now,
                        **_content(claim),
                    )
                    session.add(row)
                    session.flush()
                    _log_new_claim(session, row, claim)
                else:
                    for name, value in _content(claim).items():
                        setattr(row, name, value)
                    row.note_id = note.id
                    row.updated_at = now
                ids.append(str(row.id))
            session.commit()
            rows = {
                str(r.id): r for r in session.query(ClaimRecord).filter(ClaimRecord.id.in_(ids))
            }
            return _read(session, [rows[i] for i in ids])

    def retire_for_note(
        self,
        taxonomy_id: str,
        note_ref: str,
        keep_keys: Sequence[str] = (),
        superseded_by: Optional[str] = None,
    ) -> RetiredClaims:
        now = datetime.now(timezone.utc)
        deleted = superseded = 0
        with self._session_factory() as session:
            query = (
                session.query(ClaimRecord)
                .join(ClaimNoteRecord, ClaimNoteRecord.id == ClaimRecord.note_id)
                .filter(
                    ClaimRecord.taxonomy_id == str(taxonomy_id),
                    ClaimNoteRecord.ref == note_ref,
                    ClaimRecord.superseded_at.is_(None),
                )
            )
            if keep_keys:
                query = query.filter(ClaimRecord.key.notin_(list(keep_keys)))
            for row in query.all():
                if _is_answered(session, row):
                    _supersede(row, superseded_by, now)
                    superseded += 1
                else:
                    session.delete(row)
                    deleted += 1
            session.commit()
        return RetiredClaims(deleted=deleted, superseded=superseded)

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
                ClaimRecord.created_at, ClaimRecord.key, ClaimRecord.id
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
        with self._session_factory() as session:
            row = session.get(ClaimRecord, str(claim_id))
            if row is None:
                return
            row.triage = triage_to_json(triage)
            row.updated_at = datetime.now(timezone.utc)
            session.commit()

    def set_verdict(self, claim_id: str, verdict: ClaimVerdict) -> None:
        with self._session_factory() as session:
            row = session.get(ClaimRecord, str(claim_id))
            if row is None:
                return
            row.verdict = verdict_to_json(verdict)
            row.updated_at = datetime.now(timezone.utc)
            _log_verdict(session, str(row.id), verdict)
            session.commit()

    def clear_verdict(self, claim_id: str, cleared_by: str) -> None:
        with self._session_factory() as session:
            row = session.get(ClaimRecord, str(claim_id))
            if row is None or row.verdict is None:
                return
            row.verdict = None
            row.updated_at = datetime.now(timezone.utc)
            _log_verdict(session, str(row.id), None, cleared_by)
            session.commit()

    @staticmethod
    def _filtered(session: Session, filters: ClaimFilter) -> Query:
        query = (
            session.query(ClaimRecord)
            .join(ClaimNoteRecord, ClaimNoteRecord.id == ClaimRecord.note_id)
            .filter(ClaimRecord.taxonomy_id == str(filters.taxonomy_id))
        )
        if filters.subject_id is not None:
            query = query.filter(ClaimRecord.subject_id == str(filters.subject_id))
        if filters.note_ref is not None:
            query = query.filter(ClaimNoteRecord.ref == filters.note_ref)
        if filters.note_sources is not None:
            query = query.filter(
                ClaimNoteRecord.source.in_([source.value for source in filters.note_sources])
            )
        if filters.proposal_id is not None:
            proposal_id = str(filters.proposal_id)
            query = query.filter(
                or_(
                    ClaimNoteRecord.ref.in_(
                        select(literal(OPERATION_NOTE_PREFIX) + ProposalOperation.id).where(
                            ProposalOperation.proposal_id == proposal_id
                        )
                    ),
                    ClaimNoteRecord.ref.in_(
                        select(literal(DECISION_NOTE_PREFIX) + ProposalDecisionRecord.id).where(
                            ProposalDecisionRecord.proposal_id == proposal_id
                        )
                    ),
                    ClaimNoteRecord.ref.in_(
                        select(literal(OPINION_NOTE_PREFIX) + AdvocateOpinionRecord.id).where(
                            AdvocateOpinionRecord.proposal_id == proposal_id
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
        if filters.states is None:
            query = query.filter(ClaimRecord.superseded_at.is_(None))
        else:
            query = query.filter(or_(*(_in_state(s) for s in filters.states)))
        return query


def _in_state(state: ClaimState):
    """The condition for a claim's state (see ClaimState)."""
    if state is ClaimState.SUPERSEDED:
        return ClaimRecord.superseded_at.isnot(None)
    namings = _applied_namings().subquery()
    resolved = exists().where(namings.c.claim_id == ClaimRecord.id)
    current = and_(ClaimRecord.superseded_at.is_(None), not_(resolved))
    verdict_validity = func.json_extract(ClaimRecord.verdict, "$.validity")
    judged = ClaimRecord.verdict.isnot(None)
    real_defect = verdict_validity == Validity.REAL_DEFECT.value
    if state is ClaimState.RESOLVED:
        return and_(ClaimRecord.superseded_at.is_(None), resolved)
    if state is ClaimState.NOT_A_DEFECT:
        return and_(current, judged, not_(real_defect))
    if state is ClaimState.JUDGED:
        return and_(current, judged, real_defect)
    unjudged = and_(current, ClaimRecord.verdict.is_(None))
    if state is ClaimState.TRIAGED:
        return and_(unjudged, ClaimRecord.triage.isnot(None))
    return and_(unjudged, ClaimRecord.triage.is_(None))
