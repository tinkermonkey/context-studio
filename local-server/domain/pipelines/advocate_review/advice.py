"""
One advocate's advice on a briefing: one JSON call through the LLMProvider.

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
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from domain.advocacy.entities import Advocate
from domain.advocacy.opinions import Stance
from domain.extraction.exceptions import IncompleteLLMResponseError
from domain.extraction.llm_calls import TokenTally, complete_parsed, failure_fields
from domain.pipelines.llm_json import extract_json
from domain.pipelines.ports import LLMProvider, LLMResponse

from .briefing import Briefing

_logger = logging.getLogger(__name__)

ADVISE_STAGE = "advise"
STANCES = tuple(s.value for s in Stance)

SYSTEM_PROMPT = """You are {name}, an advocate on the review panel of the {taxonomy} taxonomy. You speak for {constituent}.

Your perspective:
{perspective}

A change proposal to the taxonomy is under review. People decide each of its operations; your opinion is advice that they, and the proposer, read before they do. Judge each operation you are asked about from your perspective, using the facts in the briefing. Say no_view when an operation doesn't touch what you care about.

Answer with one JSON object and nothing else:
{{"opinions": [{{"seq": <the operation's number>, "stance": "support" | "oppose" | "concern" | "no_view", "rationale": "<why, in one to three sentences>", "cites": ["<identifier of an entity your rationale relies on>"], "suggested_change": "<what you would change instead, in words>" or null}}], "overall": {{"stance": ..., "rationale": ..., "cites": [...], "suggested_change": ...}} or null}}

Give one opinion for each operation in the briefing, and no others. Cite entities by the identifiers the briefing names them by. Give "overall" only when you have a view of the proposal as a whole that no single operation carries; otherwise null."""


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
    used or not.
    """

    advocate_id: str
    opinions: list[AdviceItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    dropped: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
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
    """The advocate's persona and the answer it is asked for."""
    return SYSTEM_PROMPT.format(
        name=advocate.name,
        taxonomy=taxonomy_title,
        constituent=advocate.constituent,
        perspective=advocate.perspective,
    )


def advise(
    llm: LLMProvider,
    advocate: Advocate,
    briefing: Briefing,
    *,
    model: str,
    temperature: float = 0.0,
    max_tokens: int = 8000,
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
