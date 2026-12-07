"""
Asking litmus tests when extraction types individuals (#1997).

Each typed individual whose class, or a sibling of that class, carries kept
litmus tests has them asked in one decision-model call, its passage as the
state. A sibling is a class with the same parent class, or, for a top-level
class, another top-level class of the same concept scheme.

Each answer points toward or away from the classes its test is attached to: a
yes (p_yes of 0.5 or more) goes the way each attachment's polarity says, a no
the other way. Over the answers each attached class scores one for every
answer pointing toward it and minus one for every answer pointing away. Only
the answers that speak to the individual count: a test attached both ways
("X rather than Y") speaks only to an individual typed into one of its
classes, since its question presumes the thing is one of them (#2033: when
their answers counted for every sibling, 314 of 333 suggestions on the
benchmark were for a third class, and 3 of the 333 were right). The class
that scores highest, when it is not the typed class, scores above zero
and above the typed class, and no other class ties it, is the suggestion.

The advice is evidence for the reviewer: nothing is retyped because of it
(v1 advises only, design #1333). A call that fails leaves its individual
without advice and never fails the extraction.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from domain.decision.exceptions import DecisionModelError
from domain.decision.value_objects import YesNoAnswer, YesNoQuestion
from domain.extraction.triples import class_reference_aliases
from domain.litmus.entities import LitmusTest
from domain.litmus.value_objects import AttachedKind, LitmusState, Polarity

if TYPE_CHECKING:
    from domain.decision.ports import DecisionModels
    from domain.litmus.services import LitmusService
    from domain.ontology.entities import Class
    from domain.ontology.ports import OntologyRepository

logger = logging.getLogger(__name__)

# p_yes at or above this is a yes (as when a test is measured)
YES_AT = 0.5
# Decision-model calls in flight at once
CONCURRENCY = 6
# The key the advice is kept under, on a typing triple and in an evidence item
EVIDENCE_KEY = "litmus"
# The evidence item's label
EVIDENCE_LABEL = "Litmus tests"


@dataclass(frozen=True)
class AdviceTarget:
    """
    One typed individual to ask the tests about.

    Attributes:
        key: The caller's name for it (its advice comes back under this key)
        class_ref: The class it was typed with: an id, identifier, title or
            external reference identifier
        passage: The text it was found in: the decision model's state
    """

    key: str
    class_ref: str
    passage: str


@dataclass(frozen=True)
class TestAnswer:
    """
    One test's answer about one individual.

    toward and away are the classes the answer points toward and away from,
    its polarity applied: a yes goes the attachment's way, a no the other.
    Both are empty when the model gave no probability.
    """

    test_id: str
    identifier: str
    question: str
    p_yes: float | None
    answer: bool | None
    toward: tuple[str, ...] = ()
    away: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "test_id": self.test_id,
            "identifier": self.identifier,
            "question": self.question,
            "p_yes": None if self.p_yes is None else round(self.p_yes, 4),
            "answer": self.answer,
            "toward": list(self.toward),
            "away": list(self.away),
        }


@dataclass(frozen=True)
class LitmusAdvice:
    """What the tests said about one individual, and the class they point to (if any)."""

    decision_model: str
    typed_class_id: str
    answers: tuple[TestAnswer, ...]
    suggested_class_id: str | None = None

    def as_dict(self) -> dict[str, Any]:
        """As JSON: what a typing triple carries under "litmus"."""
        return {
            "decision_model": self.decision_model,
            "typed_class_id": self.typed_class_id,
            "suggested_class_id": self.suggested_class_id,
            "answers": [answer.as_dict() for answer in self.answers],
        }

    @classmethod
    def from_dict(cls, data: Any) -> LitmusAdvice | None:
        """Read advice back from as_dict's shape; None when it doesn't read."""
        if not isinstance(data, Mapping):
            return None
        model, typed = data.get("decision_model"), data.get("typed_class_id")
        suggested = data.get("suggested_class_id")
        answers = data.get("answers")
        if not isinstance(model, str) or not isinstance(typed, str):
            return None
        if not isinstance(answers, list):
            return None
        read = []
        for item in answers:
            answer = _answer_from(item)
            if answer is None:
                return None
            read.append(answer)
        return cls(
            decision_model=model,
            typed_class_id=typed,
            answers=tuple(read),
            suggested_class_id=suggested if isinstance(suggested, str) else None,
        )


def evidence_item(data: Any) -> dict[str, str] | None:
    """
    The evidence item for a typing triple's advice (as_dict's shape): evidence
    values are text, so the advice is kept as JSON under "litmus", with a label.
    None when it doesn't read.
    """
    advice = LitmusAdvice.from_dict(data)
    if advice is None:
        return None
    return {"label": EVIDENCE_LABEL, EVIDENCE_KEY: json.dumps(advice.as_dict(), sort_keys=True)}


def advice_from_evidence(evidence: Sequence[Any]) -> LitmusAdvice | None:
    """An operation's litmus advice, read from its evidence; None when it has none that reads."""
    for item in evidence:
        if isinstance(item, Mapping) and isinstance(item.get(EVIDENCE_KEY), str):
            try:
                return LitmusAdvice.from_dict(json.loads(item[EVIDENCE_KEY]))
            except ValueError:
                return None
    return None


def _answer_from(item: Any) -> TestAnswer | None:
    if not isinstance(item, Mapping):
        return None
    texts = [item.get(k) for k in ("test_id", "identifier", "question")]
    if not all(isinstance(t, str) for t in texts):
        return None
    p_yes, answer = item.get("p_yes"), item.get("answer")
    if p_yes is not None and (isinstance(p_yes, bool) or not isinstance(p_yes, (int, float))):
        return None
    if answer is not None and not isinstance(answer, bool):
        return None
    toward, away = item.get("toward") or [], item.get("away") or []
    if not all(isinstance(c, str) for c in [*toward, *away]):
        return None
    return TestAnswer(
        test_id=str(texts[0]),
        identifier=str(texts[1]),
        question=str(texts[2]),
        p_yes=None if p_yes is None else float(p_yes),
        answer=answer,
        toward=tuple(toward),
        away=tuple(away),
    )


@dataclass
class AdviceRun:
    """
    The advice for a set of individuals, and what asking cost.

    Attributes:
        advice: Each advised individual's advice, by its target key
        decision_model: The instance that answered (None when none was asked)
        asked: Individuals the tests were asked about
        failed: Individuals whose call failed (they have no advice)
        suggested: Individuals the tests point to another class for
        cost_usd: Summed over the answers; None when the model has no price
        seconds: Wall time of the asking
        warning: Why no test was asked at all, when that was a failure
    """

    advice: dict[str, LitmusAdvice] = field(default_factory=dict)
    decision_model: str | None = None
    asked: int = 0
    failed: int = 0
    suggested: int = 0
    cost_usd: float | None = 0.0
    seconds: float = 0.0
    warning: str | None = None

    def metadata(self) -> dict[str, Any]:
        """What a run's metadata records of it."""
        return {
            "decision_model": self.decision_model,
            "asked": self.asked,
            "failed": self.failed,
            "suggested": self.suggested,
            "cost_usd": self.cost_usd,
            "seconds": round(self.seconds, 3),
        }


@dataclass(frozen=True)
class _Attached:
    """A kept test with the classes it sits on, by polarity."""

    test: LitmusTest
    toward: tuple[str, ...]
    away: tuple[str, ...]


class LitmusAdvisor:
    """Ask kept litmus tests about typed individuals; advise, never retype."""

    def __init__(
        self,
        service: LitmusService,
        ontology: OntologyRepository,
        decision_models: DecisionModels,
        default_model: str | None = None,
    ) -> None:
        """
        Args:
            service: Reads the taxonomy's tests and their attachments
            ontology: Reads the taxonomy's classes (for siblings and class references)
            decision_models: The configured decision-model instances
            default_model: The instance that answers (config.json's
                litmus.decision_model); None takes the decision models' default
        """
        self._service = service
        self._ontology = ontology
        self._decision_models = decision_models
        self._default_model = default_model

    async def advise(self, taxonomy_id: str, targets: Sequence[AdviceTarget]) -> AdviceRun:
        """
        Ask each target's tests in one call per target, side by side.

        A target whose class is unknown, or that no kept test sits near, is
        not asked. When the decision model can't be found, nothing is asked
        and the run's warning says why.
        """
        started = time.monotonic()
        run = AdviceRun()
        # The service and the repository read storage synchronously: off the event loop
        tests, classes = await asyncio.to_thread(self._library, taxonomy_id)
        if not tests or not targets:
            return run
        by_ref = _class_aliases(classes)
        siblings = _siblings(classes)
        asks: list[tuple[AdviceTarget, str, list[_Attached]]] = []
        for target in targets:
            cls = by_ref.get(target.class_ref.strip().lower())
            if cls is None:
                continue
            near = siblings.get(cls.id, {cls.id})
            applicable = [t for t in tests if near.intersection(t.toward + t.away)]
            if applicable and target.passage.strip():
                asks.append((target, cls.id, applicable))
        if not asks:
            return run
        try:
            model = self._decision_models.get(self._default_model)
        except DecisionModelError as exc:
            run.warning = f"Litmus tests were not asked: {exc}"
            logger.warning("%s", run.warning)
            return run
        run.decision_model = model.name
        gate = asyncio.Semaphore(CONCURRENCY)
        costs: list[float | None] = []

        async def ask(target: AdviceTarget, class_id: str, applicable: list[_Attached]) -> None:
            questions = {
                f"t{n}": YesNoQuestion(instructions=attached.test.question)
                for n, attached in enumerate(applicable)
            }
            async with gate:
                try:
                    replies = await model.decide_async(target.passage, questions)
                except DecisionModelError as exc:
                    run.failed += 1
                    logger.warning("Litmus tests could not be asked about %s: %s", target.key, exc)
                    return
            answers = []
            for n, attached in enumerate(applicable):
                reply = replies.get(f"t{n}")
                p_yes = reply.p_yes if isinstance(reply, YesNoAnswer) else None
                costs.append(reply.cost_usd if isinstance(reply, YesNoAnswer) else None)
                answers.append(_answer(attached, p_yes))
            advice = LitmusAdvice(
                decision_model=model.name,
                typed_class_id=class_id,
                answers=tuple(answers),
                suggested_class_id=_suggestion(class_id, answers, classes),
            )
            run.advice[target.key] = advice
            if advice.suggested_class_id is not None:
                run.suggested += 1

        run.asked = len(asks)
        await asyncio.gather(*(ask(*item) for item in asks))
        run.cost_usd = None if any(c is None for c in costs) else sum(c or 0.0 for c in costs)
        run.seconds = time.monotonic() - started
        logger.info(
            "Asked litmus tests about %d individuals of taxonomy %s with %s: %d failed,"
            " %d pointed to another class",
            run.asked,
            taxonomy_id,
            model.name,
            run.failed,
            run.suggested,
        )
        return run

    def _library(self, taxonomy_id: str) -> tuple[list[_Attached], dict[str, Class]]:
        """The taxonomy's kept tests on classes, and its classes by id."""
        tests = []
        for test in self._service.list_tests(taxonomy_id=taxonomy_id):
            if test.state is not LitmusState.KEPT:
                continue
            on_classes = [
                a
                for a in self._service.list_attachments(test.id)
                if a.entity_kind is AttachedKind.CLASS
            ]
            toward = tuple(a.entity_id for a in on_classes if a.polarity is Polarity.TOWARD)
            away = tuple(a.entity_id for a in on_classes if a.polarity is Polarity.AWAY)
            if toward or away:
                tests.append(_Attached(test, toward, away))
        if not tests:
            return [], {}
        classes = {
            cls.id: cls for cls in self._ontology.list_classes(taxonomy_id=taxonomy_id, limit=None)
        }
        return tests, classes


def _answer(attached: _Attached, p_yes: float | None) -> TestAnswer:
    answer = None if p_yes is None else p_yes >= YES_AT
    toward, away = (
        ((), ())
        if answer is None
        else (attached.toward, attached.away) if answer else (attached.away, attached.toward)
    )
    return TestAnswer(
        test_id=attached.test.id,
        identifier=attached.test.identifier,
        question=attached.test.question,
        p_yes=p_yes,
        answer=answer,
        toward=toward,
        away=away,
    )


def _suggestion(
    typed_class_id: str, answers: Sequence[TestAnswer], classes: dict[str, Class]
) -> str | None:
    """The class the answers point to, when it is another class and clearly ahead."""
    scores: dict[str, int] = {}
    for answer in answers:
        if not _speaks_to(answer, typed_class_id):
            continue
        for class_id in answer.toward:
            scores[class_id] = scores.get(class_id, 0) + 1
        for class_id in answer.away:
            scores[class_id] = scores.get(class_id, 0) - 1
    # Only a class an individual can be created in can be suggested
    candidates = {
        class_id: score
        for class_id, score in scores.items()
        if class_id in classes and not classes[class_id].derived
    }
    if not candidates:
        return None
    best = max(candidates.values())
    leaders = [class_id for class_id, score in candidates.items() if score == best]
    if len(leaders) != 1 or leaders[0] == typed_class_id:
        return None
    if best <= 0 or best <= scores.get(typed_class_id, 0):
        return None
    return leaders[0]


def _speaks_to(answer: TestAnswer, typed_class_id: str) -> bool:
    """
    Whether an answer says anything about an individual of the typed class. A
    test attached both ways ("X rather than Y") presumes the thing is one of
    its classes, so it speaks only to an individual typed into one of them; a
    test attached one way ("is it X?") speaks to a sibling's individual too.
    Its answers are still shown either way.
    """
    if not (answer.toward and answer.away):
        return True
    return typed_class_id in answer.toward or typed_class_id in answer.away


def _class_aliases(classes: dict[str, Class]) -> dict[str, Class]:
    """Every way a typing names a class (id, identifier, title, external ids), lowercased."""
    aliases: dict[str, Class] = {}
    for cls in classes.values():
        for alias in [cls.id, *class_reference_aliases(cls)]:
            aliases.setdefault(alias.strip().lower(), cls)
    return aliases


def _siblings(classes: dict[str, Class]) -> dict[str, set[str]]:
    """Each class with its siblings (itself included): same parent, or top-level in one scheme."""
    groups: dict[tuple[str, str | None], set[str]] = {}
    for cls in classes.values():
        groups.setdefault((cls.concept_scheme_id, cls.parent_class_id), set()).add(cls.id)
    return {
        cls.id: groups[(cls.concept_scheme_id, cls.parent_class_id)] for cls in classes.values()
    }
