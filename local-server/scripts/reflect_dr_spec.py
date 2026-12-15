#!/usr/bin/env python3
"""
Run the schema relationship reflection pipeline on the dr-spec demo taxonomy (#2213).

The run makes the proposal a person reviews blind (#2214) before the advocates
are measured on it (#2198). It runs on fresh databases: the app runs in this
process against the databases CONFIG_PATH's config names, relative to the
working directory, so run it from an empty folder outside the workspace.

Usage (from that folder, with the server's venv):
    python .../reflect_dr_spec.py migrate
    python .../reflect_dr_spec.py estimate [--scope SCHEME ...]
    python .../reflect_dr_spec.py run --scope SCHEME --spend
    python .../reflect_dr_spec.py refine --scope SCHEME --spend

`migrate` brings the folder's databases to the schema's head (run_migrations.py
takes relative paths from local-server/, the app from the working directory).
`estimate` loads the dr-spec demo dataset when the databases don't hold it,
then builds every sorting prompt the run would send (the evidence pack and
the three questions per relationship type, as the pipeline builds them) and
counts it, per scheme, with no model call. `run` asks the decision model and
proposes the change plan; it needs --spend and an Anthropic key in the config.

`refine` runs definition refinement in its scoped mode instead (definition
enrichment, its default configuration): one call per class of the scheme, each
changed class one update in one proposal. It records tokens, not dollars, so
its cost is worked out here from the model's prices.

The decision model is the configured default when there is one, else Claude
Sonnet 5.5 through the LLM provider (the fallback config.example.json gives
the default instance), priced so that the run records its cost.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

SERVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_DIR))

from adapters.decision.llm import SYSTEM_PROMPT, build_user_prompt  # noqa: E402
from config import DecisionModelInstanceConfig, DecisionModelsConfig  # noqa: E402
from domain.ontology.evidence import (  # noqa: E402
    ContextPolicy,
    EvidencePackBuilder,
    taxonomy_predicate_catalog,
)
from domain.ontology.ports import OntologyRepository  # noqa: E402
from domain.pipelines.schema_relationship_reflection.configurations.default import (  # noqa: E402
    get_default_config,
)
from domain.pipelines.schema_relationship_reflection.questions import (  # noqa: E402
    RelationshipCatalog,
    sorting_questions,
)
from scripts.benchmark_external import PRICES  # noqa: E402
from scripts.run_migrations import run_migrations  # noqa: E402

DATASET = "dr-spec"
MODEL = "claude-sonnet-5-5"
INSTANCE = "llm-sonnet"
# Characters a token, for English prose and JSON (a conservative count)
CHARS_PER_TOKEN = 3.5
# Output tokens an answer takes: three distributions over at most 13 options
OUTPUT_TOKENS = (250, 600)


def sonnet_decision_models() -> DecisionModelsConfig:
    """Sonnet 5.5 through the LLM provider, priced so answers carry their cost."""
    rate_in, _write, _read, rate_out = PRICES[MODEL]
    return DecisionModelsConfig(
        default=INSTANCE,
        models={
            INSTANCE: DecisionModelInstanceConfig(
                adapter="llm",
                model=MODEL,
                price_per_mtok_in=rate_in,
                price_per_mtok_out=rate_out,
            )
        },
    )


def prompt_tokens(evidence: str, questions: Mapping[str, Any]) -> int:
    """Input tokens of one decision call: the system prompt and the state with the questions."""
    chars = len(SYSTEM_PROMPT) + len(build_user_prompt(evidence, questions))
    return round(chars / CHARS_PER_TOKEN)


def scheme_prompts(repo: OntologyRepository, taxonomy_id: str) -> dict[str, list[int]]:
    """Each scheme's relationship types (by their domain's scheme) and their prompt sizes."""
    predicates = taxonomy_predicate_catalog(repo, taxonomy_id)
    catalog = RelationshipCatalog.for_taxonomy(repo, taxonomy_id, predicates)
    builder = EvidencePackBuilder(repo, predicates)
    config = get_default_config()
    policy = ContextPolicy(config["context_policy"])
    schemes: dict[str, list[int]] = {}
    for prop in catalog.relationship_types:
        scheme_id = catalog.classes[prop.domain_class_id or ""].concept_scheme_id
        scheme = repo.get_concept_scheme(scheme_id)
        name = scheme.identifier if scheme and scheme.identifier else scheme_id
        sq = sorting_questions(prop, catalog, top=int(config["top"]))
        pack = builder.build_for_relationship_type(prop.id, policy)
        schemes.setdefault(name, []).append(prompt_tokens(pack.text, sq.questions))
    return schemes


def projected_cost(tokens_in: Iterable[int]) -> tuple[float, float]:
    """Low and high cost in dollars of one call per prompt."""
    rate_in, _write, _read, rate_out = PRICES[MODEL]
    sizes = list(tokens_in)
    base = sum(sizes) * rate_in / 1e6
    low, high = (len(sizes) * out * rate_out / 1e6 for out in OUTPUT_TOKENS)
    return base + low, base + high


def estimate_table(schemes: Mapping[str, list[int]]) -> str:
    """A table of types, input tokens and projected cost per scheme, and the total."""
    rows = ["| scheme | relationship types | input tokens | cost (low-high) |", "|---|---|---|---|"]
    for name, sizes in sorted(schemes.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        low, high = projected_cost(sizes)
        rows.append(f"| {name} | {len(sizes)} | {sum(sizes):,} | ${low:.2f}-{high:.2f} |")
    every = [s for sizes in schemes.values() for s in sizes]
    low, high = projected_cost(every)
    rows.append(f"| all | {len(every)} | {sum(every):,} | ${low:.2f}-{high:.2f} |")
    return "\n".join(rows)


def _client(spend: bool) -> Any:
    """The app, started in this process against CONFIG_PATH's databases (relative to here)."""
    if not os.getenv("CONFIG_PATH"):
        raise SystemExit("Set CONFIG_PATH; run from an empty folder outside the workspace")
    if Path.cwd().resolve() == SERVER_DIR:
        raise SystemExit("Run from an empty folder, not local-server/: the databases go here")
    # Imported here: importing the app builds it, which only the commands that run it need
    from fastapi.testclient import TestClient

    from app import app
    from config import get_settings

    settings = get_settings()
    if spend and settings.decision_models.default is None:
        settings.decision_models = sonnet_decision_models()
    # The request guard answers local hosts only
    return TestClient(app, base_url="http://127.0.0.1")


def _ok(response: Any) -> Any:
    if response.status_code >= 400:
        raise SystemExit(f"{response.request.method} {response.request.url}: {response.text}")
    return response.json()


def _taxonomy_id(client: Any) -> str:
    """The dr-spec taxonomy, loaded from the demo dataset when it isn't there."""
    found = _find_taxonomy(client)
    if found is None:
        _ok(client.post(f"/api/v1/admin/demo-datasets/{DATASET}/load"))
        found = _find_taxonomy(client)
    if found is None:
        raise SystemExit(f"The {DATASET} demo dataset made no dr_spec taxonomy")
    return found


def _find_taxonomy(client: Any) -> str | None:
    listed = _ok(client.get("/api/taxonomies"))
    items = listed["items"] if isinstance(listed, dict) else listed
    return next((t["id"] for t in items if t.get("identifier") == "dr_spec"), None)


def cmd_migrate(args: argparse.Namespace) -> int:
    if Path.cwd().resolve() == SERVER_DIR:
        raise SystemExit("Run from an empty folder, not local-server/: the databases go here")
    from config import get_settings

    database = get_settings().database
    urls = {
        "local": f"sqlite:///{Path(database.local_db_path).resolve()}",
        "operations": f"sqlite:///{Path(database.operations_db_path).resolve()}",
    }
    for name, url in urls.items():
        print(f"{name}: {url}")
        code = run_migrations(name, ["upgrade", "head"], local_db_url=url, operations_db_url=url)
        if code:
            return code
    return 0


def cmd_estimate(args: argparse.Namespace) -> int:
    with _client(spend=False) as client:
        taxonomy_id = _taxonomy_id(client)
        schemes = scheme_prompts(client.app.state.ontology_repo, taxonomy_id)
    if args.scope:
        schemes = {name: sizes for name, sizes in schemes.items() if name in args.scope}
    print(f"Taxonomy {taxonomy_id}; decision model {MODEL}, one call per relationship type")
    print(estimate_table(schemes))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    if not args.spend:
        raise SystemExit("run makes paid calls: pass --spend once the estimate is approved")
    out = Path(args.out)
    with _client(spend=True) as client:
        taxonomy_id = _taxonomy_id(client)
        run = _ok(
            client.post(
                "/api/pipelines/schema_relationship_reflection/run",
                json={"taxonomy_id": taxonomy_id, "scope": args.scope},
            )
        )
    result = run.get("output_summary") or {}
    summary = {
        "run_id": run.get("id"),
        "scope": args.scope,
        "relationship_types": result.get("relationship_types"),
        "outcomes": result.get("outcomes"),
        "plan_kinds": result.get("plan_kinds"),
        "operations": result.get("operations"),
        "refused_operations": len(result.get("refused_operations") or []),
        "error_count": result.get("error_count"),
        "proposal_id": result.get("proposal_id"),
        "cost_usd": result.get("cost_usd"),
        "llm_metadata": run.get("llm_metadata"),
    }
    out.write_text(json.dumps(summary, indent=1))
    # Counts and ids only: what the operations propose stays unread until the blind review
    print(json.dumps({k: v for k, v in summary.items() if k != "llm_metadata"}, indent=1))
    return 0


def tokens_cost(model: str, tokens_in: int, tokens_out: int) -> float | None:
    """Dollars for the tokens at the model's prices, or None for a model not priced here."""
    if model not in PRICES:
        return None
    rate_in, _write, _read, rate_out = PRICES[model]
    return round((tokens_in * rate_in + tokens_out * rate_out) / 1e6, 6)


def cmd_refine(args: argparse.Namespace) -> int:
    if not args.spend:
        raise SystemExit("refine makes paid calls: pass --spend once the estimate is approved")
    out = Path(args.out)
    with _client(spend=False) as client:
        taxonomy_id = _taxonomy_id(client)
        run = _ok(
            client.post(
                "/api/pipelines/schema_node_definition_refinement/run",
                json={"taxonomy_id": taxonomy_id, "scope": args.scope},
            )
        )
    result = run.get("output_summary") or {}
    llm = run.get("llm_metadata") or {}
    summary = {
        "run_id": run.get("id"),
        "scope": args.scope,
        "classes": result.get("classes"),
        "operations": result.get("proposed"),
        "unchanged": result.get("unchanged"),
        "refused_operations": len(result.get("refused") or []),
        "error_count": result.get("error_count"),
        "proposal_id": result.get("proposal_id"),
        "model": llm.get("model"),
        "cost_usd": tokens_cost(
            str(llm.get("model")), int(llm.get("tokens_in") or 0), int(llm.get("tokens_out") or 0)
        ),
        "llm_metadata": llm,
    }
    out.write_text(json.dumps(summary, indent=1))
    # Counts and ids only: what the operations propose stays unread until the blind review
    print(json.dumps({k: v for k, v in summary.items() if k != "llm_metadata"}, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("migrate", help="bring this folder's databases to the schema's head")
    estimate = sub.add_parser("estimate", help="count the prompts per scheme; no model call")
    estimate.add_argument("--scope", nargs="*", help="only these schemes")
    run = sub.add_parser("run", help="run the pipeline on one scheme (paid)")
    run.add_argument("--scope", required=True, help="the scheme identifier, e.g. security")
    run.add_argument("--out", default="run.json", help="where the run's counts go")
    run.add_argument("--spend", action="store_true", help="allow the paid calls")
    refine = sub.add_parser("refine", help="definition refinement on one scheme (paid)")
    refine.add_argument("--scope", required=True, help="the scheme identifier, e.g. security")
    refine.add_argument("--out", default="refine.json", help="where the run's counts go")
    refine.add_argument("--spend", action="store_true", help="allow the paid calls")
    args = parser.parse_args(argv)
    commands = {
        "migrate": cmd_migrate,
        "estimate": cmd_estimate,
        "run": cmd_run,
        "refine": cmd_refine,
    }
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
