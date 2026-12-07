"""
Unit tests: what a source is extracted with. Each of its runs (individual
extraction, and schema extraction when asked) is selected as any run is: the
implementation and configuration named, or the registered defaults. An
implementation that is not registered, or that cannot extract a source, and a
configuration of another implementation are input errors that start no run.
The service puts no model in a run's input: the submitter stores each run with
its configuration's.
"""

from types import SimpleNamespace

import pytest

from domain.extraction.chunking import Heading
from domain.extraction.sources import Source, SourceKind
from domain.ontology.services import OntologyService
from domain.pipelines.entities import PipelineType
from domain.pipelines.individual_extraction.bootstrap import register_individual_extraction
from domain.pipelines.orchestration.noop import NoOpPipelineOrchestrator
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.pipelines.schema_extraction.bootstrap import register_schema_extraction
from domain.pipelines.selection import PipelineResolver
from domain.pipelines.source_extraction import SourceExtractionService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_event_publisher import FakeEventPublisher
from tests.fakes.fake_ontology_repository import FakeOntologyRepository
from tests.fakes.fake_proposal_repository import FakeChangeProposalRepository
from tests.fakes.fake_source_repository import FakeSourceRepository

TEXT = "The WRF555SDFZ is a refrigerator. It is made by Acme."


class RecordingSubmitter:
    """Records the runs it is asked to start instead of starting them."""

    def __init__(self) -> None:
        self.submitted: list[SimpleNamespace] = []

    def submit(self, pipeline_type, implementation_id, configuration_ref, input_data):
        run = SimpleNamespace(
            id=f"run-{len(self.submitted) + 1}",
            pipeline_type=pipeline_type,
            implementation_id=implementation_id,
            configuration_ref=configuration_ref,
            input_data=input_data,
        )
        self.submitted.append(run)
        return run


@pytest.fixture()
def repo():
    return FakeOntologyRepository()


@pytest.fixture()
def ontology(repo):
    return OntologyService(repo, FakeEmbeddingService(), FakeEventPublisher())


@pytest.fixture()
def registries():
    implementations = PipelineImplementationRegistry()
    configurations = PipelineConfigurationRegistry()
    register_individual_extraction(implementations, configurations)
    register_schema_extraction(implementations, configurations)
    # Every registered extraction implementation can extract a source; this one
    # stands in for one that reads pasted text only
    for pipeline_type in (PipelineType.INDIVIDUAL_EXTRACTION, PipelineType.SCHEMA_EXTRACTION):
        implementations.register_impl(pipeline_type, "text_only", NoOpPipelineOrchestrator)
        configurations.register(pipeline_type, "text_only", "text-only", {}, default=True)
    return implementations, configurations


@pytest.fixture()
def submitter():
    return RecordingSubmitter()


@pytest.fixture()
def source(ontology, repo):
    taxonomy = ontology.create_taxonomy(title="House")
    home = ontology.create_dataset(taxonomy.id, "home", "Home")
    return Source(
        taxonomy_id=taxonomy.id,
        dataset_id=home.id,
        kind=SourceKind.TEXT,
        title="Use and care guide",
        pages=1,
        chars=len(TEXT),
        text=TEXT,
        page_starts=[0],
    )


@pytest.fixture()
def service(registries, submitter, source, repo):
    implementations, configurations = registries
    sources = FakeSourceRepository()
    sources.save(source)
    return SourceExtractionService(
        sources=sources,
        ontology_repo=repo,
        resolver=PipelineResolver(implementations, configurations),
        submitter=submitter,
        runs=SimpleNamespace(list_source_runs=lambda source_ids: []),
        proposals=FakeChangeProposalRepository(),
    )


class TestImplementationChoice:
    def test_single_call_reads_a_source_when_none_is_named(self, service, submitter, source):
        service.extract(source.id, "home")

        [run] = submitter.submitted
        assert run.pipeline_type is PipelineType.INDIVIDUAL_EXTRACTION
        # The type's default implementation and that implementation's default configuration
        assert run.implementation_id == "single_call"
        assert run.configuration_ref == "extraction-single-call"

    def test_the_implementation_named_default_is_two_pass_and_still_reads_a_source(
        self, service, submitter, source
    ):
        # The id "default" is the two-pass implementation's name, not the type's default
        service.extract(source.id, "home", implementation_id="default")

        [run] = submitter.submitted
        assert run.implementation_id == "default"
        assert run.configuration_ref == "extraction-default"

    def test_a_named_implementation_runs_with_its_own_configuration(
        self, service, submitter, source, registries
    ):
        runs = service.extract(source.id, "home", implementation_id="find_then_type").runs

        [run] = submitter.submitted
        assert runs == [run]
        assert run.implementation_id == "find_then_type"
        assert run.configuration_ref == "extraction-find-then-type"
        assert run.input_data["source_id"] == source.id

    def test_a_long_source_with_no_headings_warns_the_sections_are_unseen(self, service, source):
        source.text = "the word " * 2500
        service._sources.save(source)

        started = service.extract(source.id, "home")

        assert len(started.warnings) == 1
        assert "no headings detected" in started.warnings[0]

    def test_a_long_source_with_headings_warns_of_nothing(self, service, source):
        source.text = "the word " * 2500
        source.headings = [Heading(start=i * 100, title=f"Part {i}", level=1) for i in range(3)]
        service._sources.save(source)

        assert service.extract(source.id, "home").warnings == []

    def test_a_source_that_is_not_english_warns_the_skip_does_not_support_it(self, service, source):
        # #1791: a French source would otherwise be skipped whole as another language
        source.text = (
            "Le présent document décrit l'architecture du système. Les données sont stockées"
            " dans une base de données et les services communiquent par des files de messages."
        ) * 3
        service._sources.save(source)

        started = service.extract(source.id, "home")

        [warning] = started.warnings
        assert "doesn't look like English" in warning

    def test_no_warning_when_the_skip_is_off(self, service, source):
        source.text = "word " * 5000
        service._sources.save(source)

        assert service.extract(source.id, "home", skip_boilerplate=False).warnings == []

    def test_the_runs_input_names_no_model_of_its_own(self, service, submitter, source):
        # The service names none: the submitter stores each run with its
        # configuration's (PipelineSelection.run_input)
        service.extract(source.id, "home", schema=True)

        individual, schema = submitter.submitted
        for run in (individual, schema):
            assert not {"model", "temperature", "max_tokens"} & set(run.input_data)

    def test_a_named_configuration_of_the_implementation_is_used(
        self, service, submitter, source, registries
    ):
        _, configurations = registries
        configurations.register(
            PipelineType.INDIVIDUAL_EXTRACTION,
            "find_then_type",
            "find-then-type-other-model",
            {"provider": "anthropic", "model": "another-model"},
        )

        service.extract(
            source.id,
            "home",
            configuration_ref="find-then-type-other-model",
            implementation_id="find_then_type",
        )

        [run] = submitter.submitted
        assert run.implementation_id == "find_then_type"
        assert run.configuration_ref == "find-then-type-other-model"

    def test_another_configuration_of_the_named_implementation_is_used(
        self, service, submitter, source, registries
    ):
        _, configurations = registries
        configurations.register(PipelineType.INDIVIDUAL_EXTRACTION, "default", "two-pass-other", {})
        service.extract(
            source.id,
            "home",
            configuration_ref="two-pass-other",
            implementation_id="default",
        )

        [run] = submitter.submitted
        assert run.implementation_id == "default"
        assert run.configuration_ref == "two-pass-other"

    def test_an_unknown_implementation_is_an_input_error(self, service, submitter, source):
        with pytest.raises(ValueError, match="'no_such'.*default, find_then_type"):
            service.extract(source.id, "home", implementation_id="no_such")

        assert submitter.submitted == []

    def test_an_implementation_that_cannot_extract_a_source_is_an_input_error(
        self, service, submitter, source
    ):
        # text_only is registered for individual extraction but reads pasted text only
        with pytest.raises(ValueError, match="'text_only'.*can extract a source"):
            service.extract(source.id, "home", implementation_id="text_only")

        assert submitter.submitted == []

    @pytest.mark.parametrize(
        "implementation_id, configuration_ref",
        [
            # Its own configuration: registered, so only the implementation check refuses it
            ("text_only", "text-only"),
            ("no_such", "extraction-default"),
            ("no_such", "no-such-configuration"),
        ],
    )
    def test_naming_a_configuration_does_not_let_such_an_implementation_through(
        self, service, submitter, source, implementation_id, configuration_ref
    ):
        with pytest.raises(
            ValueError,
            match=f"'{implementation_id}' is not an individual-extraction implementation that"
            r" can extract a source \(one of: default, find_then_type, single_call\)",
        ):
            service.extract(
                source.id,
                "home",
                configuration_ref=configuration_ref,
                implementation_id=implementation_id,
            )

        assert submitter.submitted == []

    @pytest.mark.parametrize(
        "implementation_id, configuration_ref",
        [
            ("find_then_type", "extraction-default"),
            ("default", "extraction-find-then-type"),
            # Nothing named is single-call, so two-pass's configuration is another's
            (None, "extraction-default"),
            ("find_then_type", "no-such-configuration"),
        ],
    )
    def test_a_configuration_of_another_implementation_is_an_input_error(
        self, service, submitter, source, implementation_id, configuration_ref
    ):
        with pytest.raises(ValueError, match=f"'{configuration_ref}' is (not )?a configuration"):
            service.extract(
                source.id,
                "home",
                configuration_ref=configuration_ref,
                implementation_id=implementation_id,
            )

        assert submitter.submitted == []

    def test_a_disabled_configuration_starts_no_run(self, service, submitter, source, registries):
        _, configurations = registries
        configurations.register(
            PipelineType.INDIVIDUAL_EXTRACTION,
            "default",
            "two-pass-other",
            {"model": "m", "enabled": False},
        )

        with pytest.raises(ValueError, match="is disabled"):
            service.extract(
                source.id,
                "home",
                configuration_ref="two-pass-other",
                implementation_id="default",
            )

        assert submitter.submitted == []

    def test_a_disabled_default_starts_no_run_when_no_configuration_is_named(
        self, service, submitter, source, registries
    ):
        # What the Extract page sends when an implementation has no enabled
        # configuration to offer: no configuration at all
        _, configurations = registries
        configurations.register(
            PipelineType.INDIVIDUAL_EXTRACTION,
            "find_then_type",
            "extraction-find-then-type",
            {"model": "m", "enabled": False},
            default=True,
        )

        with pytest.raises(
            ValueError,
            match="No configuration was named and the default one, 'extraction-find-then-type',"
            ".*is disabled \\(the implementation has no enabled configuration\\)",
        ):
            service.extract(source.id, "home", implementation_id="find_then_type")

        assert submitter.submitted == []

    def test_schema_extraction_is_not_the_named_implementations(self, service, submitter, source):
        service.extract(source.id, "home", schema=True, implementation_id="find_then_type")

        individual, schema = submitter.submitted
        assert individual.implementation_id == "find_then_type"
        assert schema.pipeline_type is PipelineType.SCHEMA_EXTRACTION
        assert schema.implementation_id == "default"
        assert schema.configuration_ref == "schema-extraction-default"
        assert individual.input_data["extraction_id"] == schema.input_data["extraction_id"]


class TestSchemaRunChoice:
    def test_the_schema_run_can_name_its_configuration(
        self, service, submitter, source, registries
    ):
        _, configurations = registries
        configurations.register(
            PipelineType.SCHEMA_EXTRACTION, "default", "schema-other-model", {"model": "another"}
        )

        service.extract(
            source.id, "home", schema=True, schema_configuration_ref="schema-other-model"
        )

        _, schema = submitter.submitted
        assert schema.implementation_id == "default"
        assert schema.configuration_ref == "schema-other-model"

    def test_a_schema_implementation_that_cannot_extract_a_source_starts_no_run(
        self, service, submitter, source
    ):
        # text_only is registered for schema extraction but proposes nothing from a source
        with pytest.raises(
            ValueError, match=r"'text_only'.*can extract a source \(one of: default\)"
        ):
            service.extract(source.id, "home", schema=True, schema_implementation_id="text_only")

        assert submitter.submitted == []

    def test_a_schema_choice_is_not_checked_when_no_schema_run_is_asked(
        self, service, submitter, source
    ):
        service.extract(source.id, "home", schema_implementation_id="no_such")

        [run] = submitter.submitted
        assert run.pipeline_type is PipelineType.INDIVIDUAL_EXTRACTION
