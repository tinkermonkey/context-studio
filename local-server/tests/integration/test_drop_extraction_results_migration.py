"""
Integration test for the migration that drops ``extraction_results`` (#2239).

Nothing has read or written the table since the four-layer extraction API was
removed (#2201), but a database that has rows must still migrate: the table goes
with them, and the downgrade brings back an empty table with its indexes.
"""

import os
import tempfile

from alembic.command import downgrade, upgrade
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

PREVIOUS_REVISION = "2a95e5a4e363"
DROP_REVISION = "d905eabca768"


def _alembic_config(db_path: str) -> Config:
    config = Config(
        os.path.join(os.path.dirname(__file__), "../../adapters/persistence/sqlite/alembic.ini")
    )
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    return config


def test_upgrade_drops_the_table_and_downgrade_recreates_it_empty():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        config = _alembic_config(db_path)
        upgrade(config, PREVIOUS_REVISION)
        engine = create_engine(f"sqlite:///{db_path}")
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO extraction_results (id, text) VALUES ('leftover-result', 'text')")
            )

        upgrade(config, DROP_REVISION)

        assert "extraction_results" not in inspect(engine).get_table_names()

        downgrade(config, PREVIOUS_REVISION)

        inspector = inspect(engine)
        assert "extraction_results" in inspector.get_table_names()
        assert {index["name"] for index in inspector.get_indexes("extraction_results")} == {
            "idx_created_at",
            "ix_extraction_results_created_at",
        }
        with engine.connect() as conn:
            assert conn.execute(text("SELECT COUNT(*) FROM extraction_results")).scalar() == 0
        engine.dispose()


def test_the_drop_is_the_single_head():
    config = _alembic_config(":memory:")
    assert ScriptDirectory.from_config(config).get_heads() == [DROP_REVISION]
