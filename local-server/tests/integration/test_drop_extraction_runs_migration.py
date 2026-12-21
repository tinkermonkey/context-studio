"""
Integration test for the migration that drops ``extraction_runs`` (#2200).

Nothing has written an ``extraction_runs`` row since the two-pass extraction was
removed (#2182), but a database that has one must still migrate: the table goes,
with its ``batch_runs`` row (which no ORM class would load), and the change
events that named the run keep their place with no run.
"""

import os
import tempfile

from alembic.command import downgrade, upgrade
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

PREVIOUS_REVISION = "9d2c41b7a5e3"
DROP_REVISION = "2a95e5a4e363"
RUN_ID = "extraction-run-1"
KEPT_RUN_ID = "import-run-1"


def _alembic_config(db_path: str) -> Config:
    config = Config(
        os.path.join(os.path.dirname(__file__), "../../adapters/persistence/sqlite/alembic.ini")
    )
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    return config


def _seed_extraction_run(engine) -> None:
    """A leftover extraction run, an import run and an event tagged with each."""
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO batch_runs (id, created_at, status, affected_entity_ids, run_type)"
                " VALUES (:id, '2026-01-01 00:00:00', :status, '[]', :run_type)"
            ),
            [
                {"id": RUN_ID, "status": "completed", "run_type": "extraction"},
                {"id": KEPT_RUN_ID, "status": "committed", "run_type": "import"},
            ],
        )
        conn.execute(
            text(
                "INSERT INTO extraction_runs (id, source_text_hash, pipeline_config_ref, model,"
                " temperature, tokens_used, duration_ms, triples_extracted, triples_committed)"
                " VALUES (:id, 'hash', 'extraction-single-call', 'test-model', 0.0, 0, 0, 0, 0)"
            ),
            {"id": RUN_ID},
        )
        conn.execute(
            text(
                "INSERT INTO change_events (id, entity_id, entity_type, operation, timestamp,"
                " new_state, batch_run_id) VALUES (:id, 'e', 'extraction_result', 'create',"
                " '2026-01-01 00:00:00', '{}', :run)"
            ),
            [
                {"id": "event-of-extraction", "run": RUN_ID},
                {"id": "event-of-import", "run": KEPT_RUN_ID},
            ],
        )


def test_upgrade_drops_the_table_and_the_runs_it_held_and_downgrade_restores_it():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        config = _alembic_config(db_path)
        upgrade(config, PREVIOUS_REVISION)
        engine = create_engine(f"sqlite:///{db_path}")
        _seed_extraction_run(engine)

        upgrade(config, DROP_REVISION)

        assert "extraction_runs" not in inspect(engine).get_table_names()
        with engine.connect() as conn:
            run_ids = {row[0] for row in conn.execute(text("SELECT id FROM batch_runs"))}
            event_runs = dict(
                conn.execute(text("SELECT id, batch_run_id FROM change_events")).fetchall()
            )
        assert run_ids == {KEPT_RUN_ID}
        assert event_runs == {"event-of-extraction": None, "event-of-import": KEPT_RUN_ID}

        downgrade(config, PREVIOUS_REVISION)

        assert "extraction_runs" in inspect(engine).get_table_names()
        engine.dispose()
