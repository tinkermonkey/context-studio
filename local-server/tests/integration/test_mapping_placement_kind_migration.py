"""
Integration tests for migration 9d2c41b7a5e3 (mapping rules may be placements, #2018).

Against a real SQLite file migrated with Alembic:
- before the revision a placement rule fails the kind CHECK
- the upgrade keeps the rules and their references and accepts a placement rule
- the kind CHECK still refuses an unknown kind
- the downgrade refuses to run while a placement rule is stored, and works once it is gone
"""

import os
import sqlite3
import sys

import pytest
from alembic.command import downgrade, upgrade
from alembic.config import Config

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

ALEMBIC_INI = os.path.join(
    os.path.dirname(__file__), "../../adapters/persistence/sqlite/alembic.ini"
)
REVISION = "9d2c41b7a5e3"
PREVIOUS_REVISION = "6eea03ea0e88"


def _config(db_path: str) -> Config:
    config = Config(ALEMBIC_INI)
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    return config


def _insert_mapping(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT INTO mappings (id, source_taxonomy_id, target_taxonomy_id, identifier, title,"
        " settings, created_at, last_modified) VALUES ('m1', 's', 't', 'm', 'M', '{}',"
        " '2026-12-21', '2026-12-21')"
    )


def _insert_rule(conn: sqlite3.Connection, rule_id: str, kind: str) -> None:
    conn.execute(
        "INSERT INTO mapping_rules (id, mapping_id, kind, position, params, created_at,"
        " last_modified) VALUES (?, 'm1', ?, 0, '{}', '2026-12-21', '2026-12-21')",
        (rule_id, kind),
    )


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "local.db")


def test_placement_is_refused_before_the_revision(db_path):
    upgrade(_config(db_path), PREVIOUS_REVISION)
    with sqlite3.connect(db_path) as conn:
        _insert_mapping(conn)
        with pytest.raises(sqlite3.IntegrityError, match="check_mapping_rule_kind"):
            _insert_rule(conn, "r1", "placement")


def test_upgrade_keeps_rules_and_references_and_accepts_placement(db_path):
    upgrade(_config(db_path), PREVIOUS_REVISION)
    with sqlite3.connect(db_path) as conn:
        _insert_mapping(conn)
        _insert_rule(conn, "r1", "containment")
        conn.execute(
            "INSERT INTO mapping_rule_refs (mapping_id, rule_id, side, entity_kind, entity_id,"
            " role) VALUES ('m1', 'r1', 'source', 'property', 'p', 'relationship_type')"
        )

    upgrade(_config(db_path), REVISION)

    with sqlite3.connect(db_path) as conn:
        _insert_rule(conn, "r2", "placement")
        assert conn.execute("SELECT id, kind FROM mapping_rules ORDER BY id").fetchall() == [
            ("r1", "containment"),
            ("r2", "placement"),
        ]
        assert conn.execute("SELECT rule_id FROM mapping_rule_refs").fetchall() == [("r1",)]
        with pytest.raises(sqlite3.IntegrityError, match="check_mapping_rule_kind"):
            _insert_rule(conn, "r3", "teleport")


def test_downgrade_refuses_while_a_placement_rule_is_stored(db_path):
    upgrade(_config(db_path), REVISION)
    with sqlite3.connect(db_path) as conn:
        _insert_mapping(conn)
        _insert_rule(conn, "r1", "placement")

    with pytest.raises(RuntimeError, match="placement rule"):
        downgrade(_config(db_path), PREVIOUS_REVISION)

    with sqlite3.connect(db_path) as conn:
        conn.execute("DELETE FROM mapping_rules WHERE kind = 'placement'")
        _insert_rule(conn, "r2", "fold")
    downgrade(_config(db_path), PREVIOUS_REVISION)

    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT id FROM mapping_rules").fetchall() == [("r2",)]
        with pytest.raises(sqlite3.IntegrityError, match="check_mapping_rule_kind"):
            _insert_rule(conn, "r3", "placement")
