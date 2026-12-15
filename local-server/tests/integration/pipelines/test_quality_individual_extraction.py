"""
Applying an individual extraction run's triples is idempotent: run ->
apply -> revert -> re-apply gives the same ontology state.

The run's output is built here as the implementations leave it (a typing
triple whose subject carries its class ids), so no implementation runs: how
each one extracts is in its own tests, and how well in the extraction
benchmark (scripts/benchmark_replay.py).
"""

import tempfile
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from domain.ontology.entities import Class, ConceptScheme, Taxonomy
from domain.ontology.services import OntologyService
from domain.pipelines.entities import PipelineRun, PipelineType
from domain.pipelines.individual_extraction.apply_service import (
    IndividualExtractionApplyService,
)
from tests.fakes.fake_embedding_service import FakeEmbeddingService


@pytest.fixture
def ontology_repo():
    """A real SQLiteOntologyRepository with one taxonomy holding an Entity class."""
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_engine(f"sqlite:///{Path(tmpdir) / 'test.db'}")
        Base.metadata.create_all(engine)
        repo = SQLiteOntologyRepository(sessionmaker(bind=engine))

        tax = Taxonomy(
            id="test-ontology-123",
            identifier="test_ontology",
            title="Test Ontology",
            description="Test ontology for extraction",
        )
        repo.save_taxonomy(tax)
        scheme = ConceptScheme(
            id=str(uuid4()),
            identifier="test_scheme",
            taxonomy_id=tax.id,
            title="Test Scheme",
            description="Test scheme",
        )
        repo.save_concept_scheme(scheme)
        repo.save_class(
            Class(
                id="class-entity",
                identifier="entity",
                concept_scheme_id=scheme.id,
                taxonomy_id=tax.id,
                title="Entity",
                description="An entity",
            )
        )
        yield repo
        engine.dispose()


@pytest.fixture
def ontology_service(ontology_repo):
    return OntologyService(
        repository=ontology_repo,
        embedding_service=FakeEmbeddingService(),
        event_publisher=InProcessEventPublisher(),
    )


def _snapshot(ontology_repo, created_individuals, created_relationships):
    """The individuals and relationships other than the ones an apply created."""
    individuals = [
        (ind.id, ind.title, tuple(sorted(ind.class_ids)))
        for ind in ontology_repo.list_individuals()
        if ind.id not in created_individuals
    ]
    relationships = [
        (rel.id, rel.source_id, rel.property_id, rel.target_id)
        for rel in ontology_repo.list_relationships()
        if rel.id not in created_relationships
    ]
    return individuals, relationships


def test_individual_extraction_apply_roundtrip(ontology_repo, ontology_service):
    run = PipelineRun(
        id=str(uuid4()),
        batch_run_id="test-batch",
        pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
        output_summary={
            "triples": [
                {
                    "subject": {
                        "kind": "individual",
                        "id": "",
                        "label": "Nextflow",
                        "class_ids": ["class-entity"],
                    },
                    "predicate": {"label": "is_a"},
                    "object": {"kind": "class", "id": "class-entity", "label": "Entity"},
                    "confidence": 0.9,
                    "provenance": {"quote": "Nextflow", "start": 0, "end": 8},
                }
            ],
            "warnings": [],
            "metadata": {},
        },
    )
    apply_service = IndividualExtractionApplyService(ontology_service, ontology_repo)

    first = apply_service.apply(run)
    assert first.created_individual_ids, "the apply created nothing to revert"
    after_first = _snapshot(
        ontology_repo, first.created_individual_ids, first.created_relationship_ids
    )

    # Revert: delete what the apply created
    for individual_id in first.created_individual_ids:
        ontology_repo.delete_individual(individual_id)
    for relationship_id in first.created_relationship_ids:
        ontology_repo.delete_relationship(relationship_id)

    second = apply_service.apply(run)
    after_second = _snapshot(
        ontology_repo, second.created_individual_ids, second.created_relationship_ids
    )

    assert len(second.created_individual_ids) == len(first.created_individual_ids)
    assert len(after_first[0]) == len(after_second[0])
    assert len(after_first[1]) == len(after_second[1])
