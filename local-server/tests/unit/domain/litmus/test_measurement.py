"""
Unit tests (#1994): measuring a litmus test against its examples with a
decision model, the keep rule, and what is recorded.
"""

import pytest

from domain.decision.exceptions import DecisionModelUnavailableError, UnknownDecisionModelError
from domain.litmus.entities import LitmusExample
from domain.litmus.events import LitmusEntityUpdated
from domain.litmus.exceptions import InvalidLitmusError, LitmusNotFoundError
from domain.litmus.measurement import LitmusMeasurement
from domain.litmus.value_objects import ExampleOrigin, KeepRule, LitmusState
from tests.fakes.fake_decision_model import FakeDecisionModel, FakeDecisionModels
from tests.unit.domain.litmus.test_service import World

RULE = KeepRule(min_agreement=0.85, min_examples=10)


def _with_examples(world, answers):
    """A test with one example per expected answer; snippets are 'example N'."""
    test = world.a_test()
    for n, expected in enumerate(answers):
        world.litmus.create_example(
            test_id=test.id, snippet=f"example {n}", expected_answer=expected, reason="Why."
        )
    return test


def _model(p_by_snippet, name="clef", **kwargs):
    return FakeDecisionModel(name, p_yes_by_state=p_by_snippet, **kwargs)


def _measurement(world, *models, default_model=None):
    return LitmusMeasurement(
        world.litmus, FakeDecisionModels(*models), RULE, default_model=default_model
    )


# ------------------------------------------------------------------ keep rule


@pytest.mark.parametrize(
    "agreement, examples, current, expected",
    [
        (0.85, 10, LitmusState.DRAFT, LitmusState.KEPT),
        (1.0, 25, LitmusState.DRAFT, LitmusState.KEPT),
        (0.84, 10, LitmusState.DRAFT, LitmusState.DRAFT),
        (1.0, 9, LitmusState.DRAFT, LitmusState.DRAFT),
        # A kept test measured below the bar goes back to draft
        (0.5, 10, LitmusState.KEPT, LitmusState.DRAFT),
        (0.9, 12, LitmusState.KEPT, LitmusState.KEPT),
        # A retired test stays retired, however it measures
        (1.0, 20, LitmusState.RETIRED, LitmusState.RETIRED),
    ],
)
def test_keep_rule(agreement, examples, current, expected):
    assert RULE.state_for(agreement, examples, current) is expected


# ---------------------------------------------------------------- measuring


async def test_measure_records_agreement_count_and_kept_state():
    world = World()
    test = _with_examples(world, [True] * 6 + [False] * 4)
    # Every example answered as expected
    model = _model({f"example {n}": 0.9 if n < 6 else 0.1 for n in range(10)})

    measured = await _measurement(world, model).measure(test.id)

    assert measured.agreement == 1.0
    assert measured.examples == 10
    assert measured.decision_model == "clef"
    assert measured.test.state is LitmusState.KEPT
    stored = world.litmus.get_test(test.id)
    assert (stored.measured_agreement, stored.measured_examples) == (1.0, 10)
    assert stored.state is LitmusState.KEPT
    # Each example is its own state, asked the test's question
    states = [state for state, _ in model.calls]
    assert sorted(states) == sorted(f"example {n}" for n in range(10))
    question = model.calls[0][1]["litmus"]
    assert question.instructions == test.question


async def test_measure_below_the_bar_stays_draft_and_says_which_examples_disagreed():
    world = World()
    test = _with_examples(world, [True] * 10)
    # Three examples answered no; 0.5 counts as yes
    p = {f"example {n}": 0.2 if n < 3 else 0.5 for n in range(10)}

    measured = await _measurement(world, _model(p)).measure(test.id)

    assert measured.agreement == pytest.approx(0.7)
    assert measured.test.state is LitmusState.DRAFT
    disagreeing = [a for a in measured.answers if not a.agrees]
    assert len(disagreeing) == 3
    assert all(a.answer is False and a.expected_answer is True for a in disagreeing)


async def test_too_few_examples_stay_draft_however_well_they_agree():
    world = World()
    test = _with_examples(world, [True] * 4)

    measured = await _measurement(world, _model({}, p_yes={"litmus": 0.99})).measure(test.id)

    assert measured.agreement == 1.0
    assert measured.test.state is LitmusState.DRAFT


async def test_a_kept_test_that_measures_below_the_bar_goes_back_to_draft():
    world = World()
    test = _with_examples(world, [True] * 10)
    await _measurement(world, _model({}, p_yes={"litmus": 0.9})).measure(test.id)
    assert world.litmus.get_test(test.id).state is LitmusState.KEPT

    measured = await _measurement(world, _model({}, p_yes={"litmus": 0.1})).measure(test.id)

    assert measured.agreement == 0.0
    assert world.litmus.get_test(test.id).state is LitmusState.DRAFT


async def test_a_retired_test_records_its_numbers_and_stays_retired():
    world = World()
    test = _with_examples(world, [True] * 10)
    world.litmus.update_test(test.id, state="retired")

    measured = await _measurement(world, _model({}, p_yes={"litmus": 0.9})).measure(test.id)

    stored = world.litmus.get_test(test.id)
    assert stored.state is LitmusState.RETIRED
    assert stored.measured_agreement == 1.0
    assert measured.test.state is LitmusState.RETIRED


async def test_no_probability_counts_as_disagreement():
    world = World()
    test = _with_examples(world, [True, False])

    measured = await _measurement(world, _model({"example 0": None, "example 1": None})).measure(
        test.id
    )

    assert measured.agreement == 0.0
    assert [a.answer for a in measured.answers] == [None, None]


async def test_measuring_is_recorded_as_a_change_to_the_test():
    world = World()
    test = _with_examples(world, [True] * 10)
    world.events.clear()

    await _measurement(world, _model({}, p_yes={"litmus": 0.9})).measure(test.id)

    updates = world.events.get_events_of_type(LitmusEntityUpdated)
    assert len(updates) == 1
    assert updates[0].entity_id == test.id
    assert updates[0].new_values == {
        "measured_agreement": 1.0,
        "measured_examples": 10,
        "state": "kept",
    }


async def test_measuring_again_with_the_same_result_records_nothing_new():
    world = World()
    test = _with_examples(world, [True] * 10)
    measurement = _measurement(world, _model({}, p_yes={"litmus": 0.9}))
    await measurement.measure(test.id)
    world.events.clear()

    await measurement.measure(test.id)

    assert not world.events.get_events_of_type(LitmusEntityUpdated)


async def test_cost_is_summed_and_none_when_unpriced():
    world = World()
    test = _with_examples(world, [True] * 3)

    priced = await _measurement(world, _model({}, cost_usd=0.01)).measure(test.id)
    unpriced = await _measurement(world, _model({}, cost_usd=None)).measure(test.id)

    assert priced.cost_usd == pytest.approx(0.03)
    assert unpriced.cost_usd is None


# ------------------------------------------------------------ which model


async def test_the_named_model_then_the_configured_one_then_the_default():
    world = World()
    test = _with_examples(world, [True])
    clef, jev = _model({}, name="clef"), _model({}, name="jev")

    assert (await _measurement(world, clef, jev).measure(test.id)).decision_model == "clef"
    configured = _measurement(world, clef, jev, default_model="jev")
    assert (await configured.measure(test.id)).decision_model == "jev"
    assert (await configured.measure(test.id, "clef")).decision_model == "clef"


async def test_an_unknown_model_is_refused():
    world = World()
    test = _with_examples(world, [True])

    with pytest.raises(UnknownDecisionModelError):
        await _measurement(world, _model({})).measure(test.id, "nope")


# ------------------------------------------------------------------ refusals


async def test_a_test_with_no_examples_is_refused():
    world = World()
    test = world.a_test()

    with pytest.raises(InvalidLitmusError, match="no examples"):
        await _measurement(world, _model({})).measure(test.id)


async def test_an_unknown_test_is_refused():
    world = World()

    with pytest.raises(LitmusNotFoundError):
        await _measurement(world, _model({})).measure("missing")


async def test_a_failing_model_fails_the_whole_measurement_and_records_nothing():
    world = World()
    test = _with_examples(world, [True] * 10)
    world.events.clear()

    with pytest.raises(DecisionModelUnavailableError):
        await _measurement(world, _model({}, fail=True)).measure(test.id)

    stored = world.litmus.get_test(test.id)
    assert stored.measured_agreement is None
    assert stored.state is LitmusState.DRAFT
    assert not world.events.get_events()


# ------------------------------------------- changes while it is measured


class _ChangesTheTestWhileAnswering(FakeDecisionModel):
    """A model whose first answer comes after `change` has run on the test."""

    def __init__(self, change, **kwargs):
        super().__init__("clef", **kwargs)
        self._change = change

    async def decide_async(self, state, questions):
        if self._change:
            change, self._change = self._change, None
            change()
        return await super().decide_async(state, questions)


async def test_a_test_retired_while_it_is_measured_stays_retired():
    world = World()
    test = _with_examples(world, [True] * 10)
    model = _ChangesTheTestWhileAnswering(
        lambda: world.litmus.update_test(test.id, state="retired"), p_yes={"litmus": 0.9}
    )

    measured = await _measurement(world, model).measure(test.id)

    assert measured.test.state is LitmusState.RETIRED
    assert world.litmus.get_test(test.id).state is LitmusState.RETIRED


async def test_a_question_changed_while_it_is_measured_records_nothing():
    world = World()
    test = _with_examples(world, [True] * 10)
    model = _ChangesTheTestWhileAnswering(
        lambda: world.litmus.update_test(test.id, question="Is it something else?"),
        p_yes={"litmus": 0.9},
    )

    with pytest.raises(InvalidLitmusError, match="question changed"):
        await _measurement(world, model).measure(test.id)

    stored = world.litmus.get_test(test.id)
    assert stored.measured_agreement is None
    assert stored.state is LitmusState.DRAFT


# ------------------------------------------------------- measuring a draft


def _draft_examples(answers):
    return [
        LitmusExample(
            id=f"e{n}",
            test_id="",
            snippet=f"draft {n}",
            expected_answer=expected,
            reason="Gold.",
            origin=ExampleOrigin.GOLD,
        )
        for n, expected in enumerate(answers)
    ]


async def test_a_draft_is_measured_without_recording_anything():
    world = World()
    world.events.clear()
    examples = _draft_examples([True] * 5 + [False] * 5)
    model = _model({f"draft {n}": 0.9 if n < 5 else 0.1 for n in range(10)}, cost_usd=0.01)

    measured = await _measurement(world, model).measure_draft("Does it run?", examples)

    assert (measured.agreement, measured.examples) == (1.0, 10)
    assert measured.state is LitmusState.KEPT
    assert measured.decision_model == "clef"
    assert measured.cost_usd == pytest.approx(0.1)
    assert model.calls[0][1]["litmus"].instructions == "Does it run?"
    assert not world.events.get_events()
    assert world.litmus.list_tests(world.dr.id) == []


async def test_a_draft_below_the_bar_or_with_too_few_examples_stays_draft():
    world = World()
    low = await _measurement(world, _model({}, p_yes={"litmus": 0.9})).measure_draft(
        "Q?", _draft_examples([True] * 8 + [False] * 4)
    )
    few = await _measurement(world, _model({}, p_yes={"litmus": 0.9})).measure_draft(
        "Q?", _draft_examples([True] * 9)
    )

    assert low.agreement == pytest.approx(8 / 12)
    assert low.state is LitmusState.DRAFT
    assert few.state is LitmusState.DRAFT


async def test_a_draft_with_no_examples_is_refused():
    world = World()
    with pytest.raises(InvalidLitmusError, match="no examples"):
        await _measurement(world, _model({})).measure_draft("Q?", [])


async def test_a_draft_is_measured_with_the_named_model():
    world = World()
    clef, jev = _model({}, name="clef"), _model({}, name="jev")
    measured = await _measurement(world, clef, jev).measure_draft(
        "Q?", _draft_examples([True]), "jev"
    )
    assert measured.decision_model == "jev"
