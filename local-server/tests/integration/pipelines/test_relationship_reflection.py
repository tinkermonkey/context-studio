"""
Integration tests for the schema relationship reflection pipeline (#1410), run
through the background executor on real SQLite with the pinned DR spec (0.8.4)
bundle imported as a corpus: the run asks every relationship type in scope its
sorting questions (a scripted decision model, no network), records progress,
cost and latency, and links the one change proposal it makes; the proposed
retarget applies as any update does.
"""

import re
import tempfile
import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.pipelines.run_executor import BackgroundRunExecutor
from domain.decision.value_objects import ChoiceAnswer
from domain.ontology.services import OntologyService
from domain.pipelines.entities import PipelineRunStatus, PipelineType
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.pipelines.schema_relationship_reflection import (
    register_schema_relationship_reflection,
)
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationStatus, OperationType, ProposalSource
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_llm_provider import FakeLLMProvider
from tests.integration.pipelines._harness.dr_spec import (
    DR_SPEC_TAXONOMY_IDENTIFIER,
    import_dr_spec_bundle,
    pinned_dr_spec_bundle,
)
from tests.utils.change_recording import wire_change_recorder

RETARGETED = "operation_delivers_response"
KEPT = "operation_aggregates_parameter"
_TRIPLE = re.compile(r"The catalog says '(\S+) (\S+) (\S+)'")


class RetargetingModel:
    """
    Keeps every relationship type except `retarget` (a 'source predicate target'
    string), whose best target is `new_target`.
    """

    name = "scripted"
    is_configured = True

    def __init__(self, retarget, new_target):
        self.retarget = retarget
        self.new_target = new_target
        self.calls = 0

    def decide(self, state, questions):
        self.calls += 1
        source, predicate, target = _TRIPLE.search(questions["source_for"].instructions).groups()
        current = {"source_for": source, "target_for": target, "predicate_for": predicate}
        if f"{source} {predicate} {target}" == self.retarget:
            current["target_for"] = self.new_target
        out = {}
        for name, question in questions.items():
            options = list(question.options())
            choice = current[name]
            out[name] = ChoiceAnswer(
                choice=choice,
                probabilities={o: 0.9 if o == choice else 0.1 / len(options) for o in options},
                model=self.name,
                latency_ms=25.0,
                cost_usd=0.0001,
            )
        return out

    async def decide_async(self, state, questions):
        return self.decide(state, questions)


class Models:
    def __init__(self, model):
        self.model = model

    def get(self, name=None):
        return self.model

    def describe(self):
        return []


@pytest.fixture(scope="module")
def spec_db():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "spec.db"
        engine = create_local_db_engine(f"sqlite:///{path}")
        Base.metadata.create_all(engine)
        repo = SQLiteOntologyRepository(session_factory=sessionmaker(bind=engine))
        import_dr_spec_bundle(
            sessionmaker(bind=engine), FakeEmbeddingService(), pinned_dr_spec_bundle()
        )
        # DR mirrors this taxonomy: only its client, over MCP, may run the reflection
        taxonomy = repo.get_by_identifier(DR_SPEC_TAXONOMY_IDENTIFIER)
        repo.save_taxonomy(replace(taxonomy, mirrored=True))
        engine.dispose()
        yield path


@pytest.fixture()
def world(spec_db, tmp_path):
    db = tmp_path / "local.db"
    db.write_bytes(spec_db.read_bytes())
    engine = create_local_db_engine(f"sqlite:///{db}")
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
    yield SimpleNamespace(
        session_factory=session_factory, repo=repo, proposals=proposals, engine=engine
    )
    engine.dispose()


def by_identifier(repo):
    return {p.identifier: p for p in repo.list_property_definitions(limit=None)}


def make_executor(world, model):
    implementations = PipelineImplementationRegistry()
    configurations = PipelineConfigurationRegistry()
    register_schema_relationship_reflection(implementations, configurations)
    return BackgroundRunExecutor(
        runs=PipelineRepository(world.session_factory),
        batches=BatchRepository(world.session_factory),
        implementations=implementations,
        configurations=configurations,
        llm_provider=FakeLLMProvider(),
        app_state=SimpleNamespace(
            ontology_repo=world.repo,
            decision_models=Models(model),
            proposal_service=world.proposals,
        ),
        poll_seconds=0.05,
    )


def wait_for_end(runs, run_id, timeout=60.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        run = runs.get(run_id)
        if run.status not in (PipelineRunStatus.PENDING, PipelineRunStatus.RUNNING):
            return run
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_background_run_proposes_a_retarget_that_applies(world):
    props = by_identifier(world.repo)
    retargeted, kept = props[RETARGETED], props[KEPT]
    taxonomy = world.repo.get_by_identifier(DR_SPEC_TAXONOMY_IDENTIFIER)
    # The workspace marks the DR taxonomy mirrored: only its client, over MCP, may run this
    assert taxonomy.mirrored
    model = RetargetingModel("api_operation delivers api_response", "api_tag")
    executor = make_executor(world, model)
    run = executor.submit(
        PipelineType.SCHEMA_RELATIONSHIP_REFLECTION,
        "default",
        "default",
        {"taxonomy_id": taxonomy.id, "scope": [retargeted.id, kept.id], "requested_via": "mcp"},
    )
    executor.start()
    try:
        done = wait_for_end(PipelineRepository(world.session_factory), run.id)
    finally:
        executor.stop()

    assert done.status == PipelineRunStatus.COMPLETED, done.failure_reason
    assert (done.items_done, done.items_total) == (2, 2)
    assert done.llm_metadata["decision_model"] == "scripted"
    assert done.llm_metadata["requests"] == 2
    assert done.llm_metadata["cost_usd"] == pytest.approx(0.0006)
    assert done.llm_metadata["latency_ms_total"] == pytest.approx(50.0)
    assert done.output_summary["outcomes"] == {"reproduced": 1, "no_better": 0, "alternative": 1}
    assert done.proposal_id == done.output_summary["proposal_id"]

    proposal = world.proposals.get(done.proposal_id)
    assert proposal.source is ProposalSource.PIPELINE
    assert proposal.taxonomy_id == taxonomy.id
    (op,) = proposal.operations
    assert op.op is OperationType.UPDATE and op.target_id == retargeted.id
    tag = next(c for c in world.repo.list_classes(limit=None) if c.identifier == "api_tag")
    assert op.fields["range_class_id"] == tag.id

    applied = world.proposals.apply(proposal.id, [op.id])
    assert applied.operations[0].status is OperationStatus.APPLIED, applied.operations[0].reason
    after = world.repo.get_property_definition(retargeted.id)
    assert after.range_class_id == tag.id
    assert (after.domain_class_id, after.canonical_predicate) == (
        retargeted.domain_class_id,
        retargeted.canonical_predicate,
    )
