"""
The runs on a source are found by an index (#1573): `GET /api/sources` asks for
the runs of every source it lists, which scanned every run before.
"""

from sqlalchemy import event

from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.connection import (
    create_local_db_engine,
    create_session_factory,
)
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from domain.pipelines.entities import PipelineType


def test_listing_a_sources_runs_uses_the_source_id_index(tmp_path):
    engine = create_local_db_engine(f"sqlite:///{tmp_path / 'local.db'}")
    Base.metadata.create_all(engine)
    runs = PipelineRepository(create_session_factory(engine))
    batches = BatchRepository(create_session_factory(engine))
    for source in ("src-a", "src-b"):
        run = runs.create(
            batch_run_id=batches.create().id,
            pipeline_type=PipelineType.NO_OP,
            implementation_id="default",
            configuration_ref="c",
            configuration_slug="c",
            configuration_version=1,
            input_data={},
        )
        runs.update_summaries(run.id, input_summary={"source_id": source})

    statements: list[str] = []

    @event.listens_for(engine, "before_cursor_execute")
    def capture(conn, cursor, statement, parameters, context, executemany):
        if "pipeline_runs" in statement and statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)
            captured_parameters.append(parameters)

    captured_parameters: list = []
    found = runs.list_source_runs(["src-a"])

    assert [run.source_id for run in found] == ["src-a"]
    with engine.connect() as connection:
        plan = connection.exec_driver_sql(
            "EXPLAIN QUERY PLAN " + statements[-1], captured_parameters[-1]
        ).fetchall()
    details = " ".join(str(row[-1]) for row in plan)
    assert "idx_pipeline_runs_source_id" in details, details
