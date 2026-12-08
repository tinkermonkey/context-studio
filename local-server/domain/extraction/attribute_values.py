"""
Attribute values: a stage that sets the values of a class's attributes that
the source text states, for the individuals an extraction typed (#2071).

Typing says what an individual is; a class also declares attributes (a
requirement's priority, an obligation of must/should/may). One call reads a
batch of typed individuals, each with its class and the passage that states
it, against the attributes of their classes (identifier, datatype, allowed
values, description), and sets only the values a passage states. The rest stay
unset: a reviewer sets them, or leaves them empty.

An answer is checked as a proposal checks a create: a value for something that
is not an attribute of the individual's class, or that does not fit the
attribute's datatype or allowed values, is left out and a warning counts it.
A batch that could not be read leaves its individuals without values and a
warning says so; it never fails the run, since a typed individual stands
without them. The calls follow llm_calls.complete_parsed.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from domain.ontology.attribute_values import fitting_values
from domain.ontology.entities import AttributeDefinition
from domain.pipelines.ports import LLMProvider
from domain.pipelines.stage_prompts import StagePrompt, render

from .exceptions import IncompleteLLMResponseError
from .find_then_type import _json_object
from .llm_calls import TokenTally, complete_parsed, failure_fields

_logger = logging.getLogger(__name__)

# The most individuals one call reads, and the most output tokens it may write
BATCH_SIZE = 20
ATTRIBUTE_VALUES_MAX_TOKENS = 8000
# The longest passage shown per individual
_PASSAGE_CHARS = 1200


@dataclass(frozen=True)
class AttributeTarget:
    """A typed individual whose attributes are to be read: its title, class reference and passage."""

    title: str
    class_ref: str
    passage: str


@dataclass
class AttributeValuesResult:
    """
    The values a text states for its typed individuals.

    ``values`` maps an individual's index (in the targets given) to its
    values by attribute identifier; an individual that has none is absent.
    ``metadata`` holds the model and tokens spent, ``asked`` (individuals read)
    and ``not_read`` (individuals of a batch that could not be read).
    """

    values: dict[int, dict[str, Any]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, int | str] = field(default_factory=dict)
    provider_refused: bool = False


def fill_attribute_values(
    llm: LLMProvider,
    sleep: Callable[[float], None],
    targets: Sequence[AttributeTarget],
    attributes: Mapping[str, Mapping[str, AttributeDefinition]],
    model: str,
    temperature: float,
    prompt: StagePrompt,
    max_tokens: int | None = None,
    effort: str | None = None,
) -> AttributeValuesResult:
    """
    Set the values the passages state (the fill_attributes stage): one LLM call
    per BATCH_SIZE individuals.

    Args:
        targets: The typed individuals
        attributes: Each class reference's attributes, by identifier; a target
            whose class is not here, or has none, is not asked
        prompt: The stage's prompts
        max_tokens: The most output tokens a call may produce;
            ATTRIBUTE_VALUES_MAX_TOKENS when None
        effort: How much the model thinks; its default when None

    Returns:
        The values by target index; a warning for each problem met
    """
    spent = TokenTally()
    started = time.time()
    result = AttributeValuesResult()
    asked = [i for i, target in enumerate(targets) if attributes.get(target.class_ref)]
    not_read = dropped = 0
    for start in range(0, len(asked), BATCH_SIZE):
        batch = asked[start : start + BATCH_SIZE]
        classes = sorted({targets[i].class_ref for i in batch})
        request: dict[str, Any] = {
            "system_prompt": prompt.system,
            "user_prompt": render(
                prompt.user,
                {
                    "attributes": _render_attributes(classes, attributes),
                    "items": _render_items([targets[i] for i in batch]),
                },
            ),
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens or ATTRIBUTE_VALUES_MAX_TOKENS,
            "response_format": "json",
        }
        if effort is not None:
            request["effort"] = effort
        try:
            answers = complete_parsed(llm, sleep, "fill_attributes", request, _parse_answers, spent)
        except Exception as exc:
            _logger.error("Reading attribute values failed: %s", exc, exc_info=exc)
            fields = failure_fields(exc)
            not_read += len(batch)
            result.warnings.append(
                f"Attribute values of {len(batch)} individuals could not be read:"
                f" {fields['failure_reason']}"
            )
            if fields["provider_refused"]:
                # Every later call would fail the same way: none is made
                not_read += len(asked) - start - len(batch)
                result.provider_refused = True
                break
            continue
        for number, given in answers.items():
            if not 1 <= number <= len(batch):
                continue
            index = batch[number - 1]
            kept, problems = fitting_values(attributes[targets[index].class_ref], given)
            dropped += len(problems)
            if kept:
                result.values[index] = kept
    if dropped:
        result.warnings.append(
            f"{dropped} attribute values were left out because the attribute is not the class's"
            " or the value does not fit it"
        )
    result.metadata = {
        "model": model,
        **spent.usage(),
        "duration_ms": int((time.time() - started) * 1000),
        "asked": len(asked),
        "not_read": not_read,
        "filled": len(result.values),
    }
    return result


def _parse_answers(content: str) -> dict[int, dict[str, Any]]:
    """
    Read an answer: a JSON object with an ``individuals`` list of
    ``{item, attributes}``, as item number -> attributes.

    Raises:
        IncompleteLLMResponseError: If the answer is not such an object
    """
    listed = _json_object(content).get("individuals")
    if not isinstance(listed, list):
        raise IncompleteLLMResponseError("its JSON has no individuals list")
    answers: dict[int, dict[str, Any]] = {}
    for item in listed:
        if not isinstance(item, dict):
            continue
        number, given = item.get("item"), item.get("attributes")
        if isinstance(number, int) and not isinstance(number, bool) and isinstance(given, dict):
            answers.setdefault(number, {}).update(given)
    return answers


def _render_attributes(
    classes: Sequence[str], attributes: Mapping[str, Mapping[str, AttributeDefinition]]
) -> str:
    """Each class with its attributes: identifier (datatype, allowed values): description."""
    lines: list[str] = []
    for class_ref in classes:
        lines.append(f"## {class_ref}")
        for identifier, attribute in attributes[class_ref].items():
            datatype = getattr(attribute.datatype, "value", attribute.datatype)
            allowed = (
                f"; one of: {', '.join(attribute.allowed_values)}"
                if attribute.allowed_values
                else ""
            )
            description = " ".join((attribute.description or attribute.title or "").split())
            lines.append(f"- {identifier} ({datatype}{allowed}): {description}")
    return "\n".join(lines)


def _render_items(targets: Sequence[AttributeTarget]) -> str:
    return "\n".join(
        f'{number}. {target.title} | {target.class_ref} | "'
        + " ".join(target.passage.split())[:_PASSAGE_CHARS]
        + '"'
        for number, target in enumerate(targets, start=1)
    )
