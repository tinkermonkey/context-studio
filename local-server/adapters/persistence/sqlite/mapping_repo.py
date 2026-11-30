"""SQLite repository for mappings and their rules (MappingRepository port)."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import delete, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from adapters.persistence.sqlite.models import (
    MappingRecord,
    MappingRuleRecord,
    MappingRuleRefRecord,
)
from adapters.persistence.sqlite.transaction import SessionFactory
from domain.mapping.entities import Mapping, MappingRule
from domain.mapping.exceptions import DuplicateMappingError, MappingNotFoundError
from domain.mapping.value_objects import Curation, RuleKind, RuleReference

_KIND_ORDER = {kind.value: index for index, kind in enumerate(RuleKind)}


def _to_mapping(row: MappingRecord) -> Mapping:
    return Mapping(
        id=row.id,  # type: ignore[arg-type]
        identifier=row.identifier,  # type: ignore[arg-type]
        title=row.title,  # type: ignore[arg-type]
        source_taxonomy_id=row.source_taxonomy_id,  # type: ignore[arg-type]
        target_taxonomy_id=row.target_taxonomy_id,  # type: ignore[arg-type]
        description=row.description,  # type: ignore[arg-type]
        settings=dict(row.settings or {}),  # type: ignore[arg-type]
        created_at=row.created_at,  # type: ignore[arg-type]
        last_modified=row.last_modified,  # type: ignore[arg-type]
    )


def _to_rule(row: MappingRuleRecord) -> MappingRule:
    return MappingRule(
        id=row.id,  # type: ignore[arg-type]
        mapping_id=row.mapping_id,  # type: ignore[arg-type]
        kind=RuleKind(row.kind),
        position=row.position,  # type: ignore[arg-type]
        params=dict(row.params or {}),  # type: ignore[arg-type]
        identifier=row.identifier,  # type: ignore[arg-type]
        description=row.description,  # type: ignore[arg-type]
        curation=Curation.from_json(row.curation),
        created_at=row.created_at,  # type: ignore[arg-type]
        last_modified=row.last_modified,  # type: ignore[arg-type]
    )


def _ref_rows(mapping_id: str, rule_id: str | None, refs: list[RuleReference]) -> list:
    return [
        MappingRuleRefRecord(
            mapping_id=mapping_id,
            rule_id=rule_id,
            side=ref.side.value,
            entity_kind=ref.kind.value,
            entity_id=ref.entity_id,
            role=ref.role,
            guard_values=list(ref.values) if ref.values else None,
        )
        for ref in refs
    ]


def _sort_rules(rules: list[MappingRule]) -> list[MappingRule]:
    return sorted(rules, key=lambda r: (_KIND_ORDER[r.kind.value], r.position, r.created_at))


class SQLiteMappingRepository:
    """MappingRepository over local.db."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    # Mappings

    def save_mapping(self, mapping: Mapping) -> Mapping:
        with self._session_factory() as session:
            row = session.get(MappingRecord, str(mapping.id))
            if row is None:
                row = MappingRecord(id=str(mapping.id), created_at=mapping.created_at)
                session.add(row)
            row.source_taxonomy_id = str(mapping.source_taxonomy_id)  # type: ignore[assignment]
            row.target_taxonomy_id = str(mapping.target_taxonomy_id)  # type: ignore[assignment]
            row.identifier = mapping.identifier  # type: ignore[assignment]
            row.title = mapping.title  # type: ignore[assignment]
            row.description = mapping.description  # type: ignore[assignment]
            row.settings = dict(mapping.settings)  # type: ignore[assignment]
            row.last_modified = mapping.last_modified  # type: ignore[assignment]
            self._execute(
                session,
                delete(MappingRuleRefRecord).where(
                    MappingRuleRefRecord.mapping_id == str(mapping.id),
                    MappingRuleRefRecord.rule_id.is_(None),
                ),
                f"A mapping '{mapping.identifier}' already exists on that taxonomy",
            )
            session.add_all(_ref_rows(str(mapping.id), None, mapping.references))
            self._commit(
                session,
                f"A mapping '{mapping.identifier}' already exists on that taxonomy",
            )
        return self.get_mapping(str(mapping.id))  # type: ignore[return-value]

    def get_mapping(self, mapping_id: str) -> Optional[Mapping]:
        with self._session_factory() as session:
            row = session.get(MappingRecord, str(mapping_id))
            return _to_mapping(row) if row is not None else None

    def list_mappings(self, taxonomy_id: str | None = None) -> list[Mapping]:
        with self._session_factory() as session:
            query = select(MappingRecord).order_by(MappingRecord.identifier)
            if taxonomy_id is not None:
                query = query.where(
                    or_(
                        MappingRecord.source_taxonomy_id == str(taxonomy_id),
                        MappingRecord.target_taxonomy_id == str(taxonomy_id),
                    )
                )
            return [_to_mapping(row) for row in session.scalars(query)]

    def delete_mapping(self, mapping_id: str) -> bool:
        with self._session_factory() as session:
            row = session.get(MappingRecord, str(mapping_id))
            if row is None:
                return False
            # Deleted explicitly, not left to ON DELETE CASCADE, so it holds
            # on a connection without PRAGMA foreign_keys
            session.execute(
                delete(MappingRuleRefRecord).where(
                    MappingRuleRefRecord.mapping_id == str(mapping_id)
                )
            )
            session.execute(
                delete(MappingRuleRecord).where(MappingRuleRecord.mapping_id == str(mapping_id))
            )
            session.delete(row)
            session.commit()
            return True

    # Rules

    def save_rule(self, rule: MappingRule) -> MappingRule:
        with self._session_factory() as session:
            if session.get(MappingRecord, str(rule.mapping_id)) is None:
                raise MappingNotFoundError(f"Mapping {rule.mapping_id} not found")
            row = session.get(MappingRuleRecord, str(rule.id))
            if row is None:
                row = MappingRuleRecord(id=str(rule.id), created_at=rule.created_at)
                session.add(row)
            row.mapping_id = str(rule.mapping_id)  # type: ignore[assignment]
            row.kind = rule.kind.value  # type: ignore[assignment]
            row.position = rule.position  # type: ignore[assignment]
            row.identifier = rule.identifier  # type: ignore[assignment]
            row.params = dict(rule.params)  # type: ignore[assignment]
            row.description = rule.description  # type: ignore[assignment]
            row.curation = rule.curation.to_json() if rule.curation else None  # type: ignore[assignment]
            row.last_modified = rule.last_modified  # type: ignore[assignment]
            self._execute(
                session,
                delete(MappingRuleRefRecord).where(MappingRuleRefRecord.rule_id == str(rule.id)),
                f"A rule '{rule.identifier}' already exists in that mapping",
            )
            session.add_all(_ref_rows(str(rule.mapping_id), str(rule.id), rule.references))
            self._commit(session, f"A rule '{rule.identifier}' already exists in that mapping")
        return self.get_rule(str(rule.id))  # type: ignore[return-value]

    def get_rule(self, rule_id: str) -> Optional[MappingRule]:
        with self._session_factory() as session:
            row = session.get(MappingRuleRecord, str(rule_id))
            return _to_rule(row) if row is not None else None

    def list_rules(self, mapping_id: str) -> list[MappingRule]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(MappingRuleRecord).where(MappingRuleRecord.mapping_id == str(mapping_id))
            )
            return _sort_rules([_to_rule(row) for row in rows])

    def delete_rule(self, rule_id: str) -> bool:
        with self._session_factory() as session:
            row = session.get(MappingRuleRecord, str(rule_id))
            if row is None:
                return False
            session.execute(
                delete(MappingRuleRefRecord).where(MappingRuleRefRecord.rule_id == str(rule_id))
            )
            session.delete(row)
            session.commit()
            return True

    def rules_referencing(self, entity_id: str) -> list[MappingRule]:
        with self._session_factory() as session:
            rule_ids = select(MappingRuleRefRecord.rule_id).where(
                MappingRuleRefRecord.entity_id == str(entity_id),
                MappingRuleRefRecord.rule_id.is_not(None),
            )
            rows = session.scalars(
                select(MappingRuleRecord).where(MappingRuleRecord.id.in_(rule_ids))
            )
            return _sort_rules([_to_rule(row) for row in rows])

    def mappings_referencing(self, entity_id: str) -> list[Mapping]:
        with self._session_factory() as session:
            mapping_ids = select(MappingRuleRefRecord.mapping_id).where(
                MappingRuleRefRecord.entity_id == str(entity_id),
                MappingRuleRefRecord.rule_id.is_(None),
            )
            rows = session.scalars(
                select(MappingRecord)
                .where(MappingRecord.id.in_(mapping_ids))
                .order_by(MappingRecord.identifier)
            )
            return [_to_mapping(row) for row in rows]

    @classmethod
    def _execute(cls, session: Session, statement, duplicate_message: str) -> None:
        """Run a statement whose autoflush may hit a unique constraint."""
        try:
            session.execute(statement)
        except IntegrityError as exc:
            cls._raise(session, exc, duplicate_message)

    @classmethod
    def _commit(cls, session: Session, duplicate_message: str) -> None:
        try:
            session.commit()
        except IntegrityError as exc:
            cls._raise(session, exc, duplicate_message)

    @staticmethod
    def _raise(session: Session, exc: IntegrityError, duplicate_message: str) -> None:
        session.rollback()
        if "UNIQUE" in str(exc.orig).upper():
            raise DuplicateMappingError(duplicate_message) from exc
        raise exc
