"""
Integration test for migration 187b7cbc97f7 (#2028): claims keep their history.
Claims written before it keep their notes (stored once, per note), their verdicts
(the first line of each one's history) and their keys, against a real file-based
SQLite database migrated with Alembic.
"""

import json
import sqlite3
from pathlib import Path

import pytest
from alembic.command import downgrade, upgrade
from alembic.config import Config

ALEMBIC_INI = str(Path(__file__).parent / "../../adapters/persistence/sqlite/alembic.ini")
REVISION = "187b7cbc97f7"
PREVIOUS_REVISION = "b05a67bc0616"
VERDICT = {
    "validity": "real_defect",
    "adjudicated_by": "dr-bench-gold",
    "adjudicated_at": "2026-11-09T12:00:00+00:00",
    "rationale": "Gold",
    "category": "naming",
    "severity": 2,
    "fix_scope": 1,
}


@pytest.fixture()
def old_database(tmp_path):
    db = str(tmp_path / "local.db")
    config = Config(ALEMBIC_INI)
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db}")
    upgrade(config, PREVIOUS_REVISION)
    with sqlite3.connect(db) as conn:
        for taxonomy in ("tax-1", "tax-2"):
            conn.execute(
                "INSERT INTO ontology_entities (id, node_type, title, external_references,"
                " lexical_senses, data_properties, created_at, last_modified, version, status,"
                " is_indexed) VALUES (?, 'taxonomy', ?, '[]', '[]', '[]', '2026-01-01',"
                " '2026-01-01', 1, 'draft', 0)",
                (taxonomy, taxonomy),
            )
        claims = [
            # Two claims of one note, each with its own copy of the text (one is missing)
            ("c1", "tax-1", "n1#1", "n1", "maintainer", None, None),
            ("c2", "tax-1", "n1#2", "n1", "maintainer", "The whole note", json.dumps(VERDICT)),
            ("c3", "tax-1", "n2#1", "n2", "reviewer", "Another note", None),
            # The same note ref in another taxonomy is another note
            ("c4", "tax-2", "n1#1", "n1", "reviewer", "Elsewhere", None),
        ]
        for n, (claim_id, taxonomy, key, ref, source, text, verdict) in enumerate(claims):
            conn.execute(
                "INSERT INTO claims (id, taxonomy_id, key, note_ref, note_source, note_text,"
                " text, affected_ids, unresolved_refs, verdict, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, '[]', '[]', ?, ?, ?)",
                (
                    claim_id,
                    taxonomy,
                    key,
                    ref,
                    source,
                    text,
                    f"Claim {key}",
                    verdict,
                    f"2026-11-0{n + 1} 10:00:00.000000",
                    "2026-11-09 10:00:00.000000",
                ),
            )
    return db, config


def rows(db, sql):
    with sqlite3.connect(db) as conn:
        return conn.execute(sql).fetchall()


def test_notes_move_to_one_row_each_and_claims_point_at_them(old_database):
    db, config = old_database

    upgrade(config, REVISION)

    notes = rows(db, "SELECT taxonomy_id, ref, source, text FROM claim_notes ORDER BY 1, 2")
    assert notes == [
        ("tax-1", "n1", "maintainer", "The whole note"),
        ("tax-1", "n2", "reviewer", "Another note"),
        ("tax-2", "n1", "reviewer", "Elsewhere"),
    ]
    got = rows(
        db,
        "SELECT claims.id, claim_notes.taxonomy_id, claim_notes.ref FROM claims"
        " JOIN claim_notes ON claim_notes.id = claims.note_id ORDER BY claims.id",
    )
    assert got == [
        ("c1", "tax-1", "n1"),
        ("c2", "tax-1", "n1"),
        ("c3", "tax-1", "n2"),
        ("c4", "tax-2", "n1"),
    ]
    columns = {r[1] for r in rows(db, "PRAGMA table_info(claims)")}
    assert {"note_id", "superseded_at", "superseded_by"} <= columns
    assert not columns & {"note_ref", "note_source", "note_text"}


def test_a_verdict_a_claim_holds_becomes_the_first_line_of_its_history(old_database):
    db, config = old_database

    upgrade(config, REVISION)

    history = rows(
        db,
        "SELECT claim_id, validity, adjudicated_by, rationale, category, severity, fix_scope,"
        " adjudicated_at FROM claim_verdicts",
    )
    assert history == [
        (
            "c2",
            "real_defect",
            "dr-bench-gold",
            "Gold",
            "naming",
            2,
            1,
            "2026-11-09 12:00:00.000",
        )
    ]
    assert json.loads(rows(db, "SELECT verdict FROM claims WHERE id = 'c2'")[0][0]) == VERDICT


def test_a_key_is_unique_among_current_claims_only(old_database):
    db, config = old_database
    upgrade(config, REVISION)

    with sqlite3.connect(db) as conn:
        columns = "id, taxonomy_id, key, note_id, text, affected_ids, unresolved_refs"
        note = conn.execute("SELECT note_id FROM claims WHERE id = 'c1'").fetchone()[0]
        insert = (
            f"INSERT INTO claims ({columns}, superseded_at, created_at, updated_at)"
            " VALUES (?, 'tax-1', 'n1#1', ?, 'Reworded', '[]', '[]', ?, '2026-12-01', '2026-12-01')"
        )
        with pytest.raises(sqlite3.IntegrityError):  # a second current claim: refused
            conn.execute(insert, ("c5", note, None))
        conn.execute("UPDATE claims SET superseded_at = '2026-12-01' WHERE id = 'c1'")
        conn.execute(insert, ("c5", note, None))  # c1 is superseded now
        conn.commit()


def test_downgrade_gives_each_claim_its_note_back(old_database):
    db, config = old_database
    upgrade(config, REVISION)

    downgrade(config, PREVIOUS_REVISION)

    got = rows(db, "SELECT id, note_ref, note_source, note_text FROM claims ORDER BY id")
    assert got == [
        ("c1", "n1", "maintainer", "The whole note"),
        ("c2", "n1", "maintainer", "The whole note"),
        ("c3", "n2", "reviewer", "Another note"),
        ("c4", "n1", "reviewer", "Elsewhere"),
    ]
    tables = {r[0] for r in rows(db, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert not tables & {"claim_notes", "claim_verdicts"}
