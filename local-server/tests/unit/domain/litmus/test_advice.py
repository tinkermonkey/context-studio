"""
Unit tests (#1997): asking kept litmus tests about typed individuals. The
answers point toward or away from the classes a test sits on, the class they
point to clearly is suggested, and nothing is retyped.
"""

import json

import pytest

from domain.litmus.advice import (
    AdviceTarget,
    LitmusAdvice,
    LitmusAdvisor,
    advice_from_evidence,
    evidence_item,
)
from domain.litmus.value_objects import KeepRule
from domain.ontology.services import OntologyService
from tests.fakes.fake_decision_model import FakeDecisionModel, FakeDecisionModels
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_event_publisher import FakeEventPublisher
from tests.unit.domain.litmus.test_service import World

HARM = "Does the text name something that could go wrong?"
JUDGED = "Does the text judge how things stand now?"


class AdviceWorld(World):
    """World's Motivation scheme (Risk, Goal) with Assessment, and Sub-goal under Goal."""

    def __init__(self):
        super().__init__()
        o = OntologyService(self.repo, FakeEmbeddingService(), FakeEventPublisher())
        self.assessment = o.create_class(
            self.risk.concept_scheme_id, "Assessment", identifier="assessment"
        )
        self.subgoal = o.create_class(
            self.risk.concept_scheme_id,
            "Sub-goal",
            identifier="sub_goal",
            parent_class_id=self.goal.id,
        )

    def kept(self, identifier, question, toward=(), away=()):
        test = self.litmus.create_test(
            taxonomy_id=self.dr.id, identifier=identifier, question=question
        )
        for cls in toward:
            self.attach(test, cls, "toward")
        for cls in away:
            self.attach(test, cls, "away")
        return self.litmus.record_measurement(
            test.id, question=question, agreement=1.0, examples=10, keep_rule=KeepRule()
        )

    def attach(self, test, cls, polarity):
        self.litmus.create_attachment(
            test_id=test.id, entity_kind="class", entity_id=cls.id, polarity=polarity
        )


@pytest.fixture()
def world():
    return AdviceWorld()


def _advisor(world, model, default_model=None):
    return LitmusAdvisor(world.litmus, world.repo, FakeDecisionModels(model), default_model)


def _target(cls, passage="An outage could take the data center offline.", key="a"):
    return AdviceTarget(key=key, class_ref=cls.id, passage=passage)


async def test_a_yes_points_the_attachments_way_and_the_class_is_suggested(world):
    harm = world.kept("names_a_harm", HARM, toward=[world.risk], away=[world.assessment])
    model = FakeDecisionModel("clef", p_yes={"t0": 0.91}, cost_usd=0.002)

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.assessment)])

    advice = run.advice["a"]
    assert advice.decision_model == "clef"
    assert advice.typed_class_id == world.assessment.id
    assert advice.suggested_class_id == world.risk.id
    [answer] = advice.answers
    assert (answer.test_id, answer.identifier, answer.question) == (harm.id, "names_a_harm", HARM)
    assert (answer.p_yes, answer.answer) == (0.91, True)
    assert (answer.toward, answer.away) == ((world.risk.id,), (world.assessment.id,))
    # One call, the passage as the state, the test's question asked
    [(state, questions)] = model.calls
    assert state == "An outage could take the data center offline."
    assert [q.instructions for q in questions.values()] == [HARM]
    assert run.metadata() | {"seconds": 0} == {
        "decision_model": "clef",
        "asked": 1,
        "failed": 0,
        "suggested": 1,
        "cost_usd": 0.002,
        "seconds": 0,
    }


async def test_a_no_points_the_other_way(world):
    world.kept("names_a_harm", HARM, toward=[world.risk], away=[world.assessment])
    model = FakeDecisionModel("clef", p_yes={"t0": 0.2})

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.risk)])

    [answer] = run.advice["a"].answers
    assert answer.answer is False
    assert (answer.toward, answer.away) == ((world.assessment.id,), (world.risk.id,))
    assert run.advice["a"].suggested_class_id == world.assessment.id


async def test_answers_that_agree_with_the_typing_suggest_nothing(world):
    world.kept("names_a_harm", HARM, toward=[world.risk], away=[world.assessment])
    model = FakeDecisionModel("clef", p_yes={"t0": 0.9})

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.risk)])

    assert run.advice["a"].suggested_class_id is None
    assert run.suggested == 0


async def test_a_test_on_a_sibling_is_asked_and_one_beyond_the_siblings_is_not(world):
    # Risk and Assessment are top-level siblings in Motivation; Sub-goal sits under Goal
    world.kept("names_a_harm", HARM, toward=[world.risk])
    world.kept("breaks_a_goal_down", "Is it part of a larger goal?", toward=[world.subgoal])
    model = FakeDecisionModel("clef", p_yes={"t0": 0.9})

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.assessment)])

    assert [a.identifier for a in run.advice["a"].answers] == ["names_a_harm"]
    assert run.advice["a"].suggested_class_id == world.risk.id


async def test_a_test_attached_both_ways_suggests_nothing_for_a_third_class(world):
    # "Risk rather than Assessment?" presumes one of the two: its answer is
    # shown for a Goal, but says nothing about what a Goal should be
    world.kept("names_a_harm", HARM, toward=[world.risk], away=[world.assessment])
    model = FakeDecisionModel("clef", p_yes={"t0": 0.2})

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.goal)])

    [answer] = run.advice["a"].answers
    assert answer.answer is False
    assert run.advice["a"].suggested_class_id is None
    assert run.suggested == 0


async def test_every_test_near_the_class_is_asked_in_one_call(world):
    world.kept("names_a_harm", HARM, toward=[world.risk], away=[world.assessment])
    world.kept("judges_now", JUDGED, toward=[world.assessment], away=[world.risk])
    # The two answers point opposite ways: Risk and Assessment tie at 0
    model = FakeDecisionModel("clef", p_yes={"t0": 0.9, "t1": 0.9})

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.assessment)])

    assert len(model.calls) == 1
    assert {a.identifier for a in run.advice["a"].answers} == {"names_a_harm", "judges_now"}
    assert run.advice["a"].suggested_class_id is None


async def test_draft_and_retired_tests_are_not_asked(world):
    world.litmus.create_test(taxonomy_id=world.dr.id, identifier="draft", question=HARM)
    retired = world.kept("retired", HARM, toward=[world.risk])
    world.litmus.update_test(retired.id, state="retired")
    model = FakeDecisionModel("clef", p_yes={"t0": 0.9})

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.assessment)])

    assert model.calls == []
    assert run.advice == {} and run.asked == 0 and run.decision_model is None


async def test_the_class_is_named_by_identifier_or_title(world):
    world.kept("names_a_harm", HARM, toward=[world.risk])
    model = FakeDecisionModel("clef", p_yes={"t0": 0.9})
    targets = [
        AdviceTarget("by-identifier", "assessment", "A passage."),
        AdviceTarget("by-title", "Assessment", "A passage."),
        AdviceTarget("unknown", "nothing_like_it", "A passage."),
        AdviceTarget("no-passage", "assessment", "  "),
    ]

    run = await _advisor(world, model).advise(world.dr.id, targets)

    assert set(run.advice) == {"by-identifier", "by-title"}
    assert run.asked == 2


async def test_a_failed_call_leaves_that_individual_without_advice(world):
    world.kept("names_a_harm", HARM, toward=[world.risk])
    model = FakeDecisionModel("clef", fail=True)

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.assessment)])

    assert run.advice == {}
    assert (run.asked, run.failed) == (1, 1)


async def test_an_unknown_decision_model_asks_nothing_and_says_why(world):
    world.kept("names_a_harm", HARM, toward=[world.risk])
    model = FakeDecisionModel("clef", p_yes={"t0": 0.9})

    run = await _advisor(world, model, default_model="jev").advise(
        world.dr.id, [_target(world.assessment)]
    )

    assert model.calls == []
    assert run.advice == {} and run.asked == 0
    assert "Litmus tests were not asked" in run.warning


async def test_a_model_with_no_price_leaves_the_cost_unknown(world):
    world.kept("names_a_harm", HARM, toward=[world.risk])
    model = FakeDecisionModel("clef", p_yes={"t0": 0.9}, cost_usd=None)

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.assessment)])

    assert run.cost_usd is None


async def test_no_probability_points_nowhere(world):
    world.kept("names_a_harm", HARM, toward=[world.risk])
    model = FakeDecisionModel("clef", p_yes={"t0": None})

    run = await _advisor(world, model).advise(world.dr.id, [_target(world.assessment)])

    [answer] = run.advice["a"].answers
    assert (answer.answer, answer.toward, answer.away) == (None, (), ())
    assert run.advice["a"].suggested_class_id is None


async def test_the_advice_reads_back_from_its_evidence_item(world):
    world.kept("names_a_harm", HARM, toward=[world.risk], away=[world.assessment])
    model = FakeDecisionModel("clef", p_yes={"t0": 0.91})
    run = await _advisor(world, model).advise(world.dr.id, [_target(world.assessment)])
    advice = run.advice["a"]

    item = evidence_item(advice.as_dict())

    # Evidence values are text: the advice is kept as JSON, and carries no quote
    assert item["label"] == "Litmus tests"
    assert "quote" not in item
    assert json.loads(item["litmus"])["suggested_class_id"] == world.risk.id
    assert advice_from_evidence([{"quote": "x"}, item]) == advice


@pytest.mark.parametrize(
    "data",
    [
        None,
        "advice",
        {"decision_model": "clef"},
        {"decision_model": "clef", "typed_class_id": "c", "answers": [{"test_id": 1}]},
        {"decision_model": "clef", "typed_class_id": "c", "answers": "none"},
    ],
)
def test_advice_that_does_not_read_is_none(data):
    assert LitmusAdvice.from_dict(data) is None
    assert evidence_item(data) is None


def test_evidence_without_advice_or_with_bad_json_has_none():
    assert advice_from_evidence([{"quote": "x"}]) is None
    assert advice_from_evidence([{"label": "Litmus tests", "litmus": "{not json"}]) is None
