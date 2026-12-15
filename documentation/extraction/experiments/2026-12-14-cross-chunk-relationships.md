---
date: 2026-12-14
kind: experiment
implementations: [single_call]
models: []
takes: 1
cost_usd: 0
verdict: inconclusive
reproducible: yes
---

# Relationships between individuals in different chunks (2026-12-14)

Paths below are under `local-server/`. Harness: `scripts/benchmark_cross_chunk.py`. No model was called: the page counts from the gold and from `single_call`'s recorded answers.

**In short:** on the ten benchmark documents, 64 of 395 gold relationships (16.2%) join two individuals that `single_call` found but placed in no common chunk, so its per-chunk relate step can never propose them. That is 29.6% of the 216 gold relationships whose two ends it found, on 7 of the 10 documents. Two more recorded takes on three documents give 22.6% and 23.6%. Listing up to 50 individuals of earlier chunks in each chunk's relate call would put 46 of the 64 within its reach. That option is now a configuration setting, `carry_individuals`, off by default. Whether it pays off needs paid takes, which this page does not have.

## Question

Chunked extraction reads relationships chunk by chunk, and each relate call sees only the individuals placed in its chunk (#1572). A relationship between an individual named in one chunk and one named only in another is never proposed. How often does that happen on the benchmark? If rarely, the issue can wait. If often, build the cheapest of the issue's options: carry a short list of the individuals already found into each later chunk's relate call.

## Decision rule (set in advance)

Set by the owner's plan of 2026-12-14, before counting:

- **Rare**, and #1572 moves to a later milestone: under 5% of gold relationships cross chunks, or they do so on only one or two documents.
- **Common**, and the cheapest option is built: otherwise.

The count is a free measurement. It cannot say whether carrying individuals helps. That needs three paid takes with the setting on, scored against the takes on record (see [Verdict](#verdict)).

## Method

- Documents: the ten person-checked benchmark documents, dev and holdout together (no tuning is done here).
- Chunking: as a run on a source does it: markdown headings, the boilerplate skip, `chunk_text` at 8,000 characters (`domain/extraction/chunking.py`).
- Placing an individual in chunks, two ways:
  - **by gold evidence**: every chunk a passage of its gold evidence overlaps. This ignores what the extractor found.
  - **as `single_call` places it**: the recorded find-individuals answers (`tests/integration/fixtures/cassettes/extraction_benchmark_single_call/`, one take) are read with `single_call`'s own code, which places an individual in the chunk of its passage and in every chunk of its section that names it as written. The found individuals are matched to gold with the benchmark's matcher, duplicates included.
- A gold relationship is **cross-chunk** when no chunk holds both its ends. For `single_call` only relationships whose two ends were found count, since the others are lost to the individuals, not to chunking.
- **Reach** of the carry option: a cross-chunk relationship counts as reachable when a chunk holding its gold evidence holds one end, and the other end is among the individuals carried from earlier chunks (nearest chunk first, at most the cap).
- Cost: $0.

## Results

One take (the `single_call` recordings of 2026-12-05):

| document | chunks | gold relationships | cross-chunk by gold evidence | both ends found by `single_call` | cross-chunk as `single_call` placed them |
|---|---:|---:|---:|---:|---:|
| activitypub | 12 | 38 | 12 | 23 | 16 |
| aosa_llvm | 7 | 43 | 13 | 19 | 7 |
| edit_check | 6 | 45 | 20 | 28 | 14 |
| gitlab_architecture | 7 | 83 | 31 | 71 | 9 |
| mastodon_overview | 1 | 8 | 0 | 7 | 0 |
| mastodon_scaling | 4 | 39 | 5 | 28 | 4 |
| microservices | 3 | 33 | 6 | 3 | 0 |
| software_architecture | 5 | 43 | 0 | 12 | 9 |
| software_design_pattern | 4 | 8 | 1 | 0 | 0 |
| wikimedia_enterprise | 4 | 55 | 17 | 25 | 5 |
| **total** | | **395** | **105 (26.6%)** | **216** | **64 (29.6% of 216; 16.2% of 395)** |

By gold evidence alone, 105 relationships (26.6%) cross chunks on 8 documents. `single_call` already reduces that by placing an individual in every chunk that names it, not only where its passage is. Even so, 64 relationships stay out of reach of every relate call on 7 documents. In `edit_check`, 12 of the 14 are drivers, assessments and outcomes that influence or realize goals stated in the opening section. Elsewhere they are mostly parts and operations described in one section and related to something named in another: ActivityPub's outbox operations and the outbox, the properties of an actor, GitLab Shell and GitLab Rails.

Two more recorded `single_call` takes (the pre-review experiment's "off" arm, three documents):

| take | cross-chunk / both ends found | of all gold |
|---|---:|---:|
| take 2 | 26 / 110 (23.6%) | 14.2% |
| take 3 | 28 / 124 (22.6%) | 15.3% |

How many of the 64 a relate call could reach if it also listed individuals of earlier chunks, by the most it lists:

| cap | 10 | 20 | 30 | 50 | 100 | none |
|---|---:|---:|---:|---:|---:|---:|
| reachable | 15 | 29 | 38 | 46 | 51 | 53 |

The other 11 have their gold evidence in a chunk that holds neither end, or only an end placed in a later chunk. A cap of 50 adds at most about 50 short lines to a relate prompt. Uncapped, the last chunk of `activitypub` would list 225.

## Limits

- One take for the ten documents. The two extra takes cover only three documents.
- "Reachable" is an upper bound. It says that the relate call would see both ends and the passage, not that the model would state the relationship. More individuals in the prompt may also add wrong relationships.
- Gold evidence marks one passage per relationship. A relationship stated in several places may be reachable from a chunk this count does not look at.
- The count caps over found individuals, so an individual found twice under one name takes two places under the cap; the setting carries one per name. At a given cap the reach is slightly understated.
- `microservices` and `software_design_pattern` say little: `single_call` found both ends of only 3 and 0 of their gold relationships.

## Verdict

**Common** by the rule: 16.2% of gold relationships, on 7 documents. The cheapest option is built: the relate step that `single_call` and `find_then_type` share takes a `carry_individuals` setting (a whole number, off by default). With it set, each chunk's relate call also lists up to that many individuals typed in earlier chunks and not in this one, the nearest chunk's first. They are carried without their passages, and the merge joins a relationship to the individual wherever it was typed.

It is off by default because it is unmeasured. Turning it on changes every relate prompt, so the recorded takes no longer answer and new paid recordings are needed. The next step is three takes of `single_call` with `carry_individuals: 50` on the ten documents, scored against takes on record. A rule to confirm on that experiment's page before it runs: turn it on if mean paired relationship recall rises by the noise threshold with precision no more than 0.05 lower, and keep it off otherwise. Measured on 2026-12-14 in [Carrying individuals into the relate step](2026-12-14-carry-individuals.md): three paired takes raise dev relationship recall by 0.045 and holdout recall by 0.097, with precision a little higher, but the dev gain is under the noise threshold, so the setting stayed off. Read against relationship thresholds set afterwards (2026-12-15, #2192), it passes, and `extraction-single-call` carries 50 by default.

## Reproduce

From `local-server/`, venv active:

```bash
python scripts/benchmark_cross_chunk.py
python scripts/benchmark_cross_chunk.py --list
python scripts/benchmark_cross_chunk.py --cassettes tests/integration/fixtures/cassettes/pre_review_benchmark/off/take2
python scripts/benchmark_cross_chunk.py --cassettes tests/integration/fixtures/cassettes/pre_review_benchmark/off/take3
```

## Links

- Issue: #1572
- Pull requests: the one that adds this page and `carry_individuals`
- Related: [R1 against `single_call`](2026-12-04-r1-against-single-call.md) (a whole-document call, which avoids chunk boundaries, did not beat the relate step)
