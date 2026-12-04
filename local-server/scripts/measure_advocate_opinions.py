#!/usr/bin/env python3
"""
Measure advocate opinions against what a person decided (#1785).

A proposal a person has reviewed (the edit_check gold check is the one with
human verdicts) is copied as a pending proposal, so the advocates see each
operation as it was proposed and not how it was decided. A panel is asked
about a sample of its operations, once with the briefing alone and once with
the briefing and taxonomy lookups, and each arm's oppose and concern opinions
are compared with the person's verdicts: how often an oppose lands on an
operation the person rejected or retyped, and how often a kept operation
draws one.

The app runs in this process, against the databases the config names (a QA
instance's copy: ./dev.sh --worktree --from-workspace, then
CONFIG_PATH=../.qa-instance/config.json). Nothing here touches the workspace.

Usage (from local-server/):
    python scripts/measure_advocate_opinions.py stage --proposal ID --out DIR
    python scripts/measure_advocate_opinions.py ask --out DIR --arm briefing --spend
    python scripts/measure_advocate_opinions.py ask --out DIR --arm lookups --spend
    python scripts/measure_advocate_opinions.py score --out DIR

`stage` writes DIR/stage.json: the copy's id, each operation's label and the
sample asked about. `ask` writes DIR/run-<arm>[-<take>].json: the run, its
tokens and the opinions it recorded. `score` reads them and prints the table.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from domain.pipelines.advocate_review.configurations.default import (  # noqa: E402
    get_default_config,
)
from domain.pipelines.entities import PipelineType  # noqa: E402
from scripts.benchmark_external import PRICES  # noqa: E402

# What a person did with an operation
KEPT = "kept"
RETYPED = "retyped"
REJECTED = "rejected"
# A relationship rejected only because one of its ends was: not a verdict on it
REJECTED_WITH_END = "rejected_with_end"
CHANGED = (REJECTED, RETYPED)

# The arms: lookup rounds each advocate may take before it answers
ARMS = {"briefing": 0, "lookups": 4}
# The advocate_review configuration each arm is registered as, in this process only
CONFIGURATION_PREFIX = "measure-opinions-"
STARTER_ADVOCATES = Path(__file__).resolve().parent.parent / "datafiles/starter_advocates.json"
# One briefing covers at most this many operations (the default configuration's limit)
SAMPLE_SIZE = 40
DATASET = "advocate-measure"


# ------------------------------------------------------------------ labels


def label_operations(proposal: Mapping[str, Any]) -> dict[int, str]:
    """
    What the person did with each operation of a reviewed proposal, by seq:
    kept (applied as proposed), retyped (applied with other classes), rejected,
    or rejected_with_end (a relationship whose end was rejected).
    """
    operations = proposal["operations"]
    rejected_refs = {
        o["ref"]
        for o in operations
        if o["kind"] == "individual" and o["status"] == "rejected" and o.get("ref")
    }
    labels: dict[int, str] = {}
    for o in operations:
        if o["status"] == "rejected":
            ends = {
                str(o["fields"].get(k, "")).removeprefix("$") for k in ("source_id", "target_id")
            }
            with_end = o["kind"] == "relationship" and ends & rejected_refs
            labels[o["seq"]] = REJECTED_WITH_END if with_end else REJECTED
        elif o["status"] == "applied":
            applied = o.get("applied_fields") or {}
            proposed_classes = o["fields"].get("class_ids")
            retyped = "class_ids" in applied and applied["class_ids"] != proposed_classes
            labels[o["seq"]] = RETYPED if retyped else KEPT
    return labels


def pick_sample(
    labels: Mapping[int, str], kinds: Mapping[int, str], size: int, seed: int
) -> list[int]:
    """
    The seqs to ask about: every operation the person changed, then kept ones
    drawn at random (seeded) up to size, from each kind (individual,
    relationship) in proportion to how many of each were kept. Relationships
    rejected with an end are left out.
    """
    changed = sorted(s for s, label in labels.items() if label in CHANGED)
    room = max(0, size - len(changed))
    kept_by_kind: dict[str, list[int]] = {}
    for seq, label in sorted(labels.items()):
        if label == KEPT:
            kept_by_kind.setdefault(kinds[seq], []).append(seq)
    total_kept = sum(len(v) for v in kept_by_kind.values())
    rng = random.Random(seed)
    picked: list[int] = []
    kinds_in_order = sorted(kept_by_kind)
    for i, kind in enumerate(kinds_in_order):
        pool = kept_by_kind[kind]
        if i == len(kinds_in_order) - 1:
            share = room - len(picked)
        else:
            share = round(room * len(pool) / total_kept) if total_kept else 0
        picked += rng.sample(pool, min(max(share, 0), len(pool)))
    return sorted(changed + picked)


# ------------------------------------------------------------------- score


def _rate(hits: int, of: int) -> dict[str, Any]:
    return {"hits": hits, "of": of, "rate": round(hits / of, 3) if of else None}


def score(
    labels: Mapping[int, str],
    asked: Iterable[int],
    opinions: Iterable[Mapping[str, Any]],
    stances: tuple[str, ...] = ("oppose",),
) -> dict[str, Any]:
    """
    How a run's opinions in `stances` line up with the person's verdicts, for
    the panel (an operation flagged by any advocate) and for each advocate.

    Returns, for each of "panel" and each advocate name:
        flagged: operations it flagged
        precision: of those, how many the person changed (rejected or retyped)
        recall: of the changed operations asked about, how many it flagged
        rejected_recall, retyped_recall: the same per kind of change
        kept_flagged: of the kept operations asked about, how many it flagged
    """
    asked = sorted(set(asked))
    scored = [s for s in asked if labels.get(s) in (KEPT, REJECTED, RETYPED)]
    flagged_by: dict[str, set[int]] = {"panel": set()}
    for opinion in opinions:
        seq = opinion.get("seq")
        name = opinion.get("advocate_name") or opinion["advocate_id"]
        flagged_by.setdefault(name, set())
        if seq in scored and opinion["stance"] in stances:
            flagged_by[name].add(seq)
            flagged_by["panel"].add(seq)

    def of_label(*wanted: str) -> list[int]:
        return [s for s in scored if labels[s] in wanted]

    changed, kept = of_label(*CHANGED), of_label(KEPT)
    result: dict[str, Any] = {}
    for name, flagged in flagged_by.items():
        result[name] = {
            "flagged": len(flagged),
            "precision": _rate(len(flagged & set(changed)), len(flagged)),
            "recall": _rate(len(flagged & set(changed)), len(changed)),
            "rejected_recall": _rate(
                len(flagged & set(of_label(REJECTED))), len(of_label(REJECTED))
            ),
            "retyped_recall": _rate(len(flagged & set(of_label(RETYPED))), len(of_label(RETYPED))),
            "kept_flagged": _rate(len(flagged & set(kept)), len(kept)),
        }
    return result


def stance_counts(opinions: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """How many opinions of each stance a run recorded."""
    counts: dict[str, int] = {}
    for opinion in opinions:
        counts[opinion["stance"]] = counts.get(opinion["stance"], 0) + 1
    return counts


def run_costs(llm_metadata: Mapping[str, Any]) -> dict[str, Any]:
    """A run's model, tokens, lookups, time and cost, from its LLM metadata."""
    model = llm_metadata["model"]
    tokens_in, tokens_out = llm_metadata.get("tokens_in", 0), llm_metadata.get("tokens_out", 0)
    return {
        "model": model,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tool_calls": sum(a.get("tool_calls", 0) for a in llm_metadata.get("advocates", [])),
        "wall_ms": llm_metadata.get("wall_ms"),
        "cost_usd": cost_usd(model, tokens_in, tokens_out),
        "advocates": llm_metadata.get("advocates", []),
    }


def cost_usd(model: str, tokens_in: int, tokens_out: int) -> float:
    """What the tokens cost at list price, every input token uncached (an upper bound)."""
    price_in, _, _, price_out = PRICES[model]
    return round((tokens_in * price_in + tokens_out * price_out) / 1_000_000, 4)


# --------------------------------------------------------------------- app


def _client() -> Any:
    """The app, started in this process (its lifespan runs) against CONFIG_PATH's databases."""
    if not os.getenv("CONFIG_PATH"):
        raise SystemExit("Set CONFIG_PATH to a QA instance's config (never the workspace's)")
    # Imported here: importing the app builds it, which only the commands that run it need
    from fastapi.testclient import TestClient

    from app import app

    # The request guard answers local hosts only
    return TestClient(app, base_url="http://127.0.0.1")


def _ok(response: Any) -> Any:
    if response.status_code >= 400:
        raise SystemExit(f"{response.request.method} {response.request.url}: {response.text}")
    return response.json()


def _seat_starter_advocates(client: Any, taxonomy_id: str) -> list[str]:
    """The starter advocates on the taxonomy's panel, created when missing."""
    existing = {a["name"]: a["id"] for a in _ok(client.get("/api/advocates"))["items"]}
    ids = []
    for advocate in json.loads(STARTER_ADVOCATES.read_text())["advocates"]:
        if advocate["name"] not in existing:
            created = _ok(client.post("/api/advocates", json=advocate))
            existing[advocate["name"]] = created["id"]
        ids.append(existing[advocate["name"]])
    _ok(client.put(f"/api/taxonomies/{taxonomy_id}/advocates", json={"advocate_ids": ids}))
    return ids


def _pending_copy(proposal: Mapping[str, Any], dataset_id: str) -> dict[str, Any]:
    """
    The proposal's operations as they were proposed, pending, in a new proposal:
    no status, decision or note (a gold check's notes give the benchmark tier).
    """
    operations = [
        {
            "seq": o["seq"],
            "op": o["op"],
            "kind": o["kind"],
            **({"ref": o["ref"]} if o.get("ref") else {}),
            **({"target_id": o["target_id"]} if o.get("target_id") else {}),
            "fields": o["fields"],
            **({"rationale": o["rationale"]} if o.get("rationale") else {}),
            "evidence": o["evidence"],
        }
        for o in proposal["operations"]
    ]
    source_id = (proposal.get("client_metadata") or {}).get("source_id")
    return {
        "taxonomy_id": proposal["taxonomy_id"],
        "title": proposal["title"].replace("Gold check", "Extraction"),
        "rationale": "Individuals and relationships extracted from the source document.",
        "source": "pipeline",
        "dataset_id": dataset_id,
        "review_only": True,
        "operations": operations,
        "client_metadata": {"source_id": source_id} if source_id else {},
    }


def cmd_stage(args: argparse.Namespace) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with _client() as client:
        proposal = _ok(client.get(f"/api/proposals/{args.proposal}"))
        labels = label_operations(proposal)
        kinds = {o["seq"]: o["kind"] for o in proposal["operations"]}
        datasets = _ok(client.get("/api/datasets", params={"taxonomy_id": proposal["taxonomy_id"]}))
        items = datasets["items"] if isinstance(datasets, dict) else datasets
        dataset = next((d for d in items if d["identifier"] == DATASET), None) or _ok(
            client.post(
                "/api/datasets",
                json={
                    "taxonomy_id": proposal["taxonomy_id"],
                    "identifier": DATASET,
                    "title": "Advocate opinion measurement (#1785)",
                },
            )
        )
        copy = _ok(client.post("/api/proposals", json=_pending_copy(proposal, dataset["id"])))
        pending = [o["seq"] for o in copy["operations"] if o["status"] != "pending"]
        if pending:
            raise SystemExit(f"Copy {copy['id']}: operations {pending} are not pending")
        advocates = _seat_starter_advocates(client, proposal["taxonomy_id"])
    sample = pick_sample(labels, kinds, args.size, args.seed)
    stage = {
        "source_proposal_id": proposal["id"],
        "proposal_id": copy["id"],
        "taxonomy_id": proposal["taxonomy_id"],
        "advocate_ids": advocates,
        "labels": {str(s): label for s, label in sorted(labels.items())},
        "kinds": {str(s): k for s, k in sorted(kinds.items())},
        "seed": args.seed,
        "sample": sample,
    }
    (out / "stage.json").write_text(json.dumps(stage, indent=1))
    counts = {label: list(labels.values()).count(label) for label in set(labels.values())}
    print(f"Copy {copy['id']}: {len(copy['operations'])} operations; labels {counts}")
    print(f"Sample of {len(sample)}: {sample}")
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    if not args.spend:
        raise SystemExit("ask calls the LLM for every advocate: pass --spend")
    out = Path(args.out)
    stage = json.loads((out / "stage.json").read_text())
    name = f"run-{args.arm}" + (f"-{args.take}" if args.take > 1 else "")
    if (out / f"{name}.json").exists():
        raise SystemExit(f"{out / name}.json exists: one file per take (--take)")
    with _client() as client:
        configuration = CONFIGURATION_PREFIX + args.arm
        client.app.state.config_registry.register(
            PipelineType.ADVOCATE_REVIEW,
            "default",
            configuration,
            {**get_default_config(), "lookup_rounds": ARMS[args.arm]},
        )
        run = _ok(
            client.post(
                "/api/pipelines/advocate_review/run",
                json={
                    "configuration_ref": configuration,
                    "proposal_id": stage["proposal_id"],
                    "seqs": stage["sample"],
                    "advocate_ids": stage["advocate_ids"],
                },
            )
        )
        opinions = _ok(client.get(f"/api/proposals/{stage['proposal_id']}/opinions"))
    mine = [
        o for group in opinions["operations"] for o in group["opinions"] if o["run_id"] == run["id"]
    ] + [o for o in opinions["proposal"] if o["run_id"] == run["id"]]
    record = {
        "arm": args.arm,
        "take": args.take,
        "run_id": run["id"],
        "status": run.get("status"),
        "lookup_rounds": ARMS[args.arm],
        **run_costs(run.get("llm_metadata") or {}),
        "opinions": mine,
    }
    (out / f"{name}.json").write_text(json.dumps(record, indent=1))
    print(
        f"{name}: run {run['id']} {record['status']}, {len(mine)} opinions,"
        f" {record['tokens_in']}+{record['tokens_out']} tokens, ${record['cost_usd']}"
    )
    return 0


def report(stage: Mapping[str, Any], runs: list[Mapping[str, Any]]) -> str:
    """The score of every run, as Markdown tables."""
    labels = {int(s): label for s, label in stage["labels"].items()}
    asked = stage["sample"]
    lines = []
    for stances, title in ((("oppose",), "oppose"), (("oppose", "concern"), "oppose or concern")):
        lines += [
            f"### Flagged = {title}",
            "",
            "| run | who | flagged | precision | recall | rejected | retyped | kept flagged |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for run in runs:
            scores = score(labels, asked, run["opinions"], stances)
            for who in sorted(scores, key=lambda n: (n != "panel", n)):
                s = scores[who]

                def cell(rate: Mapping[str, Any]) -> str:
                    shown = "n/a" if rate["rate"] is None else f"{rate['rate']:.2f}"
                    return f"{rate['hits']}/{rate['of']} ({shown})"

                lines.append(
                    f"| {run['arm']} {run['take']} | {who} | {s['flagged']} | {cell(s['precision'])}"
                    f" | {cell(s['recall'])} | {cell(s['rejected_recall'])}"
                    f" | {cell(s['retyped_recall'])} | {cell(s['kept_flagged'])} |"
                )
        lines.append("")
    lines += ["### Runs", "", "| run | opinions | stances | lookups | tokens in / out | cost |"]
    lines.append("|---|---|---|---|---|---|")
    for run in runs:
        lines.append(
            f"| {run['arm']} {run['take']} | {len(run['opinions'])}"
            f" | {stance_counts(run['opinions'])} | {run['tool_calls']}"
            f" | {run['tokens_in']} / {run['tokens_out']} | ${run['cost_usd']} |"
        )
    return "\n".join(lines)


def cmd_score(args: argparse.Namespace) -> int:
    out = Path(args.out)
    stage = json.loads((out / "stage.json").read_text())
    runs = sorted(
        (json.loads(p.read_text()) for p in out.glob("run-*.json")),
        key=lambda run: (run["arm"], run["take"]),
    )
    if not runs:
        raise SystemExit(f"No run-*.json in {out}")
    print(report(stage, runs))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    stage = sub.add_parser("stage", help="Copy a reviewed proposal as pending; seat the panel")
    stage.add_argument("--proposal", required=True, help="The reviewed proposal's id")
    stage.add_argument("--out", required=True, help="Where the stage and run files go")
    stage.add_argument("--size", type=int, default=SAMPLE_SIZE)
    stage.add_argument("--seed", type=int, default=1785)
    stage.set_defaults(func=cmd_stage)
    ask = sub.add_parser("ask", help="Ask the panel about the sample (calls the LLM)")
    ask.add_argument("--out", required=True)
    ask.add_argument("--arm", choices=sorted(ARMS), required=True)
    ask.add_argument("--take", type=int, default=1)
    ask.add_argument("--spend", action="store_true", help="Confirm the LLM calls")
    ask.set_defaults(func=cmd_ask)
    scored = sub.add_parser("score", help="Score the runs against the person's verdicts")
    scored.add_argument("--out", required=True)
    scored.set_defaults(func=cmd_score)
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
