"""
The extraction benchmark's spurious items: what the recorded runs propose that
matches nothing in a document's gold extraction (#1982).

A recorded run is one of the benchmark's committed recordings, replayed free
(scripts/benchmark_replay.py: one per recorded implementation and
configuration), or a saved take of the head-to-head's arms
(scripts/benchmark_external.py: arm A takes 2 and 3, and every take of B,
B-haiku, B-sonnet and R1; A take 1 is a replay of a committed recording, so it
is left out). Each run is scored against the gold extraction with the
benchmark's harness; a prediction it counts as spurious (matching no gold
individual, alias or `excluded` entry) is a candidate. Candidates are
deduplicated by name (the harness's name key): each has the title and class the
runs gave it most often, the runs that proposed it, and the earliest passage
any of them cited.

Some candidates are things gold missed. `extraction_benchmark.py check
--spurious` puts them in front of a person in the gold check, and `write-gold`
writes the verdicts back.
"""

import asyncio
import json
import os
import sys
from collections import Counter
from dataclasses import dataclass, field
from functools import cache

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts import benchmark_external, benchmark_replay
from tests.integration.pipelines._harness.benchmark import (
    Gold,
    Passage,
    Predicted,
    load_gold,
    name_key,
    score,
)
from tests.integration.pipelines._harness.cassettes import CassetteLLMProvider

# The head-to-head arms whose saved takes count as recorded runs. A take 1 is the
# committed recording replayed (benchmark_external.py export-a-take1), so it is skipped.
EXTERNAL_ARMS = ("A", "B", "B-haiku", "B-sonnet", "R1")
SKIPPED_TAKES = {("A", 1)}


@dataclass(frozen=True)
class RecordedRun:
    """One recorded run of a document: its name and the individuals it predicted."""

    name: str
    individuals: tuple[Predicted, ...]


@dataclass
class Candidate:
    """
    A name the recorded runs proposed that matches nothing in gold.

    Attributes:
        title: The title the runs gave it most often (the first seen on a tie)
        classes: The classes they gave it, most often first
        runs: The runs that proposed it, in run order
        passage: The earliest passage any of them cited, if any cited one
    """

    title: str
    classes: list[str] = field(default_factory=list)
    runs: list[str] = field(default_factory=list)
    passage: Passage | None = None


def spurious_candidates(gold: Gold, runs: list[RecordedRun]) -> list[Candidate]:
    """
    The spurious predictions of every run, deduplicated by name, the ones most
    runs proposed first (then by title).
    """
    titles: dict[str, Counter[str]] = {}
    classes: dict[str, Counter[str]] = {}
    found: dict[str, Candidate] = {}
    for run in runs:
        spurious = {item["title"] for item in score(gold, run.individuals).spurious}
        for prediction in run.individuals:
            if prediction.title not in spurious:
                continue
            key = name_key(prediction.title)
            candidate = found.setdefault(key, Candidate(prediction.title))
            titles.setdefault(key, Counter())[prediction.title] += 1
            classes.setdefault(key, Counter()).update(prediction.class_refs)
            if run.name not in candidate.runs:
                candidate.runs.append(run.name)
            for passage in prediction.evidence:
                if candidate.passage is None or passage.start < candidate.passage.start:
                    candidate.passage = passage
    for key, candidate in found.items():
        candidate.title = titles[key].most_common(1)[0][0]
        candidate.classes = [c for c, _ in classes[key].most_common()]
    return sorted(found.values(), key=lambda c: (-len(c.runs), c.title.lower()))


@cache
def _ontology() -> benchmark_replay.BenchmarkOntology:
    return benchmark_replay.benchmark_ontology()


def _replays(document_id: str) -> list[RecordedRun]:
    """Every committed recording of the document, replayed (no network)."""
    runs = []
    for target in benchmark_replay.recorded_targets():
        path = benchmark_replay.cassette_path(document_id, target)
        if not path.exists():
            continue
        provider = CassetteLLMProvider(path)
        individuals, _ = asyncio.run(
            # Only the individuals are read, so the attribute values are not asked for
            benchmark_replay.extract_document(
                _ontology(), provider, document_id, target, attribute_fill=False
            )
        )
        if provider.misses:
            raise SystemExit(
                f"The {target.implementation} recording of {document_id} is stale: "
                "replay it (scripts/benchmark_replay.py) and record it again"
            )
        runs.append(
            RecordedRun(
                f"replay {target.implementation}/{target.configuration}", tuple(individuals)
            )
        )
    return runs


def _takes(gold: Gold) -> list[RecordedRun]:
    """The head-to-head's saved takes of the document that count as recorded runs."""
    classes, predicates = benchmark_external.catalog()
    class_refs, predicate_ids = {c["ref"] for c in classes}, {p["identifier"] for p in predicates}
    runs = []
    for arm in EXTERNAL_ARMS:
        folder = benchmark_external.EXTERNAL_DIR / arm / gold.document_id
        for path in sorted(folder.glob("take*.json")):
            take = json.loads(path.read_text(encoding="utf-8"))
            if take.get("failed") or (arm, take["take"]) in SKIPPED_TAKES:
                continue
            individuals, _, _ = benchmark_external.predictions(
                take, gold.source_text, class_refs, predicate_ids
            )
            runs.append(RecordedRun(f"{arm} take {take['take']}", tuple(individuals)))
    return runs


def recorded_runs(document_id: str) -> list[RecordedRun]:
    """The document's recorded runs: the replayed recordings, then the saved takes."""
    return _replays(document_id) + _takes(load_gold(document_id))
