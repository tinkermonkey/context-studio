"""
The server exports spans (#2264): a request to the real app makes a server span that reaches the
span exporter, and the SQLAlchemy instrumentor loads against the pinned SQLAlchemy.

The tracer provider is process-wide and can be set once, so the test that wires the real app
runs in a child process: it imports app.py with telemetry enabled, sets up telemetry as the
lifespan does, with the OTLP span exporter swapped for an in-memory one, and prints the spans.
"""

import json
import subprocess
import sys
from pathlib import Path

from fastapi import FastAPI
from opentelemetry.instrumentation.dependencies import get_dependency_conflicts
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from sqlalchemy import create_engine, text

from adapters.telemetry.instrumentors import instrument_fastapi, instrument_sqlalchemy

SERVER_ROOT = Path(__file__).resolve().parents[2]

# What app.py's lifespan does with telemetry, minus the databases and models it also starts.
# The app is imported first (as uvicorn does), so its instrumentation runs before the provider
# exists, as in the server. /mcp answers 503 while the MCP server is not running: a request
# the app handles, with no database behind it.
CHILD_SCRIPT = """
import json
from unittest import mock

from fastapi.testclient import TestClient
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

import app as server
from adapters.telemetry import setup_telemetry

exporter = InMemorySpanExporter()
with mock.patch("adapters.telemetry.provider_setup.create_span_exporter", return_value=exporter):
    telemetry = setup_telemetry(server.settings.telemetry)
response = TestClient(server.app, base_url="http://127.0.0.1:8000").get("/mcp")
if telemetry.provider:
    telemetry.provider.tracer_provider.force_flush()
print(json.dumps({
    "status": response.status_code,
    "spans": [
        {"name": span.name, "kind": span.kind.name, "service": span.resource.attributes["service.name"]}
        for span in exporter.get_finished_spans()
    ],
}))
"""


def run_child(tmp_path: Path, telemetry: dict) -> dict:
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps({"telemetry": telemetry}))
    result = subprocess.run(
        [sys.executable, "-c", CHILD_SCRIPT],
        cwd=SERVER_ROOT,
        env={"CONFIG_PATH": str(config_path), "PATH": ""},
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_a_request_to_the_app_makes_a_server_span_that_reaches_the_exporter(tmp_path: Path) -> None:
    outcome = run_child(
        tmp_path,
        {"enabled": True, "export_logs": False, "service_name": "context-studio-test"},
    )

    assert outcome["status"] == 503
    server_spans = [span for span in outcome["spans"] if span["kind"] == "SERVER"]
    assert [span["name"] for span in server_spans] == ["GET /mcp"]
    assert server_spans[0]["service"] == "context-studio-test"


def test_a_request_makes_no_span_when_telemetry_is_disabled(tmp_path: Path) -> None:
    outcome = run_child(tmp_path, {"enabled": False})

    assert outcome["status"] == 503
    assert outcome["spans"] == []


def test_the_fastapi_instrumentor_refuses_an_app_that_has_already_started() -> None:
    """Instrumenting from the lifespan is too late, and says so rather than doing nothing."""
    app = FastAPI()
    app.middleware_stack = app.build_middleware_stack()

    assert instrument_fastapi(app) is False


def test_the_fastapi_instrumentor_wraps_an_app_that_has_not_started() -> None:
    app = FastAPI()

    assert instrument_fastapi(app) is True


def test_the_sqlalchemy_instrumentor_accepts_the_pinned_sqlalchemy() -> None:
    conflict = get_dependency_conflicts(SQLAlchemyInstrumentor().instrumentation_dependencies())

    assert conflict is None


def test_the_sqlalchemy_instrumentor_loads_and_traces_queries() -> None:
    engine = create_engine("sqlite://")
    try:
        assert instrument_sqlalchemy(engine) is True
        with engine.connect() as connection:
            connection.execute(text("select 1"))
    finally:
        SQLAlchemyInstrumentor().uninstrument()
        engine.dispose()
