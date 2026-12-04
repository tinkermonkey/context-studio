"""SQLite repository for litmus tests, their attachments and examples (LitmusRepository port)."""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from adapters.persistence.sqlite.models import (
    LitmusAttachmentRecord,
    LitmusExampleRecord,
    LitmusTestRecord,
)
from adapters.persistence.sqlite.transaction import SessionFactory
from domain.litmus.entities import LitmusAttachment, LitmusExample, LitmusTest
from domain.litmus.exceptions import DuplicateLitmusError, LitmusNotFoundError


def _to_test(row: LitmusTestRecord) -> LitmusTest:
    return LitmusTest(
        id=row.id,
        taxonomy_id=row.taxonomy_id,
        identifier=row.identifier,
        question=row.question,
        state=row.state,  # type: ignore[arg-type]  # the entity coerces it
        measured_agreement=row.measured_agreement,
        measured_examples=row.measured_examples,
        created_at=row.created_at,
        last_modified=row.last_modified,
    )


def _to_attachment(row: LitmusAttachmentRecord) -> LitmusAttachment:
    return LitmusAttachment(
        id=row.id,
        test_id=row.test_id,
        entity_kind=row.entity_kind,  # type: ignore[arg-type]  # the entity coerces it
        entity_id=row.entity_id,
        polarity=row.polarity,  # type: ignore[arg-type]  # the entity coerces it
        created_at=row.created_at,
        last_modified=row.last_modified,
    )


def _to_example(row: LitmusExampleRecord) -> LitmusExample:
    return LitmusExample(
        id=row.id,
        test_id=row.test_id,
        snippet=row.snippet,
        expected_answer=bool(row.expected_answer),
        reason=row.reason,
        origin=row.origin,  # type: ignore[arg-type]  # the entity coerces it
        created_at=row.created_at,
        last_modified=row.last_modified,
    )


class SQLiteLitmusRepository:
    """LitmusRepository over local.db."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    # Tests

    def save_test(self, test: LitmusTest) -> LitmusTest:
        with self._session_factory() as session:
            row = session.get(LitmusTestRecord, str(test.id))
            if row is None:
                row = LitmusTestRecord(id=str(test.id), created_at=test.created_at)
                session.add(row)
            row.taxonomy_id = str(test.taxonomy_id)
            row.identifier = test.identifier
            row.question = test.question
            row.state = test.state.value
            row.measured_agreement = test.measured_agreement
            row.measured_examples = test.measured_examples
            row.last_modified = test.last_modified
            _commit(session, f"A litmus test '{test.identifier}' already exists in that taxonomy")
        return self.get_test(str(test.id))  # type: ignore[return-value]

    def get_test(self, test_id: str) -> Optional[LitmusTest]:
        with self._session_factory() as session:
            row = session.get(LitmusTestRecord, str(test_id))
            return _to_test(row) if row is not None else None

    def list_tests(
        self, taxonomy_id: str | None = None, entity_id: str | None = None
    ) -> list[LitmusTest]:
        with self._session_factory() as session:
            query = select(LitmusTestRecord).order_by(
                LitmusTestRecord.identifier, LitmusTestRecord.id
            )
            if taxonomy_id is not None:
                query = query.where(LitmusTestRecord.taxonomy_id == str(taxonomy_id))
            if entity_id is not None:
                attached = select(LitmusAttachmentRecord.test_id).where(
                    LitmusAttachmentRecord.entity_id == str(entity_id)
                )
                query = query.where(LitmusTestRecord.id.in_(attached))
            return [_to_test(row) for row in session.scalars(query)]

    def delete_test(self, test_id: str) -> bool:
        with self._session_factory() as session:
            row = session.get(LitmusTestRecord, str(test_id))
            if row is None:
                return False
            # Deleted explicitly, not left to ON DELETE CASCADE, so it holds
            # on a connection without PRAGMA foreign_keys
            for model in (LitmusAttachmentRecord, LitmusExampleRecord):
                session.execute(delete(model).where(model.test_id == str(test_id)))
            session.delete(row)
            session.commit()
            return True

    # Attachments

    def save_attachment(self, attachment: LitmusAttachment) -> LitmusAttachment:
        with self._session_factory() as session:
            _require_test(session, attachment.test_id)
            row = session.get(LitmusAttachmentRecord, str(attachment.id))
            if row is None:
                row = LitmusAttachmentRecord(
                    id=str(attachment.id), created_at=attachment.created_at
                )
                session.add(row)
            row.test_id = str(attachment.test_id)
            row.entity_kind = attachment.entity_kind.value
            row.entity_id = str(attachment.entity_id)
            row.polarity = attachment.polarity.value
            row.last_modified = attachment.last_modified
            _commit(
                session,
                f"Litmus test {attachment.test_id} already sits on {attachment.entity_id}",
            )
        return self.get_attachment(str(attachment.id))  # type: ignore[return-value]

    def get_attachment(self, attachment_id: str) -> Optional[LitmusAttachment]:
        with self._session_factory() as session:
            row = session.get(LitmusAttachmentRecord, str(attachment_id))
            return _to_attachment(row) if row is not None else None

    def list_attachments(self, test_id: str) -> list[LitmusAttachment]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(LitmusAttachmentRecord)
                .where(LitmusAttachmentRecord.test_id == str(test_id))
                .order_by(LitmusAttachmentRecord.created_at, LitmusAttachmentRecord.id)
            )
            return [_to_attachment(row) for row in rows]

    def delete_attachment(self, attachment_id: str) -> bool:
        return _delete(self._session_factory, LitmusAttachmentRecord, attachment_id)

    # Examples

    def save_example(self, example: LitmusExample) -> LitmusExample:
        with self._session_factory() as session:
            _require_test(session, example.test_id)
            row = session.get(LitmusExampleRecord, str(example.id))
            if row is None:
                row = LitmusExampleRecord(id=str(example.id), created_at=example.created_at)
                session.add(row)
            row.test_id = str(example.test_id)
            row.snippet = example.snippet
            row.expected_answer = example.expected_answer
            row.reason = example.reason
            row.origin = example.origin.value
            row.last_modified = example.last_modified
            _commit(session, "")
        return self.get_example(str(example.id))  # type: ignore[return-value]

    def get_example(self, example_id: str) -> Optional[LitmusExample]:
        with self._session_factory() as session:
            row = session.get(LitmusExampleRecord, str(example_id))
            return _to_example(row) if row is not None else None

    def list_examples(self, test_id: str) -> list[LitmusExample]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(LitmusExampleRecord)
                .where(LitmusExampleRecord.test_id == str(test_id))
                .order_by(LitmusExampleRecord.created_at, LitmusExampleRecord.id)
            )
            return [_to_example(row) for row in rows]

    def delete_example(self, example_id: str) -> bool:
        return _delete(self._session_factory, LitmusExampleRecord, example_id)


def _require_test(session: Session, test_id: str) -> None:
    if session.get(LitmusTestRecord, str(test_id)) is None:
        raise LitmusNotFoundError(f"Litmus test {test_id} not found")


def _delete(session_factory: SessionFactory, model: Any, entity_id: str) -> bool:
    with session_factory() as session:
        row = session.get(model, str(entity_id))
        if row is None:
            return False
        session.delete(row)
        session.commit()
        return True


def _commit(session: Session, duplicate_message: str) -> None:
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if duplicate_message and "UNIQUE" in str(exc.orig).upper():
            raise DuplicateLitmusError(duplicate_message) from exc
        raise
