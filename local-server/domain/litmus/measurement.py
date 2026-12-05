"""
Measuring a litmus test (#1994): how often a decision model gives each of the
test's examples its expected answer.

Each example's snippet is the state and the test's question a yes/no question;
the answer is yes when p_yes is at least 0.5. The agreement and the number of
examples are recorded on the test, and the keep rule sets its state: kept when
the decision model agrees often enough on enough examples, else a draft. A
retired test stays retired. Measuring retypes nothing: tests only advise.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Sequence

from domain.decision.value_objects import YesNoAnswer, YesNoQuestion
from domain.litmus.entities import LitmusExample, LitmusTest
from domain.litmus.exceptions import InvalidLitmusError
from domain.litmus.value_objects import KeepRule, LitmusState

if TYPE_CHECKING:
    from domain.decision.ports import DecisionModel, DecisionModels
    from domain.litmus.services import LitmusService

logger = logging.getLogger(__name__)

# The question's name in the decision-model call
QUESTION = "litmus"
# p_yes at or above this is a yes
YES_AT = 0.5


@dataclass(frozen=True)
class ExampleAnswer:
    """What the decision model said about one example."""

    example_id: str
    snippet: str
    expected_answer: bool
    # The probability of yes (None when the model gave none)
    p_yes: float | None
    # p_yes >= 0.5 (None when the model gave no probability)
    answer: bool | None
    agrees: bool


@dataclass(frozen=True)
class Measurement:
    """A test as measured, with each example's answer."""

    test: LitmusTest
    decision_model: str
    agreement: float
    examples: int
    keep_rule: KeepRule
    answers: list[ExampleAnswer]
    # Summed over the examples; None when the model has no price configured
    cost_usd: float | None


@dataclass(frozen=True)
class DraftMeasurement:
    """
    A question not yet in the library, measured against examples: nothing is
    recorded. state is what the keep rule would give a draft test measured so.
    """

    question: str
    decision_model: str
    agreement: float
    examples: int
    state: LitmusState
    answers: list[ExampleAnswer]
    # Summed over the examples; None when the model has no price configured
    cost_usd: float | None


class LitmusMeasurement:
    """Measure litmus tests against their examples and record the result."""

    def __init__(
        self,
        service: LitmusService,
        decision_models: DecisionModels,
        keep_rule: KeepRule,
        default_model: str | None = None,
    ) -> None:
        """
        Args:
            service: Reads the test and its examples, and records the result
            decision_models: The configured decision-model instances
            keep_rule: When a measured test is kept
            default_model: The instance that measures when none is named
                (config.json's litmus.decision_model); None takes the
                decision models' own default
        """
        self._service = service
        self._decision_models = decision_models
        self.keep_rule = keep_rule
        self._default_model = default_model

    async def measure(self, test_id: str, model_name: str | None = None) -> Measurement:
        """
        Ask the test's question of each of its examples with the named
        decision model (else litmus.decision_model, else the default), then
        record the agreement, the count and the state the keep rule gives. A
        kept test that measures below the bar goes back to draft.

        Raises:
            LitmusNotFoundError: if there is no such test
            InvalidLitmusError: if the test has no examples, or its question
                changed while it was being measured
            UnknownDecisionModelError: if no instance has that name
            DecisionModelError: if the decision model can't answer one of the
                examples; the whole measurement fails and nothing is recorded
        """
        # The service reads and writes storage synchronously: off the event loop
        test = await asyncio.to_thread(self._service.require_test, test_id)
        model = self._decision_models.get(model_name or self._default_model)
        examples = await asyncio.to_thread(self._service.list_examples, test_id)
        if not examples:
            raise InvalidLitmusError(
                f"Litmus test {test.identifier} has no examples to measure it against"
            )
        answers, agreement, cost = await _ask(model, test.question, examples)
        recorded = await asyncio.to_thread(
            self._service.record_measurement,
            test_id,
            question=test.question,
            agreement=agreement,
            examples=len(answers),
            keep_rule=self.keep_rule,
        )
        logger.info(
            "Measured litmus test %s (%s) with %s: %.2f agreement on %d examples, %s -> %s",
            test.identifier,
            test.id,
            model.name,
            agreement,
            len(answers),
            test.state.value,
            recorded.state.value,
        )
        return Measurement(
            test=recorded,
            decision_model=model.name,
            agreement=agreement,
            examples=len(answers),
            keep_rule=self.keep_rule,
            answers=answers,
            cost_usd=cost,
        )

    async def measure_draft(
        self,
        question: str,
        examples: Sequence[LitmusExample],
        model_name: str | None = None,
    ) -> DraftMeasurement:
        """
        Ask a drafted question of examples as measure() asks a test's, and say
        what the keep rule would make of it, recording nothing: a drafted test
        is proposed, and kept only by measuring it once it is in the library.

        Raises:
            InvalidLitmusError: if there are no examples
            UnknownDecisionModelError: if no instance has that name
            DecisionModelError: if the decision model can't answer one of them
        """
        if not examples:
            raise InvalidLitmusError("A drafted litmus test has no examples to measure it against")
        model = self._decision_models.get(model_name or self._default_model)
        answers, agreement, cost = await _ask(model, question, examples)
        return DraftMeasurement(
            question=question,
            decision_model=model.name,
            agreement=agreement,
            examples=len(answers),
            state=self.keep_rule.state_for(agreement, len(answers), LitmusState.DRAFT),
            answers=answers,
            cost_usd=cost,
        )


async def _ask(
    model: DecisionModel, question: str, examples: Sequence[LitmusExample]
) -> tuple[list[ExampleAnswer], float, float | None]:
    """
    Each example's answer to the question, the share answered as expected, and
    the summed cost (None when the model has no price). All calls run to their
    end; the first failure is raised.
    """
    asked = {QUESTION: YesNoQuestion(instructions=question)}
    results = await asyncio.gather(
        *(model.decide_async(example.snippet, asked) for example in examples),
        return_exceptions=True,
    )
    for result in results:
        if isinstance(result, BaseException):
            raise result
    replies = [r for r in results if not isinstance(r, BaseException)]
    answers = [_answer(example, reply[QUESTION]) for example, reply in zip(examples, replies)]
    agreement = sum(a.agrees for a in answers) / len(answers)
    costs = [reply[QUESTION].cost_usd for reply in replies]
    cost = None if any(c is None for c in costs) else sum(c for c in costs if c is not None)
    return answers, agreement, cost


def _answer(example: LitmusExample, reply: object) -> ExampleAnswer:
    p_yes = reply.p_yes if isinstance(reply, YesNoAnswer) else None
    answer = None if p_yes is None else p_yes >= YES_AT
    return ExampleAnswer(
        example_id=example.id,
        snippet=example.snippet,
        expected_answer=example.expected_answer,
        p_yes=p_yes,
        answer=answer,
        agrees=answer is not None and answer == example.expected_answer,
    )
