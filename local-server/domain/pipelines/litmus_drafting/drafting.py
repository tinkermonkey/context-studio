"""
One LLM call that drafts a litmus test for a confusable pair (#1996).

The model reads both classes (title, definition, the taxonomy's notes on when
to use the other, the signals that something is one) and a few gold passages
of each, and answers with one yes/no question about a passage that tells the
two apart, and which of the two a yes means. It writes no examples: those come
from gold, and the ones it was shown are not the ones the draft is measured on.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from domain.extraction.exceptions import IncompleteLLMResponseError
from domain.extraction.llm_calls import TokenTally, complete_parsed
from domain.litmus.entities import MAX_QUESTION_CHARS, MAX_REASON_CHARS
from domain.ontology.entities import Class
from domain.pipelines.llm_json import extract_json
from domain.pipelines.ports import LLMProvider

from .pairs import GoldPassage

DRAFT_STAGE = "draft"

SYSTEM_PROMPT = """You write litmus tests for a taxonomy. A litmus test is one polarizing yes/no question about a short passage that tells apart two classes extraction confuses. A decision model will answer it against passages that describe one thing each, so the question must be answerable from the passage alone.

A good test:
- asks about one observable property of the thing the passage describes, the property that differs between the two classes;
- is answered yes for things of one class and no for things of the other;
- does not name either class, and does not ask "is this a ...?";
- is one sentence, under 300 characters, ending in a question mark.

Answer with one JSON object and nothing else:
{"question": "<the yes/no question>", "yes_means": "A" or "B", "reason": "<one sentence: the difference it tests>"}"""


@dataclass(frozen=True)
class Draft:
    """
    A drafted question for a pair.

    Attributes:
        question: The yes/no question
        yes_means: The class a yes means; the other is what a no means
        no_means: The other class
        reason: The difference it tests, in one sentence
    """

    question: str
    yes_means: Class
    no_means: Class
    reason: str


def user_prompt(
    a: Class,
    b: Class,
    shown_a: Sequence[GoldPassage],
    shown_b: Sequence[GoldPassage],
) -> str:
    """
    Both classes and the gold passages shown of each, as A and B, with what
    the taxonomy says about when to use the one rather than the other.
    """
    parts = []
    for label, cls, other, shown in (("A", a, b, shown_a), ("B", b, a, shown_b)):
        lines = [f"## Class {label}: {cls.title}", "", cls.description or "(no definition)"]
        notes = [
            f"Use {other.title} instead when {d['when']}"
            for d in cls.distinguish_from
            if d.get("class_id") == other.id and d.get("when")
        ]
        if notes:
            lines += ["", *notes]
        if cls.evidence_signals:
            lines += [
                "",
                "Signals that something is one:",
                *(f"- {s}" for s in cls.evidence_signals),
            ]
        if shown:
            lines += ["", f"Passages about things a person classed as {cls.title}:"]
            lines += [f'- {p.title}: "{p.snippet}"' for p in shown]
        parts.append("\n".join(lines))
    parts.append(
        "Write the litmus test that tells a passage about a thing of class A from one"
        " about a thing of class B."
    )
    return "\n\n".join(parts)


def parse_draft(content: str, a: Class, b: Class) -> Draft:
    """
    The draft in a response; IncompleteLLMResponseError when it is not one (so
    it is asked for again).
    """
    try:
        data = extract_json(content)
    except (ValueError, json.JSONDecodeError) as exc:
        raise IncompleteLLMResponseError(f"Not a JSON object: {exc}") from exc
    if not isinstance(data, dict):
        raise IncompleteLLMResponseError("The answer is not a JSON object")
    question = data.get("question")
    yes_means = data.get("yes_means")
    reason = data.get("reason")
    if not isinstance(question, str) or not question.strip().endswith("?"):
        raise IncompleteLLMResponseError("question is not a question")
    if len(question.strip()) > MAX_QUESTION_CHARS:
        raise IncompleteLLMResponseError(f"question is over {MAX_QUESTION_CHARS} characters")
    if yes_means not in ("A", "B"):
        raise IncompleteLLMResponseError('yes_means is not "A" or "B"')
    if not isinstance(reason, str) or not reason.strip():
        raise IncompleteLLMResponseError("reason is missing")
    yes, no = (a, b) if yes_means == "A" else (b, a)
    return Draft(
        question=question.strip(),
        yes_means=yes,
        no_means=no,
        reason=reason.strip()[:MAX_REASON_CHARS],
    )


def draft_test(
    llm: LLMProvider,
    a: Class,
    b: Class,
    shown_a: Sequence[GoldPassage],
    shown_b: Sequence[GoldPassage],
    *,
    model: str,
    temperature: float,
    max_tokens: int,
    spent: TokenTally,
    sleep: Callable[[float], None] = time.sleep,
) -> Draft:
    """
    Ask the LLM for a pair's draft (asked again under complete_parsed's rules
    when the answer is not one).

    Raises:
        IncompleteLLMResponseError, LLMProviderError: when no draft came back
    """
    request: dict[str, Any] = {
        "system_prompt": SYSTEM_PROMPT,
        "user_prompt": user_prompt(a, b, shown_a, shown_b),
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": "json",
    }
    return complete_parsed(
        llm, sleep, DRAFT_STAGE, request, lambda content: parse_draft(content, a, b), spent
    )
