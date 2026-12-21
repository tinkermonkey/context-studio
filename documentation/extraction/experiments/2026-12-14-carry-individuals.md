---
date: 2026-12-14
kind: experiment
implementations: [single_call]
models: [claude-opus-5-5]
takes: 4
cost_usd: 13.56
verdict: inconclusive
reproducible: yes
---

# Carrying earlier chunks' individuals into the relate step (2026-12-14)

Paths below are under `local-server/`. Harness: `scripts/benchmark_carry.py`.

**In short:** with `carry_individuals: 50`, three paired takes of `single_call` raise relationship recall on every take: +0.045 on dev (+0.028 to +0.063) and +0.097 on the holdout. Relationship precision rises as well (+0.036 dev, +0.032 holdout), and typed F1 is unchanged, since both arms share their individuals. The dev gain is under the noise threshold of 0.08 that the rule set in advance asks for, so the setting stays off by default. The three takes cost $10.05.

A [second reading](#second-reading-a-threshold-for-relationships-2026-12-15), set after this result was seen, measured how far relationship scores move between takes and read the result against a bar for each split. Under it the setting passes, and the owner turned it on by default at 50 on 2026-12-15 (#2192).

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
- Budget: about $25, approved by the owner on 2026-12-14; the script's cap is $25. Actual cost **$10.05** by the ledger of every paid call: 117 calls (39 a take), 581,872 input tokens, 1,938 written to the prompt cache, 73,644 read from it, and 384,678 output tokens. The other 25 calls of each take were answered from the default's recording at no cost.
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
- The noise threshold was measured on typed F1 over whole takes. Over the default's four takes, dev relationship recall ranged over 0.018 and holdout relationship recall over 0.051 ([Three takes](2026-12-14-three-takes.md)). This page first said 0.021 for dev, which is dev typed F1's range over takes 2-4. Whether relationship comparisons should have a threshold of their own was not decided here; the second reading below takes it up.
- Relationship precision is a lower bound: gold holds the relationships the text states most plainly.
- The holdout is two documents, and the cross-chunk gain on it is almost all `activitypub`.
- Only a cap of 50 was measured.

## Verdict

**Inconclusive by the rule set in advance, so `carry_individuals` stays off by default.** The mean paired dev relationship recall rose by 0.045, under the +0.08 the rule asks for, though every take's difference is positive. Every other condition holds: dev relationship precision rose (+0.036), holdout relationship recall rose (+0.097), and typed F1 did not move.

Nothing in the code or configuration changed. The setting stays available: a configuration can set `carry_individuals` to a whole number, and this page measures what 50 does on the benchmark.

## Second reading: a threshold for relationships (2026-12-15)

**Set after the result above was seen** (#2192). It sits beside the verdict above and does not replace it: a bar chosen with the result in view is weaker evidence than one set in advance.

The rule borrowed the 0.08 threshold, which was measured on typed F1. This reading measures how far relationship scores move between takes in the same way, from the default's four recorded takes ([Three takes](2026-12-14-three-takes.md)), with no new calls, and reads the paired result against that.

### How far relationship scores move

`single_call`'s split means by take (take 1 is the committed recording), with the setting off: the default arm of `python scripts/benchmark_carry.py score --json` (before #2192, `python scripts/benchmark_takes.py score --json` gave the same, since the default ran with the setting off):

| measure | take 1 | take 2 | take 3 | take 4 | range |
|---|---|---|---|---|---|
| dev relationship recall | 0.288 | 0.291 | 0.306 | 0.292 | 0.018 |
| dev relationship precision | 0.272 | 0.277 | 0.347 | 0.252 | 0.096 |
| holdout relationship recall | 0.107 | 0.096 | 0.057 | 0.085 | 0.051 |
| holdout relationship precision | 0.123 | 0.066 | 0.059 | 0.170 | 0.110 |
| dev typed F1, for comparison | 0.576 | 0.610 | 0.588 | 0.595 | 0.033 |
| holdout typed F1, for comparison | 0.581 | 0.599 | 0.634 | 0.592 | 0.053 |

Dev relationship recall is as steady as dev typed F1. Precision is not: with a few dozen proposed relationships a document, a handful more or fewer moves it by up to 0.11. `find_then_type` finds too few relationships to measure noise on (dev recall 0.048-0.110, holdout precision 0 or 0.5 on two documents), so it does not set the bar for `single_call`.

### Deriving the threshold

The 0.08 typed F1 threshold took the larger of the two splits' ranges (0.051 dev, 0.088 holdout, over three takes of three documents) and used it for both. The gate margins of [Three takes](2026-12-14-three-takes.md) (#2152) instead take each split's range, rounded up to the next 0.01, as that split's margin. Read either way for relationships:

- **One bar for both splits:** relationship recall 0.06 (holdout 0.051, rounded up). The dev gain of +0.045 falls short, and the verdict stays inconclusive.
- **A bar for each split:** relationship recall 0.02 on dev and 0.06 on the holdout; relationship precision 0.10 on dev and 0.12 on the holdout.

The owner chose the bar for each split on 2026-12-15. Dev decides and the holdout only vetoes, so a dev gain is read against dev's own noise; one bar would let two holdout documents, whose relationship recall averages under 0.11, set the bar for the eight dev documents.

### Paired against unpaired

Both arms of a pair share their individuals, so a paired difference leaves out the noise of finding individuals; the noise between two unpaired takes is the most a paired difference can move by chance. A tighter bar for paired comparisons would need the default's relate step run again on its own individuals, which costs calls. The data do not suggest one: the three paired differences spread over 0.035 (+0.028 to +0.063), more than dev recall moves between unpaired takes, partly because each take brings a different number of relationships within reach (45, 40 and 39). So the unpaired bars apply here, and a paired comparison uses them as an upper bound.

### The rule, read again

| condition | bar | result | holds |
|---|---|---|---|
| mean dev relationship recall difference, every take positive | at least +0.02 | +0.045 (+0.028, +0.044, +0.063 by take) | yes |
| mean dev relationship precision difference | not below −0.05 (inside precision's noise of 0.10) | +0.036 | yes |
| mean holdout relationship recall difference | not below −0.06 | +0.097 | yes |
| mean typed F1 difference, dev and holdout | not below −0.08 | 0.000, 0.000 | yes |

Every take's dev gain (the smallest +0.028) is above dev's noise of 0.018 on its own.

### A fourth pair: take 1

Turning the setting on changes the relate prompts, so the committed recording (take 1, made with it off) no longer answered them. Take 1's changed relate calls were recorded on 2026-12-15 (#2192) the same way as takes 2-4, approved by the owner at about $3.40 with a $5 cap: 39 calls, 192,285 input and 136,851 output tokens, **$3.51**. That makes a fourth pair, recorded after the bars above were set.

| take | dev R | dev P | dev typed F1 | holdout R | holdout P | holdout typed F1 |
|---|---|---|---|---|---|---|
| 1 | +0.057 | +0.058 | 0.000 | 0.000 | −0.017 | 0.000 |
| **mean of takes 1-4** | **+0.048** | **+0.041** | 0.000 | **+0.072** | +0.020 | 0.000 |

On dev, take 1 gains where the others did (`software_architecture` +0.209, `aosa_llvm` +0.116, `mastodon_scaling` +0.103). On the holdout it gains nothing: `activitypub`, which gained about 0.19 in each of takes 2-4, has 8 relationships within reach in take 1 and the relate calls state none of them. Over four pairs every condition still holds, with every take's dev gain at least +0.028.

With the setting on, the default's own takes move more: dev relationship recall ranges over 0.034 across takes 1-4 (0.320-0.354) and holdout over 0.083 (`python scripts/benchmark_takes.py score`). Read against the setting-on arm's range instead (0.04 dev, rounded up), the four-pair mean of +0.048 still passes. A comparison against the new default uses that range (recall 0.04 dev, 0.09 holdout; the [extraction README](../README.md#how-quality-is-measured) states both), not the bars above.

### Second verdict

**Passes.** The owner turned `carry_individuals` on by default at 50 on 2026-12-15 (#2192), in `configs/extraction-single-call.json`, at about $0.04 more a document. The relationship thresholds are stated with the typed F1 threshold in the [extraction README](../README.md#how-quality-is-measured).

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_carry.py score     # four pairs: takes 1-4
python scripts/benchmark_carry.py cost      # calls, tokens and dollars of the paid takes
for take in 2 3 4; do
  python scripts/benchmark_cross_chunk.py --cassettes tests/integration/fixtures/cassettes/extraction_benchmark_takes/single_call/take$take
done
```

The takes are under `tests/integration/fixtures/cassettes/extraction_benchmark_carry/` and the ledger of paid calls in `tests/integration/fixtures/pipelines/extraction_benchmark_carry/ledger.jsonl`. Since the setting became the default (#2192), each take's answers are also merged into the default's own recording of that take (the committed recording for take 1, `extraction_benchmark_takes/single_call/take<n>/` for takes 2-4) with `python scripts/benchmark_carry.py merge`, so the default replays with the setting on and the off arm still replays from the same files. The takes are therefore frozen: `record` reuses every answer the default's recording holds, and it now holds the setting's answers too, so recording a take again would call nothing. A fresh take needs the default's recording from before #2192 as `--base` (for example from `git show` of the parent of this PR's merge).

**Since 2026-12-21 (#2202):** the relate prompt changed, so the takes this page measured (take 1 re-recorded; takes 2 and up recorded with the old prompt) no longer replay with `benchmark_carry.py score`: it reports every take but the committed one as stale. The old prompt's takes replay as the *before* arm of `python scripts/benchmark_relate_prompt.py score` ([Relate prompt without concept-objects](2026-12-21-relate-prompt-without-concept-objects.md)), takes 1-2 of `single_call` and 1-4 of `find_then_type`; the rest need the repository as of the merge before #2202.

## Links

- Issue: #2183
- Pull requests: this page's
- Related: [Relationships across chunks](2026-12-14-cross-chunk-relationships.md) (#1572), [Three takes](2026-12-14-three-takes.md) (#1969)
