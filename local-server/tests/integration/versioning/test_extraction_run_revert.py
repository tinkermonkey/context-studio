"""
Integration test: an extraction run can be reverted.

An extraction run, an individual-extraction pipeline run saved to SQLite,
whose ExtractionCompleted event goes through the real ChangeEventRecorder
records one change event, an ``extraction_result`` CREATE tagged with the run
id. Reverting the run must succeed, leave that event and the run's record in
place, and not touch the graph caches.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import tempfile
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.events.change_recorder import ChangeEventRecorder
from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.extraction.events import ExtractionCompleted
from domain.ontology.entities import Class, ConceptScheme, Taxonomy
from domain.ontology.events import GraphInvalidated
from domain.pipelines.entities import PipelineType
from domain.versioning.revert_service import RevertService
from domain.versioning.value_objects import ChangeOperation
from tests.fakes.fake_event_publisher import FakeEventPublisher
from tests.utils.parent_rows import create_batch_row

TAXONOMY_ID = "tx-extract"


@pytest.fixture(params=["plain", "atomic"])
def session_factory(request):
    """Plain sessions, or the shared factory app.py uses so the revert runs in one transaction."""
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine)
        yield SharedSessionFactory(factory) if request.param == "atomic" else factory
        engine.dispose()


@pytest.fixture()
def ontology_repo(session_factory):
    repo = SQLiteOntologyRepository(session_factory=session_factory)
    repo.save_taxonomy(Taxonomy(id=TAXONOMY_ID, identifier="extract_tax", title="Extract"))
    repo.save_concept_scheme(
        ConceptScheme(id="cs-extract", taxonomy_id=TAXONOMY_ID, identifier="cs", title="CS")
    )
    repo.save_class(
        Class(
            id="cls-person",
            concept_scheme_id="cs-extract",
            taxonomy_id=TAXONOMY_ID,
            identifier="person",
            title="Person",
        )
    )
    return repo


@pytest.fixture()
def change_repo(session_factory):
    return SQLiteChangeRepository(session_factory=session_factory)


@pytest.fixture()
def pipeline_run_repo(session_factory):
    return PipelineRepository(session_factory)


@pytest.fixture()
def completed_run(change_repo, pipeline_run_repo, session_factory):
    """An individual-extraction run whose completion event the recorder logged."""
    run = pipeline_run_repo.create(
        batch_run_id=create_batch_row(session_factory),
        pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
        implementation_id="single_call",
        configuration_ref="extraction-single-call:1",
        configuration_slug="extraction-single-call",
        configuration_version=1,
        specific_data={"source_text_hash": "0" * 64, "source_document_uri": None},
    )
    publisher = InProcessEventPublisher()
    recorder = ChangeEventRecorder(change_repo)
    publisher.subscribe(ExtractionCompleted, recorder.on_extraction_completed)
    failures = publisher.publish(
        ExtractionCompleted(result_id=run.id, entity_count=0, duration_ms=0, batch_run_id=run.id)
    )
    assert failures == []
    return run.id


def test_revert_extraction_run(
    completed_run, change_repo, ontology_repo, pipeline_run_repo, session_factory
):
    """Reverting a completed extraction run succeeds and changes nothing."""
    events = change_repo.get_changes(limit=None).events
    assert len(events) == 1
    run_id = events[0].batch_run_id
    assert run_id == completed_run
    assert run_id == events[0].entity_id
    assert events[0].operation == ChangeOperation.CREATE

    publisher = FakeEventPublisher()
    scope = (
        SqliteTransactionScope(session_factory)
        if isinstance(session_factory, SharedSessionFactory)
        else None
    )
    revert_service = RevertService(
        change_repo, ontology_repo, event_publisher=publisher, transaction_scope=scope
    )
    result = revert_service.revert_with_summary(run_id)

    assert result.events_reverted == 0
    run_events = change_repo.get_changes(batch_run_id=run_id, limit=None).events
    assert [e.id for e in run_events] == [events[0].id]
    assert pipeline_run_repo.get(run_id) is not None
    assert ontology_repo.get_class("cls-person") is not None
    assert publisher.get_events_of_type(GraphInvalidated) == []
