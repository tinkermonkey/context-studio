"""
A request that hits a table the database lacks says the schema is behind (#1887).

The proposals routes map any unexpected error to "An unexpected error occurred";
with the database-error middleware the answer names the missing table and the
command that upgrades the database.
"""

import sqlite3
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.web.database_errors import add_database_error_handlers
from adapters.web.proposals_routes import router
from domain.ontology.services import OntologyService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService


def proposals_app(db_path: Path) -> FastAPI:
    """The proposals routes over a file database, wired with the middleware as app.py does."""
    engine = create_local_db_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    ontology_repo = SQLiteOntologyRepository(session_factory=session_factory)
    change_repo = SQLiteChangeRepository(session_factory=session_factory)
    ontology = OntologyService(ontology_repo, FakeEmbeddingService(), InProcessEventPublisher())
    app = FastAPI()
    add_database_error_handlers(app)
    app.include_router(router)
    app.state.proposal_service = ProposalService(
        SQLiteChangeProposalRepository(session_factory),
        ontology,
        ontology_repo,
        RevertService(change_repo=change_repo, ontology_repo=ontology_repo),
    )

    @app.get("/count-proposals")
    def count_proposals() -> int:
        """A sync route, as many are: its database work runs on the thread pool."""
        try:
            with session_factory() as session:
                return int(
                    session.execute(text("SELECT count(*) FROM change_proposals")).scalar_one()
                )
        except Exception:
            raise HTTPException(status_code=500, detail="An unexpected error occurred")

    @app.get("/count-proposals-uncaught")
    def count_proposals_uncaught() -> int:
        """A route that lets the database error escape to the server."""
        with session_factory() as session:
            return int(session.execute(text("SELECT count(*) FROM change_proposals")).scalar_one())

    @app.get("/broken")
    def broken() -> None:
        raise HTTPException(status_code=500, detail="An unexpected error occurred")

    return app


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "local.db"


def test_a_missing_table_answers_with_the_cause_and_the_command(db_path: Path) -> None:
    client = TestClient(proposals_app(db_path), raise_server_exceptions=False)
    with sqlite3.connect(db_path) as connection:
        connection.execute("DROP TABLE change_proposals")

    response = client.get("/api/proposals")

    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "database schema is behind the code" in detail
    assert "no such table: change_proposals" in detail
    assert "python scripts/run_migrations.py local upgrade head" in detail


def test_a_sync_route_on_the_thread_pool_is_explained_too(db_path: Path) -> None:
    client = TestClient(proposals_app(db_path), raise_server_exceptions=False)
    with sqlite3.connect(db_path) as connection:
        connection.execute("DROP TABLE change_proposals")

    response = client.get("/count-proposals")

    assert response.status_code == 500
    assert "no such table: change_proposals" in response.json()["detail"]


def test_an_uncaught_schema_error_is_explained_too(db_path: Path) -> None:
    client = TestClient(proposals_app(db_path), raise_server_exceptions=False)
    with sqlite3.connect(db_path) as connection:
        connection.execute("DROP TABLE change_proposals")

    response = client.get("/count-proposals-uncaught")

    assert response.status_code == 500
    assert "no such table: change_proposals" in response.json()["detail"]


def test_a_current_schema_answers_as_usual(db_path: Path) -> None:
    client = TestClient(proposals_app(db_path), raise_server_exceptions=False)

    response = client.get("/api/proposals")

    assert response.status_code == 200


def test_another_server_error_keeps_its_own_answer(db_path: Path) -> None:
    client = TestClient(proposals_app(db_path), raise_server_exceptions=False)

    response = client.get("/broken")

    assert response.status_code == 500
    assert response.json() == {"detail": "An unexpected error occurred"}
