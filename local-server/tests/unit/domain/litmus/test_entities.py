"""Unit tests (#1993): what a litmus test, attachment and example must hold."""

import pytest

from domain.litmus.entities import (
    MAX_QUESTION_CHARS,
    LitmusAttachment,
    LitmusExample,
    LitmusTest,
)
from domain.litmus.value_objects import AttachedKind, ExampleOrigin, LitmusState, Polarity


def a_test(**fields):
    return LitmusTest(
        **{
            "id": "t1",
            "taxonomy_id": "dr",
            "identifier": "names_a_harm",
            "question": "Does the text name something that could go wrong?",
            **fields,
        }
    )


def test_a_test_starts_as_a_draft_with_nothing_measured():
    test = a_test()
    assert (test.state, test.measured_agreement, test.measured_examples) == (
        LitmusState.DRAFT,
        None,
        None,
    )


def test_a_state_given_as_text_is_coerced():
    assert a_test(state="retired").state is LitmusState.RETIRED


@pytest.mark.parametrize(
    "fields",
    [
        {"identifier": "Names A Harm"},
        {"question": "  "},
        {"question": "x" * (MAX_QUESTION_CHARS + 1)},
        {"state": "maybe"},
        {"measured_agreement": 1.2},
        {"measured_examples": -1},
    ],
)
def test_a_test_refuses_what_it_cannot_hold(fields):
    with pytest.raises(ValueError):
        a_test(**fields)


def test_an_attachment_coerces_its_kind_and_polarity():
    attachment = LitmusAttachment(
        id="a1", test_id="t1", entity_kind="individual", entity_id="i1", polarity="away"
    )
    assert (attachment.entity_kind, attachment.polarity) == (AttachedKind.INDIVIDUAL, Polarity.AWAY)


@pytest.mark.parametrize(
    "fields",
    [{"entity_kind": "scheme"}, {"polarity": "sideways"}, {"entity_id": ""}],
)
def test_an_attachment_refuses_what_it_cannot_hold(fields):
    with pytest.raises(ValueError):
        LitmusAttachment(
            **{
                "id": "a1",
                "test_id": "t1",
                "entity_kind": "class",
                "entity_id": "c1",
                "polarity": "toward",
                **fields,
            }
        )


def test_an_example_holds_a_snippet_an_answer_and_a_reason():
    example = LitmusExample(
        id="e1", test_id="t1", snippet="It may fail.", expected_answer=False, reason="Hedged."
    )
    assert (example.expected_answer, example.origin) == (False, ExampleOrigin.DRAFT)


@pytest.mark.parametrize(
    "fields",
    [
        {"snippet": ""},
        {"reason": " "},
        {"expected_answer": "yes"},
        {"origin": "guess"},
        {"snippet": "x" * 4001},
    ],
)
def test_an_example_refuses_what_it_cannot_hold(fields):
    with pytest.raises(ValueError):
        LitmusExample(
            **{
                "id": "e1",
                "test_id": "t1",
                "snippet": "It may fail.",
                "expected_answer": True,
                "reason": "A harm.",
                **fields,
            }
        )
