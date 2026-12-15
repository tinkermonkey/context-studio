"""
The individual-extraction benchmark: hand-made extractions of prose documents
against a schema, and how a pipeline run compares. Each gold file names the taxonomy it
was made against; --taxonomy and --reference-source override that.

The gold extractions live in tests/integration/fixtures/pipelines/extraction_benchmark/
(see its README). This script works against a running Context Studio server:

    validate   Check every gold file against its source and the schema snapshot (no server).
    load       Put a gold extraction into the workspace as a dataset of the gold's taxonomy:
               the source document, then one proposal of individual and relationship
               creates, each with its passages, applied.
    check      Load a gold extraction for a person to check: one unapplied proposal of
               its individuals and relationships, in a new dataset gold-check-<document>,
               to review on its proposal page (gold mode). With --spurious, once that
               check is written back: what the recorded runs extract that matches
               nothing in gold, proposed in the same dataset to accept, alias or reject.
    write-gold Write the decisions taken on a gold check's proposal back to gold.json.
    score      Score a proposal an extraction run produced against the gold extraction.
    run        Extract a benchmark document with a pipeline configuration, in a fresh
               dataset, and score the proposal. This calls the configured LLM (it costs
               money) and needs --spend.

Usage (from local-server/, venv active; the server on http://127.0.0.1:8000):
    python scripts/extraction_benchmark.py validate
    python scripts/extraction_benchmark.py load [--document ID] [--replace]
    python scripts/extraction_benchmark.py check --document ID [--spurious [--min-runs N]]
    python scripts/extraction_benchmark.py write-gold --document ID --proposal PROPOSAL_ID
    python scripts/extraction_benchmark.py score --document ID --proposal PROPOSAL_ID
    python scripts/extraction_benchmark.py run --document ID [--configuration REF] --spend
"""

import argparse
import copy
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TypeGuard

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.benchmark_spurious import (
    Candidate,
    RecordedRun,
    recorded_runs,
    spurious_candidates,
)
from tests.integration.pipelines._harness.benchmark import (
    BENCHMARK_DIR,
    HOLDOUT_DOCUMENTS,
    BenchmarkScore,
    Gold,
    Passage,
    Predicted,
    PredictedRelationship,
    SCHEMA_CHANGE_KEY,
    SchemaSnapshot,
    benchmark_documents,
    load_gold,
    load_schema_bundle,
    name_key,
    score,
    validate_gold,
)

DEFAULT_BASE_URL = "http://127.0.0.1:8000"
REPORTS_DIR = Path(__file__).resolve().parents[1] / "experiments" / "reports"
FINISHED = {"completed", "failed", "cancelled"}
POLL_SECONDS = 5
# Operations sent per proposal; a gold extraction is split so each proposal validates quickly.
LIST_LIMIT = 5000


class ApiError(RuntimeError):
    """The server refused a request."""


class Api:
    """A minimal JSON client for the Context Studio API."""

    def __init__(self, base_url: str) -> None:
        self._base = base_url.rstrip("/")

    def get(self, path: str, **query: Any) -> Any:
        params = {k: v for k, v in query.items() if v is not None}
        url = f"{self._base}{path}" + (f"?{urllib.parse.urlencode(params)}" if params else "")
        return self._send(urllib.request.Request(url))

    def post(self, path: str, body: Any, **query: Any) -> Any:
        url = f"{self._base}{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        return self._send(request)

    def delete(self, path: str) -> Any:
        return self._send(urllib.request.Request(f"{self._base}{path}", method="DELETE"))

    def upload(self, path: str, fields: dict[str, str], file_name: str, data: bytes) -> Any:
        """A multipart/form-data upload of one file with text fields."""
        boundary = uuid.uuid4().hex
        parts = []
        for name, value in fields.items():
            parts.append(
                (
                    f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"'
                    f"\r\n\r\n{value}\r\n"
                ).encode()
            )
        parts.append(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                f'filename="{file_name}"\r\nContent-Type: text/markdown\r\n\r\n'
            ).encode()
            + data
            + b"\r\n"
        )
        parts.append(f"--{boundary}--\r\n".encode())
        request = urllib.request.Request(
            f"{self._base}{path}",
            data=b"".join(parts),
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        return self._send(request)

    @staticmethod
    def _send(request: urllib.request.Request) -> Any:
        try:
            with urllib.request.urlopen(request, timeout=600) as response:
                body = response.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise ApiError(
                f"{request.get_method()} {request.full_url}: {exc.code} {detail}"
            ) from exc
        except urllib.error.URLError as exc:
            raise ApiError(f"Cannot reach {request.full_url}: {exc.reason}") from exc
        return json.loads(body) if body else None


def _items(payload: Any) -> list[dict[str, Any]]:
    return payload["items"] if isinstance(payload, dict) else payload


def class_reference(cls: dict[str, Any], source: str | None) -> str:
    """The reference gold names a class by: the one from `source`, else its first."""
    references = cls.get("external_references") or []
    named = [r for r in references if r.get("source") == source]
    return (named or references)[0]["identifier"] if references else cls["identifier"]


class Schema:
    """The workspace's taxonomy: ids for the classes and relationship types gold uses."""

    def __init__(self, api: Api, identifier: str, reference_source: str | None = None) -> None:
        self.reference_source = reference_source
        taxonomy = next(
            (t for t in _items(api.get("/api/taxonomies")) if t["identifier"] == identifier), None
        )
        if taxonomy is None:
            raise ApiError(f"The workspace has no taxonomy {identifier!r}")
        self.taxonomy_id: str = taxonomy["id"]
        self.spec_version = (taxonomy.get("source_revision") or {}).get("spec_version")
        classes = api.get(f"/api/taxonomies/{self.taxonomy_id}/classes")
        self.class_id = {self._ref(c): c["id"] for c in classes}
        self.class_ref = {c["id"]: self._ref(c) for c in classes}
        predicates = {
            p["id"]: p["identifier"]
            for p in api.get(f"/api/taxonomies/{self.taxonomy_id}/predicates")
        }
        self.property_id: dict[tuple[str, str, str], str] = {}
        self.property_triple: dict[str, tuple[str, str, str]] = {}
        for prop in _items(api.get("/api/properties", limit=LIST_LIMIT)):
            domain, range_ = prop.get("domain_class_id"), prop.get("range_class_id")
            if domain in self.class_ref and range_ in self.class_ref:
                predicate = predicates.get(prop.get("predicate_id")) or prop["canonical_predicate"]
                triple = (self.class_ref[domain], predicate, self.class_ref[range_])
                self.property_id[triple] = prop["id"]
                self.property_triple[prop["id"]] = triple

    def _ref(self, cls: dict[str, Any]) -> str:
        return class_reference(cls, self.reference_source)


def _documents(selected: list[str] | None) -> list[str]:
    available = benchmark_documents()
    unknown = [d for d in selected or [] if d not in available]
    if unknown:
        raise SystemExit(f"No benchmark document {unknown}; there are: {', '.join(available)}")
    return selected or available


def _gold_json(document_id: str) -> dict[str, Any]:
    return json.loads((BENCHMARK_DIR / document_id / "gold.json").read_text(encoding="utf-8"))


def _gold_taxonomy(taxonomy: str | None, reference_source: str | None) -> tuple[str, str | None]:
    """The taxonomy and reference source to use: as given, else the ones the gold files name."""
    named = {
        (g["taxonomy"]["identifier"], g["taxonomy"].get("reference_source"))
        for g in (_gold_json(d) for d in benchmark_documents())
    }
    if len(named) != 1:
        raise SystemExit(f"The gold files name different taxonomies: {sorted(named, key=str)}")
    ((gold_taxonomy, gold_source),) = named
    return taxonomy or gold_taxonomy, reference_source or gold_source


# ---------------------------------------------------------------- validate


def cmd_validate(args: argparse.Namespace) -> int:
    failed = False
    for document_id in _documents(args.document):
        problems = validate_gold(document_id)
        gold = load_gold(document_id)
        core = sum(1 for g in gold.individuals if g.tier == "core")
        print(
            f"{document_id}: {len(gold.individuals)} individuals ({core} core), "
            f"{len(gold.relationships)} relationships, {len(problems)} problems"
        )
        for problem in problems:
            print(f"  ! {problem}")
        failed = failed or bool(problems)
    return 1 if failed else 0


# ---------------------------------------------------------------- load


def _dataset(api: Api, taxonomy_id: str, identifier: str) -> dict[str, Any] | None:
    datasets = api.get("/api/datasets", taxonomy_id=taxonomy_id)
    return next((d for d in datasets if d["identifier"] == identifier), None)


def _add_source(
    api: Api, schema: Schema, dataset: str, document_id: str, title: str
) -> dict[str, Any]:
    data = (BENCHMARK_DIR / document_id / "source.md").read_bytes()
    source = api.upload(
        "/api/sources",
        {"taxonomy_id": schema.taxonomy_id, "dataset": dataset, "title": title},
        f"{document_id}.md",
        data,
    )
    if source["status"] != "ready":
        raise ApiError(
            f"The source was not read: {source.get('failure')} {source.get('failure_detail')}"
        )
    text = api.get(f"/api/sources/{source['id']}/text")
    stored = text["text"] if isinstance(text, dict) else text
    expected = data.decode("utf-8")
    if stored != expected:
        raise ApiError(
            "The stored source text differs from source.md, so the gold offsets would not line up"
        )
    return source


def _evidence(passages: list[dict[str, Any]], source_id: str) -> list[dict[str, Any]]:
    return [
        {
            "source_id": source_id,
            "page": None,
            "start": p["start"],
            "end": p["end"],
            "quote": p["quote"],
        }
        for p in passages
    ]


def _operations(gold: dict[str, Any], schema: Schema, source_id: str) -> list[dict[str, Any]]:
    """A gold extraction as proposal operations: individual creates, then relationship creates."""
    operations: list[dict[str, Any]] = []
    class_of = {}
    for item in gold["individuals"]:
        class_of[item["key"]] = item["class"]
        fields: dict[str, Any] = {
            "title": item["title"],
            "class_ids": [schema.class_id[item["class"]]],
            "description": item["description"],
        }
        if item.get("data"):
            fields["data_properties"] = item["data"]
        operations.append(
            {
                "seq": len(operations) + 1,
                "op": "create",
                "kind": "individual",
                "ref": item["key"],
                "fields": fields,
                "notes": f"benchmark tier: {item['tier']}",
                "evidence": _evidence(item["evidence"], source_id),
                "probability": 1.0,
            }
        )
    for rel in gold["relationships"]:
        triple = (class_of[rel["source"]], rel["predicate"], class_of[rel["target"]])
        operations.append(
            {
                "seq": len(operations) + 1,
                "op": "create",
                "kind": "relationship",
                "fields": {
                    "source_id": f"${rel['source']}",
                    "target_id": f"${rel['target']}",
                    "property_definition_id": schema.property_id[triple],
                },
                "evidence": _evidence(rel["evidence"], source_id),
                "probability": 1.0,
            }
        )
    return operations


def load_document(api: Api, schema: Schema, document_id: str, replace: bool) -> None:
    gold = _gold_json(document_id)
    document = gold["document"]
    identifier, title = document["dataset"]["identifier"], document["dataset"]["title"]
    gold_version = gold["taxonomy"].get("spec_version")
    if gold_version != schema.spec_version:
        print(
            f"  note: gold was made against spec {gold_version}; "
            f"the workspace has {schema.spec_version}"
        )
    missing = sorted({i["class"] for i in gold["individuals"]} - set(schema.class_id))
    if missing:
        raise ApiError(f"The workspace schema lacks classes gold uses: {missing}")

    existing = _dataset(api, schema.taxonomy_id, identifier)
    if existing is not None:
        if existing["individual_count"] and not replace:
            print(
                f"{document_id}: dataset {identifier!r} already holds "
                f"{existing['individual_count']} "
                "individuals; pass --replace to load it again"
            )
            return
        if existing["individual_count"]:
            raise ApiError(
                f"Dataset {identifier!r} holds individuals. Revert the proposal that loaded it "
                "(Revert on its page, or POST /api/proposals/<id>/reversal and apply that), then"
                " run load again"
            )
    else:
        existing = api.post(
            "/api/datasets",
            {"taxonomy_id": schema.taxonomy_id, "identifier": identifier, "title": title},
        )
    source = _add_source(api, schema, identifier, document_id, document["title"])
    proposal_body = {
        "taxonomy_id": schema.taxonomy_id,
        "title": f"Benchmark extraction: {document['title']}",
        "rationale": (
            f"Hand-made extraction of {document['source_url']} ({document['license']}), the "
            "baseline individual-extraction pipelines are scored against. Loaded by "
            "scripts/extraction_benchmark.py from "
            f"tests/integration/fixtures/pipelines/extraction_benchmark/{document_id}/gold.json."
        ),
        "source": "user",
        "source_detail": f"extraction-benchmark:{document_id}",
        "dataset_id": existing["id"],
        "operations": _operations(gold, schema, source["id"]),
    }
    api.post("/api/proposals", proposal_body, dry_run="true")
    proposal = api.post("/api/proposals", proposal_body)
    pending = [o["id"] for o in proposal["operations"] if o["status"] == "pending"]
    if pending:
        proposal = api.post(f"/api/proposals/{proposal['id']}/apply", {"operation_ids": pending})
    failed = [o for o in proposal["operations"] if o["status"] not in ("applied", "auto_applied")]
    after = _dataset(api, schema.taxonomy_id, identifier) or {}
    print(
        f"{document_id}: dataset {identifier!r} now holds "
        f"{after.get('individual_count')} individuals "
        f"and {after.get('relationship_count')} relationships (proposal {proposal['id']}, "
        f"source {source['id']})"
    )
    for operation in failed:
        print(f"  ! op {operation['seq']} {operation['status']}: {operation.get('reason')}")
    if failed:
        raise ApiError(f"{len(failed)} operations did not apply")


def cmd_load(args: argparse.Namespace) -> int:
    api = Api(args.base_url)
    schema = Schema(api, args.taxonomy, args.reference_source)
    for document_id in _documents(args.document):
        problems = validate_gold(document_id)
        if problems:
            raise SystemExit(f"{document_id}: gold file has problems; run validate")
        load_document(api, schema, document_id, args.replace)
    return 0


# ---------------------------------------------------------------- check / write-gold

# The implementation a gold check's proposal names in its origin, and the client_metadata
# key that holds what write-gold needs to map its decisions back to the gold file
GOLD_CHECK_IMPLEMENTATION = "gold_check"
GOLD_CHECK_KEY = "gold_check"
# How a gold file is formatted: one-space indent, non-ASCII kept, no final newline
GOLD_INDENT = 1
# The tier of an element a reviewer added without giving one
ADDED_TIER = "supporting"
# check --spurious: the fewest recorded runs that must have proposed a spurious item for it
# to be proposed (#1982's done-when covers the ones 2+ runs agree on), and the near matches
# each is offered: at most this many, each at least this similar (shared words of the
# names, or shared share of a passage)
SPURIOUS_MIN_RUNS = 2
MAX_ALTERNATIVES = 3
MIN_ALTERNATIVE_SIMILARITY = 0.5
# What a rejection's reason code says in `excluded`, when the reviewer left no note
REASON_LABELS = {
    "not_in_text": "Not in the text.",
    "too_generic": "Too generic to be an element.",
    "mentioned_only": "Only mentioned in passing.",
    "out_of_scope": "Out of the document's scope.",
    "duplicate": "A duplicate of another element.",
    "other": "Rejected in review.",
}


def gold_text(gold: dict[str, Any]) -> str:
    """A gold file's text, formatted as the files are."""
    return json.dumps(gold, indent=GOLD_INDENT, ensure_ascii=False)


def gold_digest(document_id: str) -> str:
    """A short hash of a document's gold file: the version a gold check reviews."""
    return hashlib.sha256((BENCHMARK_DIR / document_id / "gold.json").read_bytes()).hexdigest()[:12]


def split_of(document_id: str) -> str:
    """Whether a document is in the dev set or the holdout."""
    return "holdout" if document_id in HOLDOUT_DOCUMENTS else "dev"


def check_operations(
    gold: dict[str, Any],
    class_id: dict[str, str],
    property_id: dict[tuple[str, str, str], str],
    source_id: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    A gold extraction as the operations of a proposal to review, and what
    write-gold needs to map the decisions on them back: each individual create
    is named (ref) by its gold key, and each relationship create's seq names
    its gold relationship.

    Returns:
        The operations, and {elements: {ref: {key, tier, acceptable_classes,
        aliases}}, relationships: {seq: {source, predicate, target, tier}}}
    """
    operations: list[dict[str, Any]] = []
    elements: dict[str, Any] = {}
    relationships: dict[str, Any] = {}
    class_of: dict[str, str] = {}
    for item in gold["individuals"]:
        class_of[item["key"]] = item["class"]
        elements[item["key"]] = {
            "key": item["key"],
            "tier": item["tier"],
            "acceptable_classes": list(item.get("acceptable_classes", ())),
            "aliases": list(item.get("aliases", ())),
        }
        operations.append(
            {
                "seq": len(operations) + 1,
                "op": "create",
                "kind": "individual",
                "ref": item["key"],
                "fields": {"title": item["title"], "class_ids": [class_id[item["class"]]]},
                "notes": f"benchmark tier: {item['tier']}",
                "evidence": _evidence(item["evidence"], source_id),
            }
        )
    for rel in gold["relationships"]:
        triple = (class_of[rel["source"]], rel["predicate"], class_of[rel["target"]])
        seq = len(operations) + 1
        relationships[str(seq)] = {
            "source": rel["source"],
            "predicate": rel["predicate"],
            "target": rel["target"],
            "tier": rel.get("tier", "core"),
        }
        operations.append(
            {
                "seq": seq,
                "op": "create",
                "kind": "relationship",
                "fields": {
                    "source_id": f"${rel['source']}",
                    "target_id": f"${rel['target']}",
                    "property_definition_id": property_id[triple],
                },
                "evidence": _evidence(rel["evidence"], source_id),
            }
        )
    return operations, {"elements": elements, "relationships": relationships}


# Who decides on behalf of nobody: a policy, a bundle import, or decisions backfilled
# from before they were recorded. Only a person's decision is a verdict on gold.
NOT_A_REVIEWER = frozenset({"policy", "bundle", "unknown"})


@dataclass
class GoldRewrite:
    """
    A gold file with a gold check's review written back.

    Attributes:
        gold: The rewritten gold file
        notes: What the rewrite did that the reviewer should know (data dropped
            by a class edit, a second class not written, an addition already
            in the file)
        origins: Gold individual key or relationship label ("source predicate
            target") -> the operation whose decision changed it ("seq N 'title'"),
            to name what to reject when the result does not validate
    """

    gold: dict[str, Any]
    notes: list[str] = field(default_factory=list)
    origins: dict[str, str] = field(default_factory=dict)


def _accepted_as_existing(operation: dict[str, Any], candidate: dict[str, Any]) -> bool:
    """
    An applied candidate the reviewer accepted as an individual already in the
    dataset: one of its near matches, or one found since it was proposed (#2135).
    """
    entity_id = operation.get("result_entity_id")
    return bool(entity_id) and (
        bool(operation.get("matched")) or entity_id in (candidate.get("alternatives") or {})
    )


def _by_reviewer(decision: dict[str, Any] | None) -> TypeGuard[dict[str, Any]]:
    return decision is not None and decision.get("decided_by") not in NOT_A_REVIEWER


def _checked(decision: dict[str, Any], proposal_id: str) -> dict[str, str]:
    """Who checked an element and when, and in which gold check's proposal."""
    return {"by": decision["decided_by"], "at": decision["decided_at"], "proposal": proposal_id}


def _slug(title: str, taken: set[str]) -> str:
    """A key for a new gold individual: its title as a slug, unique among the file's keys."""
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "element"
    key, n = base, 2
    while key in taken:
        key, n = f"{base}-{n}", n + 1
    return key


def _excluded_reason(operation: dict[str, Any], decision: dict[str, Any]) -> str:
    note = decision.get("reason") or operation.get("reason")
    if note:
        return str(note)
    code = decision.get("reason_code") or operation.get("reason_code")
    return REASON_LABELS.get(str(code), REASON_LABELS["other"])


def _extend(item: dict[str, Any], name: str, values: list[str], leave_out: set[str]) -> None:
    """Append values to a list field of a gold individual, once each; only if any are new."""
    current = list(item.get(name, ()))
    new = [v for v in dict.fromkeys(values) if v not in current and v not in leave_out]
    if new:
        item[name] = current + new


def _origin(operation: dict[str, Any]) -> str:
    title = (operation.get("applied_fields") or operation.get("fields") or {}).get("title")
    return f"seq {operation['seq']}" + (f" {title!r}" if title else "")


def _classes(
    fields: dict[str, Any], class_ref: dict[str, str], operation: dict[str, Any], notes: list[str]
) -> list[str]:
    """The class refs of an edit or addition; a second class is noted, never written."""
    classes = [class_ref[c] for c in fields.get("class_ids") or () if c in class_ref]
    if len(classes) > 1:
        notes.append(
            f"{_origin(operation)}: has {len(classes)} classes; only the first, {classes[0]}, "
            "is written (gold gives each element one class)"
        )
    return classes


def _schema_change(decision: dict[str, Any]) -> dict[str, str] | None:
    """
    A decision's finding that the schema needs to change (#2131), as gold keeps
    it: what needs to change, its claim and the intended class. None when the
    review found none.
    """
    link = (decision.get("annotations") or {}).get(SCHEMA_CHANGE_KEY)
    if not isinstance(link, dict) or not link.get("text"):
        return None
    return {k: str(link[k]) for k in ("text", "claim_key", "intended_class") if link.get(k)}


def _mark_schema_change(item: dict[str, Any], decision: dict[str, Any]) -> None:
    """
    Record a decision's schema change on a gold item. One an earlier review
    wrote stays: a finding is withdrawn by judging its claim, not by a review
    that doesn't repeat it.
    """
    change = _schema_change(decision)
    if change:
        item[SCHEMA_CHANGE_KEY] = change


def _apply_verdict(
    item: dict[str, Any],
    operation: dict[str, Any],
    decision: dict[str, Any],
    class_ref: dict[str, str],
    class_attributes: Mapping[str, Collection[str]] | None,
    proposal_id: str,
    notes: list[str],
) -> None:
    """What an applied decision writes to its gold individual."""
    annotations = decision.get("annotations") or {}
    defensible = [class_ref[c] for c in annotations.get("also_defensible") or () if c in class_ref]
    if decision["decision"] == "applied_with_edits":
        applied = decision.get("applied_fields") or {}
        classes = _classes(applied, class_ref, operation, notes)
        if classes and classes[0] != item["class"]:
            item["class"] = classes[0]
            if classes[0] in item.get("acceptable_classes", ()):
                item["acceptable_classes"] = [
                    c for c in item["acceptable_classes"] if c != classes[0]
                ]
            _drop_undefined_data(item, class_attributes, operation, notes)
        title = applied.get("title")
        if isinstance(title, str) and title and title != item["title"]:
            old = item["title"]
            item["title"] = title
            if title in item.get("aliases", ()):
                item["aliases"] = [a for a in item["aliases"] if a != title]
            _extend(item, "aliases", [old], set())
    # The old class (an edit's) goes to acceptable_classes only when marked defensible.
    _extend(item, "acceptable_classes", defensible, {item["class"]})
    if annotations.get("tier"):
        item["tier"] = annotations["tier"]
    _mark_schema_change(item, decision)
    item["checked"] = _checked(decision, proposal_id)


def _drop_undefined_data(
    item: dict[str, Any],
    class_attributes: Mapping[str, Collection[str]] | None,
    operation: dict[str, Any],
    notes: list[str],
) -> None:
    """Drop the attribute values a new class does not define, noting each."""
    if class_attributes is None or not item.get("data"):
        return
    defined = class_attributes.get(item["class"], ())
    dropped = [name for name in item["data"] if name not in defined]
    for name in dropped:
        notes.append(
            f"{_origin(operation)}: dropped data {name}={item['data'][name]!r}; "
            f"{item['class']} has no attribute {name}"
        )
    if dropped:
        item["data"] = {k: v for k, v in item["data"].items() if k not in dropped}
        if not item["data"]:
            del item["data"]


def _added_individual(
    operation: dict[str, Any],
    decision: dict[str, Any],
    class_ref: dict[str, str],
    taken: set[str],
    proposal_id: str,
    notes: list[str],
) -> dict[str, Any]:
    """A gold individual for an element a reviewer added from the text."""
    fields = operation.get("applied_fields") or operation["fields"]
    title = fields["title"]
    classes = _classes(fields, class_ref, operation, notes)
    if not classes:
        raise ValueError(f"{_origin(operation)}: its class is not in the schema")
    annotations = decision.get("annotations") or {}
    item: dict[str, Any] = {
        "key": _slug(title, taken),
        "title": title,
        "class": classes[0],
        "tier": annotations.get("tier") or ADDED_TIER,
        "description": "",
    }
    defensible = [class_ref[c] for c in annotations.get("also_defensible") or () if c in class_ref]
    _extend(item, "acceptable_classes", defensible, {item["class"]})
    item["evidence"] = [
        {"quote": e["quote"], "start": e["start"], "end": e["end"]}
        for e in operation.get("evidence", ())
        if isinstance(e.get("start"), int) and isinstance(e.get("end"), int)
    ]
    _mark_schema_change(item, decision)
    item["checked"] = _checked(decision, proposal_id)
    return item


def _already_there(added: dict[str, Any], individuals: list[dict[str, Any]]) -> bool:
    """An added element a previous write-gold wrote: same name, same first passage."""
    first = (added["evidence"] or [{}])[0]
    for item in individuals:
        evidence = (item.get("evidence") or [{}])[0]
        if name_key(item["title"]) == name_key(added["title"]) and (
            evidence.get("start"),
            evidence.get("end"),
        ) == (first.get("start"), first.get("end")):
            return True
    return False


# A relationship create's ends.
_ENDS = ("source_id", "target_id")


def _final_title(operation: dict[str, Any]) -> str:
    """An individual create's title as it was applied (a corrected one included)."""
    fields = {**operation["fields"], **(operation.get("applied_fields") or {})}
    return str(fields.get("title", ""))


def _split_leaves(
    original: dict[str, Any],
    operations: list[dict[str, Any]],
    by_operation: Mapping[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    The parts a split of `original` ends in, in seq order: its parts a reviewer
    applied, and for a part split again, that split's parts in turn.
    """
    leaves = []
    for part in sorted(operations, key=lambda o: o["seq"]):
        if part.get("split_from") != original["id"] or part["kind"] != "individual":
            continue
        if part["status"] == "rejected" and part.get("reason_code") == "split":
            leaves += _split_leaves(part, operations, by_operation)
        elif part["status"] == "applied" and _by_reviewer(by_operation.get(part["id"])):
            leaves.append(part)
    return leaves


def _part_keeping(item: dict[str, Any], leaves: list[dict[str, Any]]) -> dict[str, Any] | None:
    """
    The part of a split that keeps its gold individual's title, else one that
    keeps an alias (#2139); None if no part does.
    """
    for names in ([item["title"]], item.get("aliases", ())):
        keys = {name_key(n) for n in names}
        for part in leaves:
            if name_key(_final_title(part)) in keys:
                return part
    return None


def _relationship_copies(
    relationship: dict[str, Any], operations: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    The copies a split carried `relationship` over in, and their copies in
    turn when a part was split again: the ones that weren't carried on.
    """
    copies = []
    for copy_ in operations:
        if copy_.get("split_from") != relationship["id"] or copy_["kind"] != "relationship":
            continue
        if copy_["status"] == "rejected" and copy_.get("reason_code") == "split":
            copies += _relationship_copies(copy_, operations)
        else:
            copies.append(copy_)
    return copies


def rewrite_gold(
    gold: dict[str, Any],
    proposal: dict[str, Any],
    decisions: list[dict[str, Any]],
    class_ref: dict[str, str],
    class_attributes: Mapping[str, Collection[str]] | None = None,
    property_predicate: Mapping[str, str] | None = None,
    gold_keys: Mapping[str, str] | None = None,
) -> GoldRewrite:
    """
    A gold file with a gold check's review written back; the input is left as it is.

    Only a person's standing decision is a verdict: an operation closed without
    one (a revert rejects what was undecided) or by a policy changes nothing.

    Individuals: applied as proposed is marked checked (by, at, proposal);
    applied with a class edit takes the new class, the old one going to
    acceptable_classes only if the decision marks it also defensible, and the
    `data` values the new class does not define are dropped (noted); a title
    edit replaces the title, the old one becoming an alias; a tier annotation
    sets the tier, also defensible classes join acceptable_classes. Rejected
    ones move to `excluded` with the note (else the reason code's label), with
    every relationship touching them. A split one whose part keeps its title,
    else an alias (#2139; through a part split again too), stays, as that
    part: it takes the part's verdict as an accept with the part's fields
    (its class and title), drops the aliases other parts take as titles, and
    the other parts are added as the reviewer added them; nothing is
    excluded. Its relationships take the verdict on their copy carried to
    that part; one carried only to other parts is removed (noted). A decision that found the schema needs
    to change (#2131) writes `schema_change` ({text, claim_key, intended_class})
    on the individual, relationship or excluded entry it decided. Ones the reviewer added become new
    individuals (tier from the annotation, else "supporting"). Relationships:
    applied are marked checked (and take a tier annotation), rejected removed;
    applied with an edited type or ends replace the gold relationship with the
    edited one (its evidence kept), marked checked, when each edited end is an
    individual of the gold check and the type's predicate is known (else it is
    left as it is, noted).
    Spurious candidates (check --spurious): accepted as proposed or edited, a
    new individual as one the reviewer added; split with a part keeping its
    title, not excluded (its parts are added); accepted as an existing
    individual, its title becomes an alias of that individual's gold key,
    whether it was one of the near matches it was offered or one found since
    (#2135: a gold individual, or one another decision of this review made,
    whatever order the operations are in); rejected, it goes to `excluded`
    with the note (else the reason code's label). A gold element accepted as
    another gold individual merges into it: its title and aliases become that
    individual's aliases, and its relationships move to it.
    Pending and failed operations change nothing, so a proposal nobody reviewed
    gives the gold back unchanged; and writing the same review again changes
    nothing more.

    Args:
        gold: The gold file, as parsed
        proposal: The gold check's proposal, as GET /api/proposals/{id} returns it
        decisions: Its standing decisions, as GET /api/taxonomies/{id}/gold lists them
        class_ref: Class id -> the class's reference in gold ("product.feature")
        class_attributes: Class reference -> the attributes it defines; without
            it a class edit keeps every `data` value
        property_predicate: Relationship type id -> its predicate in gold
            ("realizes"); without it an edited relationship is left as it is
        gold_keys: Entity id -> gold key, for the gold check dataset's
            individuals under a gold name; with the candidates' near matches
            and what this review made, how an accepted-as-existing create finds
            its gold individual
    """
    result = copy.deepcopy(gold)
    rewrite = GoldRewrite(result)
    notes, origins = rewrite.notes, rewrite.origins
    proposal_id = proposal["id"]
    meta = (proposal.get("client_metadata") or {}).get(GOLD_CHECK_KEY) or {}
    elements, gold_relationships = meta.get("elements", {}), meta.get("relationships", {})
    candidates = meta.get("candidates", {})
    by_operation = {d["operation_id"]: d for d in decisions if not d.get("superseded_at")}
    items = {item["key"]: item for item in result["individuals"]}
    taken = set(items)
    removed: set[str] = set()
    removed_relationships: set[tuple[str, str, str]] = set()
    checked_relationships: dict[tuple[str, str, str], tuple[dict[str, Any], str]] = {}
    excluded_labels = {str(e.get("label")) for e in result.get("excluded", ())}
    added: list[dict[str, Any]] = []
    # Entity id -> its gold key: for the ends of edited relationships, and the
    # individual a create was accepted as. Gold elements that made an entity
    # and the candidates' near matches are known before the walk, so the order
    # of the operations doesn't matter; individuals this review adds join as
    # they are written, and a match to one waits for the walk to end.
    key_of: dict[str, str] = dict(gold_keys or {})
    for candidate in candidates.values():
        key_of.update(candidate.get("alternatives") or {})
    for operation in proposal["operations"]:
        element = elements.get(operation.get("ref"))
        if (
            element is not None
            and operation["kind"] == "individual"
            and operation["status"] == "applied"
            and not operation.get("matched")
            and operation.get("result_entity_id")
        ):
            key_of[operation["result_entity_id"]] = element["key"]
    # (operation, its decision, title, its own gold key or None) accepted as an
    # individual not known yet
    waiting: list[tuple[dict[str, Any], dict[str, Any], str, str | None]] = []
    # Gold key of an element accepted as another gold individual -> that individual's key
    merged: dict[str, str] = {}

    def moved(key: str) -> str:
        """Where a gold key went: the individual a merged element became, else itself."""
        while key in merged:
            key = merged[key]
        return key

    def alias(
        operation: dict[str, Any],
        decision: dict[str, Any],
        title: str,
        own: str | None,
        key: str,
    ) -> bool:
        """
        Write a create accepted as gold individual `key`, followed through the
        merges already written so the order of the operations doesn't matter:
        the candidate's title becomes its alias, or the element `own` merges
        into it. Classes the decision notes as also defensible join the
        individual's acceptable_classes, and a name that becomes an alias is no
        longer excluded (it is that individual, #2155): an excluded label reads
        " / " as several names, so only that part of it goes. A tier noted on
        the decision is not written (the individual keeps its own) but said in
        a note. False when `key` is the element itself (nothing to merge).
        """
        key = moved(key)
        if key == own:
            return False
        matched = items.get(key) or next((i for i in added if i["key"] == key), None)
        if matched is None or matched["key"] in removed:
            notes.append(
                f"{_origin(operation)}: was accepted as gold individual {key!r}, "
                "which is no longer in the file; not written"
            )
            return True
        names = [title]
        if own is not None:
            item = items[own]
            names = [item["title"], *item.get("aliases", ())]
            removed.add(own)
            merged[own] = key
        origins[key] = _origin(operation)
        known = {name_key(n) for n in (matched["title"], *matched.get("aliases", ()))}
        _extend(matched, "aliases", [n for n in names if name_key(n) not in known], set())
        annotations = decision.get("annotations") or {}
        defensible = [
            class_ref[c] for c in annotations.get("also_defensible") or () if c in class_ref
        ]
        _extend(matched, "acceptable_classes", defensible, {matched["class"]})
        named = {name_key(n) for n in names}
        unexcluded: list[str] = []
        still_excluded: list[dict[str, Any]] = []
        for entry in result.get("excluded", ()):
            parts = str(entry["label"]).split(" / ")
            rest = [p for p in parts if name_key(p) not in named]
            if len(rest) == len(parts):
                still_excluded.append(entry)
                continue
            unexcluded += [p for p in parts if name_key(p) in named]
            excluded_labels.discard(entry["label"])
            if rest:
                still_excluded.append({**entry, "label": " / ".join(rest)})
                excluded_labels.add(" / ".join(rest))
        if unexcluded:
            result["excluded"] = still_excluded
            notes.append(
                f"{_origin(operation)}: {unexcluded} no longer excluded:"
                f" now an alias of {matched['key']!r}"
            )
        if annotations.get("tier") and annotations["tier"] != matched["tier"]:
            notes.append(
                f"{_origin(operation)}: tier {annotations['tier']!r} noted on a name folded into "
                f"{matched['key']!r} is not written; it stays {matched['tier']!r}"
            )
        return True

    edited: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = []
    # Split parts written as the gold individual they keep the title of (#2139),
    # and the relationship copies that carry a gold relationship's verdict.
    kept_parts: set[str] = set()
    kept_refs: dict[str, str] = {}
    copy_of: dict[str, str] = {}

    def _keep_as_part(
        item: dict[str, Any],
        original: dict[str, Any],
        part: dict[str, Any],
        leaves: list[dict[str, Any]],
    ) -> None:
        """
        Write a split element as the part that keeps its title: the part's
        verdict, the relationships carried to it, and none of the names its
        other parts take.
        """
        kept_parts.add(part["id"])
        if part.get("result_entity_id"):
            key_of[part["result_entity_id"]] = item["key"]
        if part.get("ref"):
            kept_refs[f"${part['ref']}"] = item["key"]
        _apply_verdict(
            item,
            part,
            {
                **by_operation[part["id"]],
                "decision": "applied_with_edits",
                "applied_fields": {**part["fields"], **(part.get("applied_fields") or {})},
            },
            class_ref,
            class_attributes,
            proposal_id,
            notes,
        )
        others = {name_key(_final_title(p)) for p in leaves if p is not part}
        taken_names = [a for a in item.get("aliases", ()) if name_key(a) in others]
        if taken_names:
            item["aliases"] = [a for a in item["aliases"] if a not in taken_names]
            if not item["aliases"]:
                del item["aliases"]
            notes.append(
                f"{_origin(original)}: aliases {taken_names} of {item['key']!r} are now the"
                " titles of other parts of its split; dropped from it"
            )
        named = f"${original['ref']}"
        here = f"${part['ref']}"
        for relationship in proposal["operations"]:
            rel = gold_relationships.get(str(relationship["seq"]))
            if (
                rel is None
                or relationship.get("reason_code") != "split"
                or named not in (relationship["fields"].get(end) for end in _ENDS)
            ):
                continue
            copies = [
                c
                for c in _relationship_copies(relationship, proposal["operations"])
                if here in (c["fields"].get(end) for end in _ENDS)
            ]
            if copies:
                copy_of[copies[0]["id"]] = str(relationship["seq"])
                continue
            triple = (rel["source"], rel["predicate"], rel["target"])
            removed_relationships.add(triple)
            notes.append(
                f"seq {relationship['seq']} ({' '.join(triple)}) was carried only to other"
                f" parts of {item['key']!r}'s split; removed, add it to them by hand"
            )

    for operation in sorted(proposal["operations"], key=lambda o: o["seq"]):
        decision = by_operation.get(operation["id"])
        if operation["op"] != "create" or not _by_reviewer(decision):
            continue
        status = operation["status"]
        if operation["kind"] == "individual":
            if operation["id"] in kept_parts:
                continue
            if operation.get("added_by_reviewer"):
                if status == "applied":
                    new_item = _added_individual(
                        operation, decision, class_ref, taken, proposal_id, notes
                    )
                    if _already_there(new_item, result["individuals"] + added):
                        continue
                    taken.add(new_item["key"])
                    origins[new_item["key"]] = _origin(operation)
                    added.append(new_item)
                    if operation.get("result_entity_id"):
                        key_of[operation["result_entity_id"]] = new_item["key"]
                continue
            candidate = candidates.get(operation.get("ref"))
            if candidate is not None:
                # A split whose part keeps its title: that part is added as the
                # reviewer added it, so the title is not excluded (#2139).
                kept_title = (
                    status == "rejected"
                    and operation.get("reason_code") == "split"
                    and any(
                        name_key(_final_title(p)) == name_key(candidate["title"])
                        for p in _split_leaves(operation, proposal["operations"], by_operation)
                    )
                )
                if status == "rejected" and not kept_title:
                    title = candidate["title"]
                    if " / " in title:
                        # An excluded label's " / " separates names, so this title would
                        # exclude its parts, not itself
                        notes.append(
                            f"{_origin(operation)}: rejected {title!r} is not excluded: an "
                            "excluded label reads ' / ' as two names; add it by hand"
                        )
                    elif title not in excluded_labels:
                        origins[title] = _origin(operation)
                        excluded_labels.add(title)
                        entry = {"label": title, "reason": _excluded_reason(operation, decision)}
                        _mark_schema_change(entry, decision)
                        result.setdefault("excluded", []).append(entry)
                elif status == "applied" and _accepted_as_existing(operation, candidate):
                    key = key_of.get(operation["result_entity_id"])
                    if key is None:
                        waiting.append((operation, decision, candidate["title"], None))
                    else:
                        alias(operation, decision, candidate["title"], None, key)
                elif status == "applied":
                    new_item = _added_individual(
                        operation, decision, class_ref, taken, proposal_id, notes
                    )
                    if _already_there(new_item, result["individuals"] + added):
                        continue
                    taken.add(new_item["key"])
                    origins[new_item["key"]] = _origin(operation)
                    added.append(new_item)
                    if operation.get("result_entity_id"):
                        key_of[operation["result_entity_id"]] = new_item["key"]
                continue
            element = elements.get(operation.get("ref"))
            item = items.get(element["key"]) if element else None
            if item is None:
                continue
            origins[item["key"]] = _origin(operation)
            if status == "applied" and operation.get("matched"):
                key = key_of.get(operation.get("result_entity_id") or "")
                if key is None:
                    waiting.append((operation, decision, item["title"], item["key"]))
                    continue
                if alias(operation, decision, item["title"], item["key"], key):
                    continue
            leaves = (
                _split_leaves(operation, proposal["operations"], by_operation)
                if status == "rejected" and operation.get("reason_code") == "split"
                else []
            )
            part = _part_keeping(item, leaves)
            if part is not None:
                _keep_as_part(item, operation, part, leaves)
            elif status == "rejected":
                removed.add(item["key"])
                if item["title"] not in excluded_labels:
                    excluded_labels.add(item["title"])
                    entry = {
                        "label": item["title"],
                        "reason": _excluded_reason(operation, decision),
                    }
                    _mark_schema_change(entry, decision)
                    result.setdefault("excluded", []).append(entry)
            elif status == "applied":
                _apply_verdict(
                    item, operation, decision, class_ref, class_attributes, proposal_id, notes
                )
        elif operation["kind"] == "relationship":
            rel = gold_relationships.get(copy_of.get(operation["id"], str(operation["seq"])))
            if rel is None:
                continue
            triple = (rel["source"], rel["predicate"], rel["target"])
            origins[" ".join(triple)] = f"seq {operation['seq']} ({' '.join(triple)})"
            if status == "rejected":
                removed_relationships.add(triple)
                if _schema_change(decision):
                    notes.append(
                        f"seq {operation['seq']} ({' '.join(triple)}) was rejected with a schema"
                        " change; the relationship is removed and its claim keeps the finding"
                    )
            elif status == "applied" and operation.get("applied_fields"):
                edited.append((rel, operation, decision))
            elif status == "applied":
                checked_relationships[triple] = (decision, proposal_id)

    for operation, decision, title, own in waiting:
        key = key_of.get(operation.get("result_entity_id") or "")
        if key is not None and alias(operation, decision, title, own, key):
            continue
        if own is not None:
            # A gold element accepted as an individual that is no other gold
            # individual is still the reviewer's verdict on the element
            _apply_verdict(
                items[own], operation, decision, class_ref, class_attributes, proposal_id, notes
            )
        else:
            notes.append(
                f"{_origin(operation)}: was accepted as individual "
                f"{operation.get('result_entity_id')}, which is no gold individual; not written"
            )

    def end_key(value: Any) -> str | None:
        """An end's gold key: the "$ref" of a gold element, or the entity an element made."""
        if isinstance(value, str) and value in kept_refs:
            return kept_refs[value]
        if isinstance(value, str) and value.startswith("$"):
            element = elements.get(value[1:])
            return moved(element["key"]) if element else None
        return moved(key_of[value]) if isinstance(value, str) and value in key_of else None

    replacements: dict[tuple[str, str, str], tuple[str, str, str]] = {}
    for rel, operation, decision in edited:
        triple = (rel["source"], rel["predicate"], rel["target"])
        fields = operation["applied_fields"]
        source = end_key(fields.get("source_id"))
        target = end_key(fields.get("target_id"))
        predicate = (property_predicate or {}).get(fields.get("property_definition_id", ""))
        if source is None or target is None or predicate is None:
            notes.append(
                f"seq {operation['seq']} ({' '.join(triple)}) was accepted with another type"
                " or end that isn't an individual of this gold check; left as it is"
            )
            continue
        new_triple = (source, predicate, target)
        removed_relationships.add(triple)
        replacements[triple] = new_triple
        checked_relationships[new_triple] = (decision, proposal_id)
        origins[" ".join(new_triple)] = f"seq {operation['seq']} ({' '.join(new_triple)})"
    result["individuals"] = [i for i in result["individuals"] if i["key"] not in removed] + added
    relationships = []
    present = {(r["source"], r["predicate"], r["target"]) for r in result["relationships"]}
    for rel in list(result["relationships"]):
        replacement = replacements.get((rel["source"], rel["predicate"], rel["target"]))
        if replacement is not None and replacement not in present:
            present.add(replacement)
            source, predicate, target = replacement
            result["relationships"].append(
                {**rel, "source": source, "predicate": predicate, "target": target}
            )
    kept: set[tuple[str, str, str]] = set()
    for rel in result["relationships"]:
        triple = (rel["source"], rel["predicate"], rel["target"])
        if triple in removed_relationships:
            continue
        if rel["source"] in merged or rel["target"] in merged:
            # A merged element's relationships move to the individual it became.
            rel = {**rel, "source": moved(rel["source"]), "target": moved(rel["target"])}
            if rel["source"] == rel["target"]:
                notes.append(
                    f"{' '.join(triple)}: its ends merged into one individual; not written"
                )
                continue
        if rel["source"] in removed or rel["target"] in removed:
            continue
        written = (rel["source"], rel["predicate"], rel["target"])
        if written in kept:
            continue
        kept.add(written)
        checked = checked_relationships.get(triple) or checked_relationships.get(written)
        if checked is not None:
            decision, _ = checked
            tier = (decision.get("annotations") or {}).get("tier")
            if tier:
                rel["tier"] = tier
            _mark_schema_change(rel, decision)
            rel["checked"] = _checked(decision, proposal_id)
        relationships.append(rel)
    result["relationships"] = relationships
    return rewrite


def _created(proposal: dict[str, Any], check: dict[str, Any]) -> str | None:
    """
    Why a gold check's new proposal is not ready to review, if it isn't: all
    must be pending. A safety net: the proposal is review_only (#1628), so no
    approval policy should have applied any of it.
    """
    decided = [o for o in proposal["operations"] if o["status"] != "pending"]
    if not decided:
        return None
    listed = ", ".join(f"seq {o['seq']} {o['status']}" for o in decided[:5])
    return (
        f"{len(decided)} of the gold check's {len(proposal['operations'])} operations are not "
        f"pending ({listed}{', ...' if len(decided) > 5 else ''}): the taxonomy's approval policy "
        f"applied them as soon as they were proposed, so they are not a person's verdicts. "
        f"Revert proposal {proposal['id']} (Review queue, or POST "
        f"/api/proposals/{proposal['id']}/revert), delete dataset {check['dataset']!r}, change the "
        "approval policy so it does not apply individual or relationship creates, and run check "
        "again"
    )


def check_document(api: Any, schema: Any, document_id: str) -> dict[str, Any]:
    """
    Load a gold file as an unapplied proposal to review.

    Returns:
        The proposal, as the API returned it

    Raises:
        SystemExit: If the check's dataset already exists, or the proposal came
            back with operations already applied (an approval policy); what was
            created is left for the user to revert
    """
    gold = _gold_json(document_id)
    missing = sorted({i["class"] for i in gold["individuals"]} - set(schema.class_id))
    if missing:
        raise ApiError(f"The workspace schema lacks classes gold uses: {missing}")
    identifier = f"gold-check-{document_id}"
    if _dataset(api, schema.taxonomy_id, identifier) is not None:
        raise SystemExit(
            f"Dataset {identifier!r} already exists: a gold check of {document_id} is loaded. "
            "Finish it (write-gold), or delete the dataset to start again"
        )
    dataset = api.post(
        "/api/datasets",
        {
            "taxonomy_id": schema.taxonomy_id,
            "identifier": identifier,
            "title": f"Gold check: {gold['document']['title']}",
        },
    )
    source = _add_source(api, schema, identifier, document_id, gold["document"]["title"])
    operations, mapping = check_operations(gold, schema.class_id, schema.property_id, source["id"])
    body = {
        "taxonomy_id": schema.taxonomy_id,
        "title": f"Gold check: {gold['document']['title']}",
        "rationale": (
            f"The gold extraction of {document_id} "
            f"(tests/integration/fixtures/pipelines/extraction_benchmark/{document_id}/gold.json), "
            "loaded for a person to check. Nothing is applied until it is reviewed; "
            "scripts/extraction_benchmark.py write-gold writes the verdicts back."
        ),
        "source": "pipeline",
        "source_detail": f"extraction-benchmark:{document_id}",
        "dataset_id": dataset["id"],
        # A person checks every element: no approval policy applies any of it (#1628)
        "review_only": True,
        "operations": operations,
        "client_metadata": {
            "source_id": source["id"],
            "origin": {
                "pipeline_type": "individual_extraction",
                "implementation_id": GOLD_CHECK_IMPLEMENTATION,
                "configuration_ref": "gold",
                "configuration_version": 1,
                "digest": gold_digest(document_id),
            },
            GOLD_CHECK_KEY: {"document": document_id, "split": split_of(document_id), **mapping},
        },
    }
    api.post("/api/proposals", body, dry_run="true")
    proposal = api.post("/api/proposals", body)
    problem = _created(proposal, {"dataset": identifier})
    if problem is not None:
        raise SystemExit(f"{document_id}: {problem}")
    return proposal


def near_matches(
    candidate: Candidate, gold: Gold, entity_of: Mapping[str, str]
) -> list[tuple[str, str, float]]:
    """
    The gold individuals a spurious candidate may be another name of: those
    whose name shares most of its words with the candidate's title, or whose
    evidence shares most of a passage with the candidate's. Only individuals of
    the check's dataset (in entity_of, gold key -> entity id) can be offered.

    Returns:
        (entity id, gold key, similarity) for each, most similar first, at most
        MAX_ALTERNATIVES of them, each at least MIN_ALTERNATIVE_SIMILARITY
    """
    words = set(name_key(candidate.title).split())
    found = []
    for individual in gold.individuals:
        entity_id = entity_of.get(individual.key)
        if entity_id is None:
            continue
        by_name = max(
            (len(words & set(n.split())) / len(words | set(n.split())) for n in individual.names),
            default=0.0,
        )
        by_passage = max(
            (candidate.passage.overlap(e) for e in individual.evidence if candidate.passage),
            default=0.0,
        )
        similarity = round(max(by_name, by_passage), 2)
        if similarity >= MIN_ALTERNATIVE_SIMILARITY:
            found.append((entity_id, individual.key, similarity))
    found.sort(key=lambda match: (-match[2], match[1]))
    return found[:MAX_ALTERNATIVES]


def candidate_operations(
    candidates: list[Candidate],
    total_runs: int,
    class_id: Mapping[str, str],
    source_id: str,
    gold: Gold,
    entity_of: Mapping[str, str],
) -> tuple[list[dict[str, Any]], dict[str, Any], list[str]]:
    """
    Spurious candidates as the individual creates of a proposal to review: the
    class the runs gave most often (of those the schema has), the earliest
    passage they cited as evidence, the runs in the note, and the gold
    individuals each may be as near-match alternatives.

    Returns:
        The operations; the gold check's candidates mapping, {ref: {title,
        runs, alternatives: {entity id: gold key}}}, for write-gold; and the
        candidates left out because the schema has none of their classes
    """
    operations: list[dict[str, Any]] = []
    mapping: dict[str, Any] = {}
    skipped = []
    for candidate in candidates:
        classes = [c for c in candidate.classes if c in class_id]
        if not classes:
            skipped.append(f"{candidate.title!r} ({', '.join(candidate.classes) or 'no class'})")
            continue
        ref = f"spurious-{len(operations) + 1}"
        matches = near_matches(candidate, gold, entity_of)
        others = f"; also typed {', '.join(classes[1:])}" if classes[1:] else ""
        passage = candidate.passage
        operations.append(
            {
                "seq": len(operations) + 1,
                "op": "create",
                "kind": "individual",
                "ref": ref,
                "fields": {"title": candidate.title, "class_ids": [class_id[classes[0]]]},
                "notes": (
                    f"spurious candidate: proposed by {len(candidate.runs)} of {total_runs} "
                    f"recorded runs ({', '.join(candidate.runs)}){others}"
                ),
                "evidence": (
                    _evidence(
                        [{"start": passage.start, "end": passage.end, "quote": passage.quote}],
                        source_id,
                    )
                    if passage and passage.quote
                    else []
                ),
                "alternatives": [
                    {"kind": "existing", "entity_id": entity_id, "similarity": similarity}
                    for entity_id, _, similarity in matches
                ],
            }
        )
        mapping[ref] = {
            "title": candidate.title,
            "runs": len(candidate.runs),
            "alternatives": {entity_id: key for entity_id, key, _ in matches},
        }
    return operations, mapping, skipped


def _check_source(api: Any, schema: Any, identifier: str, document_id: str) -> dict[str, Any]:
    """The gold check dataset's copy of source.md, which the gold's offsets fit."""
    expected = (BENCHMARK_DIR / document_id / "source.md").read_text(encoding="utf-8")
    sources = _items(api.get("/api/sources", taxonomy_id=schema.taxonomy_id, dataset=identifier))
    for source in sources:
        if source.get("status") != "ready":
            continue
        text = api.get(f"/api/sources/{source['id']}/text")
        if (text["text"] if isinstance(text, dict) else text) == expected:
            return source
    raise SystemExit(
        f"Dataset {identifier!r} has no source whose text is {document_id}'s source.md"
    )


def check_candidates(
    api: Any,
    schema: Any,
    document_id: str,
    min_runs: int,
    runs: list[RecordedRun] | None = None,
) -> dict[str, Any]:
    """
    Propose a document's spurious candidates for a person to check, in its
    gold check dataset, beside the gold individuals already there: a person
    accepts one gold lacks, accepts one as an existing gold individual (it was
    another name for it), or rejects one that is not an element.

    Args:
        min_runs: Propose only the candidates at least this many recorded runs proposed
        runs: The recorded runs (by default the document's, replayed: see
            scripts/benchmark_spurious.py)

    Raises:
        SystemExit: If the gold check dataset is missing (run check, review it
            and write it back first), a gold check or candidates proposal there
            is still open or reviewed but not written back, or the proposal came
            back with operations applied
    """
    gold_file = _gold_json(document_id)
    gold = load_gold(document_id)
    identifier = f"gold-check-{document_id}"
    dataset = _dataset(api, schema.taxonomy_id, identifier)
    if dataset is None:
        raise SystemExit(
            f"There is no dataset {identifier!r}: spurious candidates are checked against the "
            f"checked gold. Run check --document {document_id}, review it and write-gold first"
        )
    _refuse_unwritten_checks(api, schema, document_id, dataset["id"], "spurious candidates")
    entity_of = _gold_entities(api, gold, dataset["id"])
    unmatched = len(gold.individuals) - len(entity_of)
    if unmatched:
        print(
            f"  note: {unmatched} gold individuals are not in dataset {identifier!r} under a "
            "gold name, so no candidate is offered them as a near match"
        )
    runs = recorded_runs(document_id) if runs is None else runs
    candidates = [c for c in spurious_candidates(gold, runs) if len(c.runs) >= min_runs]
    if not candidates:
        raise SystemExit(f"{document_id}: no spurious item was proposed by {min_runs}+ runs")
    source = _check_source(api, schema, identifier, document_id)
    operations, mapping, skipped = candidate_operations(
        candidates, len(runs), schema.class_id, source["id"], gold, entity_of
    )
    for item in skipped:
        print(f"  note: left out {item}: the workspace schema has none of its classes")
    title = gold_file["document"]["title"]
    body = {
        "taxonomy_id": schema.taxonomy_id,
        "title": f"Spurious candidates: {title}",
        "rationale": (
            f"What the {len(runs)} recorded runs of {document_id} propose that matches nothing in "
            f"its gold extraction, proposed by {min_runs} or more of them. Accept one gold lacks "
            "(note its tier; supporting when none is), accept it as one of its near matches when "
            "it is another name for that gold individual (the title becomes an alias), or reject "
            "what is not an element (it goes to excluded with the note). "
            "scripts/extraction_benchmark.py write-gold writes the verdicts back."
        ),
        "source": "pipeline",
        "source_detail": f"extraction-benchmark:{document_id}:spurious",
        "dataset_id": dataset["id"],
        # A person decides every candidate: no approval policy applies any of it (#1628)
        "review_only": True,
        "operations": operations,
        "client_metadata": {
            "source_id": source["id"],
            "origin": {
                "pipeline_type": "individual_extraction",
                "implementation_id": GOLD_CHECK_IMPLEMENTATION,
                "configuration_ref": "spurious",
                "configuration_version": 1,
                "digest": gold_digest(document_id),
            },
            GOLD_CHECK_KEY: {
                "document": document_id,
                "split": split_of(document_id),
                "elements": {},
                "relationships": {},
                "candidates": mapping,
            },
        },
    }
    api.post("/api/proposals", body, dry_run="true")
    proposal = api.post("/api/proposals", body)
    problem = _created(proposal, {"dataset": identifier})
    if problem is not None:
        raise SystemExit(f"{document_id}: {problem}")
    return proposal


def _refuse_unwritten_checks(
    api: Any, schema: Any, document_id: str, dataset_id: str, what_next: str
) -> None:
    """
    Stop when the gold check dataset holds a check still open, or reviewed but
    not written back (gold.json is still the version it checked).

    Raises:
        SystemExit: Naming the proposal and what to do with it
    """
    digest = gold_digest(document_id)
    for proposal in _items(
        api.get(
            "/api/proposals",
            taxonomy_id=schema.taxonomy_id,
            dataset_id=dataset_id,
            fields="summary",
            limit=500,
        )
    ):
        metadata = proposal.get("client_metadata") or {}
        if GOLD_CHECK_KEY not in metadata:
            continue
        what = (
            "spurious candidates"
            if metadata[GOLD_CHECK_KEY].get("candidates")
            else ("attribute values" if metadata[GOLD_CHECK_KEY].get("attributes") else "gold")
        )
        if proposal.get("status") == "open":
            raise SystemExit(
                f"Proposal {proposal['id']} still holds {what} to review: finish it and "
                f"write-gold it, or revert it, before proposing {what_next}"
            )
        if (
            proposal.get("status") == "done"
            and (metadata.get("origin") or {}).get("digest") == digest
        ):
            raise SystemExit(
                f"Proposal {proposal['id']} ({what}) is reviewed but not written back: "
                f"{document_id}/gold.json is still the version it checked. Run write-gold --document "
                f"{document_id} first"
            )


def duplicate_sets(gold: dict[str, Any], path: Path) -> list[dict[str, Any]]:
    """
    The near-duplicate sets a file proposes for a gold file, checked against it.

    The file is JSON: {"sets": [{"keep": key, "merge": [key, ...], "excluded":
    [label, ...], "why": text}]}. Each set names the gold individual that
    stays, the gold individuals proposed to fold into it and the excluded
    labels proposed as its aliases (a whole label, or one of the names a
    label's " / " separates); "merge" and "excluded" may be empty but not
    both.

    Raises:
        SystemExit: Listing what the file names that the gold file lacks, or
            names twice
    """
    sets = json.loads(path.read_text(encoding="utf-8"))["sets"]
    keys = {item["key"] for item in gold["individuals"]}
    labels = {entry["label"] for entry in gold.get("excluded", ())}
    labels |= {part for label in labels for part in label.split(" / ")}
    problems: list[str] = []
    seen: set[str] = set()
    for number, entry in enumerate(sets, 1):
        named = [entry["keep"], *entry.get("merge", ())]
        problems += [f"set {number}: no gold individual {k!r}" for k in named if k not in keys]
        problems += [
            f"set {number}: no excluded label {label!r}"
            for label in entry.get("excluded", ())
            if label not in labels
        ]
        problems += [f"set {number}: {k!r} is in another set" for k in named if k in seen]
        seen.update(named)
        if not entry.get("merge") and not entry.get("excluded"):
            problems.append(f"set {number}: names nothing to fold into {entry['keep']!r}")
    if problems:
        raise SystemExit("\n".join(f"{path}: {p}" for p in problems))
    return list(sets)


def duplicate_operations(
    gold: dict[str, Any],
    sets: list[dict[str, Any]],
    class_id: Mapping[str, str],
    source_id: str,
    entity_of: Mapping[str, str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    Near-duplicate sets as the creates of a gold check: each gold individual
    proposed to fold in, as its gold element, and each excluded label proposed
    as an alias, as a candidate (a label's " / " parts each a candidate of its
    own, since an alias is one name); each offered the individual that stays
    as its one near match.

    Returns:
        The operations, and the gold check mapping: {elements, relationships
        (none), candidates}
    """
    items = {item["key"]: item for item in gold["individuals"]}
    operations: list[dict[str, Any]] = []
    elements: dict[str, Any] = {}
    candidates: dict[str, Any] = {}
    for number, entry in enumerate(sets, 1):
        kept = items[entry["keep"]]
        kept_id = entity_of[kept["key"]]
        near = [{"kind": "existing", "entity_id": kept_id, "similarity": None}]
        why = (
            f"Set {number}, proposed: fold into {kept['title']!r} ({kept['class']}). {entry['why']}"
        )
        for key in entry.get("merge", ()):
            item = items[key]
            elements[key] = {
                "key": key,
                "tier": item["tier"],
                "acceptable_classes": list(item.get("acceptable_classes", ())),
                "aliases": list(item.get("aliases", ())),
            }
            operations.append(
                {
                    "seq": len(operations) + 1,
                    "op": "create",
                    "kind": "individual",
                    "ref": key,
                    "fields": {"title": item["title"], "class_ids": [class_id[item["class"]]]},
                    "notes": (
                        f"{why} Use existing folds it in: its names become aliases and its"
                        " relationships move (note its class as also defensible to keep it"
                        " acceptable). Accept as new keeps it a separate individual."
                    ),
                    "evidence": _evidence(item["evidence"], source_id),
                    "alternatives": near,
                }
            )
        parts = [p for label in entry.get("excluded", ()) for p in label.split(" / ")]
        for label in parts:
            ref = f"excluded-{len(operations) + 1}"
            candidates[ref] = {"title": label, "runs": 0, "alternatives": {kept_id: kept["key"]}}
            operations.append(
                {
                    "seq": len(operations) + 1,
                    "op": "create",
                    "kind": "individual",
                    "ref": ref,
                    "fields": {"title": label, "class_ids": [class_id[kept["class"]]]},
                    "notes": (
                        f"{why} Excluded in gold now. Use existing makes it an alias and drops"
                        " the exclusion; reject leaves it excluded."
                    ),
                    "evidence": _evidence(kept["evidence"], source_id),
                    "alternatives": near,
                }
            )
    return operations, {"elements": elements, "relationships": {}, "candidates": candidates}


def check_duplicates(api: Any, schema: Any, document_id: str, path: Path) -> dict[str, Any]:
    """
    Propose a document's near-duplicate gold individuals for a person to fold
    together (#2155), in its gold check dataset: the individual each set keeps
    is put in the dataset first (an applied proposal of its own, which is no
    gold check), so the others can be accepted as it.

        Raises:
        SystemExit: If the sets name what gold lacks, the workspace schema
            lacks a class they use, a gold check there is still open or not
            written back, or the proposal came back with operations applied
    """
    gold = _gold_json(document_id)
    sets = duplicate_sets(gold, path)
    items = {item["key"]: item for item in gold["individuals"]}
    classes = {items[k]["class"] for s in sets for k in (s["keep"], *s.get("merge", ()))}
    unknown = sorted(classes - set(schema.class_id))
    if unknown:
        raise SystemExit(f"The workspace schema has no class {', '.join(unknown)}; import it first")
    identifier = f"gold-check-{document_id}"
    title = gold["document"]["title"]
    dataset = _dataset(api, schema.taxonomy_id, identifier)
    if dataset is None:
        dataset = api.post(
            "/api/datasets",
            {
                "taxonomy_id": schema.taxonomy_id,
                "identifier": identifier,
                "title": f"Gold check: {title}",
            },
        )
        source = _add_source(api, schema, identifier, document_id, title)
    else:
        _refuse_unwritten_checks(api, schema, document_id, dataset["id"], "near duplicates")
        source = _check_source(api, schema, identifier, document_id)
    entity_of = _gold_entities(api, load_gold(document_id), dataset["id"])
    missing = [items[s["keep"]] for s in sets if s["keep"] not in entity_of]
    if missing:
        body = {
            "taxonomy_id": schema.taxonomy_id,
            "title": f"Gold individuals that near duplicates fold into: {title}",
            "rationale": (
                "The gold individuals each near-duplicate set keeps, put in the gold check "
                "dataset so the others can be accepted as them. Not a gold check: write-gold "
                "never reads it."
            ),
            "source": "user",
            "source_detail": f"extraction-benchmark:{document_id}:duplicates",
            "dataset_id": dataset["id"],
            "operations": [
                {
                    "seq": n,
                    "op": "create",
                    "kind": "individual",
                    "ref": item["key"],
                    "fields": {
                        "title": item["title"],
                        "class_ids": [schema.class_id[item["class"]]],
                    },
                    "evidence": _evidence(item["evidence"], source["id"]),
                }
                for n, item in enumerate(missing, 1)
            ],
        }
        api.post("/api/proposals", body, dry_run="true")
        kept = api.post("/api/proposals", body)
        pending = [o["id"] for o in kept["operations"] if o["status"] == "pending"]
        if pending:
            kept = api.post(f"/api/proposals/{kept['id']}/apply", {"operation_ids": pending})
        failed = [o for o in kept["operations"] if o["status"] not in ("applied", "auto_applied")]
        if failed:
            raise ApiError(
                f"{len(failed)} of the kept individuals did not apply (proposal {kept['id']})"
            )
        entity_of = _gold_entities(api, load_gold(document_id), dataset["id"])
    operations, mapping = duplicate_operations(gold, sets, schema.class_id, source["id"], entity_of)
    body = {
        "taxonomy_id": schema.taxonomy_id,
        "title": f"Near duplicates: {title}",
        "rationale": (
            f"Gold individuals of {document_id} that say nearly the same as another, each set "
            "with a proposed individual to keep (#2155). Use existing on one folds it into the "
            "kept individual (its names become aliases; an excluded label stops being excluded); "
            "accept as new keeps it apart; reject excludes it. "
            "scripts/extraction_benchmark.py write-gold writes the verdicts back."
        ),
        "source": "pipeline",
        "source_detail": f"extraction-benchmark:{document_id}:duplicates",
        "dataset_id": dataset["id"],
        # A person decides every set: no approval policy applies any of it (#1628)
        "review_only": True,
        "operations": operations,
        "client_metadata": {
            "source_id": source["id"],
            "origin": {
                "pipeline_type": "individual_extraction",
                "implementation_id": GOLD_CHECK_IMPLEMENTATION,
                "configuration_ref": "duplicates",
                "configuration_version": 1,
                "digest": gold_digest(document_id),
            },
            GOLD_CHECK_KEY: {
                "document": document_id,
                "split": split_of(document_id),
                **mapping,
            },
        },
    }
    api.post("/api/proposals", body, dry_run="true")
    proposal = api.post("/api/proposals", body)
    problem = _created(proposal, {"dataset": identifier})
    if problem is not None:
        raise SystemExit(f"{document_id}: {problem}")
    return proposal


def describe_values(reference: str, cls: Mapping[str, Any] | None, names: Collection[str]) -> str:
    """
    What a reviewer needs to judge an individual's values: its class (title,
    reference, definition) and each attribute's definition and allowed values.
    """
    if cls is None:
        return f"Class {reference}"
    lines = [
        f"Class: {cls.get('title') or reference} ({reference}). {cls.get('description') or ''}"
    ]
    attributes = {a["identifier"]: a for a in cls.get("attributes", ())}
    for name in names:
        attribute = attributes.get(name, {})
        line = f"{name}: {(attribute.get('description') or 'no definition').rstrip('.')}."
        if attribute.get("allowed_values"):
            line += f" Allowed: {', '.join(map(str, attribute['allowed_values']))}."
        lines.append(line)
    return "\n\n".join(lines)


def attribute_operations(
    gold: dict[str, Any],
    entity_of: Mapping[str, str],
    source_id: str,
    classes: Mapping[str, Mapping[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any], list[str]]:
    """
    A gold file's attribute values no person has checked yet, as the
    operations of a proposal to review (#2084): one update per individual of
    the attribute check dataset, setting its unchecked values, with the
    passage that states each (a proposal changes an entity's data_properties
    once).

    Args:
        entity_of: Gold key -> the dataset's individual under one of its gold names
        classes: Class reference -> the schema bundle's class (title,
            description, attributes): each operation's rationale describes
            the class and the attributes it sets (describe_values)

    Returns:
        The operations, {seq: {key, attributes}} for write-gold, and the gold
        keys left out for want of an individual in the dataset
    """
    operations: list[dict[str, Any]] = []
    mapping: dict[str, Any] = {}
    missing: list[str] = []
    for item in gold["individuals"]:
        evidence = item.get("data_evidence") or {}
        values = {
            name: value
            for name, value in (item.get("data") or {}).items()
            if name in evidence and not evidence[name].get("checked")
        }
        if not values:
            continue
        if item["key"] not in entity_of:
            missing.append(item["key"])
            continue
        seq = len(operations) + 1
        mapping[str(seq)] = {"key": item["key"], "attributes": list(values)}
        operations.append(
            {
                "seq": seq,
                "op": "update",
                "kind": "individual",
                "target_id": entity_of[item["key"]],
                "fields": {"data_properties": values},
                "rationale": describe_values(
                    item["class"], (classes or {}).get(item["class"]), list(values)
                ),
                "notes": (
                    "; ".join(f"{name} = {json.dumps(value)}" for name, value in values.items())
                    + ". Accept if the passages state them; else reject, noting the right"
                    " value of any that is wrong and any to keep"
                ),
                "evidence": _evidence([evidence[name] for name in values], source_id),
            }
        )
    return operations, mapping, missing


def _attribute_dataset(api: Any, schema: Any, document_id: str) -> tuple[dict[str, Any], str]:
    """
    The dataset an attribute check updates, `gold-attributes-<document>`,
    and its copy of source.md: made on first use with the gold individuals
    (title and class, no values, no relationships), applied as load does, so
    there is an individual for each value to set.
    """
    gold = _gold_json(document_id)
    identifier = f"gold-attributes-{document_id}"
    dataset = _dataset(api, schema.taxonomy_id, identifier)
    if dataset is not None:
        if not _items(api.get("/api/individuals", dataset_id=dataset["id"], limit=1)):
            raise SystemExit(
                f"{identifier} has no individuals: an earlier check stopped while loading them. "
                "Delete the dataset in the app and run the check again"
            )
        return dataset, _check_source(api, schema, identifier, document_id)["id"]
    title = gold["document"]["title"]
    dataset = api.post(
        "/api/datasets",
        {
            "taxonomy_id": schema.taxonomy_id,
            "identifier": identifier,
            "title": f"Attribute check: {title}",
        },
    )
    source = _add_source(api, schema, identifier, document_id, title)
    body = {
        "taxonomy_id": schema.taxonomy_id,
        "title": f"Gold individuals: {title}",
        "rationale": (
            f"The individuals of {document_id}'s gold file without their attribute values, "
            "for an attribute check to set them. Loaded by scripts/extraction_benchmark.py."
        ),
        "source": "user",
        "source_detail": f"extraction-benchmark:{document_id}:attributes",
        "dataset_id": dataset["id"],
        "operations": [
            {
                **operation,
                "fields": {k: v for k, v in operation["fields"].items() if k != "data_properties"},
            }
            for operation in _operations({**gold, "relationships": []}, schema, source["id"])
        ],
    }
    proposal = api.post("/api/proposals", body)
    pending = [o["id"] for o in proposal["operations"] if o["status"] == "pending"]
    if pending:
        proposal = api.post(f"/api/proposals/{proposal['id']}/apply", {"operation_ids": pending})
    failed = [o for o in proposal["operations"] if o["status"] not in ("applied", "auto_applied")]
    if failed:
        raise ApiError(f"{len(failed)} of the gold individuals did not apply in {identifier!r}")
    return dataset, source["id"]


def check_attributes(api: Any, schema: Any, document_id: str) -> dict[str, Any]:
    """
    Propose a document's unchecked attribute values for a person to check,
    in its attribute check dataset (_attribute_dataset, attribute_operations).

    Raises:
        SystemExit: If an attribute check there is still open or not written
            back, there is no unchecked value, or the proposal came back with
            operations applied
    """
    gold = _gold_json(document_id)
    missing_classes = sorted({i["class"] for i in gold["individuals"]} - set(schema.class_id))
    if missing_classes:
        raise ApiError(f"The workspace schema lacks classes gold uses: {missing_classes}")
    dataset, source_id = _attribute_dataset(api, schema, document_id)
    identifier = dataset["identifier"]
    _refuse_unwritten_checks(api, schema, document_id, dataset["id"], "attribute values")
    entity_of = _gold_entities(api, load_gold(document_id), dataset["id"])
    bundle = load_schema_bundle(BENCHMARK_DIR)
    classes = {class_reference(c, None): c for c in bundle["classes"]}
    operations, mapping, missing = attribute_operations(gold, entity_of, source_id, classes)
    if missing:
        print(
            f"  note: left out the values of {missing}: dataset {identifier!r} has no "
            "individual under their gold names"
        )
    if not operations:
        raise SystemExit(f"{document_id}: every attribute value in gold is checked")
    title = gold["document"]["title"]
    body = {
        "taxonomy_id": schema.taxonomy_id,
        "title": f"Attribute values: {title}",
        "rationale": (
            f"The attribute values gold records for {document_id}'s individuals, an update per "
            "individual with the passage that states each value. Accept one whose passages "
            "state its values; reject one that has a wrong value, noting the right value and "
            "any to keep. scripts/extraction_benchmark.py write-gold writes the verdicts back."
        ),
        "source": "pipeline",
        "source_detail": f"extraction-benchmark:{document_id}:attributes",
        "dataset_id": dataset["id"],
        # A person decides every value: no approval policy applies any of it (#1628)
        "review_only": True,
        "operations": operations,
        "client_metadata": {
            "source_id": source_id,
            "origin": {
                "pipeline_type": "individual_extraction",
                "implementation_id": GOLD_CHECK_IMPLEMENTATION,
                "configuration_ref": "attributes",
                "configuration_version": 1,
                "digest": gold_digest(document_id),
            },
            GOLD_CHECK_KEY: {
                "document": document_id,
                "split": split_of(document_id),
                "elements": {},
                "relationships": {},
                "attributes": mapping,
            },
        },
    }
    api.post("/api/proposals", body, dry_run="true")
    proposal = api.post("/api/proposals", body)
    problem = _created(proposal, {"dataset": identifier})
    if problem is not None:
        raise SystemExit(f"{document_id}: {problem}")
    return proposal


def rewrite_attributes(
    gold: dict[str, Any], proposal: dict[str, Any], decisions: list[dict[str, Any]]
) -> GoldRewrite:
    """
    A gold file with an attribute check's review written back (#2084); the
    input is left as it is. A value accepted as proposed is marked checked in
    its data_evidence; accepted with an edited value, it takes that value,
    checked; a rejected update's values leave `data` and `data_evidence`, every
    one of them (a value to keep is written back by hand), and the note on the
    rejection is printed, to write a corrected value by hand.
    Only a person's standing decision is a verdict.
    """
    result = copy.deepcopy(gold)
    rewrite = GoldRewrite(result)
    mapping = ((proposal.get("client_metadata") or {}).get(GOLD_CHECK_KEY) or {}).get(
        "attributes", {}
    )
    by_operation = {d["operation_id"]: d for d in decisions if not d.get("superseded_at")}
    items = {item["key"]: item for item in result["individuals"]}
    for operation in proposal["operations"]:
        target = mapping.get(str(operation["seq"]))
        decision = by_operation.get(operation["id"])
        if target is None or not _by_reviewer(decision):
            continue
        item = items.get(target["key"])
        passages = (item or {}).get("data_evidence") or {}
        names = [n for n in target["attributes"] if n in passages]
        gone = [n for n in target["attributes"] if n not in passages]
        if gone:
            rewrite.notes.append(
                f"{_origin(operation)}: {target['key']} {gone} no longer in the file; not written"
            )
        if item is None or not names:
            continue
        rewrite.origins[target["key"]] = _origin(operation)
        if decision["decision"] in ("applied", "applied_with_edits"):
            edited = (decision.get("applied_fields") or {}).get("data_properties") or {}
            for name in names:
                passages[name]["checked"] = _checked(decision, proposal["id"])
                if name in edited and edited[name] != item["data"][name]:
                    rewrite.notes.append(
                        f"{_origin(operation)}: {name} {item['data'][name]!r} -> {edited[name]!r}"
                    )
                    item["data"][name] = edited[name]
        elif decision["decision"] == "rejected":
            for name in names:
                del item["data"][name]
                del passages[name]
            for field_name in ("data", "data_evidence"):
                if not item[field_name]:
                    del item[field_name]
            note = decision.get("reason") or operation.get("reason") or ""
            rewrite.notes.append(
                f"{_origin(operation)}: {target['key']} {names} removed"
                + (f"; the note says: {note}" if note else "")
            )
    return rewrite


def cmd_check(args: argparse.Namespace) -> int:
    document_id = _documents([args.document])[0]
    if validate_gold(document_id):
        raise SystemExit(f"{document_id}: gold file has problems; run validate")
    api = Api(args.base_url)
    schema = Schema(api, args.taxonomy, args.reference_source)
    if sum(bool(flag) for flag in (args.spurious, args.duplicates, args.attributes)) > 1:
        raise SystemExit("Pass one of --spurious, --duplicates and --attributes")
    if args.attributes:
        proposal = check_attributes(api, schema, document_id)
        what = "attribute values proposal"
    elif args.spurious:
        proposal = check_candidates(api, schema, document_id, args.min_runs)
        what = "spurious candidates proposal"
    elif args.duplicates:
        proposal = check_duplicates(api, schema, document_id, Path(args.duplicates))
        what = "near duplicates proposal"
    else:
        proposal = check_document(api, schema, document_id)
        what = "gold check proposal"
    print(
        f"{document_id}: {what} {proposal['id']} with "
        f"{len(proposal['operations'])} operations in dataset "
        f"'gold-{'attributes' if args.attributes else 'check'}-{document_id}'"
    )
    print(f"Review it at /app/proposals/{proposal['id']}")
    return 0


def _decisions(api: Api, taxonomy_id: str, proposal_id: str) -> list[dict[str, Any]]:
    """A proposal's standing decisions, every page."""
    found: list[dict[str, Any]] = []
    while True:
        page = api.get(
            f"/api/taxonomies/{taxonomy_id}/gold",
            proposal_id=proposal_id,
            limit=500,
            offset=len(found),
        )
        found += page["items"]
        if not page["items"] or len(found) >= page["total"]:
            return found


def gold_check_problem(proposal: dict[str, Any], document_id: str, taxonomy_id: str) -> str | None:
    """Why write-gold can't write this proposal into this document's gold file, if it can't."""
    origin = (proposal.get("client_metadata") or {}).get("origin") or {}
    meta = (proposal.get("client_metadata") or {}).get(GOLD_CHECK_KEY) or {}
    if origin.get("implementation_id") != GOLD_CHECK_IMPLEMENTATION or not meta:
        return f"Proposal {proposal['id']} is not a gold check (see the check command)"
    if meta.get("document") != document_id:
        return (
            f"Proposal {proposal['id']} is a gold check of {meta.get('document')},"
            f" not {document_id}"
        )
    if proposal["taxonomy_id"] != taxonomy_id:
        return f"Proposal {proposal['id']} is in another taxonomy than --taxonomy"
    if proposal["status"] == "reverted":
        return (
            f"Proposal {proposal['id']} was reverted: none of its decisions stand. "
            "Run check again to review the gold file"
        )
    return None


def written_by(gold: dict[str, Any], proposal_id: str) -> bool:
    """Whether a previous write-gold of this proposal wrote this gold file."""
    entries = [
        *gold["individuals"],
        *gold["relationships"],
        *(p for i in gold["individuals"] for p in (i.get("data_evidence") or {}).values()),
    ]
    return any((e.get("checked") or {}).get("proposal") == proposal_id for e in entries)


def _with_origins(problems: list[str], origins: dict[str, str]) -> list[str]:
    """
    Each validation problem, with the operations behind it: the element or
    relationship it is about, and for a relationship the elements at its ends.
    """
    named = []
    for problem in problems:
        owner = problem.split(":", 1)[0]
        parts = owner.split(" ")
        candidates = [owner, *([parts[0], parts[2]] if len(parts) == 3 else [])]
        behind = list(dict.fromkeys(origins[c] for c in candidates if c in origins))
        named.append(f"{problem} (from {'; '.join(behind)})" if behind else problem)
    return named


def _gold_entities(api: Any, gold: Gold, dataset_id: str) -> dict[str, str]:
    """Gold key -> the entity id of the dataset's individual under one of its gold names."""
    names = {name: g.key for g in gold.individuals for name in g.names}
    entity_of: dict[str, str] = {}
    for individual in _items(api.get("/api/individuals", dataset_id=dataset_id, limit=LIST_LIMIT)):
        key = names.get(name_key(individual["title"]))
        if key is not None:
            entity_of.setdefault(key, individual["id"])
    return entity_of


def cmd_write_gold(args: argparse.Namespace) -> int:
    document_id = _documents([args.document])[0]
    api = Api(args.base_url)
    proposal = api.get(f"/api/proposals/{args.proposal}")
    schema = Schema(api, args.taxonomy, args.reference_source)
    problem = gold_check_problem(proposal, document_id, schema.taxonomy_id)
    if problem is not None:
        raise SystemExit(problem)
    decisions = _decisions(api, proposal["taxonomy_id"], proposal["id"])
    path = BENCHMARK_DIR / document_id / "gold.json"
    original = path.read_text(encoding="utf-8")
    gold = json.loads(original)
    digest = proposal["client_metadata"]["origin"].get("digest")
    if digest != gold_digest(document_id) and not written_by(gold, proposal["id"]):
        print(
            f"warning: {path} changed since proposal {proposal['id']} loaded it (digest "
            f"{gold_digest(document_id)}, not {digest}); its decisions are written onto the "
            "file as it is now"
        )
    attribute_check = bool(
        ((proposal.get("client_metadata") or {}).get(GOLD_CHECK_KEY) or {}).get("attributes")
    )
    rewrite = (
        rewrite_attributes(gold, proposal, decisions)
        if attribute_check
        else rewrite_gold(
            gold,
            proposal,
            decisions,
            schema.class_ref,
            SchemaSnapshot.load().attributes,
            {property_id: triple[1] for property_id, triple in schema.property_triple.items()},
            # A create accepted as any gold individual of the dataset finds its key (#2135)
            (
                {
                    entity_id: key
                    for key, entity_id in _gold_entities(
                        api, load_gold(document_id), proposal["dataset_id"]
                    ).items()
                }
                if proposal.get("dataset_id")
                else None
            ),
        )
    )
    for note in rewrite.notes:
        print(f"  note: {note}")
    if rewrite.gold == gold:
        print(f"{document_id}: nothing new to write")
        return 0
    path.write_text(gold_text(rewrite.gold), encoding="utf-8")
    problems = validate_gold(document_id)
    if problems:
        path.write_text(original, encoding="utf-8")
        listed = "\n".join(f"  ! {p}" for p in _with_origins(problems, rewrite.origins))
        raise SystemExit(
            f"{document_id}: the rewritten gold file is invalid, so it was left as it was. "
            f"Reject or change the decisions named:\n{listed}"
        )
    pending = sum(1 for o in proposal["operations"] if o["status"] in ("pending", "failed"))
    print(
        f"{document_id}: wrote {len(decisions)} decisions to {path} "
        f"({pending} operations still unchecked)"
    )
    return 0


# ---------------------------------------------------------------- score


def predictions_from_proposal(
    proposal: dict[str, Any], schema: Schema, api: Api
) -> tuple[list[Predicted], list[PredictedRelationship]]:
    """A proposal's individual and relationship creates as predictions (rejected ones left out)."""
    titles: dict[str, str] = {}
    individuals: list[Predicted] = []
    relationships: list[PredictedRelationship] = []
    operations = [
        o for o in proposal["operations"] if o["op"] == "create" and o["status"] != "rejected"
    ]
    for operation in operations:
        if operation["kind"] != "individual":
            continue
        fields = operation["fields"]
        title = str(fields.get("title") or "").strip()
        if not title:
            continue
        for handle in (f"${operation.get('ref')}", operation.get("result_entity_id")):
            if handle:
                titles[handle] = title
        individuals.append(
            Predicted(
                title=title,
                class_refs=tuple(
                    schema.class_ref[c]
                    for c in fields.get("class_ids", ())
                    if c in schema.class_ref
                ),
                evidence=tuple(
                    Passage(e["start"], e["end"], str(e.get("quote") or ""))
                    for e in operation.get("evidence", ())
                    if isinstance(e.get("start"), int) and isinstance(e.get("end"), int)
                ),
                data=dict(fields.get("data_properties") or {}),
            )
        )
    for operation in operations:
        if operation["kind"] != "relationship":
            continue
        fields = operation["fields"]
        triple = schema.property_triple.get(fields.get("property_definition_id"))
        ends = [_end_title(fields.get(name), titles, api) for name in ("source_id", "target_id")]
        if triple and all(ends):
            relationships.append(PredictedRelationship(ends[0], triple[1], ends[1]))
    return individuals, relationships


def _end_title(handle: Any, titles: dict[str, str], api: Api) -> str:
    """The title of a relationship end: a "$ref" of this proposal, or an existing individual."""
    if not handle:
        return ""
    if handle not in titles and not str(handle).startswith("$"):
        try:
            titles[handle] = api.get(f"/api/individuals/{handle}")["title"]
        except ApiError:
            titles[handle] = ""
    return titles.get(handle, "")


def write_report(result: BenchmarkScore, label: str, details: dict[str, Any]) -> Path:
    """Write a score as JSON and a short markdown digest under experiments/reports/."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    stem = REPORTS_DIR / f"benchmark_{result.document_id}_{label}_{stamp}"
    stem.with_suffix(".json").write_text(
        json.dumps({**details, **result.to_json()}, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    stem.with_suffix(".md").write_text(report_markdown(result, details), encoding="utf-8")
    return stem.with_suffix(".md")


def report_markdown(result: BenchmarkScore, details: dict[str, Any]) -> str:
    m, c = result.metrics, result.counts
    lines = [
        f"# Benchmark: {result.document_id}",
        "",
        *(f"- {name}: {value}" for name, value in details.items()),
        "",
        f"Found {c['matched']} of {c['gold']} gold individuals "
        f"({c['typed']} with an acceptable type) "
        f"from {c['predicted']} predictions; {c['spurious']} match nothing, "
        f"{c['excluded_hits']} are known distractors, {c['duplicates']} repeat one already found.",
        *(
            [
                f"{c['schema_dependent']} gold individuals need a schema change: "
                f"{c['schema_dependent_found']} found, {c['schema_dependent_typed']} with an "
                "acceptable type under today's schema."
            ]
            if c.get("schema_dependent")
            else []
        ),
        "",
        "| measure | value |",
        "|---|---|",
        *(f"| {name} | {value:.3f} |" for name, value in m.items()),
        "",
        "| layer | gold | recall | typed recall |",
        "|---|---|---|---|",
        *(
            f"| {layer} | {int(row['gold'])} | {row['recall']:.2f} | {row['typed_recall']:.2f} |"
            for layer, row in result.by_layer.items()
        ),
        "",
        "## Missed (core first)",
        *(
            f"- {item['title']} [{item['class']}] ({item['tier']})"
            + (" (needs a schema change)" if item.get("schema_dependent") else "")
            for item in sorted(result.missed, key=lambda i: i["tier"])
        ),
        "",
        "## Found with the wrong type",
        *(
            f"- {item['title']}: gold {item['gold']}, "
            f"predicted {', '.join(item['predicted']) or 'none'}"
            + (" (needs a schema change)" if item.get("schema_dependent") else "")
            for item in result.mistyped
        ),
        "",
        "## Predictions that match nothing in gold (check: an error, or something gold lacks)",
        *(f"- {item['title']} [{', '.join(item['predicted'])}]" for item in result.spurious),
        "",
        "## Known distractors extracted",
        *(f"- {title}" for title in result.excluded_hits),
        "",
    ]
    return "\n".join(lines)


def print_summary(result: BenchmarkScore) -> None:
    m = result.metrics
    print(
        f"{result.document_id}: recall {m['recall']:.3f} (core {m['recall_core']:.3f}), "
        f"precision {m['precision']:.3f}, type accuracy {m['type_accuracy']:.3f}, "
        f"typed F1 {m['typed_f1']:.3f}, relationship recall {m['relationship_recall']:.3f}"
    )
    c = result.counts
    if c.get("schema_dependent"):
        print(
            f"  {c['schema_dependent']} gold individuals need a schema change: "
            f"{c['schema_dependent_found']} found, {c['schema_dependent_typed']} typed"
        )


def cmd_score(args: argparse.Namespace) -> int:
    api = Api(args.base_url)
    schema = Schema(api, args.taxonomy, args.reference_source)
    proposal = api.get(f"/api/proposals/{args.proposal}")
    individuals, relationships = predictions_from_proposal(proposal, schema, api)
    result = score(load_gold(args.document), individuals, relationships)
    report = write_report(result, args.label, {"proposal": args.proposal})
    print_summary(result)
    print(f"report: {report}")
    return 0


# ---------------------------------------------------------------- run


def cmd_run(args: argparse.Namespace) -> int:
    if not args.spend:
        raise SystemExit(
            "run extracts the document with the configured LLM, which costs money; "
            "pass --spend to go ahead"
        )
    api = Api(args.base_url)
    schema = Schema(api, args.taxonomy, args.reference_source)
    gold = _gold_json(args.document)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    identifier = f"bench-run-{args.document.replace('_', '-')}-{stamp}"[:64]
    api.post(
        "/api/datasets",
        {
            "taxonomy_id": schema.taxonomy_id,
            "identifier": identifier,
            "title": f"Benchmark run: {gold['document']['title']} ({stamp})",
        },
    )
    source = _add_source(api, schema, identifier, args.document, gold["document"]["title"])
    body: dict[str, Any] = {"dataset": identifier, "skip_boilerplate": not args.keep_boilerplate}
    # What is left out is the registered default (domain/pipelines/selection.py)
    if args.implementation:
        body["implementation_id"] = args.implementation
    if args.configuration:
        body["configuration_ref"] = args.configuration
    started = api.post(f"/api/sources/{source['id']}/extract", body)
    run_id = started["runs"][0]["run_id"]
    print(f"{args.document}: run {run_id} started in dataset {identifier!r}")
    while True:
        last = api.get(f"/api/sources/{source['id']}").get("last_extraction") or {}
        run = next((r for r in last.get("runs", []) if r["run_id"] == run_id), None)
        if run and run["status"] in FINISHED:
            break
        if run and run.get("items_total"):
            print(f"  {run.get('items_done') or 0}/{run['items_total']} chunks", flush=True)
        time.sleep(POLL_SECONDS)
    if run["status"] != "completed" or not run.get("proposal_id"):
        raise ApiError(f"Run {run_id} ended {run['status']} with proposal {run.get('proposal_id')}")
    proposal = api.get(f"/api/proposals/{run['proposal_id']}")
    individuals, relationships = predictions_from_proposal(proposal, schema, api)
    result = score(load_gold(args.document), individuals, relationships)
    # What the run executed with, as the run records it
    stored = api.get(f"/api/pipelines/runs/{run_id}")
    details = {
        "run": run_id,
        "proposal": run["proposal_id"],
        "dataset": identifier,
        "implementation": stored["implementation_id"],
        "configuration": stored["configuration_ref"],
        "model": (stored.get("llm_metadata") or {}).get("model"),
    }
    report = write_report(result, args.label, details)
    print_summary(result)
    print(f"report: {report}")
    print(f"The proposal is left pending in the review queue (dataset {identifier!r}).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)

    def common(sub: argparse.ArgumentParser, server: bool = True) -> None:
        if server:
            sub.add_argument("--base-url", default=DEFAULT_BASE_URL)
            sub.add_argument(
                "--taxonomy", help="Identifier of the taxonomy (default: the gold files' own)"
            )
            sub.add_argument(
                "--reference-source",
                help="The external reference source gold names classes by (default: the gold files' own)",
            )

    validate = commands.add_parser("validate", help="Check the gold files")
    validate.add_argument(
        "--document", action="append", help="A document id (repeatable); all by default"
    )
    validate.set_defaults(func=cmd_validate)

    load = commands.add_parser("load", help="Load gold extractions into the workspace as datasets")
    common(load)
    load.add_argument(
        "--document", action="append", help="A document id (repeatable); all by default"
    )
    load.add_argument(
        "--replace", action="store_true", help="Load again into a dataset emptied by a revert"
    )
    load.set_defaults(func=cmd_load)

    check = commands.add_parser(
        "check", help="Load a gold extraction as an unapplied proposal for a person to check"
    )
    common(check)
    check.add_argument("--document", required=True)
    check.add_argument(
        "--spurious",
        action="store_true",
        help=(
            "Instead, propose what the recorded runs extract that matches nothing in gold, in"
            " the document's gold check dataset (after its gold check is written back)"
        ),
    )
    check.add_argument(
        "--duplicates",
        metavar="SETS_JSON",
        help=(
            "Instead, propose the near-duplicate sets this file names (see duplicate_sets) for a"
            " person to fold together, in the document's gold check dataset"
        ),
    )
    check.add_argument(
        "--attributes",
        action="store_true",
        help=(
            "Instead, propose gold's unchecked attribute values, one per operation with the"
            " passage that states it, in the document's gold check dataset"
        ),
    )
    check.add_argument(
        "--min-runs",
        type=int,
        default=SPURIOUS_MIN_RUNS,
        help=(
            f"With --spurious: only what at least this many recorded runs proposed"
            f" (default {SPURIOUS_MIN_RUNS}; 1 adds the ones a single run proposed)"
        ),
    )
    check.set_defaults(func=cmd_check)

    write_gold = commands.add_parser(
        "write-gold", help="Write a gold check's decisions back to the gold file"
    )
    common(write_gold)
    write_gold.add_argument("--document", required=True)
    write_gold.add_argument("--proposal", required=True, help="The gold check's proposal")
    write_gold.set_defaults(func=cmd_write_gold)

    score_cmd = commands.add_parser("score", help="Score a proposal against a gold extraction")
    common(score_cmd)
    score_cmd.add_argument("--document", required=True)
    score_cmd.add_argument(
        "--proposal", required=True, help="The proposal an extraction run produced"
    )
    score_cmd.add_argument("--label", default="proposal", help="A short name for the report file")
    score_cmd.set_defaults(func=cmd_score)

    run = commands.add_parser(
        "run", help="Extract a benchmark document and score it (calls the LLM)"
    )
    common(run)
    run.add_argument("--document", required=True)
    run.add_argument(
        "--implementation",
        help=(
            "An individual-extraction implementation that can extract a source; the"
            " pipeline's default implementation if omitted"
        ),
    )
    run.add_argument(
        "--configuration",
        help=("One of that implementation's configurations; its default configuration if omitted"),
    )
    run.add_argument(
        "--keep-boilerplate", action="store_true", help="Do not skip boilerplate sections"
    )
    run.add_argument("--label", default="run", help="A short name for the report file")
    run.add_argument("--spend", action="store_true", help="Confirm the run may call the LLM")
    run.set_defaults(func=cmd_run)

    args = parser.parse_args()
    if hasattr(args, "taxonomy"):
        args.taxonomy, args.reference_source = _gold_taxonomy(args.taxonomy, args.reference_source)
    try:
        return args.func(args)
    except ApiError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
