---
date: 2026-12-14
kind: experiment
implementations: [single_call]
models: [claude-opus-5-5]
takes: 3
cost_usd: null
verdict: running
reproducible: yes
---

# Carrying earlier chunks' individuals into the relate step (2026-12-14)

Paths below are under `local-server/`.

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
- Budget: about $25, approved by the owner on 2026-12-14. Actual cost: to come, from the ledger of every paid call.

## Results

To come.

## Limits

To come.

## Verdict

To come.

## Reproduce

To come.

## Links

- Issue: #2183
- Related: [Relationships across chunks](2026-12-14-cross-chunk-relationships.md) (#1572), [Three takes](2026-12-14-three-takes.md) (#1969)
