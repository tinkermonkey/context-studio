"""
Integration tests for Individual Extraction pipeline.

Tests verify:
1. What individual extraction registers: single_call (the default) and
   find_then_type
2. A run with no text is an input error
3. IndividualExtractionRun rows persisted with source_text_hash and lineage
4. The hand-authored, corpus-derived and canon fixtures are there, kept as data

How each implementation extracts is in its own tests; how well, in the
extraction benchmark (scripts/benchmark_replay.py).
"""

import asyncio
import hashlib
import json
import tempfile
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.extraction_repo import SQLiteExtractionRepository
from adapters.persistence.sqlite.extraction_run_repo import (
    SQLiteExtractionRunRepository,
)
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from domain.extraction.services import ExtractionService
from domain.ontology.entities import Class, ConceptScheme, Taxonomy
from domain.pipelines.entities import IndividualExtractionRun, PipelineType
from domain.pipelines.exceptions import PipelineInputError
from domain.pipelines.individual_extraction import (
    IndividualExtractionState,
    register_individual_extraction,
)
from domain.pipelines.individual_extraction.find_then_type import FindThenTypeOrchestrator
from domain.pipelines.individual_extraction.single_call import SingleCallOrchestrator
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from tests.fakes.canon_aware_fake_llm import CanonAwareFakeLLMProvider
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_llm_provider import FakeLLMProvider
from tests.fakes.fake_nlp_processor import FakeNLPProcessor
from tests.fakes.fake_reference_source import FakeReferenceSource
from tests.utils.canon_assertions import load_canon
from tests.utils.parent_rows import create_batch_row

# Fixture loading utilities
FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "pipelines" / "individual_extraction"

# Canon (software-architecture gold corpus) shared between the test cycle and
# the demo dataset loader.
CANON_DIR = (
    Path(__file__).parent.parent.parent.parent / "datafiles" / "canon" / "software_architecture"
)


def load_all_fixtures() -> list[dict]:
    """Load all legacy fixture files from the fixtures directory."""
    fixtures = []
    for fixture_file in sorted(FIXTURES_DIR.glob("fixture_*.json")):
        with open(fixture_file, "r") as f:
            fixtures.append(json.load(f))
    return fixtures


@pytest.fixture
def temp_db():
    """Create a temporary SQLite database for integration tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        db_url = f"sqlite:///{db_path}"

        engine = create_engine(db_url)
        Base.metadata.create_all(engine)

        yield db_url


@pytest.fixture
def session_factory(temp_db):
    """Create a session factory for the temporary database."""
    engine = create_engine(temp_db)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal


@pytest.fixture
def ontology_repo(session_factory):
    """Create a real SQLiteOntologyRepository with test data."""
    repo = SQLiteOntologyRepository(session_factory)

    # Create ontology with classes for testing. Post-migration f319bb8dc961
    # requires identifier slugs on taxonomy / concept_scheme / class.
    tax = Taxonomy(
        id=str(uuid4()),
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

    person_class = Class(
        id=str(uuid4()),
        identifier="person",
        concept_scheme_id=scheme.id,
        taxonomy_id=tax.id,
        title="Person",
        description="A person",
    )
    company_class = Class(
        id=str(uuid4()),
        identifier="company",
        concept_scheme_id=scheme.id,
        taxonomy_id=tax.id,
        title="Company",
        description="An organization",
    )

    repo.save_class(person_class)
    repo.save_class(company_class)

    yield repo


@pytest.fixture
def extraction_service(ontology_repo, session_factory):
    """Create ExtractionService with fake adapters."""
    embedding_service = FakeEmbeddingService()
    event_publisher = InProcessEventPublisher()
    extraction_repo = SQLiteExtractionRepository(session_factory)
    extraction_run_repo = SQLiteExtractionRunRepository(session_factory)

    # Use a fake LLM provider with structured response
    llm_response = """{
        "triples": [
            {
                "subject": {"kind": "individual", "id": "john_doe", "label": "John Doe"},
                "predicate": {"kind": "property", "id": "works_for", "label": "works_for"},
                "object": {"kind": "individual", "id": "acme_corp", "label": "ACME Corp"},
                "confidence": 0.95,
                "provenance": [0, 50]
            }
        ]
    }"""

    service = ExtractionService(
        ontology_repo=ontology_repo,
        embedding_service=embedding_service,
        llm=FakeLLMProvider(response_content=llm_response),
        nlp=FakeNLPProcessor(),
        reference_sources=[FakeReferenceSource()],
        event_publisher=event_publisher,
        extraction_repo=extraction_repo,
        extraction_run_repo=extraction_run_repo,
    )
    return service


@pytest.fixture
def impl_registry():
    """Create initialized implementation registry."""
    registry = PipelineImplementationRegistry()
    # Individual extraction will be registered by bootstrap below
    return registry


@pytest.fixture
def config_registry():
    """Create initialized configuration registry."""
    return PipelineConfigurationRegistry()


@pytest.fixture
def registered_extraction(impl_registry, config_registry):
    """Register individual extraction pipeline with both registries."""
    register_individual_extraction(
        impl_registry=impl_registry,
        config_registry=config_registry,
    )
    return impl_registry, config_registry


@pytest.fixture
def pipeline_run_repo(session_factory):
    """Create a PipelineRepository for persisting runs."""
    return PipelineRepository(session_factory)


class TestIndividualExtractionRegistration:
    """What individual extraction registers (#2182 removed the two-pass implementation)."""

    def test_single_call_and_find_then_type_are_the_implementations(self, registered_extraction):
        impl_registry, _ = registered_extraction

        assert impl_registry.list_by_type(PipelineType.INDIVIDUAL_EXTRACTION) == {
            "find_then_type": FindThenTypeOrchestrator,
            "single_call": SingleCallOrchestrator,
        }
        assert impl_registry.get(PipelineType.INDIVIDUAL_EXTRACTION, "default") is None

    def test_single_call_is_the_types_default(self, registered_extraction):
        """A run that names nothing uses single-call; find-then-type stays selectable."""
        impl_registry, config_registry = registered_extraction

        assert impl_registry.default_implementation(PipelineType.INDIVIDUAL_EXTRACTION) == (
            "single_call"
        )
        assert (
            config_registry.default_configuration(PipelineType.INDIVIDUAL_EXTRACTION, "single_call")
            == "extraction-single-call"
        )
        assert (
            config_registry.default_configuration(
                PipelineType.INDIVIDUAL_EXTRACTION, "find_then_type"
            )
            == "extraction-find-then-type"
        )


class TestOrchestratorExecution:
    """Test orchestrator.execute() direct method invocation."""

    def test_orchestrator_execute_rejects_missing_text(self, extraction_service):
        """A run with no text is an input error, before any model call."""
        llm_provider = FakeLLMProvider()
        orchestrator = FindThenTypeOrchestrator(
            llm_provider=llm_provider,
            extraction_service=extraction_service,
        )

        state = IndividualExtractionState(
            run_id=str(uuid4()),
            pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
            input_data={
                "text": "",
                "ontology_id": "test-ontology",
                "model": "claude-opus-4-7",
            },
        )

        with pytest.raises(PipelineInputError, match="text is required"):
            asyncio.run(orchestrator.execute(state))


class TestCorpusFixtures:
    """The hand-authored and corpus-derived fixtures, kept as data."""

    def test_cross_paper_fixtures_loaded(self):
        """Verify all hand-authored fixtures are available."""
        fixtures = load_all_fixtures()
        assert len(fixtures) >= 5, f"Expected at least 5 fixtures, found {len(fixtures)}"

        fixture_names = [f["name"] for f in fixtures]
        assert "paper_1" in fixture_names
        assert "paper_2" in fixture_names
        assert "paper_5" in fixture_names

    def test_corpus_derived_fixtures_loaded(self):
        """Verify corpus-derived fixtures are available."""
        fixtures = load_all_fixtures()
        fixture_names = [f["name"] for f in fixtures]

        # Check for corpus-derived fixtures
        expected_corpus_fixtures = [
            "cloud_provisioning_paper",
            "crdt_networks_paper",
            "kubernetes_energy_monitoring",
        ]

        for fixture_name in expected_corpus_fixtures:
            assert (
                fixture_name in fixture_names
            ), f"Corpus-derived fixture '{fixture_name}' not found in {fixture_names}"


class TestIndividualExtractionRunPersistence:
    """Test IndividualExtractionRun persistence with correct fields."""

    def test_individual_extraction_run_created_with_source_text_hash(self, pipeline_run_repo):
        """IndividualExtractionRun can be created with source_text_hash field."""
        batch_run_id = str(uuid4())
        source_text = "John Doe works for ACME Corp."
        source_text_hash = hashlib.sha256(source_text.encode()).hexdigest()

        # Create a run through the repository
        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, batch_run_id),
            pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
            implementation_id="default",
            configuration_ref="extraction-default:1",
            configuration_slug="extraction-default",
            configuration_version=1,
            specific_data={
                "source_text_hash": source_text_hash,
                "source_document_uri": "test://paper-1.txt",
            },
        )

        # Verify the run was created with IndividualExtractionRun type
        assert isinstance(run, IndividualExtractionRun)
        assert run.source_text_hash == source_text_hash
        assert run.source_document_uri == "test://paper-1.txt"
        assert run.batch_run_id == batch_run_id

    def test_individual_extraction_run_persisted_to_database(
        self, pipeline_run_repo, session_factory
    ):
        """IndividualExtractionRun row is persisted and can be retrieved."""
        batch_run_id = str(uuid4())
        source_text = "Jane Smith researches machine learning."
        source_text_hash = hashlib.sha256(source_text.encode()).hexdigest()
        str(uuid4())

        # Create and persist a run
        run = pipeline_run_repo.create(
            batch_run_id=create_batch_row(pipeline_run_repo._session_factory, batch_run_id),
            pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
            implementation_id="default",
            configuration_ref="extraction-default:1",
            configuration_slug="extraction-default",
            configuration_version=1,
            specific_data={
                "source_text_hash": source_text_hash,
                "source_document_uri": "test://paper-2.txt",
            },
        )

        # Retrieve the run from the database using a new session
        from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository

        repo2 = PipelineRepository(session_factory)
        retrieved_run = repo2.get(run.id)

        # Verify the retrieved run has the correct fields
        assert retrieved_run is not None
        assert retrieved_run.source_text_hash == source_text_hash
        assert retrieved_run.source_document_uri == "test://paper-2.txt"
        assert retrieved_run.batch_run_id == batch_run_id
        assert retrieved_run.pipeline_type == PipelineType.INDIVIDUAL_EXTRACTION

    def test_multiple_individual_extraction_runs(self, pipeline_run_repo):
        """Multiple IndividualExtractionRuns can be created with different batch IDs."""
        texts = [
            "John Doe works at MIT.",
            "Jane Smith works at Stanford.",
            "Bob Johnson works at Berkeley.",
        ]

        created_runs = []
        for i, text in enumerate(texts):
            batch_run_id = str(uuid4())
            text_hash = hashlib.sha256(text.encode()).hexdigest()
            run = pipeline_run_repo.create(
                batch_run_id=create_batch_row(pipeline_run_repo._session_factory, batch_run_id),
                pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
                implementation_id="default",
                configuration_ref="extraction-default:1",
                configuration_slug="extraction-default",
                configuration_version=1,
                specific_data={
                    "source_text_hash": text_hash,
                    "source_document_uri": f"test://paper-{i+1}.txt",
                },
            )
            created_runs.append(run)

        # All runs should be IndividualExtractionRuns
        assert len(created_runs) == 3
        for i, run in enumerate(created_runs):
            assert run.pipeline_type == PipelineType.INDIVIDUAL_EXTRACTION
            assert run.source_text_hash != ""
            assert f"paper-{i+1}.txt" in run.source_document_uri


# ---------------------------------------------------------------------------- #
# Canon-driven assertions                                                      #
# ---------------------------------------------------------------------------- #
#
# The software-architecture canon is gold data: these check the corpus itself
# and that the canon-aware fake (which answers a paper's prompt with its gold
# triples) loads every paper.


@pytest.fixture(scope="module")
def canon_bundle():
    """Parsed canon directory (master slice + paper fixtures)."""
    assert CANON_DIR.is_dir(), f"Canon directory missing: {CANON_DIR}"
    return load_canon(CANON_DIR)


class TestCanonCorpus:
    """The software-architecture canon's papers and gold."""

    def test_canon_corpus_loads_with_minimum_papers(self, canon_bundle):
        """At least the seminal 5 papers must be present; 15 is the full Phase 1 target."""
        papers_found = len(canon_bundle.papers)
        assert papers_found >= 5, (
            f"Canon corpus underpopulated: found {papers_found} papers, " f"expected ≥5"
        )
        # Sanity check on master slice integrity.
        assert len(canon_bundle.canon["taxonomies"]) >= 1
        assert len(canon_bundle.canon["concept_schemes"]) >= 5
        assert len(canon_bundle.canon["class_hierarchy"]) >= 20

    def test_fake_llm_loaded_every_paper(self, canon_bundle):
        """Every paper fixture must be loadable by the canon-aware fake."""
        fake = CanonAwareFakeLLMProvider(CANON_DIR)
        loaded = set(fake.loaded_paper_names)
        expected = set(canon_bundle.papers.keys())
        assert loaded == expected, (
            f"Fake loaded {len(loaded)} papers, canon has {len(expected)}. "
            f"Missing from fake: {expected - loaded}"
        )

    def test_cross_paper_term_service_appears_across_corpus(self, canon_bundle):
        """
        Multi-sense check: the 'service' term must be present in at least two
        canon papers (Fielding REST and Fowler microservices). This is a
        sanity check on the corpus itself — if the term collapses out of the
        gold, the multi-sense disambiguation tests in later phases will silently
        pass.
        """
        appearances = [
            name
            for name, paper in canon_bundle.papers.items()
            if "service" in paper.get("multi_sense_terms_present", [])
        ]
        assert (
            len(appearances) >= 2
        ), f"'service' multi-sense token expected in ≥2 papers, found in {appearances}"
