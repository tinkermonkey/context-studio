---
date: 2026-12-14
kind: experiment
implementations: [single_call, find_then_type]
models: [claude-opus-5-5, claude-haiku-5-5]
takes: 3
cost_usd: null
verdict: running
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
  documents); the script's cap is $150. Actual cost: to come.

## Results

To come.

## Limits

To come.

## Verdict

To come.

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_takes.py score
python scripts/benchmark_takes.py cost      # calls, tokens and dollars of the paid takes
```

The takes are under `tests/integration/fixtures/cassettes/extraction_benchmark_takes/` and the
ledger of paid calls in `tests/integration/fixtures/pipelines/extraction_benchmark_takes/ledger.jsonl`.
To record a take again (costs): `python scripts/benchmark_takes.py record --implementation
single_call --take 2 --spend`.

## Links

- Issues: #1969, #2152
- Pull requests: this page's
