"""
Integration tests for #2024, over real SQLite: an advocate review's oppose and
concern opinions become triaged claims of an agent's note that names the
advocate and its persona version, and amending the operation leaves them be.

The run is the background executor's, with the advocate review, notes-to-claims
and claim-triage pipelines registered, as the app wires them.
"""

import asyncio
import json
import time
from types import SimpleNamespace

import pytest

from adapters.factories.orchestrator_factory import build_run_specific_data
from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from adapters.pipelines.run_executor import BackgroundRunExecutor
from domain.pipelines.advocate_review import register_advocate_review
from domain.pipelines.claim_triage import register_claim_triage
from domain.pipelines.entities import PipelineRunStatus, PipelineType
from domain.pipelines.exceptions import PipelineInputError
from domain.pipelines.notes_to_claims import register_notes_to_claims
from domain.pipelines.orchestration.base import PipelineState
from domain.pipelines.ports import LLMResponse
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.versioning.claims import (
    ClaimFilter,
    ClaimState,
    ClaimVerdict,
    NoteSource,
    Validity,
)
from domain.versioning.proposals import OperationDraft
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from tests.fakes.fake_decision_model import FakeDecisionModel
from tests.integration.pipelines.test_advocate_review import PersonaLLM, World

# World's ontologist is asked below; its answer on the three operations
ANSWER = {
    "opinions": [
        {"seq": 1, "stance": "support", "rationale": "Says what makes an actor."},
        {
            "seq": 2,
            "stance": "oppose",
            "rationale": "A group is not itself an actor and the parent is wrong.",
            "cites": ["actor", "role"],
            "suggested_change": "Make Group a sibling of Actor.",
        },
        {"seq": 3, "stance": "concern", "rationale": "Too short to apply."},
    ],
    "overall": {"stance": "no_view", "rationale": "Nothing overall.", "cites": []},
}


class ClaimsLLM(PersonaLLM):
    """The advocates' LLM, which also splits the notes: by the system prompt."""

    def complete(self, system_prompt, user_prompt, model, **kwargs):
        if not system_prompt.startswith("You split"):
            return super().complete(system_prompt, user_prompt, model, **kwargs)
        note = user_prompt.split('"""')[1]
        claims = [
            {
                "text": f"{note} (one)",
                "category": None,
                "affected_ids": ["group" if "group" in note else "permission"],
                "proposed_change": "none stated",
            },
            {"text": f"{note} (two)", "affected_ids": [], "proposed_change": "none stated"},
        ]
        return LLMResponse(json.dumps({"claims": claims}), 100, 50, 10.0, "stop", model)

    async def complete_async(self, system_prompt, user_prompt, model, **kwargs):
        return self.complete(system_prompt, user_prompt, model, **kwargs)


class Models:
    def __init__(self):
        self.model = FakeDecisionModel("clef", choices={"validity": "real_defect"})

    def get(self, name=None):
        return self.model


@pytest.fixture()
def world(tmp_path):
    w = World(tmp_path)
    yield w
    w.engine.dispose()


def ask(world, llm, **input_data):
    implementations = PipelineImplementationRegistry()
    configurations = PipelineConfigurationRegistry()
    register_advocate_review(implementations, configurations)
    register_notes_to_claims(implementations, configurations)
    register_claim_triage(implementations, configurations)
    state = world.app_state()
    state.implementation_registry = implementations
    state.config_registry = configurations
    state.decision_models = Models()
    runs = PipelineRepository(world.session_factory)
    executor = BackgroundRunExecutor(
        runs=runs,
        batches=BatchRepository(world.session_factory),
        implementations=implementations,
        configurations=configurations,
        llm_provider=llm,
        app_state=state,
        poll_seconds=0.05,
    )
    data = {
        "proposal_id": world.proposal.id,
        "advocate_ids": [world.ontologist.id],
        "seqs": [1, 2, 3],
        **input_data,
    }
    submitted = executor.submit(
        PipelineType.ADVOCATE_REVIEW,
        None,
        None,
        data,
        specific_data=build_run_specific_data(PipelineType.ADVOCATE_REVIEW, data),
    )
    executor.start()
    try:
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            found = runs.get(submitted.id)
            if found.status not in (PipelineRunStatus.PENDING, PipelineRunStatus.RUNNING):
                return found
            time.sleep(0.05)
    finally:
        executor.stop()
    raise AssertionError("run did not finish")


def agent_claims(world, **filters):
    return world.claims.list_claims(
        ClaimFilter(
            taxonomy_id=world.taxonomy.id,
            note_sources=(NoteSource.AGENT,),
            **filters,
        )
    )


def test_oppose_and_concern_opinions_become_triaged_claims_naming_their_advocate(world):
    run = ask(world, ClaimsLLM({"Senior Ontologist": ANSWER}), claims="triage")

    assert run.status is PipelineRunStatus.COMPLETED, run.failure_reason
    steps = run.output_summary["claims"]
    assert steps["split"]["notes"] == 2 and steps["split"]["claims"] == 4
    assert steps["triage"]["claims"] == 4
    opinions = {a.opinion.seq: a.opinion for a in world.opinions.opinions(world.proposal.id)}

    claims = agent_claims(world)
    assert len(claims) == 4
    assert {c.note_ref for c in claims} == {
        f"opinion:{opinions[2].id}",
        f"opinion:{opinions[3].id}",
    }
    for claim in claims:
        assert claim.note_source is NoteSource.AGENT
        assert claim.note_agent == "Senior Ontologist v1"
        # The advocate version is queryable from the claim, and the proposal too
        assert (claim.note_advocate_id, claim.note_advocate_version) == (world.ontologist.id, 1)
        assert claim.note_proposal_id == world.proposal.id
        assert claim.note_decided_by is None
        assert claim.state is ClaimState.TRIAGED
        assert claim.triage.validity is Validity.REAL_DEFECT
        assert claim.source_run_id == run.id
    group = next(c for c in claims if c.note_ref == f"opinion:{opinions[2].id}")
    assert group.note_text == opinions[2].rationale
    # A create is about the owner its fields name
    assert group.subject_id == world.actor.id
    # The splitter named nothing the taxonomy has ("group" is not made yet), so each
    # claim is about what the advocate cited
    by_key = {c.key: c for c in claims}
    for n in (1, 2):
        claim = by_key[f"opinion:{opinions[2].id}#{n}"]
        assert set(claim.affected_ids) == {world.actor.id, world.role.id}
    assert by_key[f"opinion:{opinions[2].id}#1"].unresolved_refs == ["group"]
    # The support opinion and the no view are not concerns
    assert not any(c.note_ref == f"opinion:{opinions[1].id}" for c in claims)

    # A proposal's claims include its advocates' concerns, and only agents' are agents'
    in_proposal = world.claims.list_claims(
        ClaimFilter(taxonomy_id=world.taxonomy.id, proposal_id=world.proposal.id)
    )
    assert {c.id for c in in_proposal} >= {c.id for c in claims}
    human = world.claims.list_claims(
        ClaimFilter(
            taxonomy_id=world.taxonomy.id, note_sources=(NoteSource.MAINTAINER, NoteSource.REVIEWER)
        )
    )
    assert not {c.id for c in human} & {c.id for c in claims}


def test_amending_an_operation_leaves_its_advocates_claims_in_place(world):
    ask(world, ClaimsLLM({"Senior Ontologist": ANSWER}), claims="split")
    before = {c.key: (c.id, c.text) for c in agent_claims(world)}
    assert len(before) == 4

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

    assert {c.key: (c.id, c.text) for c in agent_claims(world)} == before
    stale = [a for a in world.opinions.opinions(world.proposal.id) if a.stale]
    assert stale  # the opinion on the amended operation reads stale; its claims stand


def test_a_run_asked_for_no_claims_makes_none(world):
    run = ask(world, ClaimsLLM({"Senior Ontologist": ANSWER}))

    assert run.status is PipelineRunStatus.COMPLETED
    assert run.output_summary["claims"] == {}
    assert agent_claims(world) == []


def test_a_failing_claims_step_is_a_warning_and_the_opinions_stand(world):
    class SplitterDown(ClaimsLLM):
        def complete(self, system_prompt, user_prompt, model, **kwargs):
            if system_prompt.startswith("You split"):
                raise RuntimeError("splitter is down")
            return super().complete(system_prompt, user_prompt, model, **kwargs)

    run = ask(world, SplitterDown({"Senior Ontologist": ANSWER}), claims="triage")

    assert run.status is PipelineRunStatus.COMPLETED
    assert run.output_summary["status"] == "completed_with_warnings"
    assert "split" not in run.output_summary["claims"]
    assert "triage" not in run.output_summary["claims"]  # the triage needed the split
    assert any(w["stage"] == "split" for w in run.output_summary["warnings"])
    assert len(world.opinions.opinions(world.proposal.id)) == 4
    assert agent_claims(world) == []


def test_a_run_that_cannot_take_opinions_into_claims_is_refused(world):
    # No registries in the app state: nothing can run the claims pipelines
    state = PipelineState(
        run_id="run-1",
        pipeline_type=PipelineType.ADVOCATE_REVIEW,
        input_data={
            "model": "m",
            "proposal_id": world.proposal.id,
            "claims": "split",
        },
    )
    with pytest.raises(PipelineInputError, match="can't take opinions into claims"):
        asyncio.run(world.orchestrator(PersonaLLM({})).execute(state))
    with pytest.raises(PipelineInputError, match="claims must be split or triage"):
        state.input_data["claims"] = "all"
        asyncio.run(world.orchestrator(PersonaLLM({})).execute(state))


def test_hit_rate_counts_an_advocate_versions_judged_claims_by_current_verdict(world):
    ask(world, ClaimsLLM({"Senior Ontologist": ANSWER}), claims="split")
    claims = sorted(agent_claims(world), key=lambda c: c.key)
    assert len(claims) == 4
    assert world.advocates.hit_rates() == {}  # nothing judged: no rate to show

    def judge(claim, validity):
        world.claims.set_verdict(claim.id, ClaimVerdict(validity=validity, adjudicated_by="user"))

    judge(claims[0], Validity.WORKS_AS_DESIGNED)
    judge(claims[1], Validity.REAL_DEFECT)
    judge(claims[2], Validity.JUDGMENT_CALL)
    # The fourth stays unjudged; the first is judged again and counts once, as its latest
    judge(claims[0], Validity.REAL_DEFECT)

    rates = world.advocates.hit_rates()
    assert set(rates) == {world.ontologist.id}
    version_one = rates[world.ontologist.id][1]
    assert (version_one.real_defect, version_one.judgment_call, version_one.judged) == (2, 1, 3)
    assert version_one.works_as_designed == version_one.out_of_scope == 0
    assert version_one.rate == pytest.approx(2 / 3)

    # A cleared verdict is no longer judged
    world.claims.clear_verdict(claims[2].id, "user")
    cleared = world.advocates.hit_rates()[world.ontologist.id][1]
    assert (cleared.judged, cleared.judgment_call) == (2, 0)

    # A new persona version starts with none; the old version keeps its claims
    world.advocates.update(world.ontologist.id, perspective="Cares about definitions.")
    assert set(world.advocates.hit_rates()[world.ontologist.id]) == {1}
