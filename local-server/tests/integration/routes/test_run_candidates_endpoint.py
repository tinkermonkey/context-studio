"""
Integration tests for the extraction candidates routes: each candidate carries a
stable id within its run and its entities mapped to titles.

Real SQLite (pipeline runs, ontology). Candidates are stored run fixtures — no
LLM calls, no cassettes.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.events.change_recorder import ChangeEventRecorder
from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.web.pipelines_routes import router
from domain.ontology.entities import (
    Class,
    ConceptScheme,
    Individual,
    Taxonomy,
)
from domain.ontology.events import (
    ClassCreated,
    ClassDeleted,
    IndividualCreated,
    IndividualDeleted,
    PropertyDefinitionCreated,
    PropertyDefinitionDeleted,
    RelationshipCreated,
    RelationshipDeleted,
)
from domain.ontology.services import OntologyService
from domain.pipelines.entities import PipelineRunStatus, PipelineType
from domain.versioning.revert_service import RevertService
from domain.versioning.services import VersioningService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.parent_rows import create_batch_row
from tests.utils.datasets import save_in_dataset

TAXONOMY_ID = "tx-sel"
SCHEME_ID = "cs-sel"
CLASS_ID = "cls-org"
EXISTING_ID = "ind-acme"


@pytest.fixture()
def session_factory():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        yield sessionmaker(bind=engine)
        engine.dispose()


@pytest.fixture()
def pipeline_repo(session_factory):
    return PipelineRepository(session_factory=session_factory)


@pytest.fixture()
def ontology_repo(session_factory):
    repo = SQLiteOntologyRepository(session_factory=session_factory)
    repo.save_taxonomy(Taxonomy(id=TAXONOMY_ID, identifier="sel_tax", title="Sel Taxonomy"))
    repo.save_concept_scheme(
        ConceptScheme(id=SCHEME_ID, taxonomy_id=TAXONOMY_ID, identifier="sel_scheme", title="Sel")
    )
    repo.save_class(
        Class(
            id=CLASS_ID,
            concept_scheme_id=SCHEME_ID,
            taxonomy_id=TAXONOMY_ID,
            identifier="organization",
            title="Organization",
        )
    )
    save_in_dataset(repo, Individual(id=EXISTING_ID, class_ids=[CLASS_ID], title="Acme Corp"))
    return repo


@pytest.fixture()
def change_repo(session_factory):
    return SQLiteChangeRepository(session_factory=session_factory)


@pytest.fixture()
def client(session_factory, pipeline_repo, ontology_repo, change_repo):
    publisher = InProcessEventPublisher()
    recorder = ChangeEventRecorder(change_repo)
    publisher.subscribe(IndividualCreated, recorder.on_individual_created)
    publisher.subscribe(IndividualDeleted, recorder.on_individual_deleted)
    publisher.subscribe(ClassCreated, recorder.on_class_created)
    publisher.subscribe(ClassDeleted, recorder.on_class_deleted)
    publisher.subscribe(PropertyDefinitionCreated, recorder.on_property_definition_created)
    publisher.subscribe(PropertyDefinitionDeleted, recorder.on_property_definition_deleted)
    publisher.subscribe(RelationshipCreated, recorder.on_relationship_created)
    publisher.subscribe(RelationshipDeleted, recorder.on_relationship_deleted)
    ontology_service = OntologyService(
        repository=ontology_repo,
        embedding_service=FakeEmbeddingService(),
        event_publisher=publisher,
    )

    app = FastAPI()
    app.include_router(router)
    app.state.pipeline_run_repo = pipeline_repo
    app.state.batch_repo = BatchRepository(session_factory=session_factory)
    app.state.implementation_registry = MagicMock()
    app.state.config_registry = MagicMock()
    app.state.llm_router = MagicMock()
    app.state.ontology_repo = ontology_repo
    app.state.revert_service = RevertService(change_repo=change_repo, ontology_repo=ontology_repo)
    app.state.versioning_service = VersioningService(
        change_repo=change_repo, sync_target=MagicMock(), event_publisher=MagicMock()
    )
    return TestClient(app)


def _completed_run(pipeline_repo, pipeline_type, output_summary):
    run = pipeline_repo.create(
        batch_run_id=create_batch_row(pipeline_repo._session_factory),
        pipeline_type=pipeline_type,
        implementation_id="default",
        configuration_ref="extraction-default",
        configuration_slug="extraction-default",
        configuration_version=1,
        specific_data=(
            {"source_text_hash": "abc123"}
            if pipeline_type == PipelineType.INDIVIDUAL_EXTRACTION
            else None
        ),
    )
    pipeline_repo.update_status(run.id, PipelineRunStatus.COMPLETED)
    pipeline_repo.update_summaries(run.id, output_summary=output_summary)
    return run.id


def _org_triple(label, confidence, subject_id=""):
    return {
        "subject": {
            "kind": "individual",
            "id": subject_id,
            "label": label,
            "class_ids": [CLASS_ID],
        },
        "predicate": {"property_definition_id": None, "label": "is_a"},
        "object": {"kind": "class", "id": CLASS_ID, "label": "organization"},
        "confidence": confidence,
    }


@pytest.fixture()
def individual_run(pipeline_repo):
    return _completed_run(
        pipeline_repo,
        PipelineType.INDIVIDUAL_EXTRACTION,
        {
            "triples": [
                _org_triple("Globex", 0.95),  # triple-0: reviewer rejects
                _org_triple("Initech", 0.2),  # triple-1: reviewer accepts despite low conf
                _org_triple("ACME Corporation", 0.9),  # triple-2: reviewer merges
                _org_triple("Acme Corp", 0.9, subject_id=EXISTING_ID),  # triple-3: mapped
            ]
        },
    )


class TestCandidateIdentity:
    def test_individual_candidates_carry_ids_and_mapped_titles(self, client, individual_run):
        response = client.get(
            f"/api/pipelines/runs/{individual_run}/individual-extraction-candidates"
        )
        assert response.status_code == status.HTTP_200_OK
        items = response.json()
        assert [c["candidate_id"] for c in items] == [
            "triple-0",
            "triple-1",
            "triple-2",
            "triple-3",
        ]
        assert items[0]["subject"]["title"] is None  # new mention
        assert items[0]["object"]["title"] == "Organization"  # mapped class
        assert items[3]["subject"]["title"] == "Acme Corp"  # mapped individual

    def test_schema_candidates_carry_per_kind_ids(self, client, pipeline_repo):
        run_id = _completed_run(
            pipeline_repo,
            PipelineType.SCHEMA_EXTRACTION,
            {
                "candidates": [
                    {"kind": "class", "label": "Service", "confidence": 0.9},
                    {"kind": "property_definition", "label": "calls", "confidence": 0.9},
                    {"kind": "class", "label": "Client", "confidence": 0.9},
                ],
                "connections": [
                    {"subject_ref": "Client", "predicate": "calls", "object_ref": "Service"}
                ],
            },
        )
        response = client.get(f"/api/pipelines/runs/{run_id}/schema-extraction-candidates")
        assert [c["candidate_id"] for c in response.json()] == [
            "class-0",
            "property-0",
            "class-1",
            "connection-0",
        ]
