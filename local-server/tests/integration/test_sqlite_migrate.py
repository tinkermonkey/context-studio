"""Integration tests for upgrading local.db and operations.db from Python, on real SQLite files."""

import sqlite3
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory

from adapters.persistence.sqlite.migrate import (
    DatabaseKind,
    _alembic_config,
    _current_revision,
    upgrade_to_head,
)


def head_of(kind: DatabaseKind, db_path: Path) -> str:
    head = ScriptDirectory.from_config(
        _alembic_config(kind, f"sqlite:///{db_path}")
    ).get_current_head()
    assert head is not None
    return head


def revision_before_head(kind: DatabaseKind, db_path: Path) -> str:
    config = _alembic_config(kind, f"sqlite:///{db_path}")
    script = ScriptDirectory.from_config(config)
    revision = script.get_revision(head_of(kind, db_path))
    assert revision is not None and isinstance(revision.down_revision, str)
    return revision.down_revision


def tables(db_path: Path) -> set[str]:
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {name for (name,) in rows}


@pytest.mark.parametrize(
    "kind,name,table",
    [
        (DatabaseKind.LOCAL, "local.db", "ontology_entities"),
        (DatabaseKind.OPERATIONS, "operations.db", "pipeline_configurations"),
    ],
)
class TestFirstRun:
    def test_a_missing_database_is_created_at_head_without_a_backup(
        self, tmp_path: Path, kind: DatabaseKind, name: str, table: str
    ) -> None:
        db = tmp_path / name
        result = upgrade_to_head(kind, db)

        assert result.from_revision is None
        assert result.to_revision == head_of(kind, db)
        assert result.backup_path is None
        assert table in tables(db)
        assert _current_revision(f"sqlite:///{db}") == result.to_revision
        assert sorted(p.name for p in tmp_path.iterdir()) == [name]

    def test_a_database_already_at_head_is_left_alone(
        self, tmp_path: Path, kind: DatabaseKind, name: str, table: str
    ) -> None:
        db = tmp_path / name
        upgrade_to_head(kind, db)
        result = upgrade_to_head(kind, db)

        assert result.from_revision == result.to_revision
        assert result.backup_path is None
        assert sorted(p.name for p in tmp_path.iterdir()) == [name]


@pytest.mark.parametrize(
    "kind,name",
    [(DatabaseKind.LOCAL, "local.db"), (DatabaseKind.OPERATIONS, "operations.db")],
)
class TestUpgrade:
    def old_database(self, tmp_path: Path, kind: DatabaseKind, name: str) -> tuple[Path, str]:
        """A database one revision behind head."""
        db = tmp_path / name
        previous = revision_before_head(kind, db)
        command.upgrade(_alembic_config(kind, f"sqlite:///{db}"), previous)
        return db, previous

    def test_an_older_database_is_backed_up_then_upgraded(
        self, tmp_path: Path, kind: DatabaseKind, name: str
    ) -> None:
        db, previous = self.old_database(tmp_path, kind, name)

        result = upgrade_to_head(kind, db)

        assert result.from_revision == previous
        assert result.to_revision == head_of(kind, db)
        assert _current_revision(f"sqlite:///{db}") == result.to_revision
        assert result.backup_path == tmp_path / f"{name}.pre-{previous}.bak"
        assert _current_revision(f"sqlite:///{result.backup_path}") == previous

    def test_the_first_backup_survives_a_second_upgrade_attempt(
        self, tmp_path: Path, kind: DatabaseKind, name: str
    ) -> None:
        db, previous = self.old_database(tmp_path, kind, name)
        backup = tmp_path / f"{name}.pre-{previous}.bak"
        backup.write_bytes(b"the copy from the first attempt")

        result = upgrade_to_head(kind, db)

        assert result.backup_path == backup
        assert backup.read_bytes() == b"the copy from the first attempt"
        assert _current_revision(f"sqlite:///{db}") == result.to_revision
