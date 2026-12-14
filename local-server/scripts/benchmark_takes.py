"""
Takes of a benchmark target: record an implementation again, unchanged, and
measure how far its scores move from take to take
(documentation/extraction/experiments/2026-12-14-three-takes.md).

Take 1 of a target is its committed recording (scripts/benchmark_replay.py,
`cassette_dir`). Takes 2 and up are recorded here, with the same
implementation, configuration and prompts, each in a folder of its own:

    tests/integration/fixtures/cassettes/extraction_benchmark_takes/<implementation>/take<n>/<document>.json

Every paid call is metered in
tests/integration/fixtures/pipelines/extraction_benchmark_takes/ledger.jsonl
(model, the four token meters and dollars), and a call whose worst case would
take the ledger past the cap is not made.

Usage (from local-server/, venv active):
    python scripts/benchmark_takes.py record --implementation single_call --take 2 --spend
    python scripts/benchmark_takes.py score                 # replay every take, free
    python scripts/benchmark_takes.py score --json
    python scripts/benchmark_takes.py cost                  # what the ledger holds

`record` skips a document whose take is already recorded, so an interrupted
run picks up where it stopped. `score` replays every recorded take of each
target, and prints the split means per take, their spread, and the paired
differences between the two implementations take by take.
"""

import argparse
import asyncio
import json
import os
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable, cast

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from domain.pipelines.exceptions import PipelineExecutionError  # noqa: E402
from domain.pipelines.ports import LLMProvider  # noqa: E402
from scripts.benchmark_external import Ledger  # noqa: E402
from scripts.benchmark_pre_review import metered_router  # noqa: E402
from scripts.benchmark_replay import (  # noqa: E402
    CASSETTE_DIR,
    BenchmarkTarget,
    DocumentResult,
    benchmark_ontology,
    cassette_path,
    extract_document,
    resolve_target,
    summarize,
)
from tests.integration.pipelines._harness.benchmark import (  # noqa: E402
    BENCHMARK_DIR,
    DEV_DOCUMENTS,
    HOLDOUT_DOCUMENTS,
    benchmark_documents,
    load_gold,
    score,
)
from tests.integration.pipelines._harness.cassettes import (  # noqa: E402
    CassetteLLMProvider,
    RecordingLLMProvider,
)

TAKES_DIR = CASSETTE_DIR.with_name("extraction_benchmark_takes")
RESULTS = BENCHMARK_DIR.with_name("extraction_benchmark_takes")
LEDGER = RESULTS / "ledger.jsonl"
# The owner's approval (2026-12-14): three takes of each implementation below
# on the ten documents. The cap stops a run that costs far more than expected.
BUDGET_USD = 150.0
IMPLEMENTATIONS = ("single_call", "find_then_type")
# The three measures the refinement loop's accept gate reads, then relationship recall
MEASURES = (
    ("dev", "typed_f1"),
    ("dev", "f1"),
    ("holdout", "typed_f1"),
    ("dev", "relationship_recall"),
    ("holdout", "relationship_recall"),
)


def take_path(target: BenchmarkTarget, document_id: str, take: int) -> Path:
    """Where a take of a target's document is: take 1 is the committed recording."""
    if take == 1:
        return cassette_path(document_id, target)
    return TAKES_DIR / target.implementation / f"take{take}" / f"{document_id}.json"


def recorded_takes(target: BenchmarkTarget) -> list[int]:
    """The takes of a target that hold at least one document, take 1 first."""
    folder = TAKES_DIR / target.implementation
    extra = sorted(int(p.name[4:]) for p in folder.glob("take*") if p.is_dir())
    return [1, *extra]


def record(implementation: str, take: int, documents: list[str], budget: float) -> None:
    """Record one take of an implementation on the documents, every call metered."""
    if take < 2:
        raise SystemExit("take 1 is the committed recording: record takes 2 and up")
    target = resolve_target(implementation)
    ledger = Ledger(LEDGER, budget)
    where: dict[str, Any] = {"implementation": implementation, "take": take}
    router = metered_router(ledger, where, 0)
    for document_id in documents:
        path = take_path(target, document_id, take)
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        where["document"] = document_id
        recorder = RecordingLLMProvider(router, path)
        began = time.perf_counter()
        try:
            asyncio.run(
                extract_document(
                    benchmark_ontology(), cast(LLMProvider, recorder), document_id, target
                )
            )
        except PipelineExecutionError as exc:
            # A failed take saves nothing, so running the command again records it again
            raise SystemExit(f"{implementation} take{take} {document_id}: {exc}") from exc
        if recorder.incomplete_count:
            raise SystemExit(
                f"{implementation} take{take} {document_id}: the provider cut short or errored on "
                f"{recorder.incomplete_count} of {recorder.call_count} responses; nothing saved"
            )
        recorder.flush()
        print(
            f"{implementation} take{take} {document_id}: {recorder.call_count} calls, "
            f"{time.perf_counter() - began:.0f}s, ledger ${ledger.spent():.2f}",
            flush=True,
        )


async def replay_take(
    target: BenchmarkTarget, take: int, where: Callable[[str], Path] | None = None
) -> list[DocumentResult]:
    """
    Replay and score one take of a target on every benchmark document. `where`
    gives a document's recording when it is not the target's take_path
    (scripts/benchmark_carry.py keeps its takes apart).
    """
    results = []
    for document_id in benchmark_documents():
        path = where(document_id) if where else take_path(target, document_id, take)
        if not path.exists():
            results.append(DocumentResult(document_id, "not_recorded"))
            continue
        provider = CassetteLLMProvider(path)
        try:
            individuals, relationships = await extract_document(
                benchmark_ontology(), cast(LLMProvider, provider), document_id, target
            )
        except PipelineExecutionError as exc:
            status = "stale" if provider.misses else "failed"
            results.append(
                DocumentResult(document_id, status, calls=provider.calls, detail=str(exc))
            )
            continue
        if provider.misses:
            results.append(
                DocumentResult(document_id, "stale", calls=provider.calls, misses=provider.misses)
            )
            continue
        result = score(load_gold(document_id), individuals, relationships)
        results.append(DocumentResult(document_id, "scored", result, calls=provider.calls))
    return results


def spread(values: list[float]) -> dict[str, float]:
    """Mean, range (max - min) and sample standard deviation of a measure over takes."""
    return {
        "mean": round(statistics.mean(values), 4),
        "range": round(max(values) - min(values), 4),
        "sd": round(statistics.stdev(values), 4) if len(values) > 1 else 0.0,
    }


def score_takes() -> dict[str, Any]:
    """Every recorded take of each implementation, scored, with spreads and paired deltas."""
    report: dict[str, Any] = {"targets": {}}
    for implementation in IMPLEMENTATIONS:
        target = resolve_target(implementation)
        takes: dict[int, Any] = {}
        for take in recorded_takes(target):
            results = asyncio.run(replay_take(target, take))
            summary = summarize(results, target)
            takes[take] = {
                "status": summary["status"],
                "documents": summary["documents"],
                "dev": summary["dev"],
                "holdout": summary["holdout"],
                "typed_f1": {
                    r.document_id: round(r.score.metrics["typed_f1"], 4)
                    for r in results
                    if r.score is not None
                },
            }
        whole = [t for t in takes.values() if t["status"] == "scored"]
        spreads: dict[str, Any] = {}
        for split, measure in MEASURES:
            values = [t[split][measure] for t in whole]
            if values:
                spreads[f"{split}_{measure}"] = spread(values)
        per_document = {
            document_id: spread([t["typed_f1"][document_id] for t in whole])
            for document_id in benchmark_documents()
            if whole and all(document_id in t["typed_f1"] for t in whole)
        }
        report["targets"][implementation] = {
            **target.describe(),
            "takes": takes,
            "spread": spreads,
            "document_spread": per_document,
        }
    first, second = (report["targets"][i]["takes"] for i in IMPLEMENTATIONS)
    paired = {}
    for take in sorted(set(first) & set(second)):
        if first[take]["status"] == second[take]["status"] == "scored":
            paired[take] = {
                f"{split}_{measure}": round(
                    first[take][split][measure] - second[take][split][measure], 4
                )
                for split, measure in MEASURES
            }
    report["paired_deltas"] = {"between": list(IMPLEMENTATIONS), "by_take": paired}
    return report


def ledger_cost() -> dict[str, Any]:
    """What the ledger holds, by implementation and take: calls, tokens, dollars."""
    rows: dict[str, dict[str, Any]] = {}
    if LEDGER.exists():
        for line in LEDGER.read_text().splitlines():
            if not line:
                continue
            entry = json.loads(line)
            key = f"{entry['implementation']} take{entry['take']}"
            row = rows.setdefault(
                key,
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


def print_report(report: dict[str, Any]) -> None:
    for implementation, data in report["targets"].items():
        print(f"{implementation} ({data['model']})")
        for take, t in data["takes"].items():
            if t["status"] != "scored":
                print(f"  take {take}: {t['status']} {t['documents']}")
                continue
            print(
                f"  take {take}: dev typed F1 {t['dev']['typed_f1']:.3f}, found F1 "
                f"{t['dev']['f1']:.3f}; holdout typed F1 {t['holdout']['typed_f1']:.3f}"
            )
        for name, s in data["spread"].items():
            print(f"  {name}: mean {s['mean']:.3f}, range {s['range']:.3f}, sd {s['sd']:.3f}")
    between = " - ".join(report["paired_deltas"]["between"])
    for take, deltas in report["paired_deltas"]["by_take"].items():
        print(f"take {take}, {between}: " + ", ".join(f"{k} {v:+.3f}" for k, v in deltas.items()))


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    record_cmd = commands.add_parser("record", help="Record a take with the live LLM (costs)")
    record_cmd.add_argument("--implementation", required=True, choices=IMPLEMENTATIONS)
    record_cmd.add_argument("--take", type=int, required=True)
    record_cmd.add_argument("--document", action="append", help="A document id (repeatable)")
    record_cmd.add_argument("--spend", action="store_true", help="Confirm it may call the LLM")
    record_cmd.add_argument("--budget", type=float, default=BUDGET_USD)
    score_cmd = commands.add_parser("score", help="Replay every recorded take and score it (free)")
    score_cmd.add_argument("--json", action="store_true")
    commands.add_parser("cost", help="The ledger's calls, tokens and dollars")
    args = parser.parse_args()
    if args.command == "record":
        if not args.spend:
            raise SystemExit("record calls the live LLM, which costs money; pass --spend")
        record(args.implementation, args.take, args.document or benchmark_documents(), args.budget)
        return 0
    if args.command == "cost":
        print(json.dumps(ledger_cost(), indent=1))
        return 0
    report = score_takes()
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        print_report(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
