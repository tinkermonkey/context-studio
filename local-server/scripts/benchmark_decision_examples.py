"""
`single_call` with the reviewer's own decisions as examples, against `single_call`
as it is, take by take
(documentation/extraction/experiments/2026-12-21-reviewer-decisions-as-examples.md,
#1682).

The decisions are the retypes a person made when checking the benchmark's gold:
the class the drafted gold gave an individual, the class the person chose, and
the passage that says what the individual is (DECISIONS). The arm puts them in
the find-individuals system prompt, after the class catalog, so they are part of
the cached prefix. The control is the default's prompt.

The change is in the find stage alone, so both arms are scored on the individuals
they find: the relate stage is answered with no triples and the attribute fill
is off, for both. A take of either arm is saved as the find calls' answers only:

    tests/integration/fixtures/cassettes/extraction_benchmark_decision_examples/take<n>/<document>.json

The control's take n is the default's recorded take n (take 1 the committed
recording, takes 2 and up scripts/benchmark_takes.py); its find calls have the
same prompts whichever relate prompt the take was recorded with. The documents
the examples came from (EXAMPLE_DOCUMENTS) are not scored, so the arm is never
scored on its own answers; the holdout never supplies an example.

Every paid call is metered in
tests/integration/fixtures/pipelines/extraction_benchmark_decision_examples/ledger.jsonl,
and a call whose worst case would take the ledger past the cap is not made.

Usage (from local-server/, venv active):
    python scripts/benchmark_decision_examples.py examples             # the prompt block, free
    python scripts/benchmark_decision_examples.py control              # the control's four takes, free
    python scripts/benchmark_decision_examples.py estimate --take 1    # what a take would cost, free
    python scripts/benchmark_decision_examples.py record --take 1 --spend
    python scripts/benchmark_decision_examples.py score                # both arms, paired, free
    python scripts/benchmark_decision_examples.py cost                 # what the ledger holds
"""

import argparse
import asyncio
import json
import os
import statistics
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from domain.extraction.prompts import (  # noqa: E402
    _FIND_INDIVIDUALS_SYSTEM,
    FIND_INDIVIDUALS,
)
from domain.pipelines.exceptions import PipelineExecutionError  # noqa: E402
from domain.pipelines.ports import LLMProvider, LLMResponse  # noqa: E402
from scripts.benchmark_external import Ledger, cost_usd  # noqa: E402
from scripts.benchmark_pre_review import metered_router  # noqa: E402
from scripts.benchmark_replay import (  # noqa: E402
    CASSETTE_DIR,
    BenchmarkTarget,
    benchmark_ontology,
    extract_document,
    resolve_target,
)
from scripts.benchmark_takes import take_path as control_path  # noqa: E402
from tests.integration.pipelines._harness.benchmark import (  # noqa: E402
    BENCHMARK_DIR,
    DEV_DOCUMENTS,
    HOLDOUT_DOCUMENTS,
    BenchmarkScore,
    failure_counts,
    load_gold,
    mean_metrics,
    score,
)
from tests.integration.pipelines._harness.cassettes import (  # noqa: E402
    CassetteLLMProvider,
    RecordingLLMProvider,
)

IMPLEMENTATION = "single_call"
ARM_DIR = CASSETTE_DIR.with_name("extraction_benchmark_decision_examples")
LEDGER = BENCHMARK_DIR.with_name("extraction_benchmark_decision_examples") / "ledger.jsonl"
# The owner's cap (2026-12-21, #1682): $10
BUDGET_USD = 10.0
# The control's recorded takes
CONTROL_TAKES = (1, 2, 3, 4)
# Both prompts the relate stage sends carry this line
RELATE_MARK = "Extract relationship triples"
# The system prompt's section the examples go in front of
ANCHOR = "# What to extract"
# The tokens of the class catalog in the cached system prompt (pre-review page,
# 2026-11-23), read from the cache after the call that writes it
CATALOG_TOKENS = 62573


@dataclass(frozen=True)
class Decision:
    """A retype the person made when checking a document's gold."""

    document: str
    key: str
    drafted: str  # the class the drafted gold gave the individual


# The class pairs the person decided at least twice on the dev documents, and for
# each pair the first decision, in gold order, of each document it came from.
# `drafted` is read from the gold files before each document's check (the commits
# of #1642 and #2150). The pairs decided once (principle to goal, system software
# to application component, principle to driver) are not examples; nor are the
# holdout's decisions (microservices, activitypub), which are never used.
DECISIONS = (
    Decision("edit_check", "risk-edit-quality-decreases", "motivation.assessment"),
    Decision("aosa_llvm", "calcification-risk", "motivation.assessment"),
    Decision("aosa_llvm", "apple-opengl", "application.applicationcomponent"),
    Decision("mastodon_overview", "development-environment", "technology.artifact"),
)
EXAMPLE_DOCUMENTS = tuple(sorted({d.document for d in DECISIONS}))
SCORED_DEV = tuple(d for d in DEV_DOCUMENTS if d not in EXAMPLE_DOCUMENTS)
SCORED = (*SCORED_DEV, *HOLDOUT_DOCUMENTS)
MEASURES = ("typed_f1", "type_accuracy", "f1", "precision", "recall")


def decision_block() -> str:
    """The examples, as the system prompt shows them."""
    lines = [
        "# What reviewers decided",
        "",
        "People who reviewed extractions of other documents changed the class of these "
        "individuals. Each line gives the individual, the class it was first given, the class "
        "the reviewer chose, and the passage that says what it is. They show how a reviewer "
        "reads the class definitions above; they say nothing about this document.",
        "",
    ]
    for decision in DECISIONS:
        gold = load_gold(decision.document)
        individual = next(i for i in gold.individuals if i.key == decision.key)
        quote = individual.evidence[0].quote.strip()[:300]
        lines.append(
            f'- "{individual.title}": first {decision.drafted}, '
            f'the reviewer chose {individual.class_ref}. Passage: "{quote}"'
        )
    return "\n".join(lines)


def arm_system() -> str:
    """The default find-individuals system prompt with the examples after the catalog."""
    if _FIND_INDIVIDUALS_SYSTEM.count(ANCHOR) != 1:
        raise RuntimeError("the find-individuals prompt no longer has its anchor")
    return _FIND_INDIVIDUALS_SYSTEM.replace(ANCHOR, decision_block() + "\n\n" + ANCHOR)


@dataclass(frozen=True)
class ArmTarget(BenchmarkTarget):
    """The default's target, with the examples in the find prompt when `examples`."""

    examples: bool = False

    @property
    def config(self) -> dict[str, Any]:
        if not self.examples:
            return super().config
        return {**super().config, "stage_prompts": {FIND_INDIVIDUALS: {"system": arm_system()}}}


def arm_target(examples: bool) -> ArmTarget:
    default = resolve_target(IMPLEMENTATION)
    return ArmTarget(default.implementation, default.configuration, default.selection, examples)


def arm_path(take: int, document_id: str) -> Path:
    return ARM_DIR / f"take{take}" / f"{document_id}.json"


class FindOnly:
    """
    Answers the relate stage with no triples, with no call, and passes every
    other call to `inner`: a run whose individuals are the find stage's alone.
    """

    def __init__(self, inner: Any) -> None:
        self.inner = inner

    def complete(self, **kwargs: Any) -> LLMResponse:
        if RELATE_MARK in kwargs["system_prompt"]:
            return LLMResponse(
                content='{"triples": []}',
                tokens_in=0,
                tokens_out=0,
                duration_ms=0.0,
                finish_reason="stop",
                model=kwargs["model"],
            )
        return cast(LLMResponse, self.inner.complete(**kwargs))

    async def complete_async(self, **kwargs: Any) -> LLMResponse:
        return await asyncio.to_thread(lambda: self.complete(**kwargs))

    def forget(self, **kwargs: Any) -> None:
        self.inner.forget(**kwargs)

    def is_model_available(self, model: str) -> bool:
        return bool(self.inner.is_model_available(model))

    def list_available_models(self) -> list[str]:
        return cast(list[str], self.inner.list_available_models())


class FindTally(CassetteLLMProvider):
    """A cassette that keeps the find calls' answers."""

    def __init__(self, path: Path) -> None:
        super().__init__(path)
        self.find: list[LLMResponse] = []

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 2000,
        response_format: Literal["json", "text"] | None = None,
        timeout: float | None = None,
        seed: int | None = None,
        effort: str | None = None,
    ) -> LLMResponse:
        response = super().complete(
            system_prompt,
            user_prompt,
            model,
            temperature,
            max_tokens,
            response_format,
            timeout,
            seed,
            effort,
        )
        self.find.append(response)
        return response


def replay_document(
    document_id: str, path: Path, examples: bool
) -> tuple[BenchmarkScore | None, list[LLMResponse], int]:
    """
    One document of one take, replayed from its recording and scored on the
    individuals alone: (score, find answers, prompts the recording lacks).
    """
    provider = FindTally(path)
    try:
        individuals, _ = asyncio.run(
            extract_document(
                benchmark_ontology(),
                cast(LLMProvider, FindOnly(provider)),
                document_id,
                arm_target(examples),
                attribute_fill=False,
            )
        )
    except PipelineExecutionError:
        return None, provider.find, max(provider.misses, 1)
    if provider.misses:
        return None, provider.find, provider.misses
    return score(load_gold(document_id), individuals, []), provider.find, 0


def split_means(scores: dict[str, BenchmarkScore]) -> dict[str, dict[str, Any]]:
    """The dev and holdout means of the scored documents, and what went wrong in dev."""
    dev = [scores[d] for d in SCORED_DEV if d in scores]
    holdout = [scores[d] for d in HOLDOUT_DOCUMENTS if d in scores]
    means: dict[str, dict[str, Any]] = {"dev": {}, "holdout": {}}
    if len(dev) == len(SCORED_DEV):
        means["dev"] = {**mean_metrics(dev), "failures": failure_counts(dev)}
    if len(holdout) == len(HOLDOUT_DOCUMENTS):
        means["holdout"] = {**mean_metrics(holdout), "failures": failure_counts(holdout)}
    return means


def replay_take(take: int, examples: bool) -> dict[str, Any]:
    """One arm's take: each scored document's replay, split means, find usage."""
    scores: dict[str, BenchmarkScore] = {}
    status: dict[str, str] = {}
    usage = {"calls": 0, "input": 0, "output": 0}
    for document_id in SCORED:
        path = (
            arm_path(take, document_id)
            if examples
            else control_path(arm_target(False), document_id, take)
        )
        if not path.exists():
            status[document_id] = "not_recorded"
            continue
        result, answers, misses = replay_document(document_id, path, examples)
        if result is None:
            status[document_id] = "stale"
            continue
        status[document_id] = "scored"
        scores[document_id] = result
        usage["calls"] += len(answers)
        usage["input"] += sum(a.tokens_in for a in answers)
        usage["output"] += sum(a.tokens_out for a in answers)
    return {"status": status, "scores": scores, **split_means(scores), "find": usage}


def control_spread() -> dict[str, Any]:
    """The control's four takes on the scored documents, and each measure's range of split means."""
    takes = {take: replay_take(take, False) for take in CONTROL_TAKES}
    spread: dict[str, float] = {}
    for split in ("dev", "holdout"):
        for measure in MEASURES:
            values = [t[split][measure] for t in takes.values() if t[split]]
            if len(values) > 1:
                spread[f"{split}_{measure}"] = round(max(values) - min(values), 4)
    return {"takes": takes, "range": spread}


def estimate(take: int, documents: list[str]) -> dict[str, Any]:
    """
    What recording `take` would cost, with no call made: the control's find
    calls of the same take, priced at list prices with the catalog read from the
    cache (written once) and the examples (about 600 tokens) added to each call.
    """
    model = arm_target(True).model
    calls = output = fresh = 0
    for document_id in documents:
        found = replay_document(
            document_id, control_path(arm_target(False), document_id, take), False
        )[1]
        for answer in found:
            calls += 1
            output += answer.tokens_out
            fresh += max(answer.tokens_in - CATALOG_TOKENS, 0) + 600
    usd = cost_usd(
        model,
        {
            "input": fresh,
            "cache_write": CATALOG_TOKENS,
            "cache_read": CATALOG_TOKENS * max(calls - 1, 0),
            "output": output,
        },
    )
    return {
        "take": take,
        "documents": documents,
        "find_calls": calls,
        "output_tokens": output,
        "usd": round(usd, 2),
    }


def record(take: int, documents: list[str], budget: float) -> None:
    """Record one take of the arm on the documents, the find calls only, every call metered."""
    target = arm_target(True)
    ledger = Ledger(LEDGER, budget)
    where: dict[str, Any] = {"implementation": IMPLEMENTATION, "take": take}
    router = metered_router(ledger, where, 0)
    for document_id in documents:
        path = arm_path(take, document_id)
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        where["document"] = document_id
        recorder = RecordingLLMProvider(router, path)
        began = time.perf_counter()
        try:
            asyncio.run(
                extract_document(
                    benchmark_ontology(),
                    cast(LLMProvider, FindOnly(recorder)),
                    document_id,
                    target,
                    attribute_fill=False,
                )
            )
        except PipelineExecutionError as exc:
            # A failed take saves nothing, so running the command again records it again
            raise SystemExit(f"take{take} {document_id}: {exc}") from exc
        if recorder.incomplete_count:
            raise SystemExit(
                f"take{take} {document_id}: the provider cut short or errored on "
                f"{recorder.incomplete_count} of {recorder.call_count} responses; nothing saved"
            )
        recorder.flush()
        print(
            f"take{take} {document_id}: {recorder.call_count} calls, "
            f"{time.perf_counter() - began:.0f}s, ledger ${ledger.spent():.2f}",
            flush=True,
        )


def score_takes() -> dict[str, Any]:
    """Every recorded take of the arm against the control's same take, paired."""
    report: dict[str, Any] = {"pairs": {}, "deltas": {}}
    for take in sorted(int(p.name[4:]) for p in ARM_DIR.glob("take*") if p.is_dir()):
        pair = {"control": replay_take(take, False), "arm": replay_take(take, True)}
        report["pairs"][take] = pair
        if all(set(t["status"].values()) == {"scored"} for t in (pair["control"], pair["arm"])):
            report["deltas"][take] = {
                f"{split}_{measure}": round(
                    pair["arm"][split][measure] - pair["control"][split][measure], 4
                )
                for split in ("dev", "holdout")
                for measure in MEASURES
            } | {
                "dev_mistyped": (
                    pair["arm"]["dev"]["failures"].get("mistyped", 0)
                    - pair["control"]["dev"]["failures"].get("mistyped", 0)
                ),
                "holdout_mistyped": (
                    pair["arm"]["holdout"]["failures"].get("mistyped", 0)
                    - pair["control"]["holdout"]["failures"].get("mistyped", 0)
                ),
                "find_output": pair["arm"]["find"]["output"] - pair["control"]["find"]["output"],
            }
    if report["deltas"]:
        names = next(iter(report["deltas"].values()))
        report["mean_delta"] = {
            name: round(statistics.mean(d[name] for d in report["deltas"].values()), 4)
            for name in names
        }
    return report


def ledger_cost() -> dict[str, Any]:
    """What the ledger holds, by take: calls, tokens, dollars."""
    rows: dict[str, dict[str, Any]] = {}
    if LEDGER.exists():
        for line in LEDGER.read_text().splitlines():
            if not line:
                continue
            entry = json.loads(line)
            row = rows.setdefault(
                f"take{entry['take']}",
                {"calls": 0, "input": 0, "cache_write": 0, "cache_read": 0, "output": 0, "usd": 0},
            )
            row["calls"] += 1
            row["usd"] += entry["usd"]
            for meter, count in entry["usage"].items():
                row[meter] += count
    total = {
        name: sum(row[name] for row in rows.values())
        for name in ("calls", "input", "cache_write", "cache_read", "output", "usd")
    }
    return {"by_take": rows, "total": total}


def mistyped_report(take: int) -> dict[str, Any]:
    """
    The individuals found with a class gold does not accept, per document, in the
    control's take and the arm's, and how many of them are of a class the examples
    show (gold's class is one the reviewer chose in an example): the same take
    paired, nothing decided from it.
    """
    shown = {
        next(i for i in load_gold(d.document).individuals if i.key == d.key).class_ref
        for d in DECISIONS
    }
    report: dict[str, Any] = {"classes_shown": sorted(shown), "documents": {}}
    for examples, name in ((False, "control"), (True, "arm")):
        result = replay_take(take, examples)
        for document_id, item in result["scores"].items():
            rows = item.mistyped
            entry = report["documents"].setdefault(document_id, {})
            entry[name] = [
                f"{r['title']}: {','.join(r['predicted'])} (gold {r['gold']})" for r in rows
            ]
            entry[f"{name}_of_shown_classes"] = sum(r["gold"] in shown for r in rows)
    return report


def brief(take: dict[str, Any]) -> str:
    return (
        ", ".join(
            f"{split} {m} {take[split][m]:.3f}"
            for split in ("dev", "holdout")
            for m in ("typed_f1", "type_accuracy", "f1")
            if take[split]
        )
        + "; mistyped "
        + ", ".join(
            f"{split} {take[split]['failures'].get('mistyped', 0)}" for split in ("dev", "holdout")
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("examples", help="Print the examples block (free)")
    commands.add_parser("control", help="Replay the control's takes on the scored documents (free)")
    est = commands.add_parser("estimate", help="What a take would cost (free)")
    est.add_argument("--take", type=int, required=True)
    est.add_argument("--document", action="append")
    rec = commands.add_parser("record", help="Record a take with the live LLM (costs)")
    rec.add_argument("--take", type=int, required=True)
    rec.add_argument("--document", action="append")
    rec.add_argument("--spend", action="store_true", help="Confirm it may call the LLM")
    rec.add_argument("--budget", type=float, default=BUDGET_USD)
    score_cmd = commands.add_parser("score", help="Replay both arms and pair them (free)")
    score_cmd.add_argument("--json", action="store_true")
    mis = commands.add_parser("mistyped", help="Which individuals each arm mistyped (free)")
    mis.add_argument("--take", type=int, required=True)
    commands.add_parser("cost", help="The ledger's calls, tokens and dollars")
    args = parser.parse_args()
    if args.command == "examples":
        print(decision_block())
        print(f"\nexample documents: {EXAMPLE_DOCUMENTS}\nscored: {SCORED}")
        return 0
    if args.command == "control":
        spread = control_spread()
        for take, result in spread["takes"].items():
            print(f"control take {take}: {brief(result)} {result['status']}")
        print("range over the takes:", spread["range"])
        return 0
    if args.command == "estimate":
        print(json.dumps(estimate(args.take, args.document or list(SCORED)), indent=1))
        return 0
    if args.command == "record":
        if not args.spend:
            raise SystemExit("record calls the live LLM, which costs money; pass --spend")
        record(args.take, args.document or list(SCORED), args.budget)
        return 0
    if args.command == "mistyped":
        print(json.dumps(mistyped_report(args.take), indent=1))
        return 0
    if args.command == "cost":
        print(json.dumps(ledger_cost(), indent=1))
        return 0
    report = score_takes()
    if args.json:
        print(json.dumps(report, indent=1, default=lambda o: o.to_json()))
        return 0
    for take, pair in report["pairs"].items():
        for arm in ("control", "arm"):
            print(f"take {take} {arm:7}: {brief(pair[arm])} {pair[arm]['status']}")
        if take in report["deltas"]:
            print(f"take {take} arm - control: {report['deltas'][take]}")
    if "mean_delta" in report:
        print("mean:", report["mean_delta"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
