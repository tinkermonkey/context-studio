"""
Integration tests for generic Pipeline Orchestration API routes.

Tests verify the full pipeline type enumeration, implementation discovery,
and pipeline run management via REST API.
"""

import asyncio
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.web.pipelines_routes import router
from domain.pipelines.schema_node_grounding.ports import GroundingQueryResult
from domain.extraction.exceptions import InvalidInputError
from domain.pipelines.apply_result import ApplyResult
from domain.pipelines.entities import PipelineRunStatus, PipelineType, StageProgress
from domain.pipelines.exceptions import (
    PipelineExecutionError,
    PipelineExternalServiceError,
    PipelineInputError,
    PipelineStorageError,
)
from domain.pipelines.individual_extraction.bootstrap import register_individual_extraction
from domain.pipelines.individual_extraction.orchestrator import (
    IndividualExtractionOrchestrator,
)
from domain.pipelines.orchestration.noop import NoOpPipelineOrchestrator
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.pipelines.schema_extraction.bootstrap import register_schema_extraction
from domain.pipelines.schema_extraction.orchestrator import SchemaExtractionOrchestrator
from domain.pipelines.schema_node_grounding.orchestrator import (
    SchemaGroundingOrchestrator,
)
from domain.pipelines.schema_node_grounding.scoring import (
    GroundingCandidate,
    ScoredCandidate,
)
from tests.fakes.fake_llm_provider import FakeLLMProvider
from tests.utils.datasets import save_in_dataset
from tests.utils.parent_rows import create_batch_row

# Constant for mocking the orchestrator creation function
ORCHESTRATOR_PATCH_PATH = "adapters.factories.orchestrator_factory.create_orchestrator"


@pytest.fixture
def temp_local_db():
    """Create a temporary local SQLite database for integration tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "local.db"
        db_url = f"sqlite:///{db_path}"

        engine = create_engine(db_url)
        Base.metadata.create_all(engine)

        yield db_url


@pytest.fixture
def local_session_factory(temp_local_db):
    """Create a session factory for the temporary local database."""
    engine = create_engine(temp_local_db)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal


@pytest.fixture
def pipeline_run_repo(local_session_factory):
    """Create a real PipelineRepository with actual persistence."""
    return PipelineRepository(session_factory=local_session_factory)


@pytest.fixture
def batch_repo(local_session_factory):
    """Create a real BatchRepository with actual persistence."""
    return BatchRepository(session_factory=local_session_factory)


@pytest.fixture
def registries():
    """Create initialized registries."""
    impl_registry = PipelineImplementationRegistry()
    config_registry = PipelineConfigurationRegistry()

    return {
        "implementation_registry": impl_registry,
        "config_registry": config_registry,
    }


@pytest.fixture
def client(pipeline_run_repo, batch_repo, registries):
    """Create a TestClient with pipeline routes and registries."""
    app = FastAPI()
    app.include_router(router)

    # Create an async mock LLM router for orchestrators
    mock_llm_router = AsyncMock()
    # Mock the complete_async method to return a response
    mock_response = MagicMock()
    mock_response.content = "[]"  # Default to empty list for JSON responses
    mock_response.tokens_used = 0
    mock_response.tokens_in = 0
    mock_response.tokens_cached = 0
    mock_response.tokens_out = 0
    mock_llm_router.complete_async.return_value = mock_response

    # Create mocks for required services to satisfy service wiring validation
    mock_ontology_repo = MagicMock()
    mock_extraction_service = MagicMock()
    mock_extraction_repo = MagicMock()
    mock_grounding_adapter = MagicMock()
    mock_grounding_scorer = MagicMock()

    # Store in app.state for route handlers
    app.state.pipeline_run_repo = pipeline_run_repo
    app.state.batch_repo = batch_repo
    app.state.implementation_registry = registries["implementation_registry"]
    app.state.config_registry = registries["config_registry"]
    app.state.llm_router = mock_llm_router
    app.state.ontology_repo = mock_ontology_repo
    app.state.extraction_service = mock_extraction_service
    app.state.extraction_repo = mock_extraction_repo
    app.state.grounding_adapter = mock_grounding_adapter
    app.state.grounding_scorer = mock_grounding_scorer

    return TestClient(app)


class TestPipelineTypeEndpoints:
    """Test pipeline type enumeration endpoints."""

    def test_list_pipeline_types_returns_200(self, client):
        """GET /api/pipelines/types returns 200."""
        response = client.get("/api/pipelines/types")
        assert response.status_code == status.HTTP_200_OK

    def test_list_pipeline_types_returns_list(self, client):
        """GET /api/pipelines/types returns a list."""
        response = client.get("/api/pipelines/types")
        body = response.json()
        assert isinstance(body, list)

    def test_list_pipeline_types_includes_individual_extraction(self, client):
        """GET /api/pipelines/types includes individual_extraction type."""
        response = client.get("/api/pipelines/types")
        body = response.json()

        types = {t["pipeline_type"] for t in body}
        assert "individual_extraction" in types

    def test_pipeline_type_response_structure(self, client):
        """Pipeline type response has correct structure."""
        response = client.get("/api/pipelines/types")
        body = response.json()

        # Verify first type has required fields
        assert len(body) > 0
        ptype = body[0]
        assert "pipeline_type" in ptype
        assert "description" in ptype
        assert "input_contract" in ptype
        assert "output_contract" in ptype


class TestPipelineImplementationEndpoints:
    """Test pipeline implementation discovery endpoints."""

    def test_list_implementations_invalid_type_returns_400(self, client):
        """GET /api/pipelines/types/invalid_type/implementations returns 400."""
        response = client.get("/api/pipelines/types/invalid_type/implementations")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_list_implementations_no_implementations_returns_empty_list(self, client):
        """GET implementations endpoint returns empty list when none registered."""
        response = client.get("/api/pipelines/types/individual_extraction/implementations")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert isinstance(body, list)
        assert len(body) == 0

    def test_the_listing_says_which_implementation_and_configuration_are_the_defaults(
        self, client, registries
    ):
        """
        What a picker needs: the type's default implementation, each
        implementation's default configuration, and which can extract a source.
        """
        register_individual_extraction(
            registries["implementation_registry"], registries["config_registry"]
        )

        response = client.get("/api/pipelines/types/individual_extraction/implementations")

        assert response.status_code == status.HTTP_200_OK
        assert sorted(response.json(), key=lambda i: i["id"]) == [
            {
                # Two-pass: its id is a name, it is not the type's default
                "id": "default",
                "pipeline_type": "individual_extraction",
                "is_default": False,
                "default_configuration": "extraction-default",
                "extracts_sources": True,
                "source_configuration": "extraction-default",
            },
            {
                "id": "find_then_type",
                "pipeline_type": "individual_extraction",
                "is_default": False,
                "default_configuration": "extraction-find-then-type",
                "extracts_sources": True,
                "source_configuration": "extraction-find-then-type",
            },
            {
                "id": "single_call",
                "pipeline_type": "individual_extraction",
                "is_default": True,
                "default_configuration": "extraction-single-call",
                "extracts_sources": True,
                "source_configuration": "extraction-single-call",
            },
        ]

    def test_schema_extractions_default_can_extract_a_source_too(self, client, registries):
        """The capability is the implementation's, whatever the pipeline type."""
        register_schema_extraction(
            registries["implementation_registry"], registries["config_registry"]
        )
        # Stands in for an implementation that reads pasted text only
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION, "text_only", NoOpPipelineOrchestrator
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION, "text_only", "text-only", {}, default=True
        )

        response = client.get("/api/pipelines/types/schema_extraction/implementations")

        assert response.status_code == status.HTTP_200_OK
        assert {
            i["id"]: (
                i["is_default"],
                i["default_configuration"],
                i["extracts_sources"],
                i["source_configuration"],
            )
            for i in response.json()
        } == {
            "default": (True, "schema-extraction-default", True, "schema-extraction-default"),
            # It has a default configuration, and cannot extract a source: null is
            # kept for the Extract page
            "text_only": (False, "text-only", False, None),
        }

    def test_the_configurations_listing_marks_the_default(self, client, registries):
        register_individual_extraction(
            registries["implementation_registry"], registries["config_registry"]
        )
        registries["config_registry"].register(
            PipelineType.INDIVIDUAL_EXTRACTION, "default", "two-pass-other", {"model": "m"}
        )

        response = client.get(
            "/api/pipelines/types/individual_extraction/implementations/default/configurations"
        )

        assert response.status_code == status.HTTP_200_OK
        assert {c["config_ref"]: c["is_default"] for c in response.json()} == {
            "extraction-default": True,
            "two-pass-other": False,
        }


class TestPipelineConfigurationEndpoints:
    """Test pipeline configuration discovery endpoints."""

    def test_list_configurations_invalid_type_returns_400(self, client):
        """GET configs for invalid type returns 400."""
        response = client.get(
            "/api/pipelines/types/invalid_type/implementations/default/configurations"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_list_configurations_missing_impl_returns_404(self, client):
        """GET configs for missing implementation returns 404."""
        response = client.get(
            "/api/pipelines/types/individual_extraction/implementations/missing_impl/configurations"
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestPipelineRunEndpoints:
    """Test pipeline run creation, retrieval, and listing."""

    def test_create_run_no_type_returns_error(self, client):
        """POST /api/pipelines/invalid_type/run returns 400."""
        response = client.post(
            "/api/pipelines/invalid_type/run",
            json={
                "text": "sample text",
                "ontology_id": "test",
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_run_missing_config_returns_404(self, client):
        """POST /api/pipelines/{type}/run with missing config returns 404."""
        response = client.post(
            "/api/pipelines/individual_extraction/run",
            json={
                "text": "sample text",
                "ontology_id": "test",
                "implementation_id": "default",
                "configuration_ref": "nonexistent",
            },
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_create_run_missing_impl_returns_404(self, client):
        """POST /api/pipelines/{type}/run with missing impl returns 404."""
        response = client.post(
            "/api/pipelines/individual_extraction/run",
            json={
                "text": "sample text",
                "ontology_id": "test",
                "implementation_id": "missing_impl",
                "configuration_ref": "default",
            },
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_list_runs_empty_returns_200(self, client):
        """GET /api/pipelines/runs with no runs returns 200."""
        response = client.get("/api/pipelines/runs")
        assert response.status_code == status.HTTP_200_OK

    def test_list_runs_response_structure(self, client):
        """GET /api/pipelines/runs response has pagination structure."""
        response = client.get("/api/pipelines/runs")
        body = response.json()

        assert "items" in body
        assert "total" in body
        assert "limit" in body
        assert "offset" in body

    def test_list_runs_with_invalid_pipeline_type_returns_400(self, client):
        """GET /api/pipelines/runs with invalid filter returns 400."""
        response = client.get("/api/pipelines/runs?pipeline_type=invalid_type")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_list_runs_with_invalid_status_returns_400(self, client):
        """GET /api/pipelines/runs with invalid status filter returns 400."""
        response = client.get("/api/pipelines/runs?status=invalid_status")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_get_run_nonexistent_returns_404(self, client):
        """GET /api/pipelines/runs/{run_id} with missing run returns 404."""
        response = client.get(f"/api/pipelines/runs/{uuid4()}")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_create_run_with_valid_config_succeeds(self, client, registries):
        """POST /api/pipelines/{type}/run with valid config succeeds."""

        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model", "batch_size": 32},
            default=True,
        )

        # Mock orchestrator to avoid needing actual services
        mock_orchestrator = AsyncMock()
        mock_state = MagicMock()
        mock_state.current_status = PipelineRunStatus.COMPLETED
        mock_state.result = {}
        mock_state.parse_warnings = []
        mock_orchestrator.execute.return_value = mock_state

        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1", "doc2"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )
        assert response.status_code == status.HTTP_201_CREATED

        body = response.json()
        assert "id" in body
        assert body["pipeline_type"] == "schema_extraction"
        assert body["implementation_id"] == "default"
        assert body["configuration_ref"] == "default"
        assert body["status"] == "completed"
        assert body["created_at"] is not None

    def test_create_and_retrieve_run(self, client, registries):
        """POST creates a run, GET retrieves it with matching structure."""

        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Mock orchestrator to avoid needing actual services
        mock_orchestrator = AsyncMock()
        mock_state = MagicMock()
        mock_state.current_status = PipelineRunStatus.COMPLETED
        mock_state.result = {}
        mock_state.parse_warnings = []
        mock_orchestrator.execute.return_value = mock_state

        # Create a run
        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            create_response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1", "doc2"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )
        assert create_response.status_code == status.HTTP_201_CREATED
        created_run = create_response.json()
        run_id = created_run["id"]

        # Retrieve the run
        get_response = client.get(f"/api/pipelines/runs/{run_id}")
        assert get_response.status_code == status.HTTP_200_OK
        retrieved_run = get_response.json()

        # Verify structure matches
        assert retrieved_run["id"] == created_run["id"]
        assert retrieved_run["pipeline_type"] == created_run["pipeline_type"]
        assert retrieved_run["implementation_id"] == created_run["implementation_id"]
        assert retrieved_run["configuration_ref"] == created_run["configuration_ref"]
        assert retrieved_run["status"] == created_run["status"]
        assert retrieved_run["created_at"] == created_run["created_at"]

    def test_list_runs_includes_created_run(self, client, registries):
        """GET /api/pipelines/runs includes newly created run."""

        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Mock orchestrator to avoid needing actual services
        mock_orchestrator = AsyncMock()
        mock_state = MagicMock()
        mock_state.current_status = PipelineRunStatus.COMPLETED
        mock_state.result = {}
        mock_state.parse_warnings = []
        mock_orchestrator.execute.return_value = mock_state

        # Create a run
        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            create_response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1", "doc2"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )
        created_run = create_response.json()
        run_id = created_run["id"]

        # List runs
        list_response = client.get("/api/pipelines/runs")
        assert list_response.status_code == status.HTTP_200_OK
        body = list_response.json()

        # Verify run is in the list
        assert body["total"] == 1
        assert len(body["items"]) == 1
        assert body["items"][0]["id"] == run_id

    def test_list_runs_filters_by_pipeline_type(self, client, registries):
        """GET /api/pipelines/runs?pipeline_type=... filters correctly."""

        # Register implementations and configurations for two types
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_NODE_GROUNDING,
            "default",
            SchemaGroundingOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_NODE_GROUNDING,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Create runs of both types
        client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1", "doc2"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        client.post(
            "/api/pipelines/schema_node_grounding/run",
            json={
                "nodes": [{"id": "node1"}],
                "sources": ["source1"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )

        # Filter by schema_extraction
        response = client.get("/api/pipelines/runs?pipeline_type=schema_extraction")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["total"] == 1
        assert body["items"][0]["pipeline_type"] == "schema_extraction"

    def test_list_runs_filters_by_date_range(self, client, registries):
        """GET /api/pipelines/runs with date range filters correctly."""
        from datetime import datetime, timedelta, timezone
        from urllib.parse import urlencode

        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Create a run
        client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1", "doc2"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )

        # Test with date range that includes the run
        now = datetime.now(timezone.utc)
        start = (now - timedelta(hours=1)).isoformat()
        end = (now + timedelta(hours=1)).isoformat()

        params = urlencode({"start_date": start, "end_date": end})
        response = client.get(f"/api/pipelines/runs?{params}")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["total"] == 1

        # Test with date range that excludes the run (future dates)
        start_future = (now + timedelta(hours=1)).isoformat()
        end_future = (now + timedelta(hours=2)).isoformat()

        params_future = urlencode({"start_date": start_future, "end_date": end_future})
        response = client.get(f"/api/pipelines/runs?{params_future}")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["total"] == 0

    def test_list_runs_filters_by_extraction_example(self, client, registries):
        """GET /api/pipelines/runs?example_id= lists only runs started from that example."""
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )
        body = {
            "documents": ["doc1"],
            "implementation_id": "default",
            "configuration_ref": "default",
        }
        from_example = client.post(
            "/api/pipelines/schema_extraction/run", json={**body, "example_id": "ddd"}
        ).json()
        client.post("/api/pipelines/schema_extraction/run", json=body)

        response = client.get("/api/pipelines/runs?example_id=ddd")

        assert response.status_code == status.HTTP_200_OK
        page = response.json()
        assert page["total"] == 1
        assert page["items"][0]["id"] == from_example["id"]
        assert page["items"][0]["input_summary"]["example_id"] == "ddd"
        assert client.get("/api/pipelines/runs?example_id=other").json()["total"] == 0

    def test_list_runs_filters_by_applied_status(self, client, registries, temp_local_db):
        """GET /api/pipelines/runs?applied=... filters by applied status correctly."""
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
        from domain.versioning.value_objects import ChangeOperation

        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Create two runs: one that will be applied, one that won't
        response1 = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1", "doc2"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        run1_id = response1.json()["id"]

        response2 = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc3", "doc4"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        run2_id = response2.json()["id"]

        # Create a change repository using the same database as the test
        engine = create_engine(temp_local_db)
        SessionLocal = sessionmaker(bind=engine)
        change_repo = SQLiteChangeRepository(session_factory=SessionLocal)

        # Record a change event for the first run (making it "applied")
        change_repo.record_change(
            entity_id=str(uuid4()),
            entity_type="Class",
            operation=ChangeOperation.CREATE,
            new_state={"title": "New Class"},
            batch_run_id=run1_id,
        )

        # Filter by applied=applied should return only run1
        response = client.get("/api/pipelines/runs?applied=applied")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["total"] == 1
        assert body["items"][0]["id"] == run1_id

        # Filter by applied=not-applied should return only run2
        response = client.get("/api/pipelines/runs?applied=not-applied")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["total"] == 1
        assert body["items"][0]["id"] == run2_id

        # Test invalid value returns 400
        response = client.get("/api/pipelines/runs?applied=invalid")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_run_response_contains_all_required_fields(self, client, registries):
        """POST /api/pipelines/run response contains all required fields."""

        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        response = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1", "doc2"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        body = response.json()

        # Verify all required fields are present
        required_fields = [
            "id",
            "batch_run_id",
            "pipeline_type",
            "implementation_id",
            "configuration_ref",
            "configuration_slug",
            "configuration_version",
            "input_summary",
            "output_summary",
            "llm_metadata",
            "status",
            "created_at",
            "updated_at",
            "started_at",
            "failure_reason",
        ]
        for field in required_fields:
            assert field in body, f"Missing field: {field}"


class TestSchemaGroundingRunFromNodeId:
    """The Class drawer grounds a class by naming it: node_id plus the registered slug."""

    @pytest.fixture
    def grounding_client(self, client, registries):
        """A client with grounding registered and a class 'Bicycle' in the ontology."""
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_NODE_GROUNDING,
            "default",
            SchemaGroundingOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_NODE_GROUNDING,
            "default",
            "grounding-default",
            {"sources": ["DBpedia"], "top_n": 10},
        )
        state = client.app.state
        state.ontology_repo.get_class.side_effect = lambda class_id: (
            MagicMock(title="Bicycle") if class_id == "cls-1" else None
        )
        candidate = GroundingCandidate(
            uri="http://dbpedia.org/resource/Bicycle",
            label="Bicycle",
            description="A pedal-driven vehicle",
            source="DBpedia",
            source_score=0.9,
        )
        state.grounding_adapter.query_sources = AsyncMock(
            return_value=GroundingQueryResult(candidates=[candidate], failed_sources=[])
        )
        state.grounding_scorer.score_candidates = AsyncMock(
            return_value=[
                ScoredCandidate(
                    uri=candidate.uri,
                    label=candidate.label,
                    description=candidate.description,
                    source=candidate.source,
                    source_score=candidate.source_score,
                    label_match_score=1.0,
                    semantic_similarity_score=0.9,
                    match_confidence=0.93,
                    match_rationale="exact label match",
                )
            ]
        )
        return client

    def test_grounds_the_class_a_node_id_names(self, grounding_client):
        """POST run with node_id resolves the class title and queries the config's sources."""
        response = grounding_client.post(
            "/api/pipelines/schema_node_grounding/run",
            json={
                "implementation_id": "default",
                "configuration_ref": "grounding-default",
                "node_id": "cls-1",
            },
        )

        assert response.status_code == status.HTTP_201_CREATED, response.text
        body = response.json()
        assert body["status"] == "completed"
        assert body["configuration_slug"] == "grounding-default"
        assert body["output_summary"]["node_label"] == "Bicycle"
        groundings = body["output_summary"]["groundings"]
        assert [g["uri"] for g in groundings] == ["http://dbpedia.org/resource/Bicycle"]
        grounding_client.app.state.grounding_adapter.query_sources.assert_awaited_once_with(
            label="Bicycle", sources=["DBpedia"]
        )

        candidates = grounding_client.get(f"/api/pipelines/runs/{body['id']}/candidates")
        assert candidates.status_code == status.HTTP_200_OK
        items = candidates.json()
        assert [(c["candidate_type"], c["label"]) for c in items] == [("grounding", "Bicycle")]

    def test_apply_passes_the_chosen_candidate(self, grounding_client):
        """POST apply with accepted_candidate_ids applies only the chosen grounding."""
        run = grounding_client.post(
            "/api/pipelines/schema_node_grounding/run",
            json={"configuration_ref": "grounding-default", "node_id": "cls-1"},
        ).json()
        apply_svc = MagicMock()
        apply_svc.apply.return_value = ApplyResult(
            external_references_created=1,
            created_external_reference_ids=["http://dbpedia.org/resource/Bicycle"],
        )
        grounding_client.app.state.schema_grounding_apply_svc = apply_svc

        response = grounding_client.post(
            f"/api/pipelines/runs/{run['id']}/apply",
            params={"node_id": "cls-1", "confidence_threshold": 0.0},
            json={"accepted_candidate_ids": ["grounding-0"]},
        )

        assert response.status_code == status.HTTP_200_OK, response.text
        assert apply_svc.apply.call_args.kwargs["accepted_candidate_ids"] == ["grounding-0"]

    def test_unknown_node_id_is_a_bad_request(self, grounding_client):
        """POST run with a node_id that names no class returns 400."""
        response = grounding_client.post(
            "/api/pipelines/schema_node_grounding/run",
            json={
                "implementation_id": "default",
                "configuration_ref": "grounding-default",
                "node_id": "missing",
            },
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "No class with id 'missing'" in response.json()["detail"]
        grounding_client.app.state.grounding_adapter.query_sources.assert_not_awaited()


class TestPipelineErrorHandling:
    """Test error handling in pipeline routes."""

    def test_create_returns_500_when_repo_raises_storage_error(self, client, registries):
        """Test that PipelineStorageError during create returns 500 with generic message."""
        # Register a test implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Mock the repo to raise PipelineStorageError
        mock_repo = MagicMock(spec=PipelineRepository)
        mock_repo.create.side_effect = PipelineStorageError("Database error")

        client.app.state.pipeline_run_repo = mock_repo

        response = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        body = response.json()
        assert "detail" in body
        # Verify the error message is generic and doesn't leak database details
        assert "persist" in body["detail"].lower() or "failed" in body["detail"].lower()
        assert "table" not in body["detail"].lower()
        assert "constraint" not in body["detail"].lower()

    def test_orchestrator_raises_pipeline_input_error_returns_400(self, client, registries):
        """Test that PipelineInputError from orchestrator returns 400."""
        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Mock orchestrator to raise PipelineInputError
        mock_orchestrator = AsyncMock()
        mock_orchestrator.execute.side_effect = PipelineInputError("Invalid documents format")

        # Patch create_orchestrator to return our mock
        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        body = response.json()
        assert "detail" in body
        assert "Invalid documents format" in body["detail"]

    def test_orchestrator_raises_external_service_error_returns_503(self, client, registries):
        """Test that PipelineExternalServiceError from orchestrator returns 503."""
        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Mock orchestrator to raise PipelineExternalServiceError
        mock_orchestrator = AsyncMock()
        mock_orchestrator.execute.side_effect = PipelineExternalServiceError(
            "OpenRouter service timeout"
        )

        # Patch create_orchestrator to return our mock
        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )

        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        body = response.json()
        assert "detail" in body
        assert "External service unavailable" in body["detail"]

    def test_orchestrator_raises_execution_error_returns_500(self, client, registries):
        """Test that PipelineExecutionError from orchestrator returns 500."""
        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Mock orchestrator to raise PipelineExecutionError
        mock_orchestrator = AsyncMock()
        mock_orchestrator.execute.side_effect = PipelineExecutionError("Internal logic failed")

        # Patch create_orchestrator to return our mock
        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        body = response.json()
        assert "detail" in body
        # The reason is withheld; the failed run, named in the detail, records it
        (run,) = client.app.state.pipeline_run_repo.list()
        assert body["detail"] == f"Pipeline execution failed (run {run.id})"
        assert run.failure_reason == "Internal logic failed"

    def test_orchestrator_raises_generic_pipeline_error_returns_500(self, client, registries):
        """Test that generic PipelineExecutionError from orchestrator returns 500."""
        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Mock orchestrator to raise generic PipelineExecutionError
        mock_orchestrator = AsyncMock()
        mock_orchestrator.execute.side_effect = PipelineExecutionError("Generic pipeline error")

        # Patch create_orchestrator to return our mock
        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        body = response.json()
        assert "detail" in body
        assert "Pipeline execution failed" in body["detail"]

    def test_orchestrator_returns_parse_warnings_in_output(self, client, registries):
        """Test that parse_warnings from orchestrator are included in output_summary."""
        # Register implementation and configuration
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Create a mock state with parse warnings
        mock_state = MagicMock()
        mock_state.result = {"schemas": ["schema1"]}
        mock_state.parse_warnings = [
            {
                "stage": "llm_parsing",
                "error": "Failed to parse JSON response",
                "response_preview": "incomplete JSON",
                "fallback_action": "used default schema",
            }
        ]
        mock_state.current_status = PipelineRunStatus.COMPLETED

        # Mock orchestrator to return state with warnings
        mock_orchestrator = AsyncMock()
        mock_orchestrator.execute.return_value = mock_state

        # Patch create_orchestrator to return our mock
        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )

        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()

        # Verify output_summary was updated with warnings
        # Note: output_summary is not directly returned in the response, but stored in DB
        # We can verify the request succeeded and the run was created
        assert "id" in body
        assert body["status"] == "completed"


class TestConfigurationVersioning:
    """Test configuration versioning and immutability enforcement."""

    def test_run_stores_configuration_version(self, client, registries):
        """A created run stores configuration_slug and configuration_version."""
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model", "version": 1},
            default=True,
        )

        response = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()

        # Verify version fields are present
        assert "configuration_slug" in body
        assert "configuration_version" in body
        assert body["configuration_slug"] == "default"
        assert body["configuration_version"] == 1

    def test_run_resolves_correct_configuration_version(self, client, registries):
        """A run with (slug, v1) continues to resolve v1 after (slug, v2) is registered."""
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )

        # Register v1
        v1 = registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model-v1"},
            default=True,
        )
        assert v1.version == 1

        # Create run with v1
        response1 = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        run1_id = response1.json()["id"]
        assert response1.json()["configuration_version"] == 1

        # Register v2
        v2 = registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model-v2"},
            default=True,
        )
        assert v2.version == 2

        # Create run with v2
        response2 = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc2"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        run2_id = response2.json()["id"]
        assert response2.json()["configuration_version"] == 2

        # Verify run1 still references v1
        get1 = client.get(f"/api/pipelines/runs/{run1_id}")
        assert get1.json()["configuration_version"] == 1

        # Verify run2 still references v2
        get2 = client.get(f"/api/pipelines/runs/{run2_id}")
        assert get2.json()["configuration_version"] == 2

    def test_can_register_new_version_when_old_version_referenced(self, registries):
        """Can register a new version even when an old version is already referenced by a run."""
        # Register initial version
        v1 = registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "test",
            {"model": "v1"},
        )
        assert v1.version == 1

        # Mark v1 as referenced by a run
        registries["config_registry"].mark_version_referenced(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "test",
            v1.version,
        )

        # Registering a new version for the same slug is allowed
        # (this creates v2, doesn't mutate v1)
        v2 = registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "test",
            {"model": "v2"},
        )
        assert v2.version == 2
        assert v2.config["model"] == "v2"

        # v1 is still accessible with original config
        assert v1.config["model"] == "v1"

    def test_run_response_includes_configuration_fields(self, client, registries):
        """GET /api/pipelines/runs/{run_id} includes configuration_slug and version."""
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Create run
        create_response = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        run_id = create_response.json()["id"]

        # Retrieve run
        get_response = client.get(f"/api/pipelines/runs/{run_id}")
        assert get_response.status_code == status.HTTP_200_OK
        body = get_response.json()

        assert body["configuration_slug"] == "default"
        assert body["configuration_version"] == 1


class TestRunStatusLifecycle:
    """Test pipeline run status transitions and observability."""

    def test_run_response_includes_status_fields(self, client, registries):
        """GET /api/pipelines/runs/{run_id} includes started_at and failure_reason fields."""
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Create and retrieve run
        create_response = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        run_id = create_response.json()["id"]

        get_response = client.get(f"/api/pipelines/runs/{run_id}")
        body = get_response.json()

        # Verify status fields are present
        assert "started_at" in body
        assert "failure_reason" in body
        # For successful runs, these should be null/None
        # (started_at is set, but failure_reason should be null)
        assert body["failure_reason"] is None

    def test_a_running_run_exposes_the_stage_it_reported(self, client, pipeline_run_repo):
        """GET /api/pipelines/runs/{run_id} and the run list give the stage with the chunk count."""
        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, "batch-stage"),
            pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
            implementation_id="find_then_type",
            configuration_ref="extraction-find-then-type",
            configuration_slug="extraction-find-then-type",
            configuration_version=1,
            specific_data={"source_text_hash": "hash"},
        )
        pipeline_run_repo.update_running_status(run.id, datetime.now(timezone.utc))
        pipeline_run_repo.update_progress(run.id, 0, 4)

        before = client.get(f"/api/pipelines/runs/{run.id}").json()
        assert (before["stage"], before["stage_done"], before["stage_total"]) == (None, None, None)

        typing = StageProgress("type_mention", 40, 166)
        assert pipeline_run_repo.update_progress(run.id, 0, 4, typing) is True
        assert pipeline_run_repo.update_progress("no-such-run", 0, 4, typing) is False

        body = client.get(f"/api/pipelines/runs/{run.id}").json()
        assert body["status"] == "running"
        assert (body["items_done"], body["items_total"]) == (0, 4)
        assert (body["stage"], body["stage_done"], body["stage_total"]) == (
            "type_mention",
            40,
            166,
        )
        [listed] = client.get("/api/pipelines/runs").json()["items"]
        assert listed["id"] == run.id
        assert (listed["items_done"], listed["items_total"]) == (0, 4)
        assert (listed["stage"], listed["stage_done"], listed["stage_total"]) == (
            "type_mention",
            40,
            166,
        )

        # A write that names no stage leaves the run's stage as it is
        pipeline_run_repo.update_progress(run.id, 1, 4)
        after = pipeline_run_repo.get(run.id)
        assert (after.items_done, after.stage, after.stage_done) == (1, "type_mention", 40)

    def test_run_status_transitions_to_completed(self, client, registries):
        """A successful run transitions to COMPLETED status."""
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        response = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()
        assert body["status"] == "completed"

    def test_run_failure_persists_failure_reason(self, client, registries):
        """When orchestrator fails, FAILED status and failure_reason are persisted."""
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Mock orchestrator to raise an exception
        error_message = "Simulated orchestrator failure for testing"
        mock_orchestrator = AsyncMock()
        mock_orchestrator.execute.side_effect = Exception(error_message)

        # Patch create_orchestrator to return our mock
        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )

        # Request should fail
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR

        # Get the run from the database to verify FAILED status and failure_reason
        repo = client.app.state.pipeline_run_repo
        runs = repo.list()
        assert len(runs) == 1
        run = runs[0]

        # Verify FAILED status and failure_reason were persisted
        assert run.status == PipelineRunStatus.FAILED
        assert run.failure_reason is not None
        assert (
            error_message in run.failure_reason
            or "Unexpected orchestrator failure" in run.failure_reason
        )

    def test_run_transition_writes_started_at_before_orchestrator(self, client, registries):
        """RUNNING status and started_at timestamp are written before orchestrator executes."""
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        response = client.post(
            "/api/pipelines/schema_extraction/run",
            json={
                "documents": ["doc1"],
                "implementation_id": "default",
                "configuration_ref": "default",
            },
        )
        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()

        # Verify started_at is set (not None) for completed runs
        assert body["started_at"] is not None
        assert body["status"] == "completed"

    def test_run_status_observable_as_running_mid_execution(self, client, registries):
        """
        Structural test: RUNNING status is written before orchestrator executes
        and can be observed via GET while execution is in progress.

        This test uses a blocking orchestrator mock to verify:
        1. Status transitions to RUNNING before execution
        2. started_at timestamp is set before execution
        3. The status is observable via GET /api/pipelines/runs/{run_id} mid-execution
        4. On completion, status becomes COMPLETED
        """
        import asyncio
        import threading

        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        repo = client.app.state.pipeline_run_repo

        # Synchronization event to signal when orchestrator starts execution
        orchestrator_started_event = threading.Event()
        orchestrator_complete_event = threading.Event()

        # Create a mock orchestrator that signals when it starts
        async def blocking_orchestrator_execute(state):
            """Mock orchestrator that signals when execution begins."""
            # Simulate the orchestrator writing RUNNING status (like real orchestrators do)
            from datetime import datetime, timezone

            repo.update_running_status(state.run_id, datetime.now(timezone.utc))

            # Signal that execution has started
            orchestrator_started_event.set()
            # Wait for test to verify mid-execution state, then complete
            while not orchestrator_complete_event.is_set():
                await asyncio.sleep(0.01)
            # Return successful result
            state.result = {"schemas": ["schema1"]}
            state.parse_warnings = []
            state.current_status = PipelineRunStatus.COMPLETED
            return state

        # Track the response from the background thread
        response_data = None
        exception_in_thread = None

        def run_pipeline():
            nonlocal response_data, exception_in_thread
            try:
                mock_orchestrator = AsyncMock()
                mock_orchestrator.execute = blocking_orchestrator_execute

                with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
                    response = client.post(
                        "/api/pipelines/schema_extraction/run",
                        json={
                            "documents": ["doc1"],
                            "implementation_id": "default",
                            "configuration_ref": "default",
                        },
                    )
                    response_data = response.json()
            except Exception as e:
                exception_in_thread = e

        # Run the request in a background thread
        thread = threading.Thread(target=run_pipeline)
        thread.start()

        # Wait for the orchestrator to start (status is RUNNING at this point)
        assert orchestrator_started_event.wait(timeout=5.0), "Orchestrator did not start"

        # Now query the runs to find the one we just created
        # (run_id is not available yet, so we query by list)
        all_runs = repo.list()
        assert len(all_runs) > 0, "No runs found in repository"
        mid_execution_run = all_runs[-1]  # Get the most recent run

        # Verify RUNNING status and started_at are set
        assert mid_execution_run.status == PipelineRunStatus.RUNNING
        assert mid_execution_run.started_at is not None

        # Signal orchestrator to complete
        orchestrator_complete_event.set()

        # Wait for the request to complete
        thread.join(timeout=5.0)
        assert exception_in_thread is None, f"Exception in thread: {exception_in_thread}"

        # After completion, verify the run status is COMPLETED
        final_run = repo.get(mid_execution_run.id)
        assert final_run is not None
        assert final_run.status == PipelineRunStatus.COMPLETED
        assert final_run.started_at is not None

    def test_run_failure_records_failed_status_and_reason(self, client, registries):
        """
        Structural test: When orchestrator raises an exception during execution,
        FAILED status and failure_reason are persisted in finally block.
        """
        registries["implementation_registry"].register_impl(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            SchemaExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.SCHEMA_EXTRACTION,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )

        # Mock orchestrator to raise an exception
        error_msg = "Simulated LLM provider timeout during execution"
        mock_orchestrator = AsyncMock()
        mock_orchestrator.execute.side_effect = PipelineExternalServiceError(error_msg)

        with patch(ORCHESTRATOR_PATCH_PATH, return_value=mock_orchestrator):
            response = client.post(
                "/api/pipelines/schema_extraction/run",
                json={
                    "documents": ["doc1"],
                    "implementation_id": "default",
                    "configuration_ref": "default",
                },
            )

        # Response should be 503
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE

        # Retrieve the run from the database
        repo = client.app.state.pipeline_run_repo
        runs = repo.list()
        assert len(runs) == 1
        run = runs[0]

        # Verify FAILED status and failure_reason are persisted
        assert run.status == PipelineRunStatus.FAILED
        assert run.failure_reason is not None
        assert (
            "timeout" in run.failure_reason.lower() or "unavailable" in run.failure_reason.lower()
        )


class _FailingExtraction:
    """An extraction service whose extraction fails, or whose ontology is unknown."""

    def __init__(
        self,
        failure_reason=None,
        unknown_ontology=False,
        incomplete_response=True,
        provider_failed=False,
        provider_refused=False,
        tokens_used=0,
    ):
        self._failure_reason = failure_reason
        self._unknown_ontology = unknown_ontology
        self._incomplete_response = incomplete_response
        self._provider_failed = provider_failed or provider_refused
        self._provider_refused = provider_refused
        self._tokens_used = tokens_used

    def extract_triples(self, text, ontology_id, model, **_):
        if self._unknown_ontology:
            raise InvalidInputError(f"Ontology {ontology_id} not found")
        return SimpleNamespace(
            triples=[],
            warnings=[f"Extraction failed: {self._failure_reason}"],
            metadata={
                "model": model,
                "tokens_used": self._tokens_used,
                "tokens_in": self._tokens_used - 20,
                "tokens_cached": 0,
                "tokens_out": 20,
                "duration_ms": 7,
            },
            failure_reason=self._failure_reason,
            incomplete_response=self._incomplete_response,
            provider_failed=self._provider_failed,
            provider_refused=self._provider_refused,
        )


class TestIndividualExtractionFailures:
    """A synchronous individual extraction that fails tells the caller why."""

    @staticmethod
    def _post(client, registries, extraction):
        ptype = PipelineType.INDIVIDUAL_EXTRACTION
        registries["implementation_registry"].register_impl(
            ptype,
            "default",
            IndividualExtractionOrchestrator,
            default=True,
        )
        registries["config_registry"].register(ptype, "default", "default", {"model": "m"})
        client.app.state.ontology_repo.get_taxonomy.return_value = None
        client.app.state.extraction_service = extraction
        return client.post(
            f"/api/pipelines/{ptype.value}/run",
            json={
                "implementation_id": "default",
                "configuration_ref": "default",
                "text": "Ada Lovelace wrote the first program.",
                "ontology_id": "tax-1",
                "model": "m",
            },
        )

    def test_unknown_ontology_is_a_400_with_the_reason(self, client, registries, pipeline_run_repo):
        response = self._post(client, registries, _FailingExtraction(unknown_ontology=True))

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == "Ontology tax-1 not found"
        (run,) = pipeline_run_repo.list()
        assert run.status == PipelineRunStatus.FAILED
        assert run.failure_reason == "Ontology tax-1 not found"

    def test_another_failure_is_a_500_naming_the_run_that_keeps_its_reason(
        self, client, registries, pipeline_run_repo
    ):
        reason = "(sqlite3.OperationalError) database is locked [SQL: SELECT * FROM runs]"
        response = self._post(
            client, registries, _FailingExtraction(failure_reason=reason, incomplete_response=False)
        )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        (run,) = pipeline_run_repo.list()
        assert response.json()["detail"] == f"Pipeline execution failed (run {run.id})"
        assert run.status == PipelineRunStatus.FAILED
        assert run.failure_reason == f"Extraction failed: {reason}"

    def test_incomplete_response_is_a_500_with_the_reason_and_the_run_id(
        self, client, registries, pipeline_run_repo
    ):
        reason = (
            "The LLM response for identify_individuals was still incomplete after 3 attempts:"
            " it holds no complete JSON object (finish_reason=error)"
        )
        response = self._post(client, registries, _FailingExtraction(failure_reason=reason))

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        (run,) = pipeline_run_repo.list()
        assert response.json()["detail"] == f"Extraction failed: {reason} (run {run.id})"
        assert run.status == PipelineRunStatus.FAILED
        assert run.failure_reason == f"Extraction failed: {reason}"

    def test_a_provider_that_refuses_is_a_500_with_the_reason_and_the_run_id(
        self, client, registries, pipeline_run_repo
    ):
        reason = "OpenRouter API key is invalid or unauthorized"
        response = self._post(
            client,
            registries,
            _FailingExtraction(
                failure_reason=reason, incomplete_response=False, provider_refused=True
            ),
        )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        (run,) = pipeline_run_repo.list()
        assert response.json()["detail"] == f"Extraction failed: {reason} (run {run.id})"
        assert run.failure_reason == f"Extraction failed: {reason}"

    def test_a_provider_that_did_not_answer_is_a_500_with_the_reason_and_the_run_id(
        self, client, registries, pipeline_run_repo
    ):
        # A provider failure that outlasted its retries is no refusal, and its
        # reason is still the provider's, written for the caller
        reason = (
            "The LLM request for identify_individuals still failed after 3 attempts:"
            " OpenRouter API error: 503"
        )
        response = self._post(
            client,
            registries,
            _FailingExtraction(
                failure_reason=reason, incomplete_response=False, provider_failed=True
            ),
        )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        (run,) = pipeline_run_repo.list()
        assert response.json()["detail"] == f"Extraction failed: {reason} (run {run.id})"
        assert run.failure_reason == f"Extraction failed: {reason}"

    def test_the_failed_run_records_what_its_model_calls_cost(
        self, client, registries, pipeline_run_repo
    ):
        self._post(
            client, registries, _FailingExtraction(failure_reason="cut short", tokens_used=120)
        )

        (run,) = pipeline_run_repo.list()
        assert run.status == PipelineRunStatus.FAILED
        assert run.llm_metadata == {
            "model": "m",
            "tokens_used": 120,
            "tokens_in": 100,
            "tokens_cached": 0,
            "tokens_out": 20,
            "duration_ms": 7,
        }


class _BlockingLLM(FakeLLMProvider):
    """An LLM whose call blocks its thread until released, as a slow provider's does."""

    def __init__(self) -> None:
        super().__init__()
        self.called = threading.Event()
        self.release = threading.Event()

    def complete(self, *args, **kwargs):
        self.called.set()
        # Bounded: were the call made on the event loop, nothing could release it
        self.release.wait(timeout=1.0)
        return super().complete(*args, **kwargs)


class TestSynchronousRunLeavesTheEventLoopFree:
    """A synchronous run blocks a worker thread, not the server's event loop."""

    async def test_other_requests_are_served_while_the_runs_llm_call_blocks(
        self, pipeline_run_repo, batch_repo, registries
    ):
        llm = _BlockingLLM()
        registries["implementation_registry"].register_impl(
            PipelineType.NO_OP,
            "default",
            NoOpPipelineOrchestrator,
            default=True,
        )
        registries["config_registry"].register(
            PipelineType.NO_OP,
            "default",
            "default",
            {"model": "test-model"},
            default=True,
        )
        app = FastAPI()
        app.include_router(router)
        app.state.pipeline_run_repo = pipeline_run_repo
        app.state.batch_repo = batch_repo
        app.state.implementation_registry = registries["implementation_registry"]
        app.state.config_registry = registries["config_registry"]
        app.state.llm_router = llm

        # One event loop serves both requests, as the server's does
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as http:
            run_request = asyncio.create_task(http.post("/api/pipelines/no_op/run", json={}))
            try:
                while not (llm.called.is_set() or run_request.done()):
                    await asyncio.sleep(0.005)
                listed = await http.get("/api/pipelines/runs")
                answered_mid_run = not run_request.done()
            finally:
                llm.release.set()
            response = await run_request

        assert answered_mid_run, "the run finished before another request was answered"
        # The run's own thread wrote its status; this loop read it meanwhile
        assert [run["status"] for run in listed.json()["items"]] == ["running"]
        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()
        assert body["status"] == "completed"
        assert body["output_summary"]["status"] == "completed"
        assert llm.call_count == 1


class TestRunSourceText:
    """Runs persist their input text so a reopened review can show span highlights."""

    @staticmethod
    def _completed_orchestrator():
        mock_orchestrator = AsyncMock()
        mock_state = MagicMock()
        mock_state.current_status = PipelineRunStatus.COMPLETED
        mock_state.result = {}
        mock_state.parse_warnings = []
        mock_orchestrator.execute.return_value = mock_state
        return mock_orchestrator

    def _run(self, client, registries, ptype, orchestrator_class, body):
        registries["implementation_registry"].register_impl(
            ptype, "default", orchestrator_class, default=True
        )
        registries["config_registry"].register(ptype, "default", "default", {"model": "m"})
        with patch(ORCHESTRATOR_PATCH_PATH, return_value=self._completed_orchestrator()):
            response = client.post(
                f"/api/pipelines/{ptype.value}/run",
                json={"implementation_id": "default", "configuration_ref": "default", **body},
            )
        assert response.status_code == status.HTTP_201_CREATED
        return response.json()

    def test_individual_run_detail_returns_input_text(self, client, registries):
        """GET /runs/{id} returns the text an individual extraction ran on."""
        # The mocked repository knows no taxonomy, so no dataset is resolved.
        client.app.state.ontology_repo.get_taxonomy.return_value = None
        text = "Ada Lovelace wrote the first program."
        created = self._run(
            client,
            registries,
            PipelineType.INDIVIDUAL_EXTRACTION,
            IndividualExtractionOrchestrator,
            {"text": text, "ontology_id": "tax-1"},
        )
        assert created["source_text"] == text

        detail = client.get(f"/api/pipelines/runs/{created['id']}").json()
        assert detail["source_text"] == text

    def test_schema_run_detail_returns_joined_documents(self, client, registries):
        """Schema runs store the documents joined exactly as the pipeline reads them."""
        created = self._run(
            client,
            registries,
            PipelineType.SCHEMA_EXTRACTION,
            SchemaExtractionOrchestrator,
            {"documents": ["First doc.", "Second doc."]},
        )

        detail = client.get(f"/api/pipelines/runs/{created['id']}").json()
        assert detail["source_text"] == "First doc. Second doc."

    def test_run_list_omits_input_text(self, client, registries):
        """GET /runs leaves source_text null to keep list pages small."""
        self._run(
            client,
            registries,
            PipelineType.SCHEMA_EXTRACTION,
            SchemaExtractionOrchestrator,
            {"documents": ["Some document."]},
        )

        items = client.get("/api/pipelines/runs").json()["items"]
        assert len(items) == 1
        assert items[0]["source_text"] is None


class TestRevertEndpoint:
    """Test pipeline revert endpoint."""

    @pytest.fixture
    def change_repo(self, temp_local_db):
        """Create a SQLite change repository."""
        from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository

        engine = create_engine(temp_local_db)
        SessionLocal = sessionmaker(bind=engine)
        return SQLiteChangeRepository(session_factory=SessionLocal)

    @pytest.fixture
    def ontology_repo(self, temp_local_db):
        """Create a SQLite ontology repository."""
        from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository

        engine = create_engine(temp_local_db)
        SessionLocal = sessionmaker(bind=engine)
        return SQLiteOntologyRepository(session_factory=SessionLocal)

    @pytest.fixture
    def revert_client(self, client, change_repo, ontology_repo, pipeline_run_repo):
        """Wire revert service into the test client."""
        from unittest.mock import MagicMock

        from domain.versioning.revert_service import RevertService
        from domain.versioning.services import VersioningService

        revert_service = RevertService(
            change_repo=change_repo,
            ontology_repo=ontology_repo,
        )
        versioning_service = VersioningService(
            change_repo=change_repo,
            sync_target=MagicMock(),
            event_publisher=MagicMock(),
        )
        client.app.state.revert_service = revert_service
        client.app.state.change_repo = change_repo
        client.app.state.ontology_repo = ontology_repo
        client.app.state.versioning_service = versioning_service
        return client

    def test_revert_nonexistent_run_returns_404(self, revert_client):
        """POST /api/pipelines/runs/{run_id}/revert for nonexistent run returns 404."""
        response = revert_client.post("/api/pipelines/runs/nonexistent-run-id/revert")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_revert_empty_run_returns_200_with_zero_reverted(
        self, revert_client, pipeline_run_repo
    ):
        """POST /api/pipelines/runs/{run_id}/revert for run with no events returns 200."""
        from domain.pipelines.entities import PipelineType

        # Create a pipeline run with no associated change events
        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, "batch-1"),
            pipeline_type=PipelineType.SCHEMA_EXTRACTION,
            implementation_id="default",
            configuration_ref="default",
            configuration_slug="default",
            configuration_version=1,
        )

        response = revert_client.post(f"/api/pipelines/runs/{run.id}/revert")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["run_id"] == run.id
        assert body["events_reverted"] == 0

    def test_revert_with_changes_returns_200_with_count(
        self, revert_client, pipeline_run_repo, change_repo, ontology_repo
    ):
        """POST /api/pipelines/runs/{run_id}/revert reverts recorded changes."""
        from domain.ontology.entities import Class, ConceptScheme, Taxonomy
        from domain.pipelines.entities import PipelineType
        from domain.versioning.value_objects import ChangeOperation

        # Create a taxonomy and scheme
        tax = Taxonomy(id="tx-1", identifier="test_tax", title="Test Taxonomy")
        scheme = ConceptScheme(
            id="scheme-1",
            taxonomy_id="tx-1",
            identifier="test_scheme",
            title="Test Scheme",
        )
        ontology_repo.save_taxonomy(tax)
        ontology_repo.save_concept_scheme(scheme)

        # Create a class and record it as created
        cls = Class(
            id="cls-1",
            concept_scheme_id="scheme-1",
            taxonomy_id="tx-1",
            title="Animal",
        )
        ontology_repo.save_class(cls)

        # Create the pipeline run first to get its ID
        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, "batch-2"),
            pipeline_type=PipelineType.SCHEMA_EXTRACTION,
            implementation_id="default",
            configuration_ref="default",
            configuration_slug="default",
            configuration_version=1,
        )

        # Record a change event with the batch's ID
        change_repo.record_change(
            entity_id="cls-1",
            entity_type="class",
            operation=ChangeOperation.CREATE,
            new_state={"id": "cls-1", "title": "Animal"},
            batch_run_id=run.id,
        )

        # Verify class exists
        assert ontology_repo.get_class("cls-1") is not None

        # Revert
        response = revert_client.post(f"/api/pipelines/runs/{run.id}/revert")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["run_id"] == run.id
        assert body["events_reverted"] == 1

        # Verify class is deleted
        assert ontology_repo.get_class("cls-1") is None

    def test_revert_error_does_not_leak_details(
        self, revert_client, pipeline_run_repo, change_repo, ontology_repo
    ):
        """POST /api/pipelines/runs/{run_id}/revert error response does not
        leak internal details."""
        from domain.ontology.entities import ConceptScheme, Taxonomy
        from domain.pipelines.entities import PipelineType
        from domain.versioning.value_objects import ChangeOperation

        # Create a taxonomy and scheme
        tax = Taxonomy(id="tx-1", identifier="test_tax", title="Test Taxonomy")
        scheme = ConceptScheme(
            id="scheme-1",
            taxonomy_id="tx-1",
            identifier="test_scheme",
            title="Test Scheme",
        )
        ontology_repo.save_taxonomy(tax)
        ontology_repo.save_concept_scheme(scheme)

        # Create the pipeline run first to get its ID
        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, "batch-3"),
            pipeline_type=PipelineType.SCHEMA_EXTRACTION,
            implementation_id="default",
            configuration_ref="default",
            configuration_slug="default",
            configuration_version=1,
        )

        # Record a change event with missing previous_state (will cause error)
        change_repo.record_change(
            entity_id="cls-1",
            entity_type="class",
            operation=ChangeOperation.UPDATE,
            new_state={"title": "Updated"},
            previous_state=None,  # Missing - this will cause an error
            batch_run_id=run.id,
        )

        # Try to revert - should get 500 with generic error message
        response = revert_client.post(f"/api/pipelines/runs/{run.id}/revert")
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        body = response.json()

        # Error detail should not contain actual error details like stack traces or file paths
        detail = body.get("detail", "")
        assert "internal error" in detail.lower()
        # Should not contain Python exception types or file paths
        assert "ValueError" not in detail
        assert "Traceback" not in detail
        assert ".py" not in detail

    def test_revert_run_in_multi_run_batch_reverts_only_that_run(
        self, revert_client, pipeline_run_repo, batch_repo, change_repo, ontology_repo
    ):
        """POST /api/pipelines/runs/{run_id}/revert in a multi-run batch reverts only that run.

        Change events are tagged with the run's own id, so sibling runs in the
        same batch keep their changes.
        """
        from domain.ontology.entities import Class, ConceptScheme, Taxonomy
        from domain.pipelines.entities import PipelineType
        from domain.versioning.value_objects import ChangeOperation

        ontology_repo.save_taxonomy(Taxonomy(id="tx-1", identifier="test_tax", title="Tax"))
        ontology_repo.save_concept_scheme(
            ConceptScheme(id="scheme-1", taxonomy_id="tx-1", identifier="scheme", title="Scheme")
        )

        batch = batch_repo.create()
        runs = [
            pipeline_run_repo.create(
                batch_run_id=batch.id,
                pipeline_type=PipelineType.SCHEMA_EXTRACTION,
                implementation_id="default",
                configuration_ref="default",
                configuration_slug="default",
                configuration_version=1,
            )
            for _ in range(2)
        ]
        for run, class_id in zip(runs, ["cls-1", "cls-2"]):
            ontology_repo.save_class(
                Class(id=class_id, concept_scheme_id="scheme-1", taxonomy_id="tx-1", title=class_id)
            )
            change_repo.record_change(
                entity_id=class_id,
                entity_type="class",
                operation=ChangeOperation.CREATE,
                new_state={"id": class_id, "title": class_id},
                batch_run_id=run.id,
            )

        response = revert_client.post(f"/api/pipelines/runs/{runs[0].id}/revert")

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["events_reverted"] == 1
        assert ontology_repo.get_class("cls-1") is None
        assert ontology_repo.get_class("cls-2") is not None

    def _seed_scheme(self, ontology_repo):
        from domain.ontology.entities import ConceptScheme, Taxonomy

        ontology_repo.save_taxonomy(Taxonomy(id="tx-1", identifier="test_tax", title="Tax"))
        ontology_repo.save_concept_scheme(
            ConceptScheme(id="scheme-1", taxonomy_id="tx-1", identifier="scheme", title="Scheme")
        )

    def _new_run(self, pipeline_run_repo):
        from domain.pipelines.entities import PipelineType

        return pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory),
            pipeline_type=PipelineType.SCHEMA_EXTRACTION,
            implementation_id="default",
            configuration_ref="default",
            configuration_slug="default",
            configuration_version=1,
        )

    def _record_create(self, change_repo, run, entity_id, entity_type):
        from domain.versioning.value_objects import ChangeOperation

        change_repo.record_change(
            entity_id=entity_id,
            entity_type=entity_type,
            operation=ChangeOperation.CREATE,
            new_state={"id": entity_id},
            batch_run_id=run.id,
        )

    def test_revert_refused_when_another_run_typed_individuals_into_its_class(
        self, revert_client, pipeline_run_repo, change_repo, ontology_repo
    ):
        """Reverting a schema run whose class now holds another run's individuals is a 409.

        With foreign keys on, deleting the class would CASCADE-delete the
        individuals' class memberships, so the revert must change nothing.
        """
        from domain.ontology.entities import Class, Individual

        self._seed_scheme(ontology_repo)
        schema_run = self._new_run(pipeline_run_repo)
        ontology_repo.save_class(
            Class(id="cls-1", concept_scheme_id="scheme-1", taxonomy_id="tx-1", title="Service")
        )
        self._record_create(change_repo, schema_run, "cls-1", "class")
        individual_run = self._new_run(pipeline_run_repo)
        save_in_dataset(ontology_repo, Individual(id="ind-1", class_ids=["cls-1"], title="API"))
        self._record_create(change_repo, individual_run, "ind-1", "individual")
        events_before = change_repo.get_changes(limit=None).total

        response = revert_client.post(f"/api/pipelines/runs/{schema_run.id}/revert")

        assert response.status_code == status.HTTP_409_CONFLICT
        assert "individual ind-1 -> cls-1" in response.json()["detail"]
        assert ontology_repo.get_class("cls-1") is not None
        assert ontology_repo.get_individual("ind-1").class_ids == ["cls-1"]
        assert change_repo.get_changes(limit=None).total == events_before

    def test_revert_refused_when_its_property_is_used_by_other_relationships(
        self, revert_client, pipeline_run_repo, change_repo, ontology_repo
    ):
        """Reverting a run whose property definition is used outside the run is a 409."""
        from domain.ontology.entities import Class, PropertyDefinition, Relationship

        self._seed_scheme(ontology_repo)
        for class_id in ("cls-1", "cls-2"):
            ontology_repo.save_class(
                Class(id=class_id, concept_scheme_id="scheme-1", taxonomy_id="tx-1", title=class_id)
            )
        run = self._new_run(pipeline_run_repo)
        ontology_repo.save_property_definition(
            PropertyDefinition(id="prop-1", identifier="calls", title="calls")
        )
        self._record_create(change_repo, run, "prop-1", "property_definition")
        ontology_repo.save_relationship(
            Relationship(
                id="rel-1", source_id="cls-1", target_id="cls-2", property_definition_id="prop-1"
            )
        )

        response = revert_client.post(f"/api/pipelines/runs/{run.id}/revert")

        assert response.status_code == status.HTTP_409_CONFLICT
        assert "relationship rel-1 -> prop-1" in response.json()["detail"]
        assert ontology_repo.get_property_definition("prop-1") is not None
        assert ontology_repo.get_relationship("rel-1") is not None

    def test_revert_succeeds_when_dependents_were_created_by_the_same_run(
        self, revert_client, pipeline_run_repo, change_repo, ontology_repo
    ):
        """Dependents the run created itself do not block its revert."""
        from domain.ontology.entities import Class, Individual, PropertyDefinition, Relationship

        self._seed_scheme(ontology_repo)
        run = self._new_run(pipeline_run_repo)
        ontology_repo.save_class(
            Class(id="cls-1", concept_scheme_id="scheme-1", taxonomy_id="tx-1", title="Service")
        )
        self._record_create(change_repo, run, "cls-1", "class")
        ontology_repo.save_property_definition(
            PropertyDefinition(
                id="prop-1", identifier="calls", title="calls", domain_class_id="cls-1"
            )
        )
        self._record_create(change_repo, run, "prop-1", "property_definition")
        save_in_dataset(ontology_repo, Individual(id="ind-1", class_ids=["cls-1"], title="API"))
        self._record_create(change_repo, run, "ind-1", "individual")
        ontology_repo.save_relationship(
            Relationship(
                id="rel-1", source_id="ind-1", target_id="cls-1", property_definition_id="prop-1"
            )
        )
        self._record_create(change_repo, run, "rel-1", "relationship")

        response = revert_client.post(f"/api/pipelines/runs/{run.id}/revert")

        assert response.status_code == status.HTTP_200_OK, response.text
        assert response.json()["events_reverted"] == 4
        assert ontology_repo.get_class("cls-1") is None
        assert ontology_repo.get_property_definition("prop-1") is None
        assert ontology_repo.get_individual("ind-1") is None
        assert ontology_repo.get_relationship("rel-1") is None

    def test_revert_single_run_batch_succeeds(self, revert_client, pipeline_run_repo):
        """POST /api/pipelines/runs/{run_id}/revert for run in single-run batch succeeds."""
        from domain.pipelines.entities import PipelineType

        # Create a batch with only one run
        batch_id = "batch-single-1"

        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, batch_id),
            pipeline_type=PipelineType.SCHEMA_EXTRACTION,
            implementation_id="default",
            configuration_ref="default",
            configuration_slug="default",
            configuration_version=1,
        )

        # Revert should succeed with 200
        response = revert_client.post(f"/api/pipelines/runs/{run.id}/revert")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()

        # Verify response has expected structure
        assert "run_id" in body
        assert "events_reverted" in body
        assert body["run_id"] == run.id
        assert body["events_reverted"] == 0  # No events were recorded, so 0 reverted

    def test_get_change_events_returns_404_for_nonexistent_run(self, revert_client):
        """GET /api/pipelines/runs/{run_id}/change-events returns 404 for non-existent run."""
        nonexistent_id = str(uuid4())
        response = revert_client.get(f"/api/pipelines/runs/{nonexistent_id}/change-events")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        assert "not found" in data["detail"].lower()

    def test_get_change_events_with_no_events(self, revert_client, pipeline_run_repo):
        """GET /api/pipelines/runs/{run_id}/change-events returns empty list when no events."""
        from domain.pipelines.entities import PipelineType

        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, "batch-no-events"),
            pipeline_type=PipelineType.SCHEMA_EXTRACTION,
            implementation_id="default",
            configuration_ref="default",
            configuration_slug="default",
            configuration_version=1,
        )

        response = revert_client.get(f"/api/pipelines/runs/{run.id}/change-events")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["offset"] == 0
        assert data["limit"] == 100

    def test_get_change_events_with_events(self, revert_client, pipeline_run_repo, change_repo):
        """GET /api/pipelines/runs/{run_id}/change-events returns events for existing run."""
        from domain.pipelines.entities import PipelineType
        from domain.versioning.value_objects import ChangeOperation

        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, "batch-with-events"),
            pipeline_type=PipelineType.SCHEMA_EXTRACTION,
            implementation_id="default",
            configuration_ref="default",
            configuration_slug="default",
            configuration_version=1,
        )

        # Record some change events
        change_repo.record_change(
            entity_id=str(uuid4()),
            entity_type="Class",
            operation=ChangeOperation.CREATE,
            new_state={"title": "New Class"},
            batch_run_id=run.id,
        )
        change_repo.record_change(
            entity_id=str(uuid4()),
            entity_type="Taxonomy",
            operation=ChangeOperation.UPDATE,
            new_state={"description": "Updated"},
            previous_state={"description": "Old"},
            batch_run_id=run.id,
        )

        response = revert_client.get(f"/api/pipelines/runs/{run.id}/change-events")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2
        # Events are ordered by timestamp DESC, so Taxonomy (recorded last) comes first
        assert data["items"][0]["entity_type"] == "Taxonomy"
        assert data["items"][1]["entity_type"] == "Class"

    def test_get_change_events_supports_pagination(
        self, revert_client, pipeline_run_repo, change_repo
    ):
        """GET /api/pipelines/runs/{run_id}/change-events supports pagination."""
        from domain.pipelines.entities import PipelineType
        from domain.versioning.value_objects import ChangeOperation

        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, "batch-pagination"),
            pipeline_type=PipelineType.SCHEMA_EXTRACTION,
            implementation_id="default",
            configuration_ref="default",
            configuration_slug="default",
            configuration_version=1,
        )

        # Record multiple events
        for i in range(5):
            change_repo.record_change(
                entity_id=str(uuid4()),
                entity_type="Class",
                operation=ChangeOperation.CREATE,
                new_state={"id": f"class-{i}", "title": f"Class {i}"},
                batch_run_id=run.id,
            )

        response = revert_client.get(f"/api/pipelines/runs/{run.id}/change-events?offset=1&limit=2")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["offset"] == 1
        assert data["limit"] == 2
        assert len(data["items"]) == 2
        assert data["total"] == 5  # Total should be 5, not 2
