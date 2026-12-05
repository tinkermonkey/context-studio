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
from typing import TYPE_CHECKING

from domain.decision.value_objects import YesNoAnswer, YesNoQuestion
from domain.litmus.entities import LitmusExample, LitmusTest
from domain.litmus.exceptions import InvalidLitmusError
from domain.litmus.value_objects import LitmusState

if TYPE_CHECKING:
    from domain.decision.ports import DecisionModels
    from domain.litmus.services import LitmusService

logger = logging.getLogger(__name__)

# The question's name in the decision-model call
QUESTION = "litmus"
# p_yes at or above this is a yes
YES_AT = 0.5


@dataclass(frozen=True)
class KeepRule:
    """
    When a measured test is kept: agreement of at least min_agreement on at
    least min_examples examples (from config.json's litmus section).
    """

    min_agreement: float = 0.85
    min_examples: int = 10

    def state_for(self, agreement: float, examples: int, current: LitmusState) -> LitmusState:
        """The state a test measured at `agreement` on `examples` examples takes."""
        if current is LitmusState.RETIRED:
            return LitmusState.RETIRED
        if examples >= self.min_examples and agreement >= self.min_agreement:
            return LitmusState.KEPT
        return LitmusState.DRAFT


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
            InvalidLitmusError: if the test has no examples
            UnknownDecisionModelError: if no instance has that name
            DecisionModelError: if the decision model can't answer one of the
                examples; the whole measurement fails and nothing is recorded
        """
        test = self._service.require_test(test_id)
        model = self._decision_models.get(model_name or self._default_model)
        examples = self._service.list_examples(test_id)
        if not examples:
            raise InvalidLitmusError(
                f"Litmus test {test.identifier} has no examples to measure it against"
            )
        question = {QUESTION: YesNoQuestion(instructions=test.question)}
        replies = await asyncio.gather(
            *(model.decide_async(example.snippet, question) for example in examples)
        )
        answers = [_answer(example, reply[QUESTION]) for example, reply in zip(examples, replies)]
        agreement = sum(a.agrees for a in answers) / len(answers)
        state = self.keep_rule.state_for(agreement, len(answers), test.state)
        recorded = self._service.record_measurement(
            test_id, agreement=agreement, examples=len(answers), state=state
        )
        costs = [reply[QUESTION].cost_usd for reply in replies]
        cost = None if any(c is None for c in costs) else sum(c for c in costs if c is not None)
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
