"""
How many gold relationships of the benchmark documents join individuals that
no chunk holds together, so the per-chunk relate step can never propose them
(#1572). Free: it reads the gold and the recorded single_call answers, and
makes no LLM call.

Each document is chunked as a run chunks it (markdown headings, the
boilerplate skip, chunk_text). Two ways of placing an individual in chunks:

- by gold evidence: in every chunk a passage of its gold evidence overlaps;
- as single_call places it: its recorded find-individuals answer is read with
  single_call's own code (sections, parse_individuals, _placements: the chunk
  of its passage and every chunk of its section that names it as written),
  and matched to gold with the benchmark's matcher.

A gold relationship is cross-chunk when no chunk holds both its ends. For
single_call it is counted only when both ends were found. ``reach`` counts,
for a carry_individuals cap, the cross-chunk relationships a chunk holding
their gold evidence and one end could relate when it also lists that many
individuals of earlier chunks, the nearest chunk's first.

Usage (from local-server/, venv active):
    python scripts/benchmark_cross_chunk.py
    python scripts/benchmark_cross_chunk.py --cassettes \
        tests/integration/fixtures/cassettes/pre_review_benchmark/off/take2
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adapters.sources.readers import MarkdownReader
from domain.extraction.chunking import Chunk, Heading, chunk_text
from domain.extraction.find_then_type import _json_object
from domain.extraction.section_filter import skipped_sections
from domain.extraction.single_call import parse_individuals
from domain.pipelines.individual_extraction.single_call import _placements, sections
from tests.integration.pipelines._harness.benchmark import (
    BENCHMARK_DIR,
    Passage,
    Predicted,
    benchmark_documents,
    load_gold,
    match_individuals,
    named_groups,
)

CASSETTES = Path(__file__).parent.parent / (
    "tests/integration/fixtures/cassettes/extraction_benchmark_single_call"
)
CAPS = (10, 20, 30, 50, 100, None)


def chunks_of(text: str, headings: list[Heading]) -> list[Chunk]:
    """The chunks a run on a source reads, the boilerplate skipped."""
    skipped = skipped_sections(text, page_starts=[], headings=headings, pages=None)
    return chunk_text(
        text, page_starts=[], headings=headings, skip=[(s.start, s.end) for s in skipped]
    )


def overlapping(chunks: list[Chunk], passages: list[dict[str, Any]]) -> set[int]:
    """The chunks any of the passages overlap."""
    return {c.index for c in chunks for p in passages if p["start"] < c.end and p["end"] > c.start}


def single_call_placements(
    document: str, cassettes: Path, text: str, chunks: list[Chunk]
) -> tuple[dict[str, set[int]], list[set[int]], dict[str, set[int]]]:
    """
    Where single_call placed each gold individual it found, on its recorded
    answers: (gold key -> chunks, each found individual's chunks, gold key ->
    the found individuals that are it).
    """
    texts = [text[c.start : c.end] for c in chunks]
    groups = sections(text, chunks)
    recorded = json.loads((cassettes / f"{document}.json").read_text())
    answers = [
        _json_object(r["content"]) for r in recorded.values() if '"individuals"' in r["content"]
    ]
    predicted: list[Predicted] = []
    placed: list[set[int]] = []
    for answer in answers:
        content = json.dumps(answer)
        classes = {
            str(i.get("class", "")).lower(): str(i.get("class", "")) for i in answer["individuals"]
        }

        def quotes_found(members: list[int]) -> int:
            section = text[chunks[members[0]].start : chunks[members[-1]].end]
            found, _ = parse_individuals(content, section, classes)
            return sum(f.mention.start is not None for f in found)

        # The section an answer read: the one most of its quotes are in
        members = max(groups, key=quotes_found)
        offset = chunks[members[0]].start
        found, _ = parse_individuals(content, text[offset : chunks[members[-1]].end], classes)
        for individual in found:
            mention = individual.mention
            evidence: tuple[Passage, ...] = ()
            if mention.start is not None and mention.end is not None:
                evidence = (Passage(offset + mention.start, offset + mention.end),)
            predicted.append(Predicted(mention.name, (individual.class_ref,), evidence))
            placed.append({i for i, _ in _placements(mention, offset, members, chunks, texts)})
    gold = load_gold(document)
    owners: dict[str, set[int]] = {}
    for index, individual in match_individuals(gold, predicted).items():
        owners.setdefault(individual.key, set()).add(index)
    # Duplicates under a gold individual's name are placed too, and merge with it
    for key, indexes in named_groups(gold, predicted).items():
        owners.setdefault(key, set()).update(indexes)
    where = {key: set().union(*(placed[i] for i in indexes)) for key, indexes in owners.items()}
    return where, placed, owners


def carried(placed: list[set[int]], chunk: int, cap: int | None) -> set[int]:
    """The found individuals a chunk's relate call carries, at most ``cap``."""
    earlier = [
        (max(i for i in chunks if i < chunk), -index, index)
        for index, chunks in enumerate(placed)
        if chunks and min(chunks) < chunk and chunk not in chunks
    ]
    ordered = [index for *_, index in sorted(earlier, reverse=True)]
    return set(ordered if cap is None else ordered[:cap])


def measure(document: str, cassettes: Path) -> dict[str, Any]:
    """One document's counts."""
    source = MarkdownReader().read((BENCHMARK_DIR / document / "source.md").read_bytes())
    headings = [Heading(start=h.start, title=h.title, level=h.level) for h in source.headings]
    chunks = chunks_of(source.text, headings)
    raw = json.loads((BENCHMARK_DIR / document / "gold.json").read_text())
    relationships = raw["relationships"]

    by_evidence = {i["key"]: overlapping(chunks, i["evidence"]) for i in raw["individuals"]}
    cross_by_evidence = [
        r for r in relationships if not by_evidence[r["source"]] & by_evidence[r["target"]]
    ]

    where, placed, owners = single_call_placements(document, cassettes, source.text, chunks)
    both = [r for r in relationships if r["source"] in where and r["target"] in where]
    cross = [r for r in both if not where[r["source"]] & where[r["target"]]]
    reach = {}
    for cap in CAPS:
        reachable = 0
        for r in cross:
            ends = ((r["source"], r["target"]), (r["target"], r["source"]))
            reachable += any(
                chunk in where[here] and owners[there] & carried(placed, chunk, cap)
                for chunk in overlapping(chunks, r["evidence"])
                for here, there in ends
            )
        reach[cap] = reachable
    return {
        "document": document,
        "chunks": len(chunks),
        "gold": len(relationships),
        "cross_by_evidence": len(cross_by_evidence),
        "both_found": len(both),
        "cross": len(cross),
        "reach": reach,
        "cross_relationships": [(r["source"], r["predicate"], r["target"]) for r in cross],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--cassettes", type=Path, default=CASSETTES)
    parser.add_argument("--list", action="store_true", help="list the cross-chunk relationships")
    args = parser.parse_args()
    rows = [
        measure(d, args.cassettes)
        for d in benchmark_documents()
        if (args.cassettes / f"{d}.json").exists()
    ]
    print(
        f"{'document':24} {'chunks':>6} {'gold':>5} {'by evidence':>11}"
        f" {'both found':>10} {'cross':>5}  reach by cap {list(CAPS)}"
    )
    for row in rows:
        print(
            f"{row['document']:24} {row['chunks']:6} {row['gold']:5} {row['cross_by_evidence']:11}"
            f" {row['both_found']:10} {row['cross']:5}  {list(row['reach'].values())}"
        )
    gold = sum(r["gold"] for r in rows)
    both = sum(r["both_found"] for r in rows)
    cross = sum(r["cross"] for r in rows)
    by_evidence = sum(r["cross_by_evidence"] for r in rows)
    print(
        f"by gold evidence: {by_evidence} of {gold} gold relationships cross chunks"
        f" ({by_evidence / gold:.1%})"
    )
    print(
        f"as single_call placed them: {cross} of {both} with both ends found ({cross / both:.1%}),"
        f" {cross / gold:.1%} of all gold, on {sum(1 for r in rows if r['cross'])} of"
        f" {len(rows)} documents"
    )
    reach = {cap: sum(r["reach"][cap] for r in rows) for cap in CAPS}
    print("reachable with carry_individuals at each cap:", reach)
    if args.list:
        for row in rows:
            for relationship in row["cross_relationships"]:
                print(row["document"], *relationship)
    return 0


if __name__ == "__main__":
    sys.exit(main())
