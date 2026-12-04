"""
Unit tests (#1779): one advocate's advice. An answer about an operation the
advocate wasn't asked about, a second answer on one operation, an unknown
stance or an answer without a rationale is dropped with a warning and the rest
kept; an answer that isn't the JSON asked for is asked again, and a call that
never gets one records no opinion and reports why.
"""

import asyncio
import json

from dataclasses import replace

import pytest

from domain.advocacy.entities import Advocate
from domain.advocacy.opinions import Stance
from domain.extraction.exceptions import IncompleteLLMResponseError
from domain.chat.value_objects import (
    ModelTurnEnded,
    StopReason,
    TextBlock,
    ToolOutcome,
    ToolSpec,
    ToolUseBlock,
)
from domain.pipelines.advocate_review.advice import (
    advise,
    advise_with_lookups,
    parse_advice,
    system_prompt,
)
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


def test_with_no_stated_bar_the_prompt_is_the_persona_alone():
    prompt = system_prompt(ADVOCATE, "House")
    assert (
        "Your perspective:\nCares about class boundaries and clear definitions.\n\n"
        "A change proposal to the taxonomy is under review." in prompt
    )
    assert "bar" not in prompt


def test_a_stated_bar_is_in_the_prompt_after_the_perspective():
    barred = replace(
        ADVOCATE, stated_bar="Oppose an is-a that isn't; a vague definition is a concern."
    )
    prompt = system_prompt(barred, "House")
    perspective = prompt.index("Cares about class boundaries")
    bar = prompt.index("Your bar for oppose and concern")
    assert perspective < bar < prompt.index("A change proposal to the taxonomy")
    assert "Oppose an is-a that isn't; a vague definition is a concern." in prompt
    # Everything else is as it is with no bar
    assert prompt.replace(
        prompt[prompt.index("\n\nYour bar") : prompt.index("\n\nA change")], ""
    ) == (system_prompt(ADVOCATE, "House"))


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


# ------------------------------------------------- with lookups (#1782)


class ScriptedChatModel:
    """A tool-calling chat model that replays scripted turns and keeps each request."""

    def __init__(self, *turns):
        self.turns = list(turns)
        self.requests = []

    def supports_model(self, model):
        return True

    def list_models(self):
        return []

    async def stream_chat(self, *, system, messages, tools, model, max_tokens=16000):
        self.requests.append({"system": system, "messages": list(messages), "tools": tools})
        turn = self.turns.pop(0)
        if isinstance(turn, Exception):
            raise turn
        yield ModelTurnEnded(
            stop_reason=StopReason.TOOL_USE if isinstance(turn, tuple) else StopReason.END_TURN,
            tokens_in=50,
            tokens_out=10,
            blocks=turn if isinstance(turn, tuple) else (TextBlock(turn),),
        )


class LookupTool:
    def __init__(self):
        self.calls = []

    @property
    def spec(self):
        return ToolSpec(name="search_entities", description="d", input_schema={"type": "object"})

    async def execute(self, args):
        self.calls.append(dict(args))
        return ToolOutcome(content='{"results":[]}', summary=f"Found 0 for “{args['query']}”")


def search(call_id, query):
    return (ToolUseBlock(id=call_id, name="search_entities", input={"query": query}),)


ANSWER = json.dumps({"opinions": [opinion(1), opinion(2, "concern")]})


def ask(model, tool, max_rounds=3):
    return asyncio.run(
        advise_with_lookups(model, [tool], ADVOCATE, BRIEFING, model="m", max_rounds=max_rounds)
    )


def test_an_advocate_looks_the_taxonomy_up_and_each_lookup_is_kept():
    model = ScriptedChatModel(search("c1", "group"), ANSWER)
    tool = LookupTool()

    advice = ask(model, tool)

    assert not advice.failed
    assert [(o.seq, o.stance) for o in advice.opinions] == [
        (1, Stance.SUPPORT),
        (2, Stance.CONCERN),
    ]
    assert tool.calls == [{"query": "group"}]
    assert [c.to_dict() for c in advice.tool_calls] == [
        {
            "name": "search_entities",
            "input": {"query": "group"},
            "summary": "Found 0 for “group”",
            "is_error": False,
        }
    ]
    assert (advice.metadata["tokens_in"], advice.metadata["tool_calls"]) == (100, 1)
    # The briefing says the tools read the taxonomy before the proposal is applied
    briefing_sent = model.requests[0]["messages"][0].blocks[0].text
    assert briefing_sent.startswith(BRIEFING.text)
    assert "before this proposal is applied" in briefing_sent
    assert "3 rounds of lookups" in model.requests[0]["system"]


def test_lookups_are_capped_by_the_round_budget():
    model = ScriptedChatModel(search("c1", "a"), search("c2", "b"), search("c3", "c"))
    tool = LookupTool()

    advice = ask(model, tool, max_rounds=2)

    assert advice.failed and not advice.provider_failed
    assert "used all 2 rounds of lookups" in advice.failure_reason
    assert len(tool.calls) == 2 and len(advice.tool_calls) == 2
    assert advice.opinions == []
    # The last round's results told it to answer
    assert "Lookup limit reached" in model.requests[2]["messages"][-1].blocks[-1].text


def test_an_answer_that_is_not_the_json_asked_for_fails_the_advocate():
    advice = ask(ScriptedChatModel("I support it."), LookupTool())

    assert advice.failed and advice.incomplete_response
    assert advice.opinions == []


def test_a_model_failure_fails_the_advocate_and_keeps_its_lookups():
    advice = ask(ScriptedChatModel(search("c1", "a"), RuntimeError("reset")), LookupTool())

    assert advice.failed and advice.provider_failed
    assert len(advice.tool_calls) == 1
    assert advice.metadata["tokens_in"] == 50
