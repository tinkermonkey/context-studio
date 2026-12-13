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
  (849 individuals, 376 core, 395 relationships). See the
  [benchmark README](../../../local-server/tests/integration/fixtures/pipelines/extraction_benchmark/README.md).
- Takes: one per document (2026-12-05; `single_call` on `activitypub` recorded again on
  2026-12-07). The three earlier documents replay the recordings already committed (2026-11-14 and
  2026-11-17).
- Cost: not recorded. The seven new recordings hold 45 calls, 0.99M input and 0.14M output tokens
  for `single_call` (Opus 5.5), and 1,278 calls, 24.7M input and 0.40M output tokens for
  `find_then_type` (Haiku 5.5).

## Results

One take each. Split means over all ten documents, replayed from the recordings:

| implementation | dev typed F1 | dev found F1 | dev precision / recall | dev relationship recall | holdout typed F1 | holdout found F1 | holdout relationship recall |
|---|---|---|---|---|---|---|---|
| `single_call` | 0.574 | 0.603 | 0.667 / 0.593 | 0.286 | 0.581 | 0.652 | 0.107 |
| `find_then_type` | 0.367 | 0.418 | 0.553 / 0.372 | 0.064 | 0.219 | 0.243 | 0.000 |

Dev typed F1 per document:

| document | `single_call` | `find_then_type` |
|---|---|---|
| `aosa_llvm` | 0.587 | 0.161 |
| `edit_check` | 0.384 | 0.350 |
| `gitlab_architecture` | 0.711 | 0.592 |
| `mastodon_overview` | 0.810 | 0.667 |
| `mastodon_scaling` | 0.695 | 0.484 |
| `software_architecture` | 0.600 | 0.162 |
| `software_design_pattern` | 0.138 | 0.000 |
| `wikimedia_enterprise` | 0.667 | 0.519 |

The holdout is reported only as its means.

- **`single_call` leads by about 0.21 typed F1 on dev and 0.36 on the holdout**, more than the
  three-document benchmark showed (0.09 dev, 0.13 holdout, one take each).
- **`find_then_type` proposes nothing on `software_design_pattern`.** Its recording answers every
  prompt (142 calls), and no individual reaches the plan. Why is not established.
- **`software_design_pattern` is hard for both.** Its gold shrank from 28 to 20 when the reviewer
  excluded ten pattern categories as a schema gap, and `single_call`'s precision there is 0.09: 9 of
  every 10 things it proposes match nothing in gold.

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

## Links

- Pull requests: #1968's (the benchmark's growth, its gold checks and these recordings)
- Ledger entries: the `baseline_reset` of 2026-12-13
