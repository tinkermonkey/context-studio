---
date: 2026-12-04
kind: experiment
implementations: [single_call]
models: [claude-opus-5-5]
takes: 3
cost_usd: 0
verdict: rejected
reproducible: yes
---

# R1 against `single_call`'s Opus relate step, on checked gold (2026-12-04)

Paths below are under `local-server/`. Harness: `scripts/benchmark_relationships.py against-single-call`. No new calls were made: both arms already had three recorded takes, and this page scores them against the person-checked gold (#1981).

**In short:** one Opus 5.5 call that extracts individuals and relationships together, given the allowed relationship types (R1), does not beat `single_call` as shipped (an Opus call for individuals, then the per-chunk relate step on Opus 5.5) by the noise threshold. Dev relationship recall is +0.042 for R1 (every take ahead, but by 0.003-0.088), the holdout −0.024. By the rule `single_call` keeps its relate step. R1 is more precise against gold (+0.120 on dev) and costs about half as much per document; those are reasons to look again on more documents, not a result here.

## Question

The [relationship experiment](2026-11-17-relationships.md) found that R1 doubles dev relationship recall over the per-chunk relate stage on Haiku 5.5 (R0). `single_call` shipped with the relate step on Opus 5.5 instead (the user's decision of 2026-11-17), and its one recorded take was close to R1 on dev and above it on the holdout. Does R1 beat the relate step `single_call` actually ships with? If it did, `single_call` could drop the relate step and take its relationships from the one call. This also bears on #1572 (relationships between individuals in different chunks), which a whole-document call would avoid.

## Decision rule (set in advance)

Set in #1970 and in [the current state](../README.md#recommended-next-steps) (step 2) before this comparison: switch only if R1 wins by the noise threshold. Made concrete with the bar of the 2026-11-17 experiment, and coded in `against_single_call` before the scores were read:

- **Switch to R1** when all hold: the mean paired Δ relationship recall on dev (R1 − `single_call`, same take index) is at least +0.08 and every dev take's Δ is positive; the mean paired Δ relationship precision on dev is not below −0.05; the mean paired Δ relationship recall on the holdout is not below −0.08.
- **Keep the relate step** otherwise.

Dev (`edit_check`, `gitlab_architecture`) decides; the holdout (`wikimedia_enterprise`) can only veto.

## Method

| arm | what ran | recorded |
|---|---|---|
| `single_call` (incumbent) | the app's default as shipped, configuration `extraction-single-call`: one Opus 5.5 call for individuals, then `find_then_type`'s per-chunk relate step on Opus 5.5 with the predicates each subject class allows, then recognition, merge and planning, through `scripts/benchmark_replay.py`'s path | take 1: [its page](2026-11-17-single-call-implementation.md) (2026-11-17); takes 2 and 3: the "off" arm of the [pre-review experiment](2026-11-22-pre-review-stage.md) (2026-11-23), which is `single_call` with the stage off |
| R1 | one Opus 5.5 call per document for individuals and relationships, given the class catalog with full definitions and all 987 allowed relationship types, its relationships validated against them | the [relationship experiment](2026-11-17-relationships.md)'s three takes |

- Documents: `edit_check`, `gitlab_architecture` (dev), `wikimedia_enterprise` (holdout), all with person-checked gold.
- Takes per arm: three, paired by take index.
- `single_call`'s takes are replayed from their cassettes through today's code: every request was answered by its recording, so the code that made them is unchanged in what it asks.
- Measure: relationship recall against gold (predicate and direction must match) and relationship precision against gold (a lower bound: gold holds the plainly stated relationships, not every correct one), each a split's mean over its documents.
- Budget: none needed; cost $0. A fresh recording of both arms was estimated at about $14 (R1 about $4.2, `single_call` about $9-10) and not made: see Limits.

## Results

| split | take | R1 recall | `single_call` recall | Δ | R1 precision | `single_call` precision | Δ |
|---|---|---|---|---|---|---|---|
| dev | 1 | 0.331 | 0.328 | +0.003 | 0.386 | 0.237 | +0.149 |
| dev | 2 | 0.348 | 0.259 | +0.088 | 0.344 | 0.257 | +0.088 |
| dev | 3 | 0.269 | 0.234 | +0.035 | 0.317 | 0.194 | +0.123 |
| **dev** | **mean** | 0.316 | 0.274 | **+0.042** | 0.349 | 0.229 | **+0.120** |
| holdout | 1 | 0.091 | 0.164 | −0.073 | 0.217 | 0.200 | +0.017 |
| holdout | 2 | 0.182 | 0.145 | +0.036 | 0.286 | 0.222 | +0.064 |
| holdout | 3 | 0.073 | 0.109 | −0.036 | 0.098 | 0.128 | −0.030 |
| **holdout** | **mean** | 0.115 | 0.139 | **−0.024** | 0.200 | 0.183 | +0.017 |

Per document, `single_call`'s relationship recall over its three takes: `edit_check` 0.022-0.222, `gitlab_architecture` 0.386-0.446, `wikimedia_enterprise` 0.109-0.164. R1's: 0.19-0.28, 0.34-0.52, 0.07-0.18.

Applying the rule:

| check | value | holds |
|---|---|---|
| dev mean Δ recall ≥ +0.08 | +0.042 | no |
| every dev take's Δ recall positive | +0.003, +0.088, +0.035 | yes |
| dev mean Δ precision ≥ −0.05 | +0.120 | yes |
| holdout mean Δ recall ≥ −0.08 | −0.024 | yes |

**Outcome: keep the relate step.** R1 is ahead on dev in every take, but not by the noise threshold.

Cost per document, as recorded: R1 $0.55 (dev) and $0.29 (holdout), with its 79K-token system text read from the cache. `single_call` (takes 2 and 3, from the pre-review ledger) $0.76 `edit_check`, $1.17 `gitlab_architecture`, $0.80 `wikimedia_enterprise`, of which the relate calls are about half on the longer documents.

### `single_call` over three takes

These takes also give `single_call`'s first three-take numbers on the checked gold (they were one take before), and its whole-take noise:

| split | typed F1 [by take] | relationship recall [by take] |
|---|---|---|
| dev | 0.560 [0.535, 0.557, 0.587] | 0.274 [0.328, 0.259, 0.234] |
| holdout | 0.607 [0.618, 0.634, 0.570] | 0.139 [0.164, 0.145, 0.109] |

Take to take, typed F1 moves by up to 0.05 (dev) and 0.06 (holdout), and dev relationship recall by up to 0.09, close to the 0.08 threshold. Most of that is `edit_check`'s relate step: 0.222, 0.133 and 0.022 over the three takes. Typed F1 here is scored through the app's path, so it is not comparable with R1's typed F1 from the external harness.

## Limits

- No take was recorded for this comparison. R1's takes are from 2026-11-17 and `single_call`'s from 2026-11-17 and 2026-11-23; nothing in `single_call`'s prompts has changed since (its cassettes still answer every request), but R1's call was not re-made against today's catalog. A fresh recording of both arms would cost about $14 and was not made: the dev difference is half the threshold and the holdout goes the other way, so a fresh set would have to move by more than whole-take noise to change the outcome.
- Three documents, one of them the holdout with 55 gold relationships. `edit_check`'s relationship recall for `single_call` ranges from 0.02 to 0.22 across takes, so one document dominates the dev spread.
- The two arms reach the scorer by different paths: `single_call` through the app's merge, recognition and proposal planning, R1 through the external harness's adapter. Relationship recall and precision are scored the same way on both; typed F1 is not compared for that reason.
- Relationship precision is a lower bound against gold. R1's lead on it (+0.12 dev) is the largest difference here, but this experiment's rule is on recall.

## What went wrong

- Nothing failed. The pre-review experiment's saved report (`tests/integration/fixtures/pipelines/extraction_benchmark_pre_review/benchmark.json`) was still scored on the model-made gold; replaying it on the checked gold changed its numbers slightly and not its verdict (inconclusive for both stage arms). It is committed refreshed with this page.

## Verdict

**Rejected: `single_call` keeps its relate step on Opus 5.5.** By the rule, R1 does not beat it by the noise threshold (dev +0.042, holdout −0.024). The gate "Relationship step for `single_call`" is decided for the relate step. Two things would justify looking again, on a larger benchmark rather than more takes of these three documents: R1's higher precision against gold (+0.12 dev) and its lower cost (about half a document's cost). #1572 (relationships across chunks) stays open: the relate step works per chunk.

## Reproduce

```bash
# from local-server/, offline and free
python scripts/benchmark_relationships.py against-single-call
python scripts/benchmark_pre_review.py benchmark
```

Recordings: R1's saved takes in `tests/integration/fixtures/pipelines/extraction_benchmark_external/R1/`; `single_call`'s cassettes in `tests/integration/fixtures/cassettes/extraction_benchmark_single_call/` (take 1) and `tests/integration/fixtures/cassettes/pre_review_benchmark/off/take2|take3/`.

## Links

- Issue: #1970
- Ledger entries: none new; the costs above are from `extraction_benchmark_external/ledger-relationships.jsonl` and `extraction_benchmark_pre_review/ledger.jsonl`
