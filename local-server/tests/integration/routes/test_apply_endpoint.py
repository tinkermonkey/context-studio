"""
Integration tests for POST /api/pipelines/runs/{run_id}/apply.

The route applies the runs a node's suggestions make (grounding and the two
refinements). An extraction run is not applied here: it makes a proposal, and
the route says so (#1763). Uses a real PipelineRepository (SQLite) and
FakeOntologyRepository.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import tempfile
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.web.pipelines_routes import router
from domain.ontology.entities import Class, ConceptScheme, Taxonomy
from domain.ontology.services import OntologyService
from domain.pipelines.bootstrap import register_pipelines
from domain.pipelines.entities import PipelineRunStatus, PipelineType
from domain.pipelines.exceptions import PipelineStorageError
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.pipelines.schema_node_connection_refinement.apply_service import (
    SchemaConnectionRefinementApplyService,
)
from domain.pipelines.schema_node_definition_refinement.apply_service import (
    SchemaDefinitionRefinementApplyService,
)
from domain.pipelines.schema_node_grounding.apply_service import (
    SchemaGroundingApplyService,
)
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_event_publisher import FakeEventPublisher
from tests.fakes.fake_ontology_repository import FakeOntologyRepository
from tests.utils.parent_rows import create_batch_row

TAXONOMY_ID = "tx-apply-test"
SCHEME_ID = "cs-apply-test"


@pytest.fixture()
def temp_db():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "local.db"
        engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(engine)
        SessionLocal = sessionmaker(bind=engine)
        yield SessionLocal


@pytest.fixture()
def pipeline_repo(temp_db):
    return PipelineRepository(session_factory=temp_db)


@pytest.fixture()
def batch_repo(temp_db):
    return BatchRepository(session_factory=temp_db)


@pytest.fixture()
def ontology_repo():
    r = FakeOntologyRepository()
    r.save_taxonomy(Taxonomy(id=TAXONOMY_ID, identifier="test_tax", title="Apply Test Taxonomy"))
    r.save_concept_scheme(
        ConceptScheme(
            id=SCHEME_ID,
            taxonomy_id=TAXONOMY_ID,
            identifier="test_scheme",
            title="Apply Test Scheme",
        )
    )
    return r


@pytest.fixture()
def ontology_service(ontology_repo):
    return OntologyService(
        repository=ontology_repo,
        embedding_service=FakeEmbeddingService(),
        event_publisher=FakeEventPublisher(),
    )


@pytest.fixture()
def client(pipeline_repo, batch_repo, ontology_repo, ontology_service):
    app = FastAPI()
    app.include_router(router)

    app.state.pipeline_run_repo = pipeline_repo
    app.state.batch_repo = batch_repo
    app.state.implementation_registry = MagicMock()
    app.state.config_registry = MagicMock()
    app.state.llm_router = MagicMock()
    app.state.ontology_repo = ontology_repo

    app.state.schema_grounding_apply_svc = SchemaGroundingApplyService(
        ontology_service, ontology_repo
    )
    app.state.schema_definition_apply_svc = SchemaDefinitionRefinementApplyService(
        ontology_service, ontology_repo
    )
    app.state.schema_connection_apply_svc = SchemaConnectionRefinementApplyService(
        ontology_service, ontology_repo
    )

    return TestClient(app)


def _create_and_complete_schema_run(pipeline_repo, candidates=None, connections=None):
    """Create a completed schema extraction run with the given output."""
    batch_id = str(uuid4())
    run = pipeline_repo.create(
        batch_run_id=create_batch_row(pipeline_repo._session_factory, batch_id),
        pipeline_type=PipelineType.SCHEMA_EXTRACTION,
        implementation_id="default",
        configuration_ref="extraction-default",
        configuration_slug="extraction-default",
        configuration_version=1,
    )
    run_id = run.id
    pipeline_repo.update_status(run_id, PipelineRunStatus.COMPLETED)
    pipeline_repo.update_summaries(
        run_id,
        output_summary={
            "candidates": candidates or [],
            "connections": connections or [],
        },
    )
    return run_id


def _create_and_complete_individual_run(pipeline_repo, triples=None):
    """Create a completed individual extraction run."""
    batch_id = str(uuid4())
    run = pipeline_repo.create(
        batch_run_id=create_batch_row(pipeline_repo._session_factory, batch_id),
        pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
        implementation_id="default",
        configuration_ref="extraction-default",
        configuration_slug="extraction-default",
        configuration_version=1,
        specific_data={"source_text_hash": "abc123"},
    )
    run_id = run.id
    pipeline_repo.update_status(run_id, PipelineRunStatus.COMPLETED)
    pipeline_repo.update_summaries(run_id, output_summary={"triples": triples or []})
    return run_id


# ---------------------------------------------------------------------------
# Extraction runs go through a proposal
# ---------------------------------------------------------------------------


class TestExtractionRunsAreNotAppliedFromTheRun:
    def test_a_schema_extraction_run_is_refused(self, client, pipeline_repo, ontology_repo):
        run_id = _create_and_complete_schema_run(
            pipeline_repo, candidates=[{"kind": "class", "label": "Brand New", "confidence": 0.9}]
        )

        response = client.post(f"/api/pipelines/runs/{run_id}/apply")

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert "proposal" in response.json()["detail"]

    def test_an_individual_extraction_run_is_refused(self, client, pipeline_repo):
        run_id = _create_and_complete_individual_run(pipeline_repo)

        response = client.post(
            f"/api/pipelines/runs/{run_id}/apply", json={"accepted_candidate_ids": ["triple-0"]}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert "proposal" in response.json()["detail"]


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


def _completed_grounding_run(pipeline_repo):
    batch_id = str(uuid4())
    run = pipeline_repo.create(
        batch_run_id=create_batch_row(pipeline_repo._session_factory, batch_id),
        pipeline_type=PipelineType.SCHEMA_NODE_GROUNDING,
        implementation_id="default",
        configuration_ref="grounding-default",
        configuration_slug="grounding-default",
        configuration_version=1,
    )
    pipeline_repo.update_status(run.id, PipelineRunStatus.COMPLETED)
    pipeline_repo.update_summaries(run.id, output_summary={"groundings": []})
    return run.id


class TestApplyEndpointErrors:
    def test_nonexistent_run_returns_404(self, client):
        response = client.post("/api/pipelines/runs/nonexistent-run-id/apply")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_non_completed_run_returns_422(self, client, pipeline_repo):
        batch_id = str(uuid4())
        run = pipeline_repo.create(
            batch_run_id=create_batch_row(pipeline_repo._session_factory, batch_id),
            pipeline_type=PipelineType.SCHEMA_NODE_GROUNDING,
            implementation_id="default",
            configuration_ref="grounding-default",
            configuration_slug="grounding-default",
            configuration_version=1,
        )
        # Do NOT complete the run — leave it in PENDING state

        response = client.post(f"/api/pipelines/runs/{run.id}/apply", params={"node_id": "n"})
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_grounding_missing_node_id_returns_400(self, client, pipeline_repo):
        run_id = _completed_grounding_run(pipeline_repo)

        response = client.post(f"/api/pipelines/runs/{run_id}/apply")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @pytest.mark.parametrize(
        "error,expected",
        [
            (PipelineStorageError("Database connection failed"), 500),
            (IntegrityError("Unique constraint", "", Exception()), 500),
            (OperationalError("Database unavailable", "", Exception()), 500),
            (KeyError("expected_field"), 400),
        ],
    )
    def test_apply_service_errors_map_to_http_status(self, client, pipeline_repo, error, expected):
        run_id = _completed_grounding_run(pipeline_repo)
        client.app.state.schema_grounding_apply_svc.apply = MagicMock(side_effect=error)

        response = client.post(f"/api/pipelines/runs/{run_id}/apply", params={"node_id": "n"})

        assert response.status_code == expected
        if expected == 400:
            assert "malformed" in response.json()["detail"].lower()


class TestApplyResponseStructure:
    def test_response_has_the_count_fields_of_a_node_apply(
        self, client, pipeline_repo, ontology_repo
    ):
        node = Class(
            id="cls-1",
            taxonomy_id=TAXONOMY_ID,
            concept_scheme_id=SCHEME_ID,
            identifier="node_class",
            title="C",
        )
        ontology_repo.save_class(node)
        run_id = _completed_grounding_run(pipeline_repo)

        response = client.post(f"/api/pipelines/runs/{run_id}/apply", params={"node_id": node.id})

        assert response.status_code == status.HTTP_200_OK
        body = response.json()

        assert {
            "run_id",
            "pipeline_type",
            "classes_updated",
            "properties_updated",
            "relationships_created",
            "relationships_removed",
            "external_references_created",
            "applied_candidate_ids",
            "skip_reasons",
        } <= set(body)
        assert not {"individuals_created", "merged_mentions"} & set(body)
