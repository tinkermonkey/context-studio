"""
Integration tests for the advocate review pipeline (#1779) over real SQLite.

The briefing carries the taxonomy's summary, the proposal and, per operation,
its change, the evidence pack and the neighbourhood. A run asks each advocate
of the panel (or those named), records the opinions it gives with the run's id
and the advocate's version, drops an answer it can't use with a warning, and
lists an advocate whose call failed in its output without recording anything
for it. The last test replays a recorded LLM cassette through the background
executor.
"""

import asyncio
import json
import time
from types import SimpleNamespace

import pytest

from adapters.events.in_process import InProcessEventPublisher
from adapters.factories.orchestrator_factory import build_run_specific_data
from adapters.persistence.sqlite.advocate_repo import (
    SQLiteAdvocateOpinionRepository,
    SQLiteAdvocateRepository,
)
from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.connection import create_local_db_engine, create_session_factory
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from adapters.pipelines.run_executor import BackgroundRunExecutor
from domain.advocacy.opinions import OpinionService, Stance, StaleReason
from domain.advocacy.services import AdvocateService
from domain.ontology.services import OntologyService
from domain.pipelines.advocate_review import (
    AdvocateReviewOrchestrator,
    BriefingBuilder,
    register_advocate_review,
)
from domain.pipelines.advocate_review.configurations.default import get_default_config
from domain.pipelines.entities import (
    AdvocateReviewRun,
    PipelineRunStatus,
    PipelineType,
)
from domain.pipelines.exceptions import (
    LLMProviderError,
    PipelineExecutionError,
    PipelineInputError,
)
from domain.pipelines.orchestration.base import PipelineState
from domain.pipelines.ports import LLMResponse
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.versioning.claims import ClaimService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, ProposalSource
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder

ONTOLOGIST = (
    "Senior Ontologist",
    "the people who maintain the taxonomy and read it to model their work",
    "Cares about crisp class boundaries, definitions that say what is in and what is out,"
    " names that follow the taxonomy's conventions, and relationship types whose direction"
    " and meaning are clear. Objects to classes that overlap an existing one, definitions"
    " that are circular or vague, and changes that make the hierarchy deeper without a"
    " reason.",
)
ARCHITECT = (
    "Senior Software Architect",
    "the architects who model systems with the taxonomy",
    "Cares about whether a change lets an architect say something real about a system that"
    " they could not say before, and whether it keeps models built with the taxonomy"
    " consistent. Objects to changes that add vocabulary nobody can apply the same way twice.",
)


class World:
    """A small security taxonomy, a proposal of three operations, and two advocates."""

    def __init__(self, tmp_path):
        engine = create_local_db_engine(f"sqlite:///{tmp_path / 'local.db'}")
        Base.metadata.create_all(engine)
        self.engine = engine
        self.session_factory = create_session_factory(engine)
        shared = SharedSessionFactory(self.session_factory)
        self.repo = SQLiteOntologyRepository(session_factory=shared)
        changes = SQLiteChangeRepository(session_factory=shared)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, changes)
        ontology = OntologyService(self.repo, FakeEmbeddingService(), publisher)
        self.ontology = ontology
        scope = SqliteTransactionScope(shared)
        self.proposal_repo = SQLiteChangeProposalRepository(shared)
        self.proposals = ProposalService(
            self.proposal_repo,
            ontology,
            self.repo,
            RevertService(change_repo=changes, ontology_repo=self.repo, transaction_scope=scope),
            transaction_scope=scope,
        )
        advocate_repo = SQLiteAdvocateRepository(shared)
        self.advocates = AdvocateService(advocate_repo, self.repo, scope)
        self.opinions = OpinionService(
            SQLiteAdvocateOpinionRepository(shared), advocate_repo, self.proposal_repo
        )
        self.claims = ClaimService(SQLiteClaimRepository(shared), self.repo)

        self.taxonomy = ontology.create_taxonomy(
            title="Access control",
            identifier="access_control",
            description="Who may do what in a system: the actors, the roles they hold and"
            " the permissions a role grants.",
        )
        scheme = ontology.create_scheme(
            taxonomy_id=self.taxonomy.id,
            title="Security",
            identifier="security",
            description="The security vocabulary of a system model.",
        )
        self.scheme = scheme
        self.actor = ontology.create_class(
            scheme.id, "Actor", identifier="actor", description="Someone or something that acts."
        )
        self.role = ontology.create_class(
            scheme.id,
            "Role",
            identifier="role",
            description="A named set of permissions an actor can hold.",
        )
        self.permission = ontology.create_class(
            scheme.id,
            "Permission",
            identifier="permission",
            description="The right to perform one action on one kind of resource.",
        )
        ontology.create_property_definition(
            identifier="actor_holds_role",
            title="holds",
            canonical_predicate="holds",
            domain_class_id=self.actor.id,
            range_class_id=self.role.id,
            description="The actor holds the role.",
            taxonomy_id=self.taxonomy.id,
            create_missing_predicate=True,
        )
        self.proposal = self.proposals.propose(
            self.taxonomy.id,
            "Sharpen the security vocabulary",
            [
                OperationDraft(
                    1,
                    T.UPDATE,
                    K.CLASS,
                    target_id=self.actor.id,
                    fields={
                        "description": (
                            "A person, service or device that performs actions in"
                            " the system and can be granted roles."
                        )
                    },
                    rationale="The old definition says nothing about what makes an actor.",
                ),
                OperationDraft(
                    2,
                    T.CREATE,
                    K.CLASS,
                    ref="group",
                    fields={
                        "concept_scheme_id": scheme.id,
                        "title": "Group",
                        "identifier": "group",
                        "parent_class_id": self.actor.id,
                        "description": "A set of actors that hold roles together.",
                    },
                    rationale="Roles are often granted to groups rather than people.",
                ),
                OperationDraft(
                    3,
                    T.UPDATE,
                    K.CLASS,
                    target_id=self.permission.id,
                    fields={"description": "Something allowed."},
                    rationale="Shorter.",
                ),
            ],
            ProposalSource.MCP,
            rationale="Make the security classes easier to apply.",
        )
        self.ontologist = self.advocates.create(*ONTOLOGIST)
        self.architect = self.advocates.create(*ARCHITECT)
        self.advocates.set_panel(self.taxonomy.id, [self.ontologist.id, self.architect.id])

    def orchestrator(self, llm, **kwargs):
        return AdvocateReviewOrchestrator(
            llm_provider=llm,
            ontology_repo=self.repo,
            proposal_service=self.proposals,
            advocate_service=self.advocates,
            opinion_service=self.opinions,
            in_taxonomy=self.claims.in_taxonomy,
            **kwargs,
        )

    def app_state(self):
        return SimpleNamespace(
            ontology_repo=self.repo,
            proposal_service=self.proposals,
            advocate_service=self.advocates,
            opinion_service=self.opinions,
            claim_service=self.claims,
        )


@pytest.fixture()
def world(tmp_path):
    w = World(tmp_path)
    yield w
    w.engine.dispose()


class PersonaLLM:
    """Answers by the advocate named in the system prompt: a JSON object or an exception."""

    def __init__(self, answers):
        self.answers = answers
        self.models: dict[str, str] = {}

    def complete(self, system_prompt, user_prompt, model, **kwargs):
        name = next(n for n in self.answers if f"You are {n}," in system_prompt)
        self.models[name] = model
        answer = self.answers[name]
        if isinstance(answer, Exception):
            raise answer
        return LLMResponse(
            content=json.dumps(answer),
            tokens_in=1000,
            tokens_out=200,
            duration_ms=12.0,
            finish_reason="stop",
            model=model,
        )

    def forget(self, **kwargs):
        pass


def run(world, llm, input_data, **kwargs):
    state = PipelineState(
        run_id="run-1",
        pipeline_type=PipelineType.ADVOCATE_REVIEW,
        input_data={"model": "claude-sonnet-5-5", **input_data},
    )
    return asyncio.run(world.orchestrator(llm, sleep=lambda s: None, **kwargs).execute(state))


ONTOLOGIST_ANSWER = {
    "opinions": [
        {
            "seq": 1,
            "stance": "support",
            "rationale": "Says what makes an actor.",
            "cites": ["actor", "actor_holds_role", "nowhere"],
        },
        {
            "seq": 2,
            "stance": "concern",
            "rationale": "A group is not itself an actor.",
            "cites": ["actor"],
            "suggested_change": "Make Group a sibling of Actor.",
        },
        {"seq": 3, "stance": "maybe", "rationale": "Hmm."},
        {"seq": 9, "stance": "oppose", "rationale": "Not asked."},
    ],
    "overall": {"stance": "support", "rationale": "Mostly sharper.", "cites": []},
}


def test_the_briefing_carries_the_taxonomy_the_proposal_and_each_operation(world):
    briefing = BriefingBuilder(world.repo).build(world.proposal, world.proposal.operations)

    text = briefing.text
    assert briefing.seqs == (1, 2, 3)
    assert "# Taxonomy: Access control" in text
    assert "the actors, the roles they hold" in text
    assert "# Proposal: Sharpen the security vocabulary" in text
    assert "Rationale: Make the security classes easier to apply." in text
    assert "## Operation 1: update class actor" in text
    assert "description: Someone or something that acts. -> A person, service" in text
    assert '## Operation 2: create class "group" (new, ref group)' in text
    assert "parent_class_id: actor" in text  # an id is named by its identifier
    # The evidence pack and the neighbourhood
    assert "Facts from the taxonomy:" in text
    assert "actor_holds_role: actor --[holds]--> role" in text
    assert "siblings: " in text


def test_each_advocate_gives_its_opinions_and_a_failed_one_records_nothing(world):
    llm = PersonaLLM(
        {
            "Senior Ontologist": ONTOLOGIST_ANSWER,
            "Senior Software Architect": LLMProviderError("The provider is down"),
        }
    )

    state = run(world, llm, {"proposal_id": world.proposal.id})

    result = state.result
    assert result["status"] == "completed_with_warnings"
    assert result["seqs"] == [1, 2, 3]
    assert result["opinions"] == 3 and result["dropped"] == 2
    assert result["failed"] == [
        {
            "advocate_id": world.architect.id,
            "name": "Senior Software Architect",
            "failure_reason": "The provider is down",
        }
    ]
    by_name = {r["name"]: r for r in result["advocates"]}
    ontologist = by_name["Senior Ontologist"]
    assert ontologist["status"] == "answered"
    assert ontologist["stances"] == {"support": 2, "concern": 1}
    assert ontologist["version"] == 1 and ontologist["model"] == "claude-sonnet-5-5"
    assert ontologist["tokens_in"] == 1000 and ontologist["tokens_out"] == 200
    assert any("unknown stance" in w for w in ontologist["warnings"])
    assert any("operation 9, which it wasn't asked about" in w for w in ontologist["warnings"])
    assert any("nowhere" in w for w in ontologist["warnings"])
    assert by_name["Senior Software Architect"]["status"] == "failed"
    assert by_name["Senior Software Architect"]["opinions"] == 0
    assert state.llm_metadata["failed_requests"] == 1
    assert [a["advocate_id"] for a in state.llm_metadata["advocates"]] == [
        world.ontologist.id,
        world.architect.id,
    ]
    assert any(w["stage"] == "advise" for w in state.parse_warnings)

    opinions = [a.opinion for a in world.opinions.opinions(world.proposal.id)]
    assert {(o.seq, o.stance) for o in opinions} == {
        (1, Stance.SUPPORT),
        (2, Stance.CONCERN),
        (None, Stance.SUPPORT),
    }
    assert all(o.run_id == "run-1" and o.advocate_version == 1 for o in opinions)
    assert all(o.advocate_id == world.ontologist.id for o in opinions)
    first = next(o for o in opinions if o.seq == 1)
    property_id = world.repo.get_property_definition_by_identifier("actor_holds_role").id
    assert first.cited_ids == [world.actor.id, property_id]
    second = next(o for o in opinions if o.seq == 2)
    assert second.suggested_change == "Make Group a sibling of Actor."


def test_the_run_fails_when_no_advocate_could_answer(world):
    llm = PersonaLLM(
        {
            "Senior Ontologist": LLMProviderError("down"),
            "Senior Software Architect": LLMProviderError("down"),
        }
    )

    with pytest.raises(PipelineExecutionError, match="No advocate could give an opinion"):
        run(world, llm, {"proposal_id": world.proposal.id})
    assert world.opinions.opinions(world.proposal.id) == []


def test_named_advocates_and_seqs_and_an_advocates_own_configuration(world):
    world.advocates.update(world.ontologist.id, configuration_ref="careful")
    answer = {"opinions": [{"seq": 2, "stance": "oppose", "rationale": "Wrong parent."}]}
    llm = PersonaLLM({"Senior Ontologist": answer})

    state = run(
        world,
        llm,
        {"proposal_id": world.proposal.id, "advocate_ids": [world.ontologist.id], "seqs": [2]},
        advocate_parameters=lambda ref: {"model": f"model-of-{ref}", "max_tokens": 900},
    )

    assert llm.models == {"Senior Ontologist": "model-of-careful"}
    report = state.result["advocates"][0]
    assert report["configuration_ref"] == "careful" and report["version"] == 2
    (opinion,) = [a.opinion for a in world.opinions.opinions(world.proposal.id)]
    assert (opinion.seq, opinion.stance, opinion.advocate_version) == (2, Stance.OPPOSE, 2)


def test_a_run_that_names_no_output_limit_gives_each_advocate_16000_tokens(world):
    # 40 schema operations took up to 12,200 output tokens an advocate; at 8,000
    # four of the five starter advocates were cut off and recorded nothing (#2205)
    limits: list[int] = []

    class LimitLLM(PersonaLLM):
        def complete(self, system_prompt, user_prompt, model, **kwargs):
            limits.append(kwargs["max_tokens"])
            return super().complete(system_prompt, user_prompt, model, **kwargs)

    answer = {"opinions": [{"seq": 2, "stance": "oppose", "rationale": "Wrong parent."}]}
    llm = LimitLLM({"Senior Ontologist": answer, "Senior Software Architect": answer})

    run(world, llm, {"proposal_id": world.proposal.id, "seqs": [2]})

    assert limits and set(limits) == {16000}
    assert get_default_config()["max_tokens"] == 16000


def test_an_advocates_configuration_that_cannot_be_looked_up_fails_that_advocate(world):
    world.advocates.update(world.architect.id, configuration_ref="missing")
    llm = PersonaLLM({"Senior Ontologist": ONTOLOGIST_ANSWER})

    state = run(world, llm, {"proposal_id": world.proposal.id})

    (failed,) = state.result["failed"]
    assert failed["advocate_id"] == world.architect.id
    assert "'missing'" in failed["failure_reason"]


class EditingLLM(PersonaLLM):
    """Runs `during` (an edit someone makes while the run goes on) before answering."""

    def __init__(self, answers, during):
        super().__init__(answers)
        self.during = during

    def complete(self, system_prompt, user_prompt, model, **kwargs):
        self.during()
        return super().complete(system_prompt, user_prompt, model, **kwargs)


def test_an_edit_or_an_amendment_made_while_the_run_goes_on_makes_its_opinions_stale(world):
    def during():
        world.advocates.update(world.ontologist.id, perspective="Now cares only about names.")
        world.proposals.amend(
            world.proposal.id,
            replace=[
                OperationDraft(
                    3,
                    T.UPDATE,
                    K.CLASS,
                    target_id=world.permission.id,
                    fields={"description": "The right to perform one action."},
                )
            ],
        )

    answer = {
        "opinions": [
            {"seq": 1, "stance": "support", "rationale": "Says what makes an actor."},
            {"seq": 3, "stance": "oppose", "rationale": "Too short to apply."},
        ],
        "overall": None,
    }
    llm = EditingLLM({"Senior Ontologist": answer}, during)

    run(world, llm, {"proposal_id": world.proposal.id, "advocate_ids": [world.ontologist.id]})

    assessed = {a.opinion.seq: a for a in world.opinions.opinions(world.proposal.id)}
    # Recorded under the persona the advocate was given, not the edited one
    assert {a.opinion.advocate_version for a in assessed.values()} == {1}
    assert assessed[1].stale_reasons == (StaleReason.ADVOCATE_EDITED,)
    assert assessed[3].stale_reasons == (
        StaleReason.OPERATION_AMENDED,
        StaleReason.ADVOCATE_EDITED,
    )


class FailingOpinions:
    """OpinionService whose nth record fails as a locked database would."""

    def __init__(self, opinions, fail_on):
        self._opinions = opinions
        self._calls = 0
        self._fail_on = fail_on

    def record(self, *args, **kwargs):
        self._calls += 1
        if self._calls == self._fail_on:
            raise RuntimeError("database is locked")
        return self._opinions.record(*args, **kwargs)


def test_an_opinion_that_cannot_be_saved_keeps_the_others_and_the_tokens(world):
    llm = PersonaLLM({"Senior Ontologist": ONTOLOGIST_ANSWER})
    orchestrator = world.orchestrator(llm, sleep=lambda s: None)
    orchestrator._opinions = FailingOpinions(world.opinions, fail_on=2)
    state = PipelineState(
        run_id="run-1",
        pipeline_type=PipelineType.ADVOCATE_REVIEW,
        input_data={
            "model": "claude-sonnet-5-5",
            "proposal_id": world.proposal.id,
            "advocate_ids": [world.ontologist.id],
        },
    )

    result = asyncio.run(orchestrator.execute(state)).result

    (report,) = result["advocates"]
    assert report["status"] == "answered"
    assert report["opinions"] == 2 and len(report["opinion_ids"]) == 2
    assert report["tokens_in"] == 1000
    assert any(
        "Could not record the opinion on operation 2: saving it failed" in w
        for w in report["warnings"]
    )
    assert "database is locked" not in json.dumps(result)
    assert len(world.opinions.opinions(world.proposal.id)) == 2


@pytest.mark.parametrize(
    "input_data, message",
    [
        ({}, "proposal_id is required"),
        ({"proposal_id": "nope"}, "No proposal nope"),
        ({"seqs": [7]}, "has no operation 7"),
        ({"seqs": "1"}, "seqs must be a list"),
        ({"advocate_ids": ["nobody"]}, "Advocate nobody not found"),
        ({"taxonomy_id": "other"}, "about another taxonomy"),
    ],
)
def test_input_it_cannot_run_on_is_refused(world, input_data, message):
    if "proposal_id" not in input_data and input_data:
        input_data = {"proposal_id": world.proposal.id, **input_data}

    with pytest.raises(PipelineInputError, match=message):
        run(world, PersonaLLM({}), input_data)


def test_an_empty_panel_is_refused(world):
    world.advocates.set_panel(world.taxonomy.id, [])

    with pytest.raises(PipelineInputError, match="panel has no advocates"):
        run(world, PersonaLLM({}), {"proposal_id": world.proposal.id})


def test_a_run_records_what_it_was_asked_about():
    specific = build_run_specific_data(
        PipelineType.ADVOCATE_REVIEW, {"proposal_id": "p1", "seqs": [1, 2], "model": "m"}
    )

    assert specific == {"input_summary": {"proposal_id": "p1", "seqs": [1, 2]}}


# --------------------------------------------------------------- cassette


def _wait_for_end(runs, run_id, timeout=60.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        found = runs.get(run_id)
        if found.status not in (PipelineRunStatus.PENDING, PipelineRunStatus.RUNNING):
            return found
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_a_background_run_over_a_recorded_cassette_writes_opinions(
    world, quality_llm_provider_factory, request
):
    """
    The panel's two advocates on the three operations, as the default
    configuration's model answered them (recorded with --refresh-cassettes).
    """
    llm = quality_llm_provider_factory("panel", request.path.parent / "_cassettes", "advocate_")
    implementations = PipelineImplementationRegistry()
    configurations = PipelineConfigurationRegistry()
    register_advocate_review(implementations, configurations)
    runs = PipelineRepository(world.session_factory)
    executor = BackgroundRunExecutor(
        runs=runs,
        batches=BatchRepository(world.session_factory),
        implementations=implementations,
        configurations=configurations,
        llm_provider=llm,
        app_state=world.app_state(),
        poll_seconds=0.05,
    )
    input_data = {"proposal_id": world.proposal.id}
    submitted = executor.submit(
        PipelineType.ADVOCATE_REVIEW,
        None,
        None,
        input_data,
        specific_data=build_run_specific_data(PipelineType.ADVOCATE_REVIEW, input_data),
    )
    executor.start()
    try:
        finished = _wait_for_end(runs, submitted.id)
    finally:
        executor.stop()
    if hasattr(llm, "flush"):
        assert llm.incomplete_count == 0, "a recorded answer was cut short; record again"
        llm.flush()

    assert isinstance(finished, AdvocateReviewRun)
    assert finished.status is PipelineRunStatus.COMPLETED, finished.failure_reason
    assert (finished.items_done, finished.items_total) == (2, 2)
    assert finished.input_summary == {"proposal_id": world.proposal.id}
    result = finished.output_summary
    assert result["failed"] == []
    assert {r["name"] for r in result["advocates"]} == {ONTOLOGIST[0], ARCHITECT[0]}
    opinions = [a.opinion for a in world.opinions.opinions(world.proposal.id)]
    assert result["opinions"] == len(opinions)
    # Every advocate gave an opinion on every operation it was asked about
    for advocate in (world.ontologist, world.architect):
        seqs = {o.seq for o in opinions if o.advocate_id == advocate.id and o.seq is not None}
        assert seqs == {1, 2, 3}
    assert all(o.run_id == finished.id and o.advocate_version == 1 for o in opinions)
    assert all(o.rationale for o in opinions)
    assert finished.llm_metadata["tokens_in"] > 0
