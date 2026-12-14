---
date: 2026-12-05
kind: experiment
implementations: [single_call, find_then_type]
models: [claude-opus-5-5, claude-haiku-5-5]
takes: 1
cost_usd: null
verdict: n/a
reproducible: yes
---

# The ten-document benchmark (2026-12-05)

## Question

How do the two runnable implementations score once the benchmark grows from three documents to
ten (#1968), with every gold file checked by a person? This sets the baseline the next experiments
are measured against; it compares nothing with anything.

## Decision rule (set in advance)

None: a measurement, not a comparison. One take per implementation and document was approved for
the seven new documents; the three earlier documents keep their committed recordings.

## Method

- Implementations, configurations, models: `single_call` with its benchmark configuration on
  Claude Opus 5.5 (individuals and the relate step); `find_then_type` with its benchmark
  configuration on Claude Haiku 5.5.
- Documents: dev `aosa_llvm`, `edit_check`, `gitlab_architecture`, `mastodon_overview`,
  `mastodon_scaling`, `software_architecture`, `software_design_pattern`, `wikimedia_enterprise`;
  holdout `microservices`, `activitypub`. Gold as committed on 2026-12-13: every file checked by a
  person, and the spurious items of `gitlab_architecture` and `wikimedia_enterprise` checked too
  (836 individuals since the near duplicates were folded on 2026-12-14, 376 core, 395 relationships). See the
  [benchmark README](../../../local-server/tests/integration/fixtures/pipelines/extraction_benchmark/README.md).
- Takes: one per document (2026-12-05; `single_call` on `activitypub` recorded again on
  2026-12-07). The three earlier documents replay the recordings already committed (2026-11-14 and
  2026-11-17).
- Cost: not recorded. The seven new recordings hold 45 calls, 0.99M input and 0.14M output tokens
  for `single_call` (Opus 5.5), and 1,278 calls, 24.7M input and 0.40M output tokens for
  `find_then_type` (Haiku 5.5).

## Results

One take each. Split means over all ten documents, replayed from the recordings. Re-scored on
2026-12-14, after the near duplicates in the `gitlab_architecture` and `wikimedia_enterprise` gold
were folded into aliases (#2155; 849 individuals became 836): dev typed F1 moved from 0.574 to
0.576 (`single_call`) and 0.367 to 0.368 (`find_then_type`), found F1 from 0.603 to 0.609 and
0.418 to 0.419; the holdout did not change.

| implementation | dev typed F1 | dev found F1 | dev precision / recall | dev relationship recall | holdout typed F1 | holdout found F1 | holdout relationship recall |
|---|---|---|---|---|---|---|---|
| `single_call` | 0.576 | 0.609 | 0.667 / 0.602 | 0.288 | 0.581 | 0.652 | 0.107 |
| `find_then_type` | 0.368 | 0.419 | 0.549 / 0.374 | 0.064 | 0.219 | 0.243 | 0.000 |

Dev typed F1 per document:

| document | `single_call` | `find_then_type` |
|---|---|---|
| `aosa_llvm` | 0.587 | 0.161 |
| `edit_check` | 0.384 | 0.350 |
| `gitlab_architecture` | 0.721 | 0.596 |
| `mastodon_overview` | 0.810 | 0.667 |
| `mastodon_scaling` | 0.695 | 0.484 |
| `software_architecture` | 0.600 | 0.162 |
| `software_design_pattern` | 0.138 | 0.000 |
| `wikimedia_enterprise` | 0.676 | 0.522 |

The holdout is reported only as its means.

- **`single_call` leads by about 0.21 typed F1 on dev and 0.36 on the holdout**, more than the
  three-document benchmark showed (0.09 dev, 0.13 holdout, one take each).
- **`find_then_type` proposes nothing on `software_design_pattern`, because its typing stage
  answers "none" to every mention** (#2151; see [below](#why-find_then_type-proposes-nothing-on-software_design_pattern)).
  Its find stage surfaced 14 of the 20 gold individuals.
- **`software_design_pattern` is hard for both.** Its gold shrank from 28 to 20 when the reviewer
  excluded ten pattern categories as a schema gap, and `single_call`'s precision there is 0.09: 9 of
  every 10 things it proposes match nothing in gold.

### Why `find_then_type` proposes nothing on `software_design_pattern`

Found on 2026-12-14 (#2151) by replaying the recording, free. The recording's 142 calls are 4 find
calls, one per chunk, and 138 typing calls, one per distinct mention. All 138 typing answers are
`{"class": "none"}`, so no typing triple is made, the relate stage has nothing to relate, and the
plan is empty. The individuals are not lost in merging or planning: replayed with every mention
typed as one class, the same run plans 136 creates.

It is not a defect in what the stage is sent. Each typing prompt holds the whole class catalog,
including the classes gold uses (`motivation.value`, `motivation.assessment`, `motivation.meaning`,
`motivation.stakeholder`), a passage around the mention, and the mention's quote. Claude Haiku 5.5
declined them all, the 14 that name a gold individual among them: "Patterns speed up development"
(gold `motivation.value`), "Inappropriate use increases complexity" and "No single standard
documentation format" (`motivation.assessment`), "Software design pattern" (`motivation.meaning`).
The typing rule asks for "none" when a mention is "a passing example, a generic term, or a repeat
of a heading", and in an encyclopedia article about a kind of software practice, rather than about
one system, the model reads nearly every mention as a generic term. Most of the mentions are items
the gold excludes (84 of the 136: the catalogued pattern names, a schema gap, and the people, books
and conferences of its history), but the model declined the rest too.

The same reading costs `find_then_type` most of its recall on the other general documents. Gold
individuals the find stage surfaced (scored with every mention typed as one class, relationships
left out) against those still matched after typing, from the recordings:

| document | gold | surfaced by find | kept after typing | kept |
|---|---|---|---|---|
| `gitlab_architecture` | 151 | 98 | 90 | 92% |
| `edit_check` | 73 | 47 | 37 | 79% |
| `mastodon_scaling` | 78 | 54 | 41 | 76% |
| `wikimedia_enterprise` | 124 | 85 | 60 | 71% |
| `mastodon_overview` | 20 | 18 | 12 | 67% |
| `activitypub` (holdout) | 135 | 82 | 34 | 41% |
| `aosa_llvm` | 89 | 48 | 14 | 29% |
| `software_architecture` | 86 | 57 | 9 | 16% |
| `microservices` (holdout) | 73 | 56 | 9 | 16% |
| `software_design_pattern` | 20 | 14 | 0 | 0% |

The documents about one product or deployment keep two-thirds or more of what was found. The
three encyclopedia articles keep a sixth or less, and the specification and the LLVM chapter, which
spends much of its length on compilers in general, fall in between. This is the known limit
"typing says none too often" ([current state](../README.md#what-we-know)) at its strongest. The
typing-catalog experiments found on three documents that rewording the rule recovers misses but
mistypes many of them ([2026-11-14](2026-11-14-typing-catalog-experiments.md)). Changing the rule
or the typing model needs new recordings; whether `find_then_type` is worth that is for #1969,
which decides which implementations stay. The find stage surfaces more of
this document's gold (0.70) than `single_call` matches (0.30), so the loss sits in one stage.
These are one take of typing: re-typing with nothing changed flipped about one answer in six
between a class and "none" on the first three documents, so the per-document shares above are
rough, though 138 declines out of 138 is unlikely to be noise.

## Limits

- One take per document. The noise threshold in [the current state](../README.md#how-quality-is-measured)
  was set on three documents; ten will move it.
- The numbers are not comparable with the earlier pinned scores, which were over three documents
  with `wikimedia_enterprise` as the holdout (`single_call` 0.535 dev / 0.618 holdout typed F1,
  `find_then_type` 0.446 / 0.484).
- The gold was drafted by models before a person checked it, and a few accepted spurious items are
  near duplicates of each other, which lowers recall a little for any run.

## Verdict

n/a. These are the pinned scores of the committed recordings (`COMMITTED_SCORES` in
`local-server/tests/integration/pipelines/test_extraction_benchmark_replay.py`) from 2026-12-13.

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_replay.py --implementation single_call
python scripts/benchmark_replay.py --implementation find_then_type
```

The table of what typing keeps, from the same recordings (paste into `python -` from
`local-server/`; it types every found mention as one class and relates nothing):

```python
import asyncio
from domain.extraction.entities import TripleExtractionResult, TypingResult
from domain.extraction.services import ExtractionService
from scripts.benchmark_replay import (
    benchmark_ontology, cassette_path, extract_document, replay_document, resolve_target)
from tests.integration.pipelines._harness.benchmark import benchmark_documents, load_gold, score
from tests.integration.pipelines._harness.cassettes import CassetteLLMProvider

class EveryMentionTyped(ExtractionService):
    def type_mention(self, *args, **kwargs):  # every mention gets one class
        return TypingResult("motivation.meaning", 1.0, {})
    def relate(self, *args, **kwargs):  # no relationships
        return TripleExtractionResult(triples=[], warnings=[], metadata={})

target, ontology = resolve_target("find_then_type"), benchmark_ontology()
for doc in benchmark_documents():
    provider = CassetteLLMProvider(cassette_path(doc, target))
    found = asyncio.run(extract_document(ontology, provider, doc, target, EveryMentionTyped))
    surfaced = score(load_gold(doc), *found).counts["matched"]
    kept = asyncio.run(replay_document(doc, target, ontology)).score.counts["matched"]
    print(doc, surfaced, kept)
```

## Links

- Pull requests: #1968's (the benchmark's growth, its gold checks and these recordings)
- Issues: #2151 (why `find_then_type` proposes nothing on `software_design_pattern`)
- Ledger entries: the `baseline_reset` of 2026-12-13
