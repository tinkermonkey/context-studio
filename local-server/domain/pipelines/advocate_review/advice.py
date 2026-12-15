"""
One advocate's advice on a briefing: one JSON call through the LLMProvider, or
(advise_with_lookups) a turn of the chat tool loop in which it may look the
taxonomy up first.

``advise(llm, advocate, briefing, ...)`` is the reusable step: the advocate
review pipeline calls it once per advocate, and any other orchestrator can call
it on a proposal of its own, as SingleCallOrchestrator calls pre_review. It
records nothing: the caller records the opinions it returns.

The persona goes in the system prompt, the briefing in the user prompt. The
call is made under the rules of llm_calls.complete_parsed: an answer that is
not a JSON object with an ``opinions`` list is not an answer, so it is asked for
again, and a provider failure that may pass is retried. Within an answer, an
opinion about an operation the advocate wasn't asked about, a second opinion on
one operation, an unknown stance or an opinion without a rationale is dropped
with a warning, and the rest are kept. A call that fails returns no opinions
and a failure_reason: it is never read as support.

``advise_with_lookups`` asks through the ChatModel port instead, with
read-only lookup tools on the taxonomy (search, get entity, neighbours,
relationships) and a budget of tool rounds. The briefing it sends says that
the tools read the taxonomy before the proposal is applied. Every lookup is
kept on the advice (tool_calls), and the answer is read as advise reads it.
An answer that doesn't parse, a model failure or a budget spent without an
answer fails the advocate; nothing is asked again.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import aclosing
from dataclasses import dataclass, field
from typing import Any

from domain.advocacy.entities import Advocate
from domain.advocacy.opinions import Stance, ToolCall
from domain.chat.ports import ChatModel, ChatTool
from domain.chat.tool_loop import InMemoryTranscript, ToolLoop
from domain.chat.value_objects import (
    ChatFailed,
    ChatRole,
    TextBlock,
    ToolFinished,
    ToolStarted,
    TurnCompleted,
)
from domain.extraction.exceptions import IncompleteLLMResponseError
from domain.extraction.llm_calls import TokenTally, complete_parsed, failure_fields
from domain.pipelines.llm_json import extract_json
from domain.pipelines.ports import LLMProvider, LLMResponse

from .briefing import Briefing

_logger = logging.getLogger(__name__)

ADVISE_STAGE = "advise"
# The output limit of one advocate's answer: a briefing of 40 schema operations
# took 4,400 to 12,200 tokens per advocate (#2205)
MAX_OUTPUT_TOKENS = 16000
STANCES = tuple(s.value for s in Stance)

SYSTEM_PROMPT = """You are {name}, an advocate on the review panel of the {taxonomy} taxonomy. You speak for {constituent}.

Your perspective:
{perspective}{bar}

A change proposal to the taxonomy is under review. People decide each of its operations; your opinion is advice that they, and the proposer, read before they do. Judge each operation you are asked about from your perspective, using the facts in the briefing. Say no_view when an operation doesn't touch what you care about.

Answer with one JSON object and nothing else:
{{"opinions": [{{"seq": <the operation's number>, "stance": "support" | "oppose" | "concern" | "no_view", "rationale": "<why, in one to three sentences>", "cites": ["<identifier of an entity your rationale relies on>"], "suggested_change": "<what you would change instead, in words>" or null}}], "overall": {{"stance": ..., "rationale": ..., "cites": [...], "suggested_change": ...}} or null}}

Give one opinion for each operation in the briefing, and no others. Cite entities by the identifiers the briefing names them by. Give "overall" only when you have a view of the proposal as a whole that no single operation carries; otherwise null."""

BAR_PROMPT = """

Your bar for oppose and concern (when you oppose an operation, and when a doubt is only a concern):
{stated_bar}"""

LOOKUP_PROMPT = """

Before you answer you may look the taxonomy up with the tools: search it, read an entity, its relationships or its neighbours. The briefing shows each operation's neighbourhood, not the whole taxonomy, so before you judge a new class or relationship type, search for anything it might overlap or duplicate. Keep to the lookups your judgement needs; you have {rounds} rounds of lookups. Then write your answer as the reply's text, not through a tool: the JSON object alone, no other text."""

LOOKUP_NOTE = """

## Looking the taxonomy up

The lookup tools read the taxonomy as it is now, before this proposal is applied: what the proposal adds is not there yet, and what it changes or deletes is still as it was. They see only this taxonomy."""

LOOKUP_LIMIT_NOTE = (
    "Lookup limit reached. Answer now with the JSON object alone, without calling more"
    " tools, from what you have found."
)


@dataclass(frozen=True)
class AdviceItem:
    """
    One opinion as an advocate gave it, not yet recorded.

    Attributes:
        seq: The operation; None for the whole proposal
        stance: Its stance
        rationale: Why
        cites: The entities it cites, as the advocate named them
        suggested_change: A change it suggests, in words, or None
    """

    seq: int | None
    stance: Stance
    rationale: str
    cites: tuple[str, ...] = ()
    suggested_change: str | None = None


@dataclass
class Advice:
    """
    What one advocate made of a briefing.

    ``failure_reason`` set means the call failed: there are no opinions, and
    the failure fields read as on pre_review's result. ``metadata`` holds the
    model, tokens_in, tokens_out and duration_ms of every response received,
    used or not. ``tool_calls`` are the lookups made (advise_with_lookups),
    in order, failed or not.
    """

    advocate_id: str
    opinions: list[AdviceItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    dropped: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
    tool_calls: list[ToolCall] = field(default_factory=list)
    failure_reason: str | None = None
    incomplete_response: bool = False
    provider_failed: bool = False
    provider_refused: bool = False

    @property
    def failed(self) -> bool:
        return self.failure_reason is not None


class _Tokens(TokenTally):
    """The tokens of every response received, input and output apart."""

    def __init__(self) -> None:
        super().__init__()
        self.tokens_in = 0
        self.tokens_out = 0

    def add(self, response: LLMResponse) -> None:
        super().add(response)
        self.tokens_in += response.tokens_in
        self.tokens_out += response.tokens_out


def system_prompt(advocate: Advocate, taxonomy_title: str) -> str:
    """
    The advocate's persona and the answer it is asked for. Its stated bar is
    added only when it has one: with none the prompt is as it was before
    advocates had bars.
    """
    return SYSTEM_PROMPT.format(
        name=advocate.name,
        taxonomy=taxonomy_title,
        constituent=advocate.constituent,
        perspective=advocate.perspective,
        bar=BAR_PROMPT.format(stated_bar=advocate.stated_bar) if advocate.stated_bar else "",
    )


def advise(
    llm: LLMProvider,
    advocate: Advocate,
    briefing: Briefing,
    *,
    model: str,
    temperature: float = 0.0,
    max_tokens: int = MAX_OUTPUT_TOKENS,
    sleep: Callable[[float], None] = time.sleep,
) -> Advice:
    """
    Ask one advocate for its opinions on a briefing: one LLM call (asked again
    under complete_parsed's rules when it gets no whole answer).

    Args:
        llm: The provider to ask
        advocate: Who is asked; its persona is the system prompt
        briefing: What it is asked about (BriefingBuilder.build)
        model, temperature, max_tokens: The call's parameters
        sleep: Waits before a retried call

    Returns:
        The opinions it gave, with warnings for what was dropped; on failure
        none, and a failure_reason
    """
    request = {
        "system_prompt": system_prompt(advocate, briefing.taxonomy_title),
        "user_prompt": briefing.text,
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": "json",
    }
    spent = _Tokens()
    started = time.monotonic()
    advice = Advice(advocate_id=advocate.id)
    try:
        advice.opinions, advice.warnings, advice.dropped = complete_parsed(
            llm,
            sleep,
            ADVISE_STAGE,
            request,
            lambda content: parse_advice(content, briefing.seqs),
            spent,
            stop_when_cut_off=True,
        )
    except Exception as exc:
        _logger.error(
            "Advocate %s (%s) failed on proposal %s: %s",
            advocate.id,
            advocate.name,
            briefing.proposal_id,
            exc,
            exc_info=exc,
        )
        for name, value in failure_fields(exc).items():
            setattr(advice, name, value)
    advice.metadata = {
        "model": model,
        "tokens_in": spent.tokens_in,
        "tokens_out": spent.tokens_out,
        "duration_ms": int((time.monotonic() - started) * 1000),
    }
    for warning in advice.warnings:
        _logger.warning(
            "Advocate %s on proposal %s: %s", advocate.id, briefing.proposal_id, warning
        )
    return advice


async def advise_with_lookups(
    chat_model: ChatModel,
    tools: Sequence[ChatTool],
    advocate: Advocate,
    briefing: Briefing,
    *,
    model: str,
    max_tokens: int = MAX_OUTPUT_TOKENS,
    max_rounds: int = 4,
) -> Advice:
    """
    Ask one advocate for its opinions on a briefing, letting it look the
    taxonomy up first: one turn of the tool loop, at most max_rounds rounds of
    lookups.

    Args:
        chat_model: The tool-calling model port to ask through
        tools: The read-only lookups on the proposal's taxonomy
        advocate: Who is asked; its persona is the system prompt
        briefing: What it is asked about (BriefingBuilder.build)
        model, max_tokens: The requests' model and output limit (the chat
            model port takes no temperature)
        max_rounds: The most model-to-tools round trips

    Returns:
        The opinions it gave and every lookup it made; on failure no
        opinions, and a failure_reason
    """
    started = time.monotonic()
    advice = Advice(advocate_id=advocate.id)
    transcript = InMemoryTranscript()
    await transcript.append(ChatRole.USER, (TextBlock(briefing.text + LOOKUP_NOTE),))
    calls: dict[str, ToolStarted] = {}
    tokens_in = tokens_out = 0
    failure: str | None = None
    label = f"advocate {advocate.id} on proposal {briefing.proposal_id}"
    exhausted = f"{advocate.name} used all {max_rounds} rounds of lookups without answering"
    turn = ToolLoop(chat_model, tools).run(
        transcript,
        system=system_prompt(advocate, briefing.taxonomy_title)
        + LOOKUP_PROMPT.format(rounds=max_rounds),
        model=model,
        max_rounds=max_rounds,
        max_tokens=max_tokens,
        limit_note=LOOKUP_LIMIT_NOTE,
        exhausted_message=exhausted,
        label=label,
    )
    async with aclosing(turn):
        async for event in turn:
            if isinstance(event, ToolStarted):
                calls[event.tool_use_id] = event
            elif isinstance(event, ToolFinished):
                started_call = calls.get(event.tool_use_id)
                advice.tool_calls.append(
                    ToolCall(
                        name=event.name,
                        input=dict(started_call.input) if started_call else {},
                        summary=event.summary,
                        is_error=event.is_error,
                    )
                )
            elif isinstance(event, TurnCompleted):
                tokens_in, tokens_out = event.tokens_in, event.tokens_out
            elif isinstance(event, ChatFailed):
                failure = event.message
    # A failed turn's tokens are counted from what it stored
    if failure is not None:
        tokens_in = sum(m.tokens_in for m in transcript.messages)
        tokens_out = sum(m.tokens_out for m in transcript.messages)
        advice.failure_reason = failure
        advice.provider_failed = failure != exhausted
    else:
        try:
            advice.opinions, advice.warnings, advice.dropped = parse_advice(
                transcript.answer_text(), briefing.seqs
            )
        except IncompleteLLMResponseError as exc:
            for name, value in failure_fields(exc).items():
                setattr(advice, name, value)
    if advice.failed:
        _logger.error(
            "Advocate %s (%s) failed on proposal %s after %d lookups: %s",
            advocate.id,
            advocate.name,
            briefing.proposal_id,
            len(advice.tool_calls),
            advice.failure_reason,
        )
    advice.metadata = {
        "model": model,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "duration_ms": int((time.monotonic() - started) * 1000),
        "tool_calls": len(advice.tool_calls),
    }
    for warning in advice.warnings:
        _logger.warning(
            "Advocate %s on proposal %s: %s", advocate.id, briefing.proposal_id, warning
        )
    return advice


def parse_advice(content: str, seqs: tuple[int, ...]) -> tuple[list[AdviceItem], list[str], int]:
    """
    Read an answer: a JSON object with an ``opinions`` list and an optional
    ``overall`` opinion.

    Returns:
        The opinions kept, a warning per opinion dropped and per operation
        given none, and how many were dropped

    Raises:
        IncompleteLLMResponseError: If the answer is no such object: that is
            no answer, never "no opinions"
    """
    try:
        data = extract_json(content)
    except ValueError as exc:
        raise IncompleteLLMResponseError(f"its JSON does not parse ({exc})") from exc
    if not isinstance(data, dict) or not isinstance(data.get("opinions"), list):
        raise IncompleteLLMResponseError("its JSON has no opinions list")
    asked = set(seqs)
    kept: list[AdviceItem] = []
    warnings: list[str] = []
    seen: set[int] = set()
    for entry in data["opinions"]:
        item, problem = _item(entry, whole=False)
        if item is not None and item.seq not in asked:
            problem = f"an opinion on operation {item.seq}, which it wasn't asked about"
            item = None
        elif item is not None and item.seq in seen:
            problem = f"a second opinion on operation {item.seq}"
            item = None
        if item is None:
            warnings.append(f"Dropped {problem}")
            continue
        if item.seq is not None:
            seen.add(item.seq)
        kept.append(item)
    overall = data.get("overall")
    if overall is not None:
        item, problem = _item(overall, whole=True)
        if item is None:
            warnings.append(f"Dropped the opinion on the whole proposal: {problem}")
        else:
            kept.append(item)
    dropped = len(warnings)
    missing = [seq for seq in seqs if seq not in seen]
    if missing:
        warnings.append(f"Gave no opinion on operation {', '.join(str(s) for s in missing)}")
    return kept, warnings, dropped


def _item(entry: Any, whole: bool) -> tuple[AdviceItem | None, str]:
    """An opinion from one entry of the answer, or None and why it was dropped."""
    if not isinstance(entry, Mapping):
        return None, "an opinion that is not an object"
    seq: int | None = None
    if not whole:
        raw = entry.get("seq")
        if isinstance(raw, bool) or not isinstance(raw, (int, str)):
            return None, f"an opinion with no operation number ({raw!r})"
        try:
            seq = int(raw)
        except ValueError:
            return None, f"an opinion with no operation number ({raw!r})"
    where = "the whole proposal" if whole else f"operation {seq}"
    stance = entry.get("stance")
    if stance not in STANCES:
        return None, f"an opinion on {where} with an unknown stance ({stance!r})"
    rationale = entry.get("rationale")
    if not isinstance(rationale, str) or not rationale.strip():
        return None, f"an opinion on {where} with no rationale"
    cites = entry.get("cites") or []
    suggested = entry.get("suggested_change")
    return (
        AdviceItem(
            seq=seq,
            stance=Stance(stance),
            rationale=rationale.strip(),
            cites=(
                tuple(str(c).strip() for c in cites if isinstance(c, (str, int)) and str(c).strip())
                if isinstance(cites, list)
                else ()
            ),
            suggested_change=suggested.strip() or None if isinstance(suggested, str) else None,
        ),
        "",
    )
