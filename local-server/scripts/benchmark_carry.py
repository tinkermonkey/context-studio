"""
`single_call` with `carry_individuals` on, against the setting off, take by take
(documentation/extraction/experiments/2026-12-14-carry-individuals.md, #2183).
The setting is on by default since #2192; the "default" arm is the default's
configuration with it off, as it was recorded.

Take n of the setting is paired with the default's take n (take 1, the
committed recording, and takes 2-4, scripts/benchmark_takes.py). It replays that take's recorded answer for every
prompt the setting leaves unchanged (the find-individuals call, and the relate
call of a chunk with nothing to carry) and calls the model only for the relate
prompts it changes. The two arms of a pair share their individuals, so their
difference is the relate step's alone. Each take is saved whole, reused answers
included, so it replays on its own:

    tests/integration/fixtures/cassettes/extraction_benchmark_carry/take<n>/<document>.json

`merge` adds a take's answers to the default's own recording of that take, so
the default (on since #2192) replays too. Once merged, the default's recording
answers the setting's prompts, so `record` would reuse them and call nothing:
a fresh take needs the default's pre-#2192 recording as --base.

Every paid call is metered in
tests/integration/fixtures/pipelines/extraction_benchmark_carry/ledger.jsonl,
and a call whose worst case would take the ledger past the cap is not made.

Usage (from local-server/, venv active):
    python scripts/benchmark_carry.py record --take 2 --spend
    python scripts/benchmark_carry.py score          # replay both arms, free
    python scripts/benchmark_carry.py score --json
    python scripts/benchmark_carry.py cost           # what the ledger holds
    python scripts/benchmark_carry.py merge --take 1 # into the default's recording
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

from domain.pipelines.exceptions import PipelineExecutionError  # noqa: E402
from domain.pipelines.individual_extraction.find_then_type import CARRY_SETTING  # noqa: E402
from domain.pipelines.ports import LLMProvider, LLMResponse  # noqa: E402
from scripts.benchmark_external import Ledger  # noqa: E402
from scripts.benchmark_pre_review import metered_router  # noqa: E402
from scripts.benchmark_replay import (  # noqa: E402
    CASSETTE_DIR,
    BenchmarkTarget,
    DocumentResult,
    benchmark_ontology,
    extract_document,
    resolve_target,
    summarize,
)
from scripts.benchmark_takes import replay_take  # noqa: E402
from scripts.benchmark_takes import take_path as default_takes_path  # noqa: E402
from tests.integration.pipelines._harness.benchmark import (  # noqa: E402
    BENCHMARK_DIR,
    benchmark_documents,
)
from tests.integration.pipelines._harness.cassettes import (  # noqa: E402
    RecordingLLMProvider,
    _compute_prompt_hash,
)

CARRY = 50
# Take 1 pairs with the committed recording: recorded on 2026-12-15 (#2192),
# when the setting became the default, so the default's recording replays.
TAKES = (1, 2, 3, 4)
CARRY_DIR = CASSETTE_DIR.with_name("extraction_benchmark_carry")
LEDGER = BENCHMARK_DIR.with_name("extraction_benchmark_carry") / "ledger.jsonl"
# The owner's approval (2026-12-14): about $25 for three takes on the ten documents
BUDGET_USD = 25.0
MEASURES = (
    ("dev", "relationship_recall"),
    ("dev", "relationship_precision"),
    ("dev", "typed_f1"),
    ("holdout", "relationship_recall"),
    ("holdout", "relationship_precision"),
    ("holdout", "typed_f1"),
)


@dataclass(frozen=True)
class CarryTarget(BenchmarkTarget):
    """The default's target with `carry_individuals` set on its configuration."""

    carry: int = CARRY

    @property
    def config(self) -> dict[str, Any]:
        return {**super().config, CARRY_SETTING: self.carry}


def carry_target(carry: int = CARRY) -> CarryTarget:
    """The default's target with `carry_individuals` at `carry` (0: off)."""
    default = resolve_target("single_call")
    return CarryTarget(default.implementation, default.configuration, default.selection, carry)


def off_target() -> CarryTarget:
    """The default's target with the setting off: the other arm of each pair."""
    return carry_target(0)


def take_path(document_id: str, take: int) -> Path:
    return CARRY_DIR / f"take{take}" / f"{document_id}.json"


class ReuseThenCall:
    """
    Answers a prompt from a recorded take when it holds it, else calls the
    model. `reused` and `called` count the two.
    """

    def __init__(self, recorded: Path, live: Any) -> None:
        self._recorded: dict[str, dict[str, Any]] = json.loads(recorded.read_text())
        self._live = live
        self.reused = 0
        self.called = 0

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
        key = _compute_prompt_hash(system_prompt, user_prompt, model, temperature, seed)
        entry = self._recorded.get(key)
        if entry is not None:
            self.reused += 1
            return LLMResponse(
                content=entry["content"],
                tokens_in=entry["tokens_in"],
                tokens_out=entry["tokens_out"],
                duration_ms=0.0,
                finish_reason=entry["finish_reason"],
                model=entry["model"],
            )
        self.called += 1
        return cast(
            LLMResponse,
            self._live.complete(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
                timeout=timeout,
                seed=seed,
                **({"effort": effort} if effort is not None else {}),
            ),
        )

    async def complete_async(self, **kwargs: Any) -> LLMResponse:
        return await asyncio.to_thread(lambda: self.complete(**kwargs))

    def forget(self, **kwargs: Any) -> None:
        self._live.forget(**kwargs)

    def is_model_available(self, model: str) -> bool:
        return bool(self._live.is_model_available(model))

    def list_available_models(self) -> list[str]:
        return cast(list[str], self._live.list_available_models())


def default_take_path(document_id: str, take: int) -> Path:
    """The default's take `take` of a document (scripts/benchmark_takes.py)."""
    return default_takes_path(resolve_target("single_call"), document_id, take)


def record(take: int, documents: list[str], budget: float, base: Path | None) -> None:
    """Record take `take` of the setting, reusing the default's take `take` where it answers."""
    target = carry_target()
    ledger = Ledger(LEDGER, budget)
    where: dict[str, Any] = {"implementation": "single_call", CARRY_SETTING: CARRY, "take": take}
    router = metered_router(ledger, where, 0)
    for document_id in documents:
        path = take_path(document_id, take)
        if path.exists():
            continue
        recorded = (base / f"{document_id}.json") if base else default_take_path(document_id, take)
        where["document"] = document_id
        reuse = ReuseThenCall(recorded, router)
        recorder = RecordingLLMProvider(reuse, path)
        began = time.perf_counter()
        try:
            asyncio.run(
                extract_document(
                    benchmark_ontology(), cast(LLMProvider, recorder), document_id, target
                )
            )
        except PipelineExecutionError as exc:
            # A failed take saves nothing, so running the command again records it again
            raise SystemExit(f"carry take{take} {document_id}: {exc}") from exc
        if recorder.incomplete_count:
            raise SystemExit(
                f"carry take{take} {document_id}: the provider cut short or errored on "
                f"{recorder.incomplete_count} of {recorder.call_count} responses; nothing saved"
            )
        recorder.flush()
        print(
            f"carry take{take} {document_id}: {reuse.reused} reused, {reuse.called} called, "
            f"{time.perf_counter() - began:.0f}s, ledger ${ledger.spent():.2f}",
            flush=True,
        )


def _arm(results: list[DocumentResult], target: BenchmarkTarget) -> dict[str, Any]:
    summary = summarize(results, target)
    return {
        "status": summary["status"],
        "documents": summary["documents"],
        "dev": summary["dev"],
        "holdout": summary["holdout"],
        "relationship_recall": {
            r.document_id: round(r.score.metrics["relationship_recall"], 4)
            for r in results
            if r.score is not None
        },
    }


def score_takes() -> dict[str, Any]:
    """Both arms of every pair, scored, with the paired differences and their means."""
    default = off_target()
    pairs: dict[int, Any] = {}
    for take in TAKES:
        if not (CARRY_DIR / f"take{take}").is_dir():
            continue
        pairs[take] = {
            "carry": _arm(
                asyncio.run(replay_take(carry_target(), take, lambda d: take_path(d, take))),
                carry_target(),
            ),
            "default": _arm(asyncio.run(replay_take(default, take)), default),
        }
    deltas: dict[int, dict[str, float]] = {}
    for take, pair in pairs.items():
        if pair["carry"]["status"] == pair["default"]["status"] == "scored":
            deltas[take] = {
                f"{split}_{measure}": round(
                    pair["carry"][split][measure] - pair["default"][split][measure], 4
                )
                for split, measure in MEASURES
            }
    mean = (
        {
            name: round(statistics.mean(d[name] for d in deltas.values()), 4)
            for name in next(iter(deltas.values()))
        }
        if deltas
        else {}
    )
    return {"carry_individuals": CARRY, "pairs": pairs, "deltas": deltas, "mean_delta": mean}


def merge(take: int) -> list[tuple[str, int]]:
    """
    Add take `take`'s answers to the default's recording of that take, so the
    default replays with the setting on (#2192). An answer the default's
    recording already has must be the same. Returns each document's count added.
    """
    added_by_document = []
    for carry_file in sorted((CARRY_DIR / f"take{take}").glob("*.json")):
        default_file = default_take_path(carry_file.stem, take)
        default = json.loads(default_file.read_text())
        carry = json.loads(carry_file.read_text())
        clashes = [k for k in default.keys() & carry.keys() if default[k] != carry[k]]
        if clashes:
            raise SystemExit(f"take{take} {carry_file.stem}: {len(clashes)} answers differ")
        added = {k: v for k, v in carry.items() if k not in default}
        if added:
            default_file.write_text(json.dumps({**default, **added}, indent=2))
        added_by_document.append((carry_file.stem, len(added)))
    return added_by_document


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


def print_report(report: dict[str, Any]) -> None:
    for take, pair in report["pairs"].items():
        for arm in ("default", "carry"):
            t = pair[arm]
            if t["status"] != "scored":
                print(f"take {take} {arm}: {t['status']} {t['documents']}")
                continue
            print(
                f"take {take} {arm:7}: "
                + ", ".join(
                    f"{split} {measure} {t[split][measure]:.3f}" for split, measure in MEASURES
                )
            )
    for take, deltas in report["deltas"].items():
        print(
            f"take {take}, carry - default: "
            + ", ".join(f"{k} {v:+.3f}" for k, v in deltas.items())
        )
    if report["mean_delta"]:
        print("mean: " + ", ".join(f"{k} {v:+.3f}" for k, v in report["mean_delta"].items()))


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    record_cmd = commands.add_parser("record", help="Record a take with the live LLM (costs)")
    record_cmd.add_argument("--take", type=int, required=True, choices=TAKES)
    record_cmd.add_argument("--document", action="append", help="A document id (repeatable)")
    record_cmd.add_argument(
        "--base",
        type=Path,
        help="Folder of the default's take to reuse (default: its committed take)",
    )
    record_cmd.add_argument("--spend", action="store_true", help="Confirm it may call the LLM")
    record_cmd.add_argument("--budget", type=float, default=BUDGET_USD)
    score_cmd = commands.add_parser("score", help="Replay both arms and score them (free)")
    score_cmd.add_argument("--json", action="store_true")
    commands.add_parser("cost", help="The ledger's calls, tokens and dollars")
    merge_cmd = commands.add_parser("merge", help="Add a take to the default's recording")
    merge_cmd.add_argument("--take", type=int, required=True, choices=TAKES)
    args = parser.parse_args()
    if args.command == "record":
        if not args.spend:
            raise SystemExit("record calls the live LLM, which costs money; pass --spend")
        record(args.take, args.document or benchmark_documents(), args.budget, args.base)
        return 0
    if args.command == "merge":
        for document_id, added in merge(args.take):
            print(f"take{args.take} {document_id}: {added} added")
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
