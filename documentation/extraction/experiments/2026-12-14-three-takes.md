---
date: 2026-12-14
kind: experiment
implementations: [single_call, find_then_type]
models: [claude-opus-5-5, claude-haiku-5-5]
takes: 3
cost_usd: 23.10
verdict: adopted
reproducible: yes
---

# Three takes on the ten-document benchmark (2026-12-14)

## Question

`single_call` became the default on 2026-11-17 on gold that models drafted, and since 2026-12-13 the
benchmark has ten person-checked documents, measured with one take per implementation. Two things
rest on that one take:

1. **#1969:** is `single_call` still ahead of `find_then_type` by more than the noise threshold, and
   how much does a whole take of it move? Which implementations lose and go?
2. **#2152:** the refinement loop's accept gate needs margins above what re-recording an unchanged
   implementation moves the score. They were set on the three-document benchmark (and, for
   `find_then_type`, from typing noise alone). Does the 0.08 threshold still hold on ten documents?

## Decision rule (set in advance)

Written on 2026-12-14, before the first paid take.

- **Measures:** typed F1 and found F1, means over the dev documents (eight) and the holdout documents
  (two), as `scripts/benchmark_replay.py` scores them. Relationship recall is reported, not judged.
- **Takes:** three new takes per implementation (takes 2-4), every stage recorded again, with the
  configuration the committed recordings were made with. Take 1 is the committed recording.
- **`single_call`'s noise:** the range (largest minus smallest) and the standard deviation of each
  measure over takes 2-4, and over takes 1-4.
- **`single_call` against `find_then_type`:** paired by take (2 with 2, and so on).
  - *Confirmed* when the mean typed F1 difference over takes 2-4 is at least the noise threshold
    (0.08) on dev and on the holdout, and every take of `single_call` is ahead on both.
  - *Rejected* (`find_then_type` would be the better default) when `find_then_type` is ahead by at
    least 0.08 on dev and on the holdout. That goes to the owner.
  - *Inconclusive* otherwise: `single_call` stays the default by the 2026-11-17 decision, and this page
    says which split falls short.
- **The noise threshold:** it still holds on ten documents when no implementation's typed F1, on dev
  or on the holdout, moves by 0.08 or more between any two of takes 1-4. If one does, the page says
  so and gives the largest such move; changing the threshold is the owner's decision.
- **Gardening:** an implementation that loses to the default by the threshold is removed, unless the
  page states a ground for keeping it (a cost a user may choose it for, or work that depends on it).
  At least two implementations stay selectable.
- **Gate margins (#2152),** for each implementation with recordings of all four takes: `epsilon` is the
  larger of the four-take ranges of dev typed F1 and dev found F1, `holdoutSlack` the four-take range
  of holdout typed F1, each rounded up to the next 0.01. `coverageSlack` stays 0.05 unless the
  four-take range of dev found F1 is larger, and then takes it.

## Method

- Implementations, configurations, models: `single_call` with `extraction-single-call` (Claude Opus
  5.5, the individuals call at effort high, the relate step at the model's default);
  `find_then_type` with `extraction-find-then-type` (Claude Haiku 5.5). The prompts are the ones the
  committed recordings answer; the takes were recorded from this branch's code.
- Documents: dev `aosa_llvm`, `edit_check`, `gitlab_architecture`, `mastodon_overview`,
  `mastodon_scaling`, `software_architecture`, `software_design_pattern`, `wikimedia_enterprise`;
  holdout `microservices`, `activitypub`.
- Takes per arm: three new (2-4), and the committed take 1.
- Budget: approved by the owner on 2026-12-14 (three takes of each implementation on the ten
  documents); the script's cap is $150. Actual cost **$23.10** by the ledger of every paid call:
  6,596 calls, 6.42M input tokens, 0.17M written to the prompt cache, 121.7M read from it, and
  3.04M output tokens. `single_call` $20.22 (about $6.70 a take of ten documents, $0.67 a
  document), `find_then_type` $2.88 (about $0.96 a take, $0.10 a document). The Anthropic
  workspace's usage limit stopped the first run at `edit_check`; the calls it refused were not
  answered and are not in the ledger, and the document was recorded once the limit was raised.

## Results

Scored on the gold as it stands after #2155 folded near-duplicate gold items into aliases (2026-12-14); the committed take's scores are the pinned ones. Take 1 is the committed recording; takes 2-4 are
new.

### Split means by take

| implementation | take | dev typed F1 | dev found F1 | dev relationship recall | holdout typed F1 | holdout found F1 | holdout relationship recall |
|---|---|---|---|---|---|---|---|
| `single_call` | 1 (committed) | 0.576 | 0.609 | 0.288 | 0.581 | 0.652 | 0.107 |
| `single_call` | 2 | 0.610 | 0.641 | 0.291 | 0.599 | 0.669 | 0.096 |
| `single_call` | 3 | 0.588 | 0.644 | 0.306 | 0.634 | 0.690 | 0.057 |
| `single_call` | 4 | 0.595 | 0.625 | 0.292 | 0.592 | 0.662 | 0.085 |
| `single_call` | **mean, takes 2-4** | **0.598** | 0.637 | 0.296 | **0.608** | 0.674 | 0.079 |
| `find_then_type` | 1 (committed) | 0.368 | 0.419 | 0.064 | 0.219 | 0.243 | 0.000 |
| `find_then_type` | 2 | 0.348 | 0.389 | 0.048 | 0.252 | 0.283 | 0.000 |
| `find_then_type` | 3 | 0.347 | 0.398 | 0.059 | 0.259 | 0.267 | 0.015 |
| `find_then_type` | 4 | 0.347 | 0.404 | 0.110 | 0.234 | 0.265 | 0.015 |
| `find_then_type` | **mean, takes 2-4** | **0.347** | 0.397 | 0.072 | **0.248** | 0.272 | 0.010 |

### Spread: range (largest minus smallest) and standard deviation

| implementation | measure | range, takes 2-4 | range, takes 1-4 | sd, takes 1-4 |
|---|---|---|---|---|
| `single_call` | dev typed F1 | 0.021 | 0.033 | 0.014 |
| `single_call` | dev found F1 | 0.019 | 0.036 | 0.016 |
| `single_call` | holdout typed F1 | 0.042 | 0.053 | 0.023 |
| `single_call` | dev relationship recall | 0.015 | 0.018 | 0.008 |
| `single_call` | holdout relationship recall | 0.040 | 0.051 | 0.022 |
| `find_then_type` | dev typed F1 | 0.001 | 0.021 | 0.010 |
| `find_then_type` | dev found F1 | 0.014 | 0.029 | 0.012 |
| `find_then_type` | holdout typed F1 | 0.025 | 0.040 | 0.018 |
| `find_then_type` | dev relationship recall | 0.061 | 0.061 | 0.027 |
| `find_then_type` | holdout relationship recall | 0.015 | 0.015 | 0.009 |

### Paired differences, `single_call` minus `find_then_type`

| take | dev typed F1 | dev found F1 | holdout typed F1 |
|---|---|---|---|
| 1 | +0.209 | +0.190 | +0.362 |
| 2 | +0.262 | +0.251 | +0.347 |
| 3 | +0.242 | +0.246 | +0.376 |
| 4 | +0.248 | +0.222 | +0.358 |
| **mean, takes 2-4** | **+0.250** | +0.240 | **+0.360** |

### Dev typed F1 per document: mean of takes 1-4 (range)

| document | `single_call` | `find_then_type` |
|---|---|---|
| `aosa_llvm` | 0.597 (0.124) | 0.224 (0.089) |
| `edit_check` | 0.392 (0.046) | 0.347 (0.032) |
| `gitlab_architecture` | 0.737 (0.027) | 0.535 (0.085) |
| `mastodon_overview` | 0.806 (0.133) | 0.618 (0.115) |
| `mastodon_scaling` | 0.746 (0.086) | 0.460 (0.073) |
| `software_architecture` | 0.595 (0.036) | 0.157 (0.132) |
| `software_design_pattern` | 0.212 (0.125) | 0.000 (0.000) |
| `wikimedia_enterprise` | 0.654 (0.050) | 0.479 (0.067) |

- **`single_call` stays well ahead.** Over takes 2-4 it leads `find_then_type` by 0.250 typed F1 on
  dev and 0.360 on the holdout, every take by at least 0.242 and 0.347: three times the noise
  threshold on dev and four and a half on the holdout.
- **A whole take of `single_call` moves its split means little.** Dev typed F1 ranges over 0.033
  across the four takes and the holdout's over 0.053; dev relationship recall over 0.018. Its new
  takes score a little above the committed one (dev 0.598 against 0.576), within that range.
- **One document moves much more than a split mean.** A single document's typed F1 ranges up to
  0.13 across takes (`mastodon_overview`, `software_design_pattern`, `aosa_llvm` for `single_call`;
  `software_architecture` and `mastodon_overview` for `find_then_type`). A per-document difference
  from one take says little.
- **`find_then_type` proposes nothing on `software_design_pattern` in every take**, as
  [#2151 found](2026-12-05-ten-document-benchmark.md#why-find_then_type-proposes-nothing-on-software_design_pattern)
  for the committed one: its typing answers "none" to every mention. Its holdout relationship
  recall is 0.000 to 0.015.

## Limits

- Four takes is a small sample of what a take can do: the ranges above are a floor on the spread,
  not its bound. The margins below are set at the range rounded up, not scaled up as the two-pass
  margins were.
- The gold was drafted by models and checked by a person. Near-duplicate gold items were folded
  into aliases (#2155) before the final scoring; that moved no split mean by more than 0.006.
- The holdout is two documents, so its mean moves with either one; its range is the widest.
- Only the recorded configurations were measured. Another model or another configuration of either
  implementation has its own spread.
- The takes were recorded at the same time from one machine; nothing here measures drift of the
  models over weeks.

## Verdict

By the rule set in advance:

- **`single_call` is confirmed** as the default: it leads by 0.250 (dev) and 0.360 (holdout) typed
  F1, at least 0.08 on both, and every take is ahead on both.
- **The noise threshold of 0.08 holds on ten documents.** The largest move of a split's mean typed F1
  between any two takes of either implementation is 0.053 (`single_call`'s holdout typed F1); on dev it is
  0.033. The threshold stays as stated on [the current state](../README.md#how-quality-is-measured).
- **Gardening.** `open_v1` was already deleted (#2038). The other two implementations lose by far
  more than the threshold and stay on stated grounds, so three remain selectable:
  - `find_then_type` stays selectable: it costs about a seventh of `single_call` a document, the
    refinement loop has a backlog for it, and its margins are now measured. It is far behind on
    documents about a general subject rather than one system.
  - The two-pass `default` stays, by the owner's decision of 2026-12-14: the refinement loop's
    triple-corpus guard and its variant tournament (Loops A and B) run on it, and it has no
    benchmark recordings, so it cannot be scored here. #2182 removes it together with Loops A and
    B.
- **Gate margins (#2152).** `find_then_type`: ε 0.03, holdout slack 0.04, coverage slack 0.05
  (dev typed F1 ranged over 0.021, dev found F1 over 0.029), no longer provisional. `single_call` would get ε 0.04 and
  holdout slack 0.06, recorded in [the loop's design](../../karpathy_loop_design.md#6-accept-gate-and-guardrails)
  but not in the workflow, which has no backlog for it. The two-pass `default` keeps its
  provisional margins: measuring them needs paid two-pass recordings, which were not approved.

Changed: `GATE_MARGINS` in `.claude/workflows/karpathy-loop.js` and §6 of
`documentation/karpathy_loop_design.md`; [the current state](../README.md) (its numbers now come
from these three takes); `local-server/scripts/benchmark_takes.py` and its recordings.

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_takes.py score
python scripts/benchmark_takes.py cost      # calls, tokens and dollars of the paid takes
```

Since #2192 `single_call`'s configuration sets `carry_individuals: 50`, so `benchmark_takes.py score` replays `single_call` with it on and prints higher relationship recall than this page's tables (typed F1 is unchanged). This page's `single_call` relationship numbers are the default arm of `python scripts/benchmark_carry.py score --json`, which replays the same takes with the setting off.

The takes are under `tests/integration/fixtures/cassettes/extraction_benchmark_takes/` and the
ledger of paid calls in `tests/integration/fixtures/pipelines/extraction_benchmark_takes/ledger.jsonl`.
To record a take again (costs): `python scripts/benchmark_takes.py record --implementation
single_call --take 2 --spend`.

**Since 2026-12-21 (#2202):** the relate prompt changed, so the takes this page measured (take 1 re-recorded; takes 2 and up recorded with the old prompt) no longer replay with `benchmark_takes.py score`: it reports every take but the committed one as stale. The old prompt's takes replay as the *before* arm of `python scripts/benchmark_relate_prompt.py score` ([Relate prompt without concept-objects](2026-12-21-relate-prompt-without-concept-objects.md)), takes 1-2 of `single_call` and 1-4 of `find_then_type`; the rest need the repository as of the merge before #2202.

## Links

- Issues: #1969, #2152, #2182 (removing the two-pass path), #2151, #2155
- Pull requests: this page's
