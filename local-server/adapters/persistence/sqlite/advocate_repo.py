"""
SQLite repositories for advocates, their persona versions and taxonomy panels
(AdvocateRepository port), and their opinions (AdvocateOpinionRepository port).
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import delete, func, literal, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from adapters.persistence.sqlite.models import (
    AdvocateOpinionRecord,
    AdvocateRecord,
    AdvocateVersionRecord,
    ClaimNoteRecord,
    ClaimRecord,
    TaxonomyAdvocateRecord,
)
from adapters.persistence.sqlite.transaction import SessionFactory
from domain.advocacy.entities import Advocate, AdvocateVersion, HitRate
from domain.advocacy.exceptions import AdvocateEditConflictError, DuplicateAdvocateError
from domain.advocacy.opinions import AdvocateOpinion, Stance, ToolCall
from domain.versioning.claims import NoteSource, Validity


def _to_advocate(row: AdvocateRecord) -> Advocate:
    return Advocate(
        id=row.id,
        name=row.name,
        constituent=row.constituent,
        perspective=row.perspective,
        configuration_ref=row.configuration_ref,
        stated_bar=row.stated_bar,
        version=row.version,
        retired_at=row.retired_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _to_version(row: AdvocateVersionRecord) -> AdvocateVersion:
    return AdvocateVersion(
        advocate_id=row.advocate_id,
        version=row.version,
        name=row.name,
        constituent=row.constituent,
        perspective=row.perspective,
        configuration_ref=row.configuration_ref,
        stated_bar=row.stated_bar,
        created_at=row.created_at,
    )


def _to_opinion(row: AdvocateOpinionRecord) -> AdvocateOpinion:
    return AdvocateOpinion(
        id=row.id,
        proposal_id=row.proposal_id,
        operation_id=row.operation_id,
        seq=row.seq,
        advocate_id=row.advocate_id,
        advocate_version=row.advocate_version,
        advocate_digest=row.advocate_digest,
        run_id=row.run_id,
        stance=Stance(row.stance),
        rationale=row.rationale,
        cited_ids=list(row.cited_ids or []),
        suggested_change=row.suggested_change,
        tool_calls=[ToolCall.from_dict(c) for c in row.tool_calls or []],
        operation_state=row.operation_state,
        created_at=row.created_at,
    )


class SQLiteAdvocateRepository:
    """AdvocateRepository over local.db."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def save(self, advocate: Advocate) -> Advocate:
        with self._session_factory() as session:
            row = session.get(AdvocateRecord, str(advocate.id))
            if row is None:
                row = AdvocateRecord(id=str(advocate.id), created_at=advocate.created_at)
                session.add(row)
            row.name = advocate.name
            row.constituent = advocate.constituent
            row.perspective = advocate.perspective
            row.configuration_ref = advocate.configuration_ref
            row.stated_bar = advocate.stated_bar
            row.version = advocate.version
            row.retired_at = advocate.retired_at
            row.updated_at = advocate.updated_at
            try:
                session.flush()
                self._keep_version(session, advocate)
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                if "advocates.name" in str(exc.orig):
                    raise DuplicateAdvocateError(advocate.name) from exc
                raise
        return self.get(str(advocate.id))  # type: ignore[return-value]

    @staticmethod
    def _keep_version(session: Session, advocate: Advocate) -> None:
        """
        Keep the advocate's persona as its version, once: a kept version never
        changes.

        Raises:
            AdvocateEditConflictError: if that version is kept with another
                persona (two edits of the same version, the later one lost)
        """
        persona = advocate.persona()
        kept = session.get(AdvocateVersionRecord, (persona.advocate_id, persona.version))
        if kept is not None:
            if _to_version(kept).digest != persona.digest:
                raise AdvocateEditConflictError(persona.advocate_id, persona.version)
        else:
            session.add(
                AdvocateVersionRecord(
                    advocate_id=persona.advocate_id,
                    version=persona.version,
                    name=persona.name,
                    constituent=persona.constituent,
                    perspective=persona.perspective,
                    configuration_ref=persona.configuration_ref,
                    stated_bar=persona.stated_bar,
                    created_at=persona.created_at,
                )
            )

    def get(self, advocate_id: str) -> Optional[Advocate]:
        with self._session_factory() as session:
            row = session.get(AdvocateRecord, str(advocate_id))
            return _to_advocate(row) if row is not None else None

    def get_version(self, advocate_id: str, version: int) -> Optional[AdvocateVersion]:
        with self._session_factory() as session:
            row = session.get(AdvocateVersionRecord, (str(advocate_id), version))
            return _to_version(row) if row is not None else None

    def list_versions(self, advocate_id: str) -> list[AdvocateVersion]:
        with self._session_factory() as session:
            query = (
                select(AdvocateVersionRecord)
                .where(AdvocateVersionRecord.advocate_id == str(advocate_id))
                .order_by(AdvocateVersionRecord.version)
            )
            return [_to_version(row) for row in session.scalars(query)]

    def list_advocates(self, include_retired: bool = False) -> list[Advocate]:
        with self._session_factory() as session:
            query = select(AdvocateRecord).order_by(AdvocateRecord.name)
            if not include_retired:
                query = query.where(AdvocateRecord.retired_at.is_(None))
            return [_to_advocate(row) for row in session.scalars(query)]

    def get_panel(self, taxonomy_id: str) -> list[Advocate]:
        with self._session_factory() as session:
            query = (
                select(AdvocateRecord)
                .join(
                    TaxonomyAdvocateRecord,
                    TaxonomyAdvocateRecord.advocate_id == AdvocateRecord.id,
                )
                .where(TaxonomyAdvocateRecord.taxonomy_id == str(taxonomy_id))
                .order_by(AdvocateRecord.name)
            )
            return [_to_advocate(row) for row in session.scalars(query)]

    def set_panel(self, taxonomy_id: str, advocate_ids: list[str]) -> None:
        with self._session_factory() as session:
            session.execute(
                delete(TaxonomyAdvocateRecord).where(
                    TaxonomyAdvocateRecord.taxonomy_id == str(taxonomy_id)
                )
            )
            session.add_all(
                TaxonomyAdvocateRecord(taxonomy_id=str(taxonomy_id), advocate_id=advocate_id)
                for advocate_id in dict.fromkeys(str(a) for a in advocate_ids)
            )
            session.commit()

    def remove_from_panels(self, advocate_id: str) -> None:
        with self._session_factory() as session:
            session.execute(
                delete(TaxonomyAdvocateRecord).where(
                    TaxonomyAdvocateRecord.advocate_id == str(advocate_id)
                )
            )
            session.commit()

    def hit_rates(self) -> dict[str, dict[int, HitRate]]:
        # A claim is an advocate's when its note is an agent's note on one of
        # the advocate's opinions ("opinion:<id>", as the claim repository
        # reads it); it is judged when it has a verdict, always the current one
        validity = func.json_extract(ClaimRecord.verdict, "$.validity")
        query = (
            select(
                AdvocateOpinionRecord.advocate_id,
                AdvocateOpinionRecord.advocate_version,
                validity,
                func.count(),
            )
            .select_from(ClaimRecord)
            .join(ClaimNoteRecord, ClaimNoteRecord.id == ClaimRecord.note_id)
            .join(
                AdvocateOpinionRecord,
                ClaimNoteRecord.ref == literal("opinion:") + AdvocateOpinionRecord.id,
            )
            .where(
                ClaimNoteRecord.source == NoteSource.AGENT.value,
                ClaimRecord.superseded_at.is_(None),
                ClaimRecord.verdict.isnot(None),
            )
            .group_by(
                AdvocateOpinionRecord.advocate_id,
                AdvocateOpinionRecord.advocate_version,
                validity,
            )
        )
        counts: dict[str, dict[int, dict[str, int]]] = {}
        with self._session_factory() as session:
            for advocate_id, version, verdict_validity, count in session.execute(query):
                by_version = counts.setdefault(str(advocate_id), {})
                by_version.setdefault(int(version), {})[Validity(verdict_validity).value] = count
        return {
            advocate_id: {version: HitRate(**found) for version, found in by_version.items()}
            for advocate_id, by_version in counts.items()
        }


class SQLiteAdvocateOpinionRepository:
    """AdvocateOpinionRepository over local.db."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def save_opinion(self, opinion: AdvocateOpinion) -> AdvocateOpinion:
        with self._session_factory() as session:
            session.add(
                AdvocateOpinionRecord(
                    id=str(opinion.id),
                    proposal_id=str(opinion.proposal_id),
                    operation_id=opinion.operation_id,
                    seq=opinion.seq,
                    advocate_id=str(opinion.advocate_id),
                    advocate_version=opinion.advocate_version,
                    advocate_digest=opinion.advocate_digest,
                    run_id=str(opinion.run_id),
                    stance=opinion.stance.value,
                    rationale=opinion.rationale,
                    cited_ids=list(opinion.cited_ids),
                    suggested_change=opinion.suggested_change,
                    tool_calls=[c.to_dict() for c in opinion.tool_calls],
                    operation_state=opinion.operation_state,
                    created_at=opinion.created_at,
                )
            )
            session.commit()
            row = session.get(AdvocateOpinionRecord, str(opinion.id))
            return _to_opinion(row)  # type: ignore[arg-type]  # just added

    def list_opinions(
        self, proposal_id: str, operation_id: str | None = None
    ) -> list[AdvocateOpinion]:
        with self._session_factory() as session:
            query = select(AdvocateOpinionRecord).where(
                AdvocateOpinionRecord.proposal_id == str(proposal_id)
            )
            if operation_id is not None:
                query = query.where(AdvocateOpinionRecord.operation_id == str(operation_id))
            query = query.order_by(AdvocateOpinionRecord.created_at, AdvocateOpinionRecord.id)
            return [_to_opinion(row) for row in session.scalars(query)]
