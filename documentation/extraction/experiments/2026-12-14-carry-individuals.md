---
date: 2026-12-14
kind: experiment
implementations: [single_call]
models: [claude-opus-5-5]
takes: 3
cost_usd: 10.05
verdict: inconclusive
reproducible: yes
---

# Carrying earlier chunks' individuals into the relate step (2026-12-14)

Paths below are under `local-server/`. Harness: `scripts/benchmark_carry.py`.

**In short:** with `carry_individuals: 50`, three paired takes of `single_call` raise relationship recall on every take: +0.045 on dev (+0.028 to +0.063) and +0.097 on the holdout. Relationship precision rises as well (+0.036 dev, +0.032 holdout), and typed F1 is unchanged, since both arms share their individuals. The dev gain is under the noise threshold of 0.08 that the rule set in advance asks for, so the setting stays off by default. The three takes cost $10.05.

## Question

`single_call` reads relationships chunk by chunk, and each relate call sees only the individuals of its own chunk. [Relationships across chunks](2026-12-14-cross-chunk-relationships.md) counted 64 of 395 gold relationships (16.2%) that join individuals no chunk holds together, so no relate call can propose them. It added a `carry_individuals` setting, off by default: each chunk's relate call also lists up to that many individuals typed in earlier chunks, the nearest chunk's first. With 50, up to 46 of the 64 come within reach. Does turning it on raise relationship recall by more than noise, without costing precision (#2183)?

## Decision rule (set in advance)

Written on 2026-12-14, before the first paid take. It confirms the rule the cross-chunk page proposed, in the form the [R1 comparison](2026-12-04-r1-against-single-call.md) used.

- **Measures**, as `scripts/benchmark_replay.py` scores them: relationship recall and relationship precision (typed: a relationship counts only with its gold predicate), and typed F1 of individuals, as means over the dev documents (eight) and the holdout documents (two).
- **Pairing:** take *n* with the setting on against the default's take *n*, for the default's takes 2-4 recorded under #1969 ([Three takes](2026-12-14-three-takes.md)). A difference is the setting's take minus the default's.
- **Turn it on by default** when all hold:
  - the mean paired difference in dev relationship recall is at least +0.08 (the noise threshold), and every take's is positive;
  - the mean paired difference in dev relationship precision is not below −0.05;
  - the mean paired difference in holdout relationship recall is not below −0.08;
  - the mean paired difference in typed F1 is not below −0.08 on dev or on the holdout.
- **Leave it off** otherwise. A gain under the threshold is not a result, so "inconclusive" leaves it off as well; the page says which condition falls short.

Dev decides; the holdout can only veto.

Known before the takes run: the most the setting can add is bounded by reach. With a cap of 50, 46 of the 395 gold relationships (0.116 of all gold, over both splits) come within reach of a relate call that could not see them before. A rise of 0.08 in dev recall needs most of the reachable ones stated, so the bar is high on purpose: the setting lengthens every later relate prompt and may add wrong relationships.

## Method

- Implementation, configuration, model: `single_call` with `extraction-single-call` (Claude Opus 5.5), and `carry_individuals: 50` set on the configuration for this arm only.
- Documents: dev `aosa_llvm`, `edit_check`, `gitlab_architecture`, `mastodon_overview`, `mastodon_scaling`, `software_architecture`, `software_design_pattern`, `wikimedia_enterprise`; holdout `microservices`, `activitypub`.
- Takes: three, each paired with one of the default's takes 2-4. Take *n* replays the default take *n*'s recorded answer wherever the prompt is unchanged (the find-individuals call, and the relate call of a chunk with nothing to carry) and calls the model only for relate prompts the setting changes. Both arms of a pair therefore share their individuals, and the difference is the relate step's alone.
- Budget: about $25, approved by the owner on 2026-12-14; the script's cap is $25. Actual cost **$10.05** by the ledger of every paid call: 117 calls (39 a take), 581,872 input tokens, 1,938 written to the prompt cache, 73,644 read from it, and 384,678 output tokens. Every other call of a take, 26 to 27 of them, was answered from the default's recording at no cost.
- Scored on the gold as committed on 2026-12-14, after the near-duplicate aliases (#2155) and the three takes (#1969) merged.

## Results

### Split means by take

Relationship recall (R), relationship precision (P) and typed F1, means over the split's documents.

| take | arm | dev R | dev P | dev typed F1 | holdout R | holdout P | holdout typed F1 |
|---|---|---|---|---|---|---|---|
| 2 | default | 0.291 | 0.277 | 0.610 | 0.096 | 0.066 | 0.599 |
| 2 | `carry_individuals: 50` | 0.354 | 0.321 | 0.610 | 0.188 | 0.091 | 0.599 |
| 3 | default | 0.306 | 0.347 | 0.588 | 0.057 | 0.059 | 0.634 |
| 3 | `carry_individuals: 50` | 0.350 | 0.376 | 0.588 | 0.149 | 0.100 | 0.634 |
| 4 | default | 0.292 | 0.252 | 0.595 | 0.085 | 0.170 | 0.592 |
| 4 | `carry_individuals: 50` | 0.320 | 0.287 | 0.595 | 0.190 | 0.200 | 0.592 |

### Paired differences, the setting minus the default

| take | dev R | dev P | dev typed F1 | holdout R | holdout P | holdout typed F1 |
|---|---|---|---|---|---|---|
| 2 | +0.063 | +0.043 | 0.000 | +0.092 | +0.026 | 0.000 |
| 3 | +0.044 | +0.028 | 0.000 | +0.092 | +0.041 | 0.000 |
| 4 | +0.028 | +0.036 | 0.000 | +0.105 | +0.031 | 0.000 |
| **mean** | **+0.045** | **+0.036** | 0.000 | **+0.097** | +0.032 | 0.000 |

### Relationship recall per document, paired difference by take (2, 3, 4)

| document | split | difference | cross-chunk relationships within reach at 50 (take 2, 3, 4) |
|---|---|---|---|
| `activitypub` | holdout | +0.184, +0.184, +0.211 | 8, 8, 8 |
| `aosa_llvm` | dev | +0.140, +0.163, +0.046 | 6, 7, 3 |
| `edit_check` | dev | 0, 0, 0 | 8, 7, 9 |
| `gitlab_architecture` | dev | +0.012, 0, −0.072 | 2, 3, 4 |
| `mastodon_overview` | dev | 0, 0, 0 | 0, 0, 0 (one chunk) |
| `mastodon_scaling` | dev | +0.103, +0.103, +0.051 | 4, 4, 4 |
| `microservices` | holdout | 0, 0, 0 | 3, 4, 0 |
| `software_architecture` | dev | +0.233, +0.070, +0.163 | 10, 3, 7 |
| `software_design_pattern` | dev | 0, 0, 0 | 0, 0, 0 |
| `wikimedia_enterprise` | dev | +0.018, +0.018, +0.036 | 4, 4, 4 |

The reach column is `scripts/benchmark_cross_chunk.py` run on each of the default's takes: the gold relationships whose two ends that take found but placed in no common chunk, and which a relate call listing 50 carried individuals would see. In all, 45, 40 and 39 relationships are within reach in takes 2, 3 and 4. Counted over the documents, the setting adds a net 29, 22 and 15 gold relationships: about half of those it brings within reach.

- **Every take gains on both splits**, and precision rises with recall: the relationships the relate calls add to carried individuals are mostly right, by gold.
- **The gain sits where the cross-chunk count said it would**: `activitypub`, `software_architecture`, `aosa_llvm` and `mastodon_scaling`. `edit_check` gains nothing in any take, although 7 to 9 of its relationships come within reach. These are the drivers, assessments and outcomes that influence or realize goals stated in its opening section, and the relate calls do not state them.
- **`gitlab_architecture` loses 6 relationships in take 4**: the setting changes the relate prompts of later chunks, and the model's answers to them move, including for relationships within one chunk.
- **Cost:** the relate calls a take changes read about 34% more input than the default's (about 218,000 tokens against 164,000) and write about 7% more output. That is about $0.38 more a take of ten documents, $0.04 a document, against about $0.67 a document for `single_call`.

## Limits

- Three takes, paired by sharing their individuals: the difference measures the relate step alone, and says nothing of how the setting interacts with a different set of individuals.
- The noise threshold was measured on typed F1 over whole takes. Over the default's four takes, dev relationship recall ranged over 0.021 and holdout relationship recall over 0.051 ([Three takes](2026-12-14-three-takes.md)). Whether relationship comparisons should have a threshold of their own is not decided here.
- Relationship precision is a lower bound: gold holds the relationships the text states most plainly.
- The holdout is two documents, and the cross-chunk gain on it is almost all `activitypub`.
- Only a cap of 50 was measured.

## Verdict

**Inconclusive by the rule set in advance, so `carry_individuals` stays off by default.** The mean paired dev relationship recall rose by 0.045, under the +0.08 the rule asks for, though every take's difference is positive. Every other condition holds: dev relationship precision rose (+0.036), holdout relationship recall rose (+0.097), and typed F1 did not move.

Nothing in the code or configuration changed. The setting stays available: a configuration can set `carry_individuals` to a whole number, and this page measures what 50 does on the benchmark.

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_carry.py score
python scripts/benchmark_carry.py cost      # calls, tokens and dollars of the paid takes
for take in 2 3 4; do
  python scripts/benchmark_cross_chunk.py --cassettes tests/integration/fixtures/cassettes/extraction_benchmark_takes/single_call/take$take
done
```

The takes are under `tests/integration/fixtures/cassettes/extraction_benchmark_carry/` and the ledger of paid calls in `tests/integration/fixtures/pipelines/extraction_benchmark_carry/ledger.jsonl`. To record a take again (costs): `python scripts/benchmark_carry.py record --take 2 --spend`.

## Links

- Issue: #2183
- Pull requests: this page's
- Related: [Relationships across chunks](2026-12-14-cross-chunk-relationships.md) (#1572), [Three takes](2026-12-14-three-takes.md) (#1969)
