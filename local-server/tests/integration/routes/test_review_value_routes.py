"""
Integration tests for GET /api/review-value (#1616): people's decisions on
individual extraction proposals, aggregated by origin, over real SQLite.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base, ProposalDecisionRecord
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.web.review_value_routes import router as review_value_router
from domain.ontology.services import OntologyService
from domain.pipelines.review_value import ReviewValueService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.proposals import ProposalSource, RejectionReason
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder


class _Runs:
    """The runs' recorded llm_metadata by id."""

    def __init__(self) -> None:
        self.metadata: dict[str, dict] = {}

    def get(self, run_id: str):
        metadata = self.metadata.get(run_id)
        return None if metadata is None else SimpleNamespace(llm_metadata=metadata)


@pytest.fixture()
def client():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        session_factory = sessionmaker(bind=engine)
        repo = SQLiteOntologyRepository(session_factory=session_factory)
        change_repo = SQLiteChangeRepository(session_factory=session_factory)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, change_repo)
        ontology = OntologyService(repo, FakeEmbeddingService(), publisher)
        proposals = ProposalService(
            SQLiteChangeProposalRepository(session_factory),
            ontology,
            repo,
            RevertService(change_repo=change_repo, ontology_repo=repo),
        )
        runs = _Runs()
        app = FastAPI()
        app.include_router(review_value_router)
        app.state.review_value_service = ReviewValueService(proposals, runs)  # type: ignore[arg-type]
        app.state.proposals = proposals
        app.state.runs = runs
        app.state.ontology = ontology
        app.state.session_factory = session_factory
        yield TestClient(app)
        engine.dispose()


@pytest.fixture()
def house(client):
    ontology = client.app.state.ontology
    taxonomy = ontology.create_taxonomy(title="House")
    vocab = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Vocabulary")
    room = ontology.create_class(vocab.id, "Room")
    hall = ontology.create_class(vocab.id, "Hall", parent_class_id=room.id)
    return {"taxonomy": taxonomy.id, "room": room.id, "hall": hall.id}


def extraction(client, house, titles, implementation, run_id):
    drafts = [
        OperationDraft(
            n,
            T.CREATE,
            K.INDIVIDUAL,
            fields={"title": title, "class_ids": [house["room"]]},
            evidence=[{"source_id": "src", "page": 1, "start": n, "end": n + 3, "quote": "abc"}],
        )
        for n, title in enumerate(titles, start=1)
    ]
    return client.app.state.proposals.propose(
        house["taxonomy"],
        f"Extraction by {implementation}",
        drafts,
        ProposalSource.PIPELINE,
        client_metadata={
            "source_id": "src",
            "run_id": run_id,
            "pipeline": "individual_extraction",
            "origin": {
                "pipeline_type": "individual_extraction",
                "implementation_id": implementation,
                "configuration_ref": f"extraction-{implementation}",
                "configuration_version": 1,
                "digest": "0123456789ab",
                "model": "claude-opus-5-5",
            },
        },
    )


def test_aggregates_reviews_by_origin(client, house):
    proposals = client.app.state.proposals
    client.app.state.runs.metadata["r1"] = {"cost_usd": 0.8}
    single = extraction(client, house, ["Study", "Hall", "The house"], "single_call", "r1")
    study, hall, generic = single.operations
    proposals.apply(single.id, [study.id], review_ms={study.id: 30_000})
    proposals.apply(
        single.id,
        [hall.id],
        edits={hall.id: {"title": "Hall", "class_ids": [house["hall"]]}},
        review_ms={hall.id: 60_000},
    )
    proposals.reject(
        single.id,
        [generic.id],
        reason_code=RejectionReason.TOO_GENERIC,
        review_ms={generic.id: 30_000},
    )
    other = extraction(client, house, ["Larder"], "find_then_type", "r2")
    proposals.reject(other.id, [other.operations[0].id], reason_code=RejectionReason.NOT_IN_TEXT)

    response = client.get("/api/review-value")

    assert response.status_code == 200
    body = response.json()
    assert body["days"] is None and body["decided_from"] is None
    assert [r["origin"]["implementation_id"] for r in body["rows"]] == [
        "find_then_type",
        "single_call",
    ]
    figures = body["rows"][1]["figures"]
    assert (figures["reviews"], figures["kept"], figures["class_changed"]) == (1, 1, 1)
    assert figures["rejected"] == 1
    assert figures["kept_share"] == pytest.approx(1 / 3)
    # Two minutes over two kept elements
    assert figures["minutes_per_kept_element"] == pytest.approx(1.0)
    assert figures["cost_per_review_usd"] == pytest.approx(0.8)
    assert figures["reasons"] == [{"reason_code": "too_generic", "count": 1}]
    assert body["rows"][1]["origin"]["model"] == "claude-opus-5-5"
    total = body["total"]
    assert (total["reviews"], total["proposed"], total["costed_runs"]) == (2, 4, 1)
    assert {r["reason_code"] for r in total["reasons"]} == {"too_generic", "not_in_text"}


def test_decisions_recorded_before_origins_count_under_their_proposals(client, house):
    proposals = client.app.state.proposals
    single = extraction(client, house, ["Study"], "single_call", "r1")
    proposals.apply(single.id, [single.operations[0].id])
    # Decisions taken before decisions copied their proposal's origin
    with client.app.state.session_factory() as session:
        session.execute(update(ProposalDecisionRecord).values(origin=None))
        session.commit()

    body = client.get("/api/review-value").json()

    assert [r["origin"]["implementation_id"] for r in body["rows"]] == ["single_call"]
    assert body["total"]["kept"] == 1


def test_a_period_counts_only_its_decisions(client, house):
    proposals = client.app.state.proposals
    single = extraction(client, house, ["Study"], "single_call", "r1")
    proposals.apply(single.id, [single.operations[0].id])

    body = client.get("/api/review-value", params={"days": 30}).json()

    assert body["days"] == 30
    assert body["decided_from"] is not None
    assert body["total"]["kept"] == 1


def test_no_reviews_is_an_empty_report(client):
    body = client.get("/api/review-value").json()

    assert body["rows"] == []
    assert body["total"]["reviews"] == 0
    assert body["total"]["kept_share"] is None
    assert body["total"]["minutes_per_kept_element"] is None


@pytest.mark.parametrize("days", [0, -1, 100_000])
def test_a_period_out_of_range_is_422(client, days):
    assert client.get("/api/review-value", params={"days": days}).status_code == 422
