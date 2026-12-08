"""
Asking litmus tests when single-call extraction types individuals (#1997),
over real SQLite (the ontology, the litmus library, proposals), the
background run executor and the real orchestrator, with a fake extraction
port and a decision model that replays its answers.

A kept test sits on Appliance (toward) and Business (away). The single call
types the guide's model as a Business; the test, asked about its passage,
points to Appliance. The proposal's create carries the answers as evidence
and the suggestion, keeps the class the extraction gave it, and the review
response reads the advice back. The run records what asking cost.
"""

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.litmus_repo import SQLiteLitmusRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.persistence.sqlite.source_repo import SQLiteSourceRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory
from adapters.pipelines.run_executor import BackgroundRunExecutor
from adapters.sources.file_store import LocalSourceFileStore
from adapters.sources.readers import source_readers
from adapters.web.schemas.proposals import _operation
from adapters.web.sources_routes import router
from domain.extraction.attribute_values import AttributeValuesResult
from domain.extraction.entities import FoundIndividual, Mention
from domain.extraction.sources import SourceService
from domain.litmus.advice import LitmusAdvisor, advice_from_evidence
from domain.litmus.services import LitmusService
from domain.litmus.value_objects import KeepRule
from domain.pipelines.entities import PipelineRunStatus
from domain.pipelines.individual_extraction.bootstrap import register_individual_extraction
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.pipelines.source_extraction import SourceExtractionService
from tests.fakes.fake_decision_model import FakeDecisionModel, FakeDecisionModels
from tests.fakes.fake_source_repository import FakePageFetcher
from tests.integration.sources.test_source_extraction import (  # noqa: F401 - fixtures
    add_pdf,
    factory,
    finished,
    house,
    parts,
    wait_for,
)
from tests.unit.domain.pipelines.test_schema_extraction_orchestrator import _MockLLM

QUESTION = "Is it a machine in the home?"


class SingleCallExtraction:
    """The single call types the guide's model as a Business; nothing is related."""

    def _result(self, **fields):
        return SimpleNamespace(
            warnings=[],
            metadata={"tokens_used": 1},
            failure_reason=None,
            incomplete_response=False,
            provider_failed=False,
            provider_refused=False,
            **fields,
        )

    def find_individuals(self, text, ontology_id, model, temperature, **_):
        quote = "The WRF555SDFZ is a Microservice."
        individuals = []
        if quote in text:
            start = text.index(quote)
            individuals.append(
                FoundIndividual(
                    Mention("WRF555SDFZ", "thing", quote, start, start + len(quote)), "Business"
                )
            )
        return self._result(individuals=individuals)

    def fill_attributes(self, targets, ontology_id, model, temperature, **_):
        """No class of the fake ontology has attributes."""
        return AttributeValuesResult()

    def relate(self, text, typing_triples, ontology_id, model, temperature, **_):
        return self._result(triples=[])

    def recognize(self, triples, ontology_id, dataset_id=None):
        return triples


@pytest.fixture()
def litmus(factory, parts, house):  # noqa: F811 - fixtures
    service = LitmusService(
        SQLiteLitmusRepository(SharedSessionFactory(factory)), parts.repo, InProcessEventPublisher()
    )
    classes = {c.title: c.id for c in parts.repo.list_classes(taxonomy_id=house["taxonomy"])}
    test = service.create_test(
        taxonomy_id=house["taxonomy"], identifier="a_machine", question=QUESTION
    )
    for title, polarity in (("Appliance", "toward"), ("Business", "away")):
        service.create_attachment(
            test_id=test.id, entity_kind="class", entity_id=classes[title], polarity=polarity
        )
    service.record_measurement(
        test.id, question=QUESTION, agreement=1.0, examples=10, keep_rule=KeepRule()
    )
    return SimpleNamespace(service=service, test=test, classes=classes)


@pytest.fixture()
def decision_model():
    # The answer recorded for the guide's passage
    return FakeDecisionModel(
        "clef", p_yes_by_state={"The WRF555SDFZ is a Microservice.": 0.88}, cost_usd=0.0004
    )


@pytest.fixture()
def app(tmp_path, factory, parts, litmus, decision_model):  # noqa: F811 - fixtures
    implementations = PipelineImplementationRegistry()
    configurations = PipelineConfigurationRegistry()
    register_individual_extraction(implementations, configurations)
    runs = PipelineRepository(factory)
    executor = BackgroundRunExecutor(
        runs=runs,
        batches=BatchRepository(factory),
        implementations=implementations,
        configurations=configurations,
        llm_provider=_MockLLM(),
        app_state=SimpleNamespace(
            extraction_service=SingleCallExtraction(),
            ontology_repo=parts.repo,
            proposal_service=parts.proposals,
            litmus_advisor=LitmusAdvisor(
                litmus.service, parts.repo, FakeDecisionModels(decision_model)
            ),
        ),
        poll_seconds=0.05,
    )
    sources = SQLiteSourceRepository(factory)
    app = FastAPI()
    app.include_router(router)
    app.state.source_service = SourceService(
        sources=sources,
        ontology_repo=parts.repo,
        readers=source_readers(),
        fetcher=FakePageFetcher(),
        files=LocalSourceFileStore(tmp_path / "sources"),
    )
    app.state.source_extraction_service = SourceExtractionService(
        sources=sources,
        ontology_repo=parts.repo,
        resolver=executor.resolver,
        submitter=executor,
        runs=runs,
        proposals=parts.proposals_repo,
    )
    app.state.executor = executor
    app.state.runs = runs
    yield app
    executor.stop()


def test_a_single_call_run_proposes_its_individuals_with_litmus_advice(
    app, parts, house, litmus, decision_model  # noqa: F811 - fixtures
):
    client = TestClient(app)
    source = add_pdf(client, house)
    response = client.post(f"/api/sources/{source['id']}/extract", json={"dataset": "home"})
    assert response.status_code == 202, response.text
    [run] = response.json()["runs"]
    app.state.executor.start()
    done = wait_for(lambda: finished(app, run["run_id"]))

    assert done.status is PipelineRunStatus.COMPLETED, done.failure_reason
    assert done.implementation_id == "single_call"
    # The test was asked once, about the passage, with its question
    [(state, questions)] = decision_model.calls
    assert state == "The WRF555SDFZ is a Microservice."
    assert [q.instructions for q in questions.values()] == [QUESTION]

    [operation] = parts.proposals.get(done.proposal_id).operations
    # Advice never retypes: the create keeps the extraction's class
    assert operation.fields["class_ids"] == [litmus.classes["Business"]]
    advice = advice_from_evidence(operation.evidence)
    assert advice.decision_model == "clef"
    assert advice.typed_class_id == litmus.classes["Business"]
    assert advice.suggested_class_id == litmus.classes["Appliance"]
    [answer] = advice.answers
    assert (answer.test_id, answer.p_yes, answer.answer) == (litmus.test.id, 0.88, True)

    # The review reads it back
    read = _operation(operation, False, None, None).litmus
    assert read.suggested_class_id == litmus.classes["Appliance"]
    assert read.answers[0].question == QUESTION
    assert read.answers[0].toward == [litmus.classes["Appliance"]]
    assert read.answers[0].away == [litmus.classes["Business"]]

    # What asking cost is recorded on the run
    litmus_cost = done.output_summary["metadata"]["litmus"]
    assert {k: litmus_cost[k] for k in ("decision_model", "asked", "failed", "suggested")} == {
        "decision_model": "clef",
        "asked": 1,
        "failed": 0,
        "suggested": 1,
    }
    assert litmus_cost["cost_usd"] == pytest.approx(0.0004)
