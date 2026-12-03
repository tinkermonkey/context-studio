"""SQLite repository for advocates and taxonomy panels (AdvocateRepository port)."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from adapters.persistence.sqlite.models import AdvocateRecord, TaxonomyAdvocateRecord
from adapters.persistence.sqlite.transaction import SessionFactory
from domain.advocacy.entities import Advocate
from domain.advocacy.exceptions import DuplicateAdvocateError


def _to_advocate(row: AdvocateRecord) -> Advocate:
    return Advocate(
        id=row.id,
        name=row.name,
        constituent=row.constituent,
        perspective=row.perspective,
        configuration_ref=row.configuration_ref,
        version=row.version,
        retired_at=row.retired_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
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
            row.version = advocate.version
            row.retired_at = advocate.retired_at
            row.updated_at = advocate.updated_at
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                if "UNIQUE" in str(exc.orig).upper():
                    raise DuplicateAdvocateError(advocate.name) from exc
                raise
        return self.get(str(advocate.id))  # type: ignore[return-value]

    def get(self, advocate_id: str) -> Optional[Advocate]:
        with self._session_factory() as session:
            row = session.get(AdvocateRecord, str(advocate_id))
            return _to_advocate(row) if row is not None else None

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
