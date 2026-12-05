"""
Integration tests for the litmus drafting pipeline (#1996) over real SQLite.

Gold is made the way people make it: individuals proposed with their evidence
and applied, some retyped by a reviewer (applied with other class_ids). A run
finds the confusable pairs, drafts a question per pair with a scripted LLM,
measures it on other gold passages with a scripted decision model, and
proposes the kept ones as one review-only proposal that lands in the litmus
library as drafts once applied. The last test runs it through the background
executor, as POST /api/pipelines/litmus_drafting/run does.
"""

import asyncio
import json
import time
from types import SimpleNamespace

import pytest

from adapters.events.in_process import InProcessEventPublisher
from adapters.factories.orchestrator_factory import build_run_specific_data
from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine, create_session_factory
from adapters.persistence.sqlite.litmus_repo import SQLiteLitmusRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from adapters.pipelines.run_executor import BackgroundRunExecutor
from domain.litmus.measurement import LitmusMeasurement
from domain.litmus.services import LitmusService
from domain.litmus.value_objects import AttachedKind, ExampleOrigin, KeepRule, LitmusState
from domain.ontology.services import OntologyService
from domain.pipelines.entities import LitmusDraftingRun, PipelineRunStatus, PipelineType
from domain.pipelines.exceptions import (
    LLMProviderError,
    PipelineExecutionError,
    PipelineInputError,
)
from domain.pipelines.litmus_drafting.bootstrap import register_litmus_drafting
from domain.pipelines.litmus_drafting.orchestrator import (
    LitmusDraftingOrchestrator,
    LitmusDraftingState,
)
from domain.pipelines.ports import LLMResponse
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    OperationDraft,
    OperationStatus,
    ProposalSource,
    ProposalStatus,
)
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_approval_policy_repository import FakeApprovalPolicyRepository
from tests.fakes.fake_decision_model import FakeDecisionModel, FakeDecisionModels
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder

RULE = KeepRule(min_agreement=0.85, min_examples=10)
# No sibling is close enough: pairs come from gold alone
NO_SIBLINGS = {"min_similarity": 1.5}


class World:
    """A motivation taxonomy whose reviewers confused risk and assessment."""

    def __init__(self, tmp_path):
        self.engine = create_local_db_engine(f"sqlite:///{tmp_path / 'local.db'}")
        Base.metadata.create_all(self.engine)
        self.session_factory = create_session_factory(self.engine)
        shared = SharedSessionFactory(self.session_factory)
        self.repo = SQLiteOntologyRepository(session_factory=shared)
        changes = SQLiteChangeRepository(session_factory=shared)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, changes)
        self.ontology = OntologyService(self.repo, FakeEmbeddingService(), publisher)
        litmus_repo = SQLiteLitmusRepository(shared)
        self.litmus = LitmusService(litmus_repo, self.repo, publisher)
        scope = SqliteTransactionScope(shared)
        self.proposals = ProposalService(
            SQLiteChangeProposalRepository(shared),
            self.ontology,
            self.repo,
            RevertService(
                change_repo=changes,
                ontology_repo=self.repo,
                transaction_scope=scope,
                litmus_repo=litmus_repo,
            ),
            transaction_scope=scope,
            approval_policies=FakeApprovalPolicyRepository(),
            litmus_service=self.litmus,
        )
        o = self.ontology
        self.dr = o.create_taxonomy(title="DR spec", identifier="dr_spec")
        scheme = o.create_scheme(taxonomy_id=self.dr.id, title="Motivation", identifier="mot")
        self.risk = o.create_class(scheme.id, "Risk", identifier="risk")
        self.assessment = o.create_class(scheme.id, "Assessment", identifier="assessment")
        self.goal = o.create_class(scheme.id, "Goal", identifier="goal")
        self.driver = o.create_class(scheme.id, "Driver", identifier="driver")
        self.dataset = o.create_dataset(self.dr.id, "holdout", "Holdout")
        self.p_yes: dict[str, float] = {}

    def gold(self, proposed, applied, quotes, dataset_id=None):
        """Individuals proposed as `proposed`, applied by a person as `applied`."""
        drafts = [
            OperationDraft(
                n,
                T.CREATE,
                K.INDIVIDUAL,
                fields={"title": f"{applied.title} {quote}", "class_ids": [proposed.id]},
                evidence=[{"quote": quote}],
            )
            for n, quote in enumerate(quotes, start=1)
        ]
        proposal = self.proposals.propose(
            self.dr.id, "Extracted", drafts, ProposalSource.PIPELINE, dataset_id=dataset_id
        )
        edits = (
            {op.id: {"class_ids": [applied.id]} for op in proposal.operations}
            if applied.id != proposed.id
            else None
        )
        self.proposals.apply(proposal.id, [op.id for op in proposal.operations], edits=edits)
        # Risk passages are answered yes, the rest no
        for quote in quotes:
            self.p_yes[quote] = 0.9 if applied.id == self.risk.id else 0.1

    def risk_and_assessment(self, n=7, dataset_id=None):
        self.gold(self.assessment, self.risk, ["retyped risk"], dataset_id)
        self.gold(self.risk, self.risk, [f"risk {i}" for i in range(n - 1)], dataset_id)
        self.gold(
            self.assessment, self.assessment, [f"assessment {i}" for i in range(n)], dataset_id
        )

    def measurement(self, model=None):
        return LitmusMeasurement(
            self.litmus,
            FakeDecisionModels(model or FakeDecisionModel("clef", p_yes_by_state=self.p_yes)),
            RULE,
        )

    def orchestrator(self, llm, config=None, model=None):
        return LitmusDraftingOrchestrator(
            llm_provider=llm,
            ontology_repo=self.repo,
            proposal_service=self.proposals,
            litmus_service=self.litmus,
            litmus_measurement=self.measurement(model),
            config={**NO_SIBLINGS, **(config or {})},
            run_id="run-1",
        )

    def app_state(self):
        return SimpleNamespace(
            ontology_repo=self.repo,
            proposal_service=self.proposals,
            litmus_service=self.litmus,
            litmus_measurement=self.measurement(),
        )


@pytest.fixture()
def world(tmp_path):
    w = World(tmp_path)
    yield w
    w.engine.dispose()


class DraftingLLM:
    """Asks whether the passage names something that could go wrong: yes means Risk."""

    def __init__(self, fail=None):
        self.fail = fail
        self.prompts: list[str] = []

    def complete(self, system_prompt, user_prompt, model, **kwargs):
        self.prompts.append(user_prompt)
        if self.fail:
            raise self.fail
        yes = "A" if "## Class A: Risk" in user_prompt else "B"
        answer = {
            "question": "Does the passage name something that could go wrong?",
            "yes_means": yes,
            "reason": "A risk is a possible harm; an assessment judges a situation.",
        }
        return LLMResponse(
            content=json.dumps(answer),
            tokens_in=800,
            tokens_out=60,
            duration_ms=5.0,
            finish_reason="stop",
            model=model,
        )

    def forget(self, **kwargs):
        pass


def run(world, llm, input_data=None, **kwargs):
    state = LitmusDraftingState(
        run_id="run-1",
        pipeline_type=PipelineType.LITMUS_DRAFTING,
        input_data={"model": "claude-sonnet-5-5", "taxonomy_id": world.dr.id, **(input_data or {})},
    )
    return asyncio.run(world.orchestrator(llm, **kwargs).execute(state))


def test_a_confused_pair_gets_a_measured_test_proposed_for_review(world):
    world.risk_and_assessment()
    # Goal and driver were confused once, with too little gold to measure a test on
    world.gold(world.goal, world.driver, ["driver 0"])
    llm = DraftingLLM()

    result = run(world, llm).result

    assert result["status"] == "completed"
    assert (result["pairs_found"], result["pairs_drafted"], result["tests_proposed"]) == (2, 1, 1)
    assert [s["reason"] for s in result["skipped"]] == ["too_few_gold"]
    [pair] = result["pairs"]
    assert pair["outcome"] == "proposed"
    assert pair["source"] == "gold_confusion" and pair["confusions"] == 1
    assert pair["yes_means"] == world.risk.id
    assert (pair["agreement"], pair["examples"]) == (1.0, 10)
    assert result["keep_rule"] == {"min_agreement": 0.85, "min_examples": 10}
    # The LLM was shown the retyped passage and one more of each class, not the measured ones
    [prompt] = llm.prompts
    assert '"retyped risk"' in prompt and '"assessment 0"' in prompt
    assert '"risk 1"' not in prompt and '"assessment 2"' not in prompt

    proposal = world.proposals.get(result["proposal_id"])
    assert proposal.status is ProposalStatus.OPEN and proposal.review_only
    assert proposal.source is ProposalSource.PIPELINE
    kinds = [op.kind for op in proposal.operations]
    assert kinds.count(K.LITMUS_TEST) == 1
    assert kinds.count(K.LITMUS_ATTACHMENT) == 2
    assert kinds.count(K.LITMUS_EXAMPLE) == 10
    test_op = proposal.operations[0]
    assert test_op.fields["identifier"] == "risk_not_assessment"
    assert "100% agreement on 10 gold passages with clef" in (test_op.rationale or "")


def test_the_applied_proposal_puts_a_draft_test_on_both_classes(world):
    world.risk_and_assessment()
    result = run(world, DraftingLLM()).result
    proposal = world.proposals.get(result["proposal_id"])

    applied = world.proposals.apply(proposal.id, [op.id for op in proposal.operations])

    assert all(op.status is OperationStatus.APPLIED for op in applied.operations)
    [test] = world.litmus.list_tests(world.dr.id)
    assert test.state is LitmusState.DRAFT
    attachments = {
        (a.entity_id, a.polarity.value)
        for a in world.litmus.list_attachments(test.id)
        if a.entity_kind is AttachedKind.CLASS
    }
    assert attachments == {(world.risk.id, "toward"), (world.assessment.id, "away")}
    examples = world.litmus.list_examples(test.id)
    assert len(examples) == 10
    assert all(e.origin is ExampleOrigin.GOLD for e in examples)
    assert sum(e.expected_answer for e in examples) == 5

    # A second run leaves the pair alone: a test already sits on it
    again = run(world, DraftingLLM()).result
    assert again["tests_proposed"] == 0 and again["proposal_id"] is None
    assert [s["reason"] for s in again["skipped"]] == ["already_tested"]


def test_a_second_run_before_the_first_is_reviewed_leaves_its_pairs_alone(world):
    world.risk_and_assessment()
    first = run(world, DraftingLLM()).result
    assert first["tests_proposed"] == 1

    again = run(world, DraftingLLM()).result

    assert again["pairs_drafted"] == 0 and again["proposal_id"] is None
    assert [s["reason"] for s in again["skipped"]] == ["already_tested"]


def test_an_identifier_an_open_proposal_takes_is_not_reused(world):
    world.risk_and_assessment()
    world.proposals.propose(
        world.dr.id,
        "A reviewer's test",
        [
            OperationDraft(
                1,
                T.CREATE,
                K.LITMUS_TEST,
                ref="t",
                fields={"identifier": "risk_not_assessment", "question": "Is it a harm?"},
            )
        ],
        ProposalSource.MCP,
    )

    result = run(world, DraftingLLM()).result

    proposal = world.proposals.get(result["proposal_id"])
    assert proposal.operations[0].fields["identifier"] == "risk_not_assessment_2"


def test_a_draft_below_the_keep_bar_is_reported_and_not_proposed(world):
    world.risk_and_assessment()
    # The decision model answers yes to everything: half the examples disagree
    model = FakeDecisionModel("clef", p_yes={"litmus": 0.9})

    result = run(world, DraftingLLM(), model=model).result

    assert result["tests_proposed"] == 0 and result["proposal_id"] is None
    [pair] = result["pairs"]
    assert pair["outcome"] == "not_kept"
    assert pair["agreement"] == 0.5
    assert len(pair["disagreed"]) == 5


def test_gold_from_an_excluded_dataset_is_not_read(world):
    world.risk_and_assessment(dataset_id=world.dataset.id)

    result = run(world, DraftingLLM(), {"exclude_dataset_ids": [world.dataset.id]}).result

    assert result["pairs_found"] == 0 and result["pairs_drafted"] == 0


def test_max_pairs_limits_the_pairs_drafted(world):
    world.risk_and_assessment()
    world.gold(world.goal, world.driver, [f"driver {i}" for i in range(7)])
    world.gold(world.goal, world.goal, [f"goal {i}" for i in range(7)])

    result = run(world, DraftingLLM(), {"max_pairs": 1}).result

    assert result["pairs_found"] == 2 and result["pairs_drafted"] == 1


def test_when_every_pair_fails_the_run_fails(world):
    world.risk_and_assessment()

    with pytest.raises(PipelineExecutionError, match="The provider is down"):
        run(world, DraftingLLM(fail=LLMProviderError("The provider is down")))


@pytest.mark.parametrize(
    "input_data",
    [
        {"taxonomy_id": ""},
        {"taxonomy_id": "missing"},
        {"max_pairs": 0},
        {"exclude_dataset_ids": "holdout"},
    ],
)
def test_bad_input_is_refused(world, input_data):
    with pytest.raises(PipelineInputError):
        run(world, DraftingLLM(), input_data)


# ------------------------------------------------------------ background run


def _wait_for_end(runs, run_id, timeout=30.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        found = runs.get(run_id)
        if found.status not in (PipelineRunStatus.PENDING, PipelineRunStatus.RUNNING):
            return found
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_a_background_run_is_recorded_as_a_litmus_drafting_run(world):
    world.risk_and_assessment()
    implementations = PipelineImplementationRegistry()
    configurations = PipelineConfigurationRegistry()
    register_litmus_drafting(implementations, configurations)
    runs = PipelineRepository(world.session_factory)
    executor = BackgroundRunExecutor(
        runs=runs,
        batches=BatchRepository(world.session_factory),
        implementations=implementations,
        configurations=configurations,
        llm_provider=DraftingLLM(),
        app_state=world.app_state(),
        poll_seconds=0.05,
    )
    input_data = {"taxonomy_id": world.dr.id}
    submitted = executor.submit(
        PipelineType.LITMUS_DRAFTING,
        None,
        None,
        input_data,
        specific_data=build_run_specific_data(PipelineType.LITMUS_DRAFTING, input_data),
    )
    executor.start()
    try:
        finished = _wait_for_end(runs, submitted.id)
    finally:
        executor.stop()

    assert isinstance(finished, LitmusDraftingRun)
    assert finished.status is PipelineRunStatus.COMPLETED, finished.failure_reason
    assert (finished.items_done, finished.items_total) == (1, 1)
    assert finished.output_summary["tests_proposed"] == 1
    assert finished.llm_metadata["tokens_in"] == 800
    assert finished.llm_metadata["decision_model"] == "clef"
    proposal = world.proposals.get(finished.output_summary["proposal_id"])
    assert proposal.source_detail == f"litmus_drafting run {finished.id}"
