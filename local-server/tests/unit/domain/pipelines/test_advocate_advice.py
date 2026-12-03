"""
Unit tests (#1779): one advocate's advice. An answer about an operation the
advocate wasn't asked about, a second answer on one operation, an unknown
stance or an answer without a rationale is dropped with a warning and the rest
kept; an answer that isn't the JSON asked for is asked again, and a call that
never gets one records no opinion and reports why.
"""

import json

import pytest

from domain.advocacy.entities import Advocate
from domain.advocacy.opinions import Stance
from domain.extraction.exceptions import IncompleteLLMResponseError
from domain.pipelines.advocate_review.advice import advise, parse_advice, system_prompt
from domain.pipelines.advocate_review.briefing import Briefing
from domain.pipelines.exceptions import LLMRequestRefusedError
from domain.pipelines.ports import LLMResponse

BRIEFING = Briefing(
    proposal_id="p1",
    taxonomy_id="t1",
    taxonomy_title="House",
    seqs=(1, 2),
    text="# Operations to give an opinion on (2)",
)
ADVOCATE = Advocate(
    id="a1",
    name="Senior Ontologist",
    constituent="the people who maintain the taxonomy",
    perspective="Cares about class boundaries and clear definitions.",
)


def opinion(seq, stance="support", rationale="Reads well.", **extra):
    return {"seq": seq, "stance": stance, "rationale": rationale, **extra}


class ScriptedLLM:
    """Answers each call with the next scripted reply (a string or an exception)."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.forgotten = 0

    def complete(self, **request):
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return LLMResponse(
            content=reply,
            tokens_in=100,
            tokens_out=20,
            duration_ms=5.0,
            finish_reason="stop",
            model=request["model"],
        )

    def forget(self, **request):
        self.forgotten += 1


def test_a_whole_answer_keeps_each_opinion_and_the_overall_one():
    content = json.dumps(
        {
            "opinions": [
                opinion(1, cites=["room", "room.floor_area"]),
                opinion(2, "concern", suggested_change="Say which unit.  "),
            ],
            "overall": {"stance": "support", "rationale": "A clear change.", "cites": []},
        }
    )

    kept, warnings, dropped = parse_advice(content, (1, 2))

    assert [(o.seq, o.stance) for o in kept] == [
        (1, Stance.SUPPORT),
        (2, Stance.CONCERN),
        (None, Stance.SUPPORT),
    ]
    assert kept[0].cites == ("room", "room.floor_area")
    assert kept[1].suggested_change == "Say which unit."
    assert (warnings, dropped) == ([], 0)


def test_answers_it_was_not_asked_for_or_cannot_be_read_are_dropped_with_a_warning():
    content = json.dumps(
        {
            "opinions": [
                opinion(1),
                opinion(1, "oppose"),  # a second on one operation
                opinion(3),  # not asked about
                opinion(2, "maybe"),  # unknown stance
                {"seq": 2, "stance": "oppose", "rationale": "  "},  # no rationale
                "support",  # not an object
            ],
            "overall": {"stance": "agree", "rationale": "x"},
        }
    )

    kept, warnings, dropped = parse_advice(content, (1, 2))

    assert [(o.seq, o.stance) for o in kept] == [(1, Stance.SUPPORT)]
    assert dropped == 6
    assert any("operation 3, which it wasn't asked about" in w for w in warnings)
    assert any("unknown stance ('maybe')" in w for w in warnings)
    assert any("second opinion on operation 1" in w for w in warnings)
    assert any("whole proposal" in w for w in warnings)
    assert warnings[-1] == "Gave no opinion on operation 2"


@pytest.mark.parametrize(
    "content", ["I support it all.", json.dumps({"opinion": []}), json.dumps([opinion(1)])]
)
def test_an_answer_that_is_not_the_json_asked_for_is_no_answer(content):
    with pytest.raises(IncompleteLLMResponseError):
        parse_advice(content, (1,))


def test_advise_asks_again_after_an_answer_it_cannot_read():
    good = json.dumps({"opinions": [opinion(1), opinion(2, "no_view")], "overall": None})
    llm = ScriptedLLM("Here are my thoughts...", good)

    advice = advise(llm, ADVOCATE, BRIEFING, model="m", sleep=lambda s: None)

    assert not advice.failed
    assert [o.stance for o in advice.opinions] == [Stance.SUPPORT, Stance.NO_VIEW]
    assert llm.forgotten == 1
    assert advice.metadata["tokens_in"] == 200 and advice.metadata["tokens_out"] == 40
    request = llm.requests[0]
    assert request["system_prompt"] == system_prompt(ADVOCATE, "House")
    assert "You are Senior Ontologist" in request["system_prompt"]
    assert "Cares about class boundaries" in request["system_prompt"]
    assert request["user_prompt"] == BRIEFING.text
    assert request["response_format"] == "json"


def test_a_failed_call_gives_no_opinion_and_says_why():
    llm = ScriptedLLM("no", "still no", "never")

    advice = advise(llm, ADVOCATE, BRIEFING, model="m", sleep=lambda s: None)

    assert advice.failed and advice.opinions == []
    assert advice.incomplete_response
    assert "3 attempts" in (advice.failure_reason or "")
    assert advice.metadata["tokens_in"] == 300


def test_a_refused_request_fails_at_once():
    llm = ScriptedLLM(LLMRequestRefusedError("The key was rejected"))

    advice = advise(llm, ADVOCATE, BRIEFING, model="m", sleep=lambda s: None)

    assert advice.failed and advice.provider_refused
    assert advice.failure_reason == "The key was rejected"
    assert len(llm.requests) == 1
