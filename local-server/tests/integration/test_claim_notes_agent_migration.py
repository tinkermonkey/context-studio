"""
Integration test for migration 9a823d633fc7 (#2024): claim notes name their agent.
Notes written before it keep their source and text, with no agent; the column is
there after the upgrade and gone after the downgrade, against a real file-based
SQLite database migrated with Alembic.
"""

import sqlite3
from pathlib import Path

import pytest
from alembic.command import downgrade, upgrade
from alembic.config import Config

ALEMBIC_INI = str(Path(__file__).parent / "../../adapters/persistence/sqlite/alembic.ini")
REVISION = "9a823d633fc7"
PREVIOUS_REVISION = "187b7cbc97f7"


@pytest.fixture()
def old_database(tmp_path):
    db = str(tmp_path / "local.db")
    config = Config(ALEMBIC_INI)
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db}")
    upgrade(config, PREVIOUS_REVISION)
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO ontology_entities (id, node_type, title, external_references,"
            " lexical_senses, data_properties, created_at, last_modified, version, status,"
            " is_indexed) VALUES ('tax-1', 'taxonomy', 'tax-1', '[]', '[]', '[]', '2026-01-01',"
            " '2026-01-01', 1, 'draft', 0)"
        )
        conn.execute(
            "INSERT INTO claim_notes (id, taxonomy_id, ref, source, text, created_at, updated_at)"
            " VALUES ('note-1', 'tax-1', 'n1', 'reviewer', 'The note', '2026-01-01', '2026-01-01')"
        )
    return db, config


def columns(db):
    with sqlite3.connect(db) as conn:
        return {row[1] for row in conn.execute("PRAGMA table_info(claim_notes)")}


def test_existing_notes_keep_their_source_and_text_with_no_agent(old_database):
    db, config = old_database
    assert "agent" not in columns(db)

    upgrade(config, REVISION)

    assert "agent" in columns(db)
    with sqlite3.connect(db) as conn:
        row = conn.execute("SELECT source, text, agent FROM claim_notes").fetchone()
        assert row == ("reviewer", "The note", None)
        # An agent's note can now be stored with its agent
        conn.execute(
            "INSERT INTO claim_notes (id, taxonomy_id, ref, source, agent, created_at,"
            " updated_at) VALUES ('note-2', 'tax-1', 'opinion:o-1', 'agent', 'Newcomer v2',"
            " '2026-01-01', '2026-01-01')"
        )


def test_the_downgrade_drops_the_column_and_keeps_the_notes(old_database):
    db, config = old_database
    upgrade(config, REVISION)

    downgrade(config, PREVIOUS_REVISION)

    assert "agent" not in columns(db)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT ref, source FROM claim_notes").fetchall() == [
            ("n1", "reviewer")
        ]
