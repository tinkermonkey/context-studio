"""
Do litmus tests improve the typing of confusable individuals? (#1998)
documentation/extraction/experiments/2026-12-05-litmus-typing-payoff.md

single_call's three recorded takes of the benchmark documents are replayed
through the app's path (scripts/benchmark_replay.py), the second time with the
litmus advisor wired in (#1997) and the three tests the drafting run proposed
(#1996) kept in the benchmark ontology. Before is the extraction as it is;
after is the same extraction with every suggestion the tests make taken, as a
reviewer who always took them would leave it. Both are scored on the checked
gold, overall and on the confusable individuals: those whose gold class is one
of the classes the tests are attached to.

    python scripts/benchmark_litmus.py estimate          # count the calls a recording would make, free
    python scripts/benchmark_litmus.py record --spend    # ask the decision model what is not recorded (costs)
    python scripts/benchmark_litmus.py report            # replay, score, apply the rule (free)

The decision model is config.json's litmus.decision_model (else
decision_models.default), as when the app asks the tests. Its answers are
recorded in tests/integration/fixtures/pipelines/extraction_benchmark_litmus/decisions.json
with what each cost; a replay answers every question from there.

Run from local-server/ with the venv active. Add --json for machine-readable output.
"""

import argparse
import asyncio
import hashlib
import json
import os
import sys
from collections.abc import Mapping
from dataclasses import replace
from functools import cache
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adapters.persistence.sqlite.litmus_repo import SQLiteLitmusRepository  # noqa: E402
from domain.decision.exceptions import DecisionModelUnavailableError  # noqa: E402
from domain.decision.ports import DecisionModel  # noqa: E402
from domain.decision.value_objects import Answer, Question, YesNoAnswer  # noqa: E402
from domain.litmus.advice import LitmusAdvisor, advice_from_evidence  # noqa: E402
from domain.litmus.entities import LitmusAttachment, LitmusExample, LitmusTest  # noqa: E402
from domain.litmus.services import LitmusService  # noqa: E402
from domain.litmus.value_objects import (  # noqa: E402
    AttachedKind,
    ExampleOrigin,
    LitmusState,
    Polarity,
)
from domain.pipelines.ports import LLMProvider  # noqa: E402
from scripts.benchmark_pre_review import _Chain, base_target, off_cassette  # noqa: E402
from scripts.benchmark_replay import (  # noqa: E402
    BenchmarkOntology,
    BenchmarkTarget,
    benchmark_ontology,
    plan_document,
    predictions_from_plan,
)
from tests.integration.pipelines._harness.benchmark import (  # noqa: E402
    BENCHMARK_DIR,
    DEV_DOCUMENTS,
    HOLDOUT_DOCUMENTS,
    Gold,
    Predicted,
    load_gold,
    match_individuals,
    name_key,
    named_groups,
    score,
    typed_correctly,
)
from tests.integration.pipelines._harness.cassettes import CassetteLLMProvider  # noqa: E402

RESULTS = BENCHMARK_DIR.with_name("extraction_benchmark_litmus")
TESTS_FILE = RESULTS / "tests.json"
DECISIONS_FILE = RESULTS / "decisions.json"
REPORT_FILE = RESULTS / "benchmark.json"
TAKES = (1, 2, 3)
DOCUMENTS = DEV_DOCUMENTS + HOLDOUT_DOCUMENTS
# The experiment's cap (asked for before anything was spent)
BUDGET_USD = 1.0
# The decision rule (set before any answer was recorded): the noise threshold
# on typed F1 over the confusable individuals, dev decides, the holdout can veto
PAYOFF_DELTA = 0.08
HOLDOUT_VETO = -0.08
# Characters per token, for the estimate
CHARS_PER_TOKEN = 4


def load_tests() -> list[dict[str, Any]]:
    return list(json.loads(TESTS_FILE.read_text(encoding="utf-8"))["tests"])


def confusable_classes() -> frozenset[str]:
    """The classes the tests are attached to, as DR references."""
    return frozenset(ref for t in load_tests() for ref in (*t["toward"], *t["away"]))


@cache
def litmus_service() -> LitmusService:
    """
    The tests in the benchmark ontology's database, kept (as the drafting run
    measured them), attached to the benchmark ontology's classes.
    """
    ontology = benchmark_ontology()
    repo = SQLiteLitmusRepository(ontology.session_factory)
    by_ref = {ref: class_id for class_id, ref in ontology.class_refs.items()}
    for spec in load_tests():
        test = repo.save_test(
            LitmusTest(
                id=str(uuid4()),
                taxonomy_id=ontology.taxonomy_id,
                identifier=spec["identifier"],
                question=spec["question"],
                state=LitmusState.KEPT,
                measured_agreement=spec["measured_agreement"],
                measured_examples=spec["measured_examples"],
            )
        )
        for polarity in (Polarity.TOWARD, Polarity.AWAY):
            for ref in spec[polarity.value]:
                repo.save_attachment(
                    LitmusAttachment(
                        id=str(uuid4()),
                        test_id=test.id,
                        entity_kind=AttachedKind.CLASS,
                        entity_id=by_ref[ref],
                        polarity=polarity,
                    )
                )
        for example in spec["examples"]:
            repo.save_example(
                LitmusExample(
                    id=str(uuid4()),
                    test_id=test.id,
                    snippet=example["snippet"],
                    expected_answer=example["expected_answer"],
                    reason=example["reason"],
                    origin=ExampleOrigin.GOLD,
                )
            )
    return LitmusService(repo, ontology.repo)


def _key(state: str, questions: Mapping[str, Question]) -> str:
    asked = {name: getattr(q, "instructions", "") for name, q in sorted(questions.items())}
    blob = json.dumps({"state": state, "questions": asked}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class RecordedDecisionModel:
    """
    Answers yes/no questions from the recordings; a question set it has no
    recording of goes to the live model when there is one (and the cap allows),
    else counts as a miss. `counting` answers nothing and tallies what a
    recording would send, for the estimate.
    """

    def __init__(
        self, live: DecisionModel | None = None, counting: bool = False, name: str = "clef"
    ) -> None:
        self._live, self._counting = live, counting
        self._name = live.name if live else name
        data = (
            json.loads(DECISIONS_FILE.read_text(encoding="utf-8"))
            if DECISIONS_FILE.exists()
            else {}
        )
        self.recordings: dict[str, Any] = dict(data.get("answers", {}))
        self.misses = 0
        self.asked: set[str] = set()
        self.estimate: dict[str, Any] = {"calls": 0, "questions": 0, "chars": 0}
        self._counted: set[str] = set()

    @property
    def name(self) -> str:
        return self._name

    @property
    def is_configured(self) -> bool:
        return True

    def spent(self) -> float:
        """What the recordings cost. A recording whose cost is unknown spends the cap."""
        costs = [r.get("cost_usd") for r in self.recordings.values()]
        if any(c is None for c in costs):
            return BUDGET_USD
        return sum(cast(float, c) for c in costs)

    def decide(self, state: str, questions: Mapping[str, Question]) -> dict[str, Answer]:
        raise NotImplementedError("the advisor asks asynchronously")

    async def decide_async(
        self, state: str, questions: Mapping[str, Question]
    ) -> dict[str, Answer]:
        key = _key(state, questions)
        self.asked.add(key)
        recorded = self.recordings.get(key)
        if recorded is None and self._counting:
            if key not in self._counted:
                self._counted.add(key)
                self.estimate["calls"] += 1
                self.estimate["questions"] += len(questions)
                self.estimate["chars"] += len(state) + sum(
                    len(getattr(q, "instructions", "")) for q in questions.values()
                )
            return {
                name: YesNoAnswer(model=self._name, latency_ms=0.0, p_yes=None)
                for name in questions
            }
        if recorded is None:
            if self._live is None:
                self.misses += 1
                raise DecisionModelUnavailableError("no recording answers this question set")
            if self.spent() >= BUDGET_USD:
                raise DecisionModelUnavailableError(f"the ${BUDGET_USD:.2f} cap is spent")
            replies = await self._live.decide_async(state, questions)
            costs = [getattr(r, "cost_usd", None) for r in replies.values()]
            recorded = {
                "p_yes": {
                    name: r.p_yes if isinstance(r, YesNoAnswer) else None
                    for name, r in replies.items()
                },
                "cost_usd": None if any(c is None for c in costs) else sum(c or 0.0 for c in costs),
            }
            self.recordings[key] = recorded
            self.save()
        per = (recorded.get("cost_usd") or 0.0) / max(len(questions), 1)
        return {
            name: YesNoAnswer(
                model=self._name,
                latency_ms=0.0,
                cost_usd=per,
                p_yes=recorded["p_yes"].get(name),
            )
            for name in questions
        }

    def save(self) -> None:
        RESULTS.mkdir(parents=True, exist_ok=True)
        DECISIONS_FILE.write_text(
            json.dumps(
                {"decision_model": self._name, "answers": self.recordings},
                indent=1,
                sort_keys=True,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )


class _OneModel:
    """DecisionModels with one instance, whatever name is asked."""

    def __init__(self, model: RecordedDecisionModel) -> None:
        self._model = model

    def get(self, name: str | None = None) -> DecisionModel:
        return cast(DecisionModel, self._model)

    def describe(self) -> list[Any]:
        return []


def live_decision_model() -> DecisionModel:
    """The instance the app asks litmus tests with: config.json's, by its name."""
    from adapters.decision.registry import build_decision_models
    from adapters.factories.litmus_factory import litmus_decision_model
    from config import get_settings

    settings = get_settings()
    return build_decision_models(settings.decision_models).get(litmus_decision_model(settings))


async def plan_take(
    document_id: str, take: int, model: RecordedDecisionModel
) -> tuple[list[Predicted], list[Predicted], list[dict[str, Any]]] | None:
    """
    Replay one take with the advisor wired in: the predictions before and
    after the suggestions are taken, and each suggestion. None when the take
    is not recorded.
    """
    path = off_cassette(document_id, take)
    if not path.exists():
        return None
    ontology = benchmark_ontology()
    advisor = LitmusAdvisor(litmus_service(), ontology.repo, _OneModel(model))
    chain = _Chain([CassetteLLMProvider(path)])
    operations = await plan_document(
        ontology,
        cast(LLMProvider, chain),
        document_id,
        cast(BenchmarkTarget, base_target()),
        orchestrator_services={"litmus_advisor": advisor},
        attribute_fill=False,  # recorded before #2084: no fill_attributes call
    )
    if chain.misses:
        raise RuntimeError(f"{document_id} take {take}: its cassette no longer answers")
    before, _ = predictions_from_plan(operations, ontology)
    after_ops, suggestions = _take_suggestions(operations, ontology)
    after, _ = predictions_from_plan(after_ops, ontology)
    return before, after, suggestions


def _take_suggestions(
    operations: list[Any], ontology: BenchmarkOntology
) -> tuple[list[Any], list[dict[str, Any]]]:
    """The operations with every suggested class taken, and the suggestions."""
    taken, suggestions = [], []
    for planned in operations:
        advice = advice_from_evidence(planned.draft.evidence)
        if advice is None or advice.suggested_class_id is None:
            taken.append(planned)
            continue
        draft = planned.draft
        suggestions.append(
            {
                "title": str(draft.fields.get("title") or ""),
                "typed": ontology.class_refs.get(advice.typed_class_id, advice.typed_class_id),
                "suggested": ontology.class_refs.get(
                    advice.suggested_class_id, advice.suggested_class_id
                ),
            }
        )
        fields = {**draft.fields, "class_ids": [advice.suggested_class_id]}
        taken.append(replace(planned, draft=replace(draft, fields=fields)))
    return taken, suggestions


def example_titles() -> frozenset[str]:
    """
    The gold individuals the tests were drafted and measured on, by title: each
    example's reason names the individual ("A person classed 'X' as ...").
    """
    titles = set()
    for test in load_tests():
        for example in test["examples"]:
            reason = example["reason"]
            if "classed '" in reason and "' as " in reason:
                titles.add(name_key(reason.split("classed '", 1)[1].rsplit("' as ", 1)[0]))
    return frozenset(titles)


def confusable_metrics(
    gold: Gold,
    predicted: list[Predicted],
    classes: frozenset[str],
    leave_out: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """
    Typing on the confusable individuals, read as score() reads typing: recall
    over the gold individuals whose class is one of `classes`, precision over
    the predictions typed into one of them, type accuracy over those found.
    Gold individuals titled in `leave_out` (the tests' own examples) are left
    out, with the predictions that match them.
    """
    matches = match_individuals(gold, predicted)
    groups = named_groups(gold, predicted)
    gold_names = {name for g in gold.individuals for name in g.names}
    left_out = {g.key for g in gold.individuals if name_key(g.title) in leave_out}
    members = [g for g in gold.individuals if g.class_ref in classes and g.key not in left_out]
    found = {
        g.key: index
        for index, g in matches.items()
        if g.class_ref in classes and g.key not in left_out
    }
    typed = {
        key
        for key, index in found.items()
        if typed_correctly(matches[index], [predicted[i] for i in groups.get(key, [index])])
    }
    into = [
        i
        for i, p in enumerate(predicted)
        if classes.intersection(p.class_refs)
        and not (i not in matches and name_key(p.title) in gold_names)
        and not (i in matches and matches[i].key in left_out)
    ]
    right = [i for i in into if i in matches and typed_correctly(matches[i], [predicted[i]])]
    recall = len(typed) / len(members) if members else 0.0
    precision = len(right) / len(into) if into else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "gold": len(members),
        "found": len(found),
        "typed": len(typed),
        "predicted_into": len(into),
        "typed_recall": round(recall, 4),
        "typed_precision": round(precision, 4),
        "typed_f1": round(f1, 4),
        "type_accuracy": round(len(typed) / len(found), 4) if found else None,
        "typed_keys": sorted(typed),
    }


def judge_suggestions(
    gold: Gold, before: list[Predicted], suggestions: list[dict[str, Any]]
) -> dict[str, int]:
    """
    How each suggestion would land with a reviewer who knows the gold: right
    (gold accepts the suggested class and not the one typed), wrong (gold
    accepted the typed class, or accepts neither), or on an individual gold
    does not have.
    """
    matches = match_individuals(gold, before)
    by_title = {name_key(p.title): matches.get(i) for i, p in enumerate(before)}
    counts = {"right": 0, "wrong_was_right": 0, "wrong_both": 0, "not_in_gold": 0}
    for s in suggestions:
        g = by_title.get(name_key(s["title"]))
        if g is None:
            counts["not_in_gold"] += 1
        elif g.accepts(s["suggested"]) and not g.accepts(s["typed"]):
            counts["right"] += 1
        elif g.accepts(s["typed"]):
            counts["wrong_was_right"] += 1
        else:
            counts["wrong_both"] += 1
    return counts


def oracle_typing(
    gold: Gold, predicted: list[Predicted], classes: frozenset[str]
) -> list[Predicted]:
    """
    The ceiling for any retyping. A prediction that matches a gold individual
    of `classes` gets that individual's gold class, which counts for recall
    and precision. One that matches a gold individual of another class, and
    is typed into `classes` wrongly, gets its gold class too, leaving the
    set. One typed into `classes` that gold accepts stays as it is: it is a
    right prediction, and moving it out would lower precision.
    """
    matches = match_individuals(gold, predicted)

    def retype(i: int, p: Predicted) -> bool:
        if i not in matches:
            return False
        if matches[i].class_ref in classes:
            return True
        return bool(classes.intersection(p.class_refs)) and not typed_correctly(matches[i], [p])

    return [
        replace(p, class_refs=(matches[i].class_ref,)) if retype(i, p) else p
        for i, p in enumerate(predicted)
    ]


def run_all(model: RecordedDecisionModel) -> dict[str, Any]:
    """Every take of every document: scores before and after, and the suggestions."""
    classes = confusable_classes()
    rows = []
    for document_id in DOCUMENTS:
        gold = load_gold(document_id)
        for take in TAKES:
            planned = asyncio.run(plan_take(document_id, take, model))
            if planned is None:
                rows.append({"document": document_id, "take": take, "status": "not_recorded"})
                continue
            before, after, suggestions = planned
            arms = {}
            oracle = oracle_typing(gold, before, classes)
            for arm, predicted in (("before", before), ("after", after), ("oracle", oracle)):
                overall = score(gold, predicted).metrics
                arms[arm] = {
                    "typed_f1": overall["typed_f1"],
                    "type_accuracy": overall["type_accuracy"],
                    "confusable": confusable_metrics(gold, predicted, classes),
                    "confusable_unseen": confusable_metrics(
                        gold, predicted, classes, example_titles()
                    ),
                }
            rows.append(
                {
                    "document": document_id,
                    "take": take,
                    "status": "scored",
                    "split": "dev" if document_id in DEV_DOCUMENTS else "holdout",
                    "suggestions": suggestions,
                    "judged": judge_suggestions(gold, before, suggestions),
                    **arms,
                }
            )
    return {"rows": rows}


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Each split's mean paired difference by take, and the rule applied."""
    scored = [r for r in rows if r["status"] == "scored"]
    splits: dict[str, dict[str, Any]] = {}
    for split in ("dev", "holdout"):
        mine = [r for r in scored if r["split"] == split]
        per_take: list[dict[str, Any]] = []
        for take in TAKES:
            these = [r for r in mine if r["take"] == take]
            if not these:
                continue

            def m(arm: str, path: tuple[str, ...]) -> float:
                values = []
                for r in these:
                    value: Any = r[arm]
                    for p in path:
                        value = value[p]
                    values.append(value or 0.0)
                return sum(values) / len(values)

            per_take.append(
                {
                    "take": take,
                    "confusable_typed_f1": [
                        round(m(a, ("confusable", "typed_f1")), 4) for a in ("before", "after")
                    ],
                    "oracle_confusable_typed_f1": round(m("oracle", ("confusable", "typed_f1")), 4),
                    "confusable_type_accuracy": [
                        round(m(a, ("confusable", "type_accuracy")), 4) for a in ("before", "after")
                    ],
                    "unseen_typed_f1": [
                        round(m(a, ("confusable_unseen", "typed_f1")), 4)
                        for a in ("before", "after")
                    ],
                    "typed_f1": [round(m(a, ("typed_f1",)), 4) for a in ("before", "after")],
                }
            )
        judged: dict[str, int] = {}
        for r in mine:
            for k, v in r["judged"].items():
                judged[k] = judged.get(k, 0) + v
        splits[split] = {
            "per_take": per_take,
            "delta_confusable_typed_f1": _mean(
                [t["confusable_typed_f1"][1] - t["confusable_typed_f1"][0] for t in per_take]
            ),
            "delta_confusable_type_accuracy": _mean(
                [
                    t["confusable_type_accuracy"][1] - t["confusable_type_accuracy"][0]
                    for t in per_take
                ]
            ),
            "delta_unseen_typed_f1": _mean(
                [t["unseen_typed_f1"][1] - t["unseen_typed_f1"][0] for t in per_take]
            ),
            "oracle_delta_confusable_typed_f1": _mean(
                [t["oracle_confusable_typed_f1"] - t["confusable_typed_f1"][0] for t in per_take]
            ),
            "delta_typed_f1": _mean([t["typed_f1"][1] - t["typed_f1"][0] for t in per_take]),
            "suggestions": judged,
        }
    dev, holdout = splits["dev"], splits["holdout"]
    pays = (
        dev["delta_confusable_typed_f1"] is not None
        and dev["delta_confusable_typed_f1"] >= PAYOFF_DELTA
        and (
            holdout["delta_confusable_typed_f1"] is None
            or holdout["delta_confusable_typed_f1"] >= HOLDOUT_VETO
        )
    )
    return {"splits": splits, "pays_off": pays}


def estimate() -> dict[str, Any]:
    """What recording the missing answers would send, and its cost at the model's price."""
    model = RecordedDecisionModel(counting=True)
    run_all(model)
    est: dict[str, Any] = dict(model.estimate)
    tokens = est["chars"] / CHARS_PER_TOKEN
    price = _price_per_mtok_in()
    est["tokens_in_estimate"] = round(tokens)
    est["price_per_mtok_in"] = price
    est["cost_usd_estimate"] = round(tokens * price / 1e6, 4) if price is not None else None
    est["already_recorded"] = len(model.recordings)
    return est


def _price_per_mtok_in() -> float | None:
    from adapters.factories.litmus_factory import litmus_decision_model
    from config import get_settings

    settings = get_settings()
    name = litmus_decision_model(settings) or settings.decision_models.default
    cfg = settings.decision_models.models.get(name or "")
    return cfg.price_per_mtok_in if cfg else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=("estimate", "record", "report"))
    parser.add_argument("--spend", action="store_true", help="allow live decision-model calls")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.command == "estimate":
        result: dict[str, Any] = estimate()
    elif args.command == "record":
        if not args.spend:
            parser.error("record calls the decision model: pass --spend")
        model = RecordedDecisionModel(live=live_decision_model())
        run_all(model)
        result = {"recorded": len(model.recordings), "spent_usd": round(model.spent(), 4)}
    else:
        model = RecordedDecisionModel()
        rows = run_all(model)["rows"]
        if model.misses:
            print(
                f"{model.misses} question sets are not recorded: run record --spend",
                file=sys.stderr,
            )
            return 1
        result = {
            "decision_model": model.name,
            "spent_usd": round(model.spent(), 4),
            **summarize(rows),
            "rows": rows,
        }
        REPORT_FILE.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(result, indent=1))
    else:
        printable = {k: v for k, v in result.items() if k != "rows"}
        print(json.dumps(printable, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
