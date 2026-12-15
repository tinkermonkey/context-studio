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

A schema proposal whose verdicts are known in advance (#2197) is staged from an
items file instead of a reviewed proposal:
    python scripts/measure_advocate_opinions.py stage --items FILE --out DIR

Each item is a known-good change (one a person accepted, removed from the
taxonomy first by an applied proposal of its `revert` operations, so the
pending proposal adds it back) or a known-bad one, with the fault it has.
Known-good items are scored as kept and known-bad ones as rejected, and recall
is also split by fault. `stage` writes the briefing every advocate will read to
DIR/briefing.md, to check before any paid run.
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

from domain.ontology.evidence import taxonomy_predicate_catalog  # noqa: E402
from domain.pipelines.advocate_review.briefing import BriefingBuilder  # noqa: E402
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

# An items file's verdicts: a change a person accepted, or one made to fail
GOOD, BAD = "good", "bad"
# The fields of an item's operation that name a class, as "class:<identifier>"
CLASS_FIELDS = ("class_id", "domain_class_id", "range_class_id")
CLASS_PREFIX = "class:"
# What a pending items proposal says, the same for every operation it holds
ITEMS_TITLE = "DR spec gaps"
ITEMS_RATIONALE = "Gaps found in the DR spec while modelling software with it."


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


# ------------------------------------------------------------------- items


def order_items(items: list[Mapping[str, Any]], seed: int) -> list[Mapping[str, Any]]:
    """The items in the order the proposal asks about them: shuffled (seeded), so no run of
    good or bad ones gives the label away."""
    ordered = list(items)
    random.Random(seed).shuffle(ordered)
    return ordered


def resolve_classes(fields: Mapping[str, Any], class_ids: Mapping[str, str]) -> dict[str, Any]:
    """The fields with each class named as "class:<identifier>" replaced by its id."""
    return {
        key: (
            class_ids[value.removeprefix(CLASS_PREFIX)]
            if key in CLASS_FIELDS and isinstance(value, str) and value.startswith(CLASS_PREFIX)
            else value
        )
        for key, value in fields.items()
    }


def item_operation(
    spec: Mapping[str, Any], seq: int, target_id: str | None, class_ids: Mapping[str, str]
) -> dict[str, Any]:
    """An item's operation (or one of its revert operations) as a proposal operation."""
    operation: dict[str, Any] = {
        "seq": seq,
        "op": spec["op"],
        "kind": spec["kind"],
        "fields": resolve_classes(spec.get("fields") or {}, class_ids),
    }
    if target_id:
        operation["target_id"] = target_id
    if spec.get("ref"):
        operation["ref"] = spec["ref"]
    return operation


def item_labels(ordered: list[Mapping[str, Any]]) -> tuple[dict[int, str], dict[int, str]]:
    """
    By seq (1 = the first item asked about): the label the score reads (a
    known-good item as kept, a known-bad one as rejected) and the item's fault
    ("none" for a known-good item).
    """
    labels, faults = {}, {}
    for seq, item in enumerate(ordered, start=1):
        labels[seq] = KEPT if item["label"] == GOOD else REJECTED
        faults[seq] = item.get("fault") or "none"
    return labels, faults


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


def failed_advocates(output_summary: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The advocates a run asked who recorded no opinions, with the reason."""
    return [
        {"name": a["name"], "failure_reason": a.get("failure_reason")}
        for a in output_summary.get("advocates", [])
        if a.get("status") == "failed"
    ]


def recall_by_fault(
    faults: Mapping[int, str],
    opinions: Iterable[Mapping[str, Any]],
    stances: tuple[str, ...],
) -> dict[str, dict[str, Any]]:
    """Of each fault's known-bad operations, how many the panel flagged with `stances`."""
    flagged = {o.get("seq") for o in opinions if o["stance"] in stances}
    groups: dict[str, list[int]] = {}
    for seq, fault in faults.items():
        if fault != "none":
            groups.setdefault(fault, []).append(seq)
    return {
        fault: _rate(len(flagged & set(seqs)), len(seqs)) for fault, seqs in sorted(groups.items())
    }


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


class _Targets:
    """Resolves an item's target (a class, an attribute or a relationship type) to its id."""

    def __init__(self, client: Any, taxonomy_id: str) -> None:
        self._client = client
        classes = _ok(client.get(f"/api/taxonomies/{taxonomy_id}/classes"))
        self.class_ids = {c["identifier"]: c["id"] for c in classes}
        in_taxonomy = set(self.class_ids.values())
        self.property_ids: dict[str, str] = {}
        offset = 0
        while True:
            page = _ok(client.get("/api/properties", params={"limit": 500, "offset": offset}))
            for p in page["items"]:
                if p.get("domain_class_id") in in_taxonomy:
                    self.property_ids[p["identifier"]] = p["id"]
            offset += len(page["items"])
            if not page["items"] or offset >= page.get("total", 0):
                break
        self._attributes: dict[str, dict[str, str]] = {}

    def __call__(self, target: Mapping[str, str] | None) -> str | None:
        if not target:
            return None
        if "property" in target:
            return self.property_ids[target["property"]]
        class_id = self.class_ids[target["class"]]
        if "attribute" not in target:
            return class_id
        if class_id not in self._attributes:
            rows = _ok(self._client.get(f"/api/classes/{class_id}/attribute-definitions"))
            self._attributes[class_id] = {a["identifier"]: a["id"] for a in rows["items"]}
        return self._attributes[class_id][target["attribute"]]


def _stage_items(client: Any, items_file: Path, seed: int) -> dict[str, Any]:
    """
    Removes the known-good changes from the taxonomy (one applied proposal), then
    proposes every item, pending and review-only, in a seeded order.
    """
    spec = json.loads(items_file.read_text())
    taxonomies = _ok(client.get("/api/taxonomies"))["items"]
    taxonomy = next(t for t in taxonomies if t["identifier"] == spec["taxonomy"])
    targets = _Targets(client, taxonomy["id"])
    reverts = [r for item in spec["items"] for r in item.get("revert") or []]
    revert = _ok(
        client.post(
            "/api/proposals",
            json={
                "taxonomy_id": taxonomy["id"],
                "title": "Remove the landed changes the measurement proposes again (#2197)",
                "rationale": "Staging for a measurement; not a change to keep.",
                "source": "user",
                "review_only": True,
                "operations": [
                    item_operation(r, seq, targets(r.get("target")), targets.class_ids)
                    for seq, r in enumerate(reverts, start=1)
                ],
            },
        )
    )
    applied = _ok(
        client.post(
            f"/api/proposals/{revert['id']}/apply",
            json={"operation_ids": [o["id"] for o in revert["operations"]]},
        )
    )
    failed = [o["seq"] for o in applied["operations"] if o["status"] != "applied"]
    if failed:
        raise SystemExit(f"Reverting {revert['id']}: operations {failed} did not apply")
    # Targets changed: a removed relationship type or attribute is created again
    targets = _Targets(client, taxonomy["id"])
    ordered = order_items(spec["items"], seed)
    proposal = _ok(
        client.post(
            "/api/proposals",
            json={
                "taxonomy_id": taxonomy["id"],
                "title": ITEMS_TITLE,
                "rationale": ITEMS_RATIONALE,
                "source": "user",
                "review_only": True,
                "operations": [
                    {
                        **item_operation(
                            item["operation"],
                            seq,
                            targets(item["operation"].get("target")),
                            targets.class_ids,
                        ),
                        "rationale": item["rationale"],
                    }
                    for seq, item in enumerate(ordered, start=1)
                ],
            },
        )
    )
    labels, faults = item_labels(ordered)
    return {
        "revert_proposal_id": revert["id"],
        "proposal_id": proposal["id"],
        "taxonomy_id": taxonomy["id"],
        "labels": {str(s): label for s, label in labels.items()},
        "faults": {str(s): fault for s, fault in faults.items()},
        "kinds": {str(s): item["kind"] for s, item in enumerate(ordered, start=1)},
        "keys": {str(s): item["key"] for s, item in enumerate(ordered, start=1)},
        "seed": seed,
        "sample": sorted(labels),
    }


def _write_briefing(client: Any, stage: Mapping[str, Any], out: Path) -> int:
    """
    The briefing built the way the pipeline builds it for the sample (the
    pipeline builds its own when asked; this copy is for checking before a
    paid run), written to out; returns its length in characters.
    """
    repo = client.app.state.ontology_repo
    proposal = client.app.state.proposal_service.get(stage["proposal_id"])
    asked = [o for o in proposal.operations if o.seq in set(stage["sample"])]
    builder = BriefingBuilder(repo, lambda tid: taxonomy_predicate_catalog(repo, tid))
    text = builder.build(proposal, asked, get_default_config()["context_policy"]).text
    out.write_text(text)
    return len(text)


def cmd_stage_items(args: argparse.Namespace) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with _client() as client:
        stage = _stage_items(client, Path(args.items), args.seed)
        stage["advocate_ids"] = _seat_starter_advocates(client, stage["taxonomy_id"])
        chars = _write_briefing(client, stage, out / "briefing.md")
    (out / "stage.json").write_text(json.dumps(stage, indent=1))
    print(f"Proposal {stage['proposal_id']}: {len(stage['sample'])} operations")
    print(f"Briefing: {chars} characters, about {chars // 4} tokens, in {out / 'briefing.md'}")
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    if not args.spend:
        raise SystemExit("ask calls the LLM for every advocate: pass --spend")
    out = Path(args.out)
    stage = json.loads((out / "stage.json").read_text())
    name = f"run-{args.arm}" + (f"-{args.take}" if args.take > 1 else "")
    config = {**get_default_config(), "lookup_rounds": ARMS[args.arm]}
    if args.max_tokens:
        config["max_tokens"] = args.max_tokens
    if (out / f"{name}.json").exists():
        raise SystemExit(f"{out / name}.json exists: one file per take (--take)")
    with _client() as client:
        configuration = CONFIGURATION_PREFIX + args.arm
        client.app.state.config_registry.register(
            PipelineType.ADVOCATE_REVIEW,
            "default",
            configuration,
            config,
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
        "max_tokens": config["max_tokens"],
        "failed": failed_advocates(run.get("output_summary") or {}),
        **run_costs(run.get("llm_metadata") or {}),
        "opinions": mine,
    }
    (out / f"{name}.json").write_text(json.dumps(record, indent=1))
    print(
        f"{name}: run {run['id']} {record['status']}, {len(mine)} opinions,"
        f" {record['tokens_in']}+{record['tokens_out']} tokens, ${record['cost_usd']}"
    )
    for advocate in record["failed"]:
        print(f"  {advocate['name']} failed: {advocate['failure_reason']}")
    # A run where an advocate failed is kept for its cost, but scores a smaller panel
    return 1 if record["failed"] else 0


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
    if stage.get("faults"):
        faults = {int(s): fault for s, fault in stage["faults"].items()}
        groups = sorted({f for f in faults.values() if f != "none"})
        for stances, title in (
            (("oppose",), "oppose"),
            (("oppose", "concern"), "oppose or concern"),
        ):
            lines += [
                f"### Panel recall by fault, flagged = {title}",
                "",
                "| run | " + " | ".join(groups) + " |",
                "|---|" + "---|" * len(groups),
            ]
            for run in runs:
                by_fault = recall_by_fault(faults, run["opinions"], stances)
                cells = [f"{by_fault[g]['hits']}/{by_fault[g]['of']}" for g in groups]
                lines.append(f"| {run['arm']} {run['take']} | " + " | ".join(cells) + " |")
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


def _stage_command(args: argparse.Namespace) -> int:
    if args.items:
        args.seed = 2026 if args.seed is None else args.seed
        return cmd_stage_items(args)
    args.seed = 1785 if args.seed is None else args.seed
    return cmd_stage(args)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    stage = sub.add_parser(
        "stage",
        help="Copy a reviewed proposal as pending, or propose an items file's items; seat the panel",
    )
    source = stage.add_mutually_exclusive_group(required=True)
    source.add_argument("--proposal", help="The reviewed proposal's id")
    source.add_argument("--items", help="An items file of known-good and known-bad changes")
    stage.add_argument("--out", required=True, help="Where the stage and run files go")
    stage.add_argument(
        "--size", type=int, default=SAMPLE_SIZE, help="Operations to sample (not with --items)"
    )
    stage.add_argument("--seed", type=int, default=None, help="Default 1785, or 2026 with --items")
    stage.set_defaults(func=_stage_command)
    ask = sub.add_parser("ask", help="Ask the panel about the sample (calls the LLM)")
    ask.add_argument("--out", required=True)
    ask.add_argument("--arm", choices=sorted(ARMS), required=True)
    ask.add_argument("--take", type=int, default=1)
    ask.add_argument("--spend", action="store_true", help="Confirm the LLM calls")
    ask.add_argument(
        "--max-tokens",
        type=int,
        default=None,
        help="Each advocate's output limit, for this measurement only (default: the pipeline's)",
    )
    ask.set_defaults(func=cmd_ask)
    scored = sub.add_parser("score", help="Score the runs against the person's verdicts")
    scored.add_argument("--out", required=True)
    scored.set_defaults(func=cmd_score)
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
