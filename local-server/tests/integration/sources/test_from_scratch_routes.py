"""
POST /api/sources/{source_id}/from-scratch (#1974) over real SQLite: a
from-scratch review of a source starts empty, and review value reads what its
reviewer adds as the baseline row.
"""

from dataclasses import replace
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.source_repo import SQLiteSourceRepository
from adapters.web.review_value_routes import router as review_value_router
from adapters.web.sources_routes import router as sources_router
from domain.extraction.sources import Source, SourceStatus
from domain.ontology.services import OntologyService
from domain.pipelines.from_scratch import FromScratchReviewService
from domain.pipelines.review_value import ReviewValueService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder

TEXT = "The Study faces the hall. A Pantry sits off the Den."


class _NoRuns:
    def get(self, run_id: str):
        return None


@pytest.fixture()
def app(tmp_path):
    engine = create_local_db_engine(f"sqlite:///{tmp_path / 'local.db'}")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    repo = SQLiteOntologyRepository(session_factory=session_factory)
    change_repo = SQLiteChangeRepository(session_factory=session_factory)
    publisher = InProcessEventPublisher()
    wire_change_recorder(publisher, change_repo)
    ontology = OntologyService(repo, FakeEmbeddingService(), publisher)
    sources = SQLiteSourceRepository(session_factory)
    proposals = ProposalService(
        SQLiteChangeProposalRepository(session_factory),
        ontology,
        repo,
        RevertService(change_repo=change_repo, ontology_repo=repo),
        source_repo=sources,
    )
    app = FastAPI()
    app.include_router(sources_router)
    app.include_router(review_value_router)
    app.state.proposal_service = proposals
    app.state.from_scratch_review_service = FromScratchReviewService(sources, repo, proposals)
    app.state.review_value_service = ReviewValueService(proposals, _NoRuns())  # type: ignore[arg-type]

    taxonomy = ontology.create_taxonomy(title="House")
    vocab = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Vocabulary")
    room = ontology.create_class(vocab.id, "Room")
    dataset = ontology.create_dataset(taxonomy.id, "notes", "Notes")
    source = sources.save(
        Source(
            taxonomy_id=taxonomy.id,
            dataset_id=dataset.id,
            kind="text",
            title="Floor plan notes",
            text=TEXT,
            chars=len(TEXT),
            pages=1,
            page_starts=[0],
        )
    )
    app.state.house = SimpleNamespace(
        source=source, dataset=dataset, room=room.id, sources=sources, ontology=ontology
    )
    yield app
    engine.dispose()


@pytest.fixture()
def client(app):
    return TestClient(app)


def start(client, source_id, dataset):
    return client.post(f"/api/sources/{source_id}/from-scratch", json={"dataset": dataset})


def test_it_starts_an_empty_review_of_the_source(client, app):
    house = app.state.house

    response = start(client, house.source.id, house.dataset.identifier)

    assert response.status_code == 200, response.text
    review = response.json()
    assert review["operations"] == []
    assert review["status"] == "open"
    assert review["source"] == "pipeline"
    assert review["dataset_id"] == house.dataset.id
    assert review["origin"]["implementation_id"] == "from_scratch"
    assert review["client_metadata"]["source_id"] == house.source.id


def test_starting_again_resumes_the_open_review(client, app):
    house = app.state.house

    first = start(client, house.source.id, house.dataset.id).json()

    assert start(client, house.source.id, house.dataset.id).json()["id"] == first["id"]


def test_starting_again_after_adding_resumes_the_same_review(client, app):
    house = app.state.house
    first = start(client, house.source.id, house.dataset.id).json()
    begin = TEXT.index("Study")
    app.state.proposal_service.add_individual(
        first["id"],
        "Study",
        [house.room],
        {"source_id": house.source.id, "start": begin, "end": begin + 5, "quote": "Study"},
    )

    again = start(client, house.source.id, house.dataset.id).json()

    assert again["id"] == first["id"]
    assert len(again["operations"]) == 1


def test_an_unknown_source_or_dataset_is_not_found(client, app):
    house = app.state.house

    assert start(client, "missing", house.dataset.id).status_code == 404
    assert start(client, house.source.id, "missing").status_code == 404


def test_a_source_not_ready_is_a_conflict(client, app):
    house = app.state.house
    house.sources.save(replace(house.source, status=SourceStatus.FETCHING))

    assert start(client, house.source.id, house.dataset.id).status_code == 409


def test_a_blank_dataset_is_refused(client, app):
    assert start(client, app.state.house.source.id, "").status_code == 422


def test_review_value_shows_what_was_added_as_the_baseline_row(client, app):
    house = app.state.house
    review = start(client, house.source.id, house.dataset.id).json()
    begin = TEXT.index("Pantry")
    app.state.proposal_service.add_individual(
        review["id"],
        "Pantry",
        [house.room],
        {"source_id": house.source.id, "start": begin, "end": begin + 6, "quote": "Pantry"},
        review_ms=90_000,
    )

    report = client.get("/api/review-value").json()

    [row] = report["rows"]
    assert row["baseline"] is True
    assert row["origin"]["implementation_id"] == "from_scratch"
    assert row["figures"]["added"] == 1
    assert row["figures"]["minutes_per_kept_element"] == 1.5
    assert report["total"]["reviews"] == 0
