"""
The relate stage's prompt without the invitation to name a new concept as a
relationship's object, against the prompt before it, take by take
(documentation/extraction/experiments/2026-12-21-relate-prompt-without-concept-objects.md,
#2202). The relate stage is shared by `single_call` and `find_then_type`, and
`ExtractionService.relate()` keeps only relationships between two typed
individuals, so the concept-object triples the old prompt invited were always
dropped.

The two arms differ in the relate stage's prompt only. The "before" arm is the
default's target with the old text set as a stage prompt override
(BEFORE_SYSTEM, BEFORE_USER, copied as they were on 2026-12-21); the "after"
arm is the default's own prompt. Take n of "after" is paired with take n of
"before": the default's recording of that take (take 1 the committed
recording, takes 2 and up scripts/benchmark_takes.py). It replays that take's
recorded answer for every prompt the change leaves unchanged (the
find-individuals, typing and attribute-fill calls) and calls the model only for
the relate prompts, which every chunk's relate call changes. The two arms of a
pair share their individuals, so their difference is the relate step's alone.
Each take is saved whole, reused answers included, so it replays on its own:

    tests/integration/fixtures/cassettes/extraction_benchmark_relate_prompt/<implementation>/take<n>/<document>.json

Every paid call is metered in
tests/integration/fixtures/pipelines/extraction_benchmark_relate_prompt/ledger.jsonl,
and a call whose worst case would take the ledger past the cap is not made.

Usage (from local-server/, venv active):
    python scripts/benchmark_relate_prompt.py estimate --implementation single_call  # free
    python scripts/benchmark_relate_prompt.py record --implementation single_call --take 1 --spend
    python scripts/benchmark_relate_prompt.py score          # replay both arms, free
    python scripts/benchmark_relate_prompt.py score --json
    python scripts/benchmark_relate_prompt.py cost           # what the ledger holds
"""

import argparse
import asyncio
import json
import os
import re
import statistics
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from domain.extraction.prompts import DERIVE_RELATIONSHIPS  # noqa: E402
from domain.pipelines.exceptions import PipelineExecutionError  # noqa: E402
from domain.pipelines.ports import LLMProvider, LLMResponse  # noqa: E402
from scripts.benchmark_external import Ledger, cost_usd  # noqa: E402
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
from scripts.benchmark_takes import ReuseThenCall  # noqa: E402
from scripts.benchmark_takes import take_path as default_take_path  # noqa: E402
from tests.integration.pipelines._harness.benchmark import (  # noqa: E402
    BENCHMARK_DIR,
    benchmark_documents,
    load_gold,
    score,
)
from tests.integration.pipelines._harness.cassettes import (  # noqa: E402
    CassetteLLMProvider,
    RecordingLLMProvider,
)

IMPLEMENTATIONS = ("single_call", "find_then_type")
# The takes of each implementation, paired with the default's takes of the same
# number. `single_call`'s relate step runs on Opus, so a take costs about $4 and
# the owner's cap of $10 pays for two; `find_then_type`'s runs on Haiku, about
# $0.10 a take, so all four of its recorded takes are paired.
TAKES = {"single_call": (1, 2), "find_then_type": (1, 2, 3, 4)}
RELATE_DIR = CASSETTE_DIR.with_name("extraction_benchmark_relate_prompt")
LEDGER = BENCHMARK_DIR.with_name("extraction_benchmark_relate_prompt") / "ledger.jsonl"
# The owner's cap (2026-12-21, #2202): $10, both implementations' recordings included
BUDGET_USD = 10.0
MEASURES = (
    ("dev", "relationship_recall"),
    ("dev", "relationship_precision"),
    ("dev", "typed_f1"),
    ("holdout", "relationship_recall"),
    ("holdout", "relationship_precision"),
    ("holdout", "typed_f1"),
)
# Both prompts carry this line, so it picks out the relate stage's calls
RELATE_MARK = "Extract relationship triples"

# The relate stage's prompts before #2202, copied as they were
BEFORE_SYSTEM = """You are an expert knowledge graph extraction assistant.
Your task is to state the relationships a text asserts between a fixed set of
already-identified individuals.

Extract relationship triples in the following JSON format:
{
  "triples": [
    {
      "subject": {"kind": "individual", "id": "...", "label": "..."},
      "predicate": {"property_definition_id": "...", "label": "..."},
      "object": {"kind": "individual", "id": "...", "label": "..."},
      "confidence": 0.95,
      "provenance": {"text_offset_start": 0, "text_offset_end": 10, "raw": "..."}
    }
  ]
}

For each relationship triple, set provenance.raw to an exact, verbatim substring that
evidences the relationship (typically spanning both entities and the connecting clause,
not just a single entity mention), and set text_offset_start/text_offset_end to the
best-effort character positions of that substring.

Use one of the individuals listed in the prompt as the SUBJECT of each relationship,
copying its label EXACTLY. The OBJECT may be one of the listed individuals OR a new
concept, quality, or outcome the text names as what the subject relates to (for example
an abstract quality such as "readability", "loose coupling", or "duplication") — many
relationships point at such concepts even though they are not concrete typeable
entities. When the object is a new concept, set object.kind to "individual" and give it
a concise label taken from the text; never introduce a new SUBJECT this way. Emit a
relationship only when the text states one. Do NOT emit typing ("is_a") triples in this
step. {predicate_instruction}

Return only valid JSON. If no relationships can be extracted, return {"triples": []}."""
BEFORE_USER = """State the relationships the following text asserts, scoped to the
        ontology context provided. Each relationship's subject is one of the identified
        individuals; its object is either another identified individual or a new concept
        the text names as the relationship's target.

Text:
{text}

Ontology: {ontology}

Identified individuals:
{individuals}{allowed}"""


@dataclass(frozen=True)
class RelateTarget(BenchmarkTarget):
    """The default's target, with the relate stage's old prompt set when `before`."""

    before: bool = False

    @property
    def config(self) -> dict[str, Any]:
        if not self.before:
            return super().config
        stage = {"system": BEFORE_SYSTEM, "user": BEFORE_USER}
        return {**super().config, "stage_prompts": {DERIVE_RELATIONSHIPS: stage}}


def arm_target(implementation: str, before: bool) -> RelateTarget:
    default = resolve_target(implementation)
    return RelateTarget(default.implementation, default.configuration, default.selection, before)


def after_path(implementation: str, document_id: str, take: int) -> Path:
    """
    The new prompt's take. Once the new prompt is kept, take 1 is the committed
    recording (the old one is in `before_take1/`).
    """
    kept = RELATE_DIR / implementation / "before_take1"
    if take == 1 and kept.is_dir():
        return cassette_path(document_id, resolve_target(implementation))
    return RELATE_DIR / implementation / f"take{take}" / f"{document_id}.json"


def before_path(implementation: str, document_id: str, take: int) -> Path:
    """
    The default's take as recorded with the old prompt. Take 1 is the committed
    recording, until the new prompt is kept and re-records it: the old take 1 is
    then kept in `before_take1/` beside the new takes.
    """
    kept = RELATE_DIR / implementation / "before_take1" / f"{document_id}.json"
    target = resolve_target(implementation)
    if take == 1:
        return kept if kept.exists() else cassette_path(document_id, target)
    return default_take_path(target, document_id, take)


class RelateTally(CassetteLLMProvider):
    """A cassette that keeps every relate call's prompt and answer."""

    def __init__(self, path: Path) -> None:
        super().__init__(path)
        self.relate: list[tuple[str, LLMResponse]] = []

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
        if RELATE_MARK in system_prompt:
            self.relate.append((user_prompt, response))
        return response


class DryRun:
    """
    Stands in for the model with no call made. A relate prompt it has an answer
    for (`answers`, keyed by `answer_key`) gets that answer; the other calls it
    is asked for are counted in `calls` and answered with nothing.
    """

    def __init__(self, answers: dict[str, str]) -> None:
        self.answers = answers
        self.calls: list[str] = []

    def complete(self, **kwargs: Any) -> LLMResponse:
        system, user = kwargs["system_prompt"], kwargs["user_prompt"]
        self.calls.append(system)
        content = self.answers.get(answer_key(user), '{"triples": []}')
        return LLMResponse(
            content=content,
            tokens_in=0,
            tokens_out=0,
            duration_ms=0.0,
            finish_reason="stop",
            model=kwargs["model"],
        )

    def forget(self, **kwargs: Any) -> None:
        return None

    def is_model_available(self, model: str) -> bool:
        return True

    def list_available_models(self) -> list[str]:
        return []


def answer_key(relate_user_prompt: str) -> str:
    """What a relate prompt asks about, whatever its instructions say: its text and individuals."""
    return relate_user_prompt.split("\nText:\n", 1)[-1]


def listed_individuals(user_prompt: str) -> set[str]:
    """The labels of the individuals a relate prompt lists, lowercased."""
    block = re.search(r"Identified individuals:\n(.*?)(\n\nAllowed|\Z)", user_prompt, re.S)
    labels = set()
    for line in (block.group(1) if block else "").splitlines():
        labels.add(re.sub(r" \(a [^)]*\)$", "", line.removeprefix("- ")).strip().lower())
    return labels


def relate_usage(calls: list[tuple[str, LLMResponse]]) -> dict[str, Any]:
    """
    What a take's relate calls hold: calls, the tokens the recording reports,
    the dollars at list prices (every input token at the uncached rate, so a
    little over what the ledger meters), triples, and how many of them have an
    object that is not one of the individuals the prompt lists.
    """
    usage = {"calls": 0, "input": 0, "output": 0, "usd": 0.0, "triples": 0, "unlisted_objects": 0}
    for user_prompt, response in calls:
        usage["calls"] += 1
        usage["input"] += response.tokens_in
        usage["output"] += response.tokens_out
        usage["usd"] += cost_usd(
            response.model,
            {
                "input": response.tokens_in,
                "cache_write": 0,
                "cache_read": 0,
                "output": response.tokens_out,
            },
        )
        try:
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", response.content.strip())
            triples = json.loads(text).get("triples", [])
        except ValueError:
            continue
        listed = listed_individuals(user_prompt)
        usage["triples"] += len(triples)
        usage["unlisted_objects"] += sum(
            1
            for triple in triples
            if str((triple.get("object") or {}).get("label", "")).strip().lower() not in listed
        )
    return usage


def estimate(implementation: str, take: int, documents: list[str]) -> dict[str, Any]:
    """
    What recording `take` of the new prompt would pay for, with no call made:
    the calls the default's recording of the take does not answer, when each
    relate call is answered as the old prompt answered it (so the individuals
    and everything built on them stay as they were), and what the old prompt's
    relate calls cost at list prices. A call other than relate is one the new
    relate answers would change; with the old answers there should be none.
    """
    target = arm_target(implementation, before=False)
    before_target = arm_target(implementation, before=True)
    relate_calls: list[tuple[str, LLMResponse]] = []
    would_call = other = reused = 0
    for document_id in documents:
        path = before_path(implementation, document_id, take)
        recorded = RelateTally(path)
        asyncio.run(
            extract_document(
                benchmark_ontology(), cast(LLMProvider, recorded), document_id, before_target
            )
        )
        relate_calls += recorded.relate
        dry = DryRun({answer_key(user): response.content for user, response in recorded.relate})
        reuse = ReuseThenCall(path, dry)
        asyncio.run(
            extract_document(benchmark_ontology(), cast(LLMProvider, reuse), document_id, target)
        )
        would_call += sum(RELATE_MARK in system for system in dry.calls)
        other += sum(RELATE_MARK not in system for system in dry.calls)
        reused += reuse.reused
    return {
        "implementation": implementation,
        "take": take,
        "relate_calls_to_pay_for": would_call,
        "other_calls_to_pay_for": other,
        "answered_from_the_recording": reused,
        "old_prompt_relate_calls": relate_usage(relate_calls),
    }


def record(implementation: str, take: int, documents: list[str], budget: float) -> None:
    """Record take `take` of the new prompt, reusing the default's take `take` where it answers."""
    target = arm_target(implementation, before=False)
    ledger = Ledger(LEDGER, budget)
    where: dict[str, Any] = {"implementation": implementation, "take": take}
    router = metered_router(ledger, where, 0)
    for document_id in documents:
        path = after_path(implementation, document_id, take)
        if path.exists():
            continue
        where["document"] = document_id
        reuse = ReuseThenCall(before_path(implementation, document_id, take), router)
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
            raise SystemExit(f"{implementation} take{take} {document_id}: {exc}") from exc
        if recorder.incomplete_count:
            raise SystemExit(
                f"{implementation} take{take} {document_id}: the provider cut short or errored on "
                f"{recorder.incomplete_count} of {recorder.call_count} responses; nothing saved"
            )
        recorder.flush()
        print(
            f"{implementation} take{take} {document_id}: {reuse.reused} reused, "
            f"{reuse.called} called, {time.perf_counter() - began:.0f}s, "
            f"ledger ${ledger.spent():.2f}",
            flush=True,
        )


async def _replay(
    target: BenchmarkTarget, path_of: Any
) -> tuple[list[DocumentResult], dict[str, Any]]:
    """Replay every document of one arm's take and score it; the relate calls' usage as well."""
    results: list[DocumentResult] = []
    relate_calls: list[tuple[str, LLMResponse]] = []
    for document_id in benchmark_documents():
        path = path_of(document_id)
        if not path.exists():
            results.append(DocumentResult(document_id, "not_recorded"))
            continue
        provider = RelateTally(path)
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
        relate_calls += provider.relate
        if provider.misses:
            results.append(
                DocumentResult(document_id, "stale", calls=provider.calls, misses=provider.misses)
            )
            continue
        scored = score(load_gold(document_id), individuals, relationships)
        results.append(DocumentResult(document_id, "scored", scored, calls=provider.calls))
    return results, relate_usage(relate_calls)


def _replay_arm(implementation: str, before: bool, take: int) -> dict[str, Any]:
    target = arm_target(implementation, before)
    results, relate = asyncio.run(
        _replay(
            target,
            (
                (lambda d: before_path(implementation, d, take))
                if before
                else (lambda d: after_path(implementation, d, take))
            ),
        )
    )
    summary = summarize(results, target)
    return {
        "status": summary["status"],
        "documents": summary["documents"],
        "dev": summary["dev"],
        "holdout": summary["holdout"],
        "relate": relate,
    }


def score_takes() -> dict[str, Any]:
    """Both arms of every recorded pair, scored, with the paired differences and their means."""
    report: dict[str, Any] = {}
    for implementation in IMPLEMENTATIONS:
        pairs: dict[int, Any] = {}
        for take in TAKES[implementation]:
            if not any(after_path(implementation, d, take).exists() for d in benchmark_documents()):
                continue
            pairs[take] = {
                "before": _replay_arm(implementation, True, take),
                "after": _replay_arm(implementation, False, take),
            }
        deltas: dict[int, dict[str, float]] = {}
        for take, pair in pairs.items():
            if pair["before"]["status"] == pair["after"]["status"] == "scored":
                deltas[take] = {
                    f"{split}_{measure}": round(
                        pair["after"][split][measure] - pair["before"][split][measure], 4
                    )
                    for split, measure in MEASURES
                }
                for meter in ("input", "output", "usd"):
                    deltas[take][f"relate_{meter}"] = round(
                        pair["after"]["relate"][meter] - pair["before"]["relate"][meter], 4
                    )
        mean = (
            {
                name: round(statistics.mean(d[name] for d in deltas.values()), 4)
                for name in next(iter(deltas.values()))
            }
            if deltas
            else {}
        )
        report[implementation] = {"pairs": pairs, "deltas": deltas, "mean_delta": mean}
    return report


def ledger_cost() -> dict[str, Any]:
    """What the ledger holds, by implementation and take: calls, tokens, dollars."""
    rows: dict[str, dict[str, Any]] = {}
    if LEDGER.exists():
        for line in LEDGER.read_text().splitlines():
            if not line:
                continue
            entry = json.loads(line)
            row = rows.setdefault(
                f"{entry['implementation']} take{entry['take']}",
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
    for implementation, result in report.items():
        for take, pair in result["pairs"].items():
            for arm in ("before", "after"):
                t = pair[arm]
                if t["status"] != "scored":
                    print(f"{implementation} take {take} {arm}: {t['status']} {t['documents']}")
                    continue
                relate = t["relate"]
                print(
                    f"{implementation} take {take} {arm:6}: "
                    + ", ".join(f"{s} {m} {t[s][m]:.3f}" for s, m in MEASURES)
                    + f"; relate {relate['calls']} calls, {relate['output']} out, "
                    f"${relate['usd']:.2f}, {relate['unlisted_objects']}/{relate['triples']} "
                    "unlisted objects"
                )
        for take, deltas in result["deltas"].items():
            print(
                f"{implementation} take {take}, after - before: "
                + ", ".join(f"{k} {v:+.3f}" for k, v in deltas.items())
            )
        if result["mean_delta"]:
            print(
                f"{implementation} mean: "
                + ", ".join(f"{k} {v:+.3f}" for k, v in result["mean_delta"].items())
            )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("record", "Record a take with the live LLM (costs)"),
        ("estimate", "Count the calls a take would pay for (free)"),
    ):
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("--implementation", choices=IMPLEMENTATIONS, required=True)
        cmd.add_argument("--take", type=int, required=True)
        cmd.add_argument("--document", action="append", help="A document id (repeatable)")
        if name == "record":
            cmd.add_argument("--spend", action="store_true", help="Confirm it may call the LLM")
            cmd.add_argument("--budget", type=float, default=BUDGET_USD)
    score_cmd = commands.add_parser("score", help="Replay both arms and score them (free)")
    score_cmd.add_argument("--json", action="store_true")
    commands.add_parser("cost", help="The ledger's calls, tokens and dollars")
    args = parser.parse_args()
    if args.command == "record":
        if not args.spend:
            raise SystemExit("record calls the live LLM, which costs money; pass --spend")
        record(args.implementation, args.take, args.document or benchmark_documents(), args.budget)
        return 0
    if args.command == "estimate":
        documents = args.document or benchmark_documents()
        print(json.dumps(estimate(args.implementation, args.take, documents), indent=1))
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
