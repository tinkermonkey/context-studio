---
date: 2026-12-21
kind: experiment
implementations: [single_call, find_then_type]
models: [claude-opus-5-5, claude-haiku-5-5]
takes: 2
cost_usd: null
verdict: running
reproducible: yes
---

# A relate prompt that no longer invites concept-objects (2026-12-21)

Paths below are under `local-server/`. Harness: `scripts/benchmark_relate_prompt.py`.

**In short:** pre-registered before any paid call. The relate stage's prompt still tells the model it may name "a new concept, quality, or outcome" as a relationship's object, but `ExtractionService.relate()` keeps only relationships between two typed individuals, so those triples are always dropped. About one triple in six (`single_call`) to one in five (`find_then_type`) of the recorded relate answers is one of them. This experiment removes the invitation and measures whether the relate step's output shrinks without moving relationship recall or precision.

## Question

Does a relate prompt that names only the listed individuals as a relationship's subject and object cost less output, and score the same, as the prompt that also invites a new concept as the object (#2202)? The stage is shared by `single_call` (Opus 5.5) and `find_then_type` (Haiku 5.5), and every relate call's prompt changes, so both implementations' recordings have to be made again if it is kept.

Since #2196 (#2182) the relate step only stamps each relationship's property definition: the concept-object typing that served the removed two-pass implementation is gone. What remains of the invitation is output the model spends and the code discards.

## Decision rule (set in advance)

Written on 2026-12-21, before the first paid call.

**The change.** Only the relate stage's prompts change (`domain/extraction/prompts.py`). The system prompt's paragraph that opened the object to "a new concept, quality, or outcome" becomes:

> Use one of the individuals listed in the prompt as the SUBJECT of each relationship and another listed individual as its OBJECT, copying each label EXACTLY. Emit a relationship only when the text states one. Do NOT emit typing ("is_a") triples in this step.

and the user template's "its object is either another identified individual or a new concept the text names as the relationship's target" becomes "Each relationship's subject and object are both among the identified individuals." Nothing else changes: not the JSON example, the provenance rule, the predicate instruction or the allowed-predicate block. The new text is one variant, written before any score; no other wording is tried.

**Arms and pairing.** *Before*: the current prompt (the default's recorded takes). *After*: the new prompt. Take *n* of *after* is paired with take *n* of *before*; it replays the recorded answer of *before*'s take *n* for every prompt the change leaves unchanged (finding, typing, attribute fill) and calls the model only for the relate prompts. Both arms of a pair therefore share their individuals, and the difference is the relate step's alone. Typed F1 of individuals is the same in both arms by construction, and is reported as a check.

**Measures**, as `scripts/benchmark_replay.py` scores them, means over the dev documents (eight) and the holdout documents (two): relationship recall, relationship precision (typed), typed F1; and what the relate calls cost: output tokens, and dollars at list prices.

**Takes.** `single_call`: two, takes 1 and 2 of the default (below, the cap allows no more). `find_then_type`: four, takes 1-4 (its relate step runs on Haiku and costs about $0.09 a take).

**Keep the new prompt** when all hold, each a mean over the paired takes of *after* minus *before*:

1. `single_call` dev relationship recall is not below −0.02, and its dev relationship precision is not below −0.10 (the relationship noise thresholds of [the current state](../README.md#how-quality-is-measured): the range of a split's mean between takes, rounded up);
2. `single_call` holdout relationship recall is not below −0.06 and holdout relationship precision not below −0.12 (the holdout only vetoes);
3. `single_call` typed F1 is not below −0.08 on dev or on the holdout (the typed F1 threshold; it should not move);
4. `single_call`'s relate output tokens fall in each take, and the relate step's list-price cost does not rise;
5. `find_then_type` dev relationship recall is not below −0.07 (its own range over its four recorded takes, 0.048-0.110, rounded up; it finds too few relationships to have a bar of its own for precision or for the holdout, which are reported).

`single_call` decides because it is the default and where the relate step costs money; `find_then_type` can only veto. **Leave the prompt as it is** otherwise, and the page says which condition failed. A gain in recall or precision is not claimed whatever it measures: with two takes it cannot be told from noise, and the change is made for its cost.

**What keeping means.** Re-record the committed recordings so the benchmark replays the new prompt (take 1 of each implementation becomes the new take 1, the old committed take 1 kept beside it so the pair still replays), pin the scores where the benchmark pins them, and put the new text in `prompts.py` (already there on this branch while measuring; restored if rejected).

## Method

- Implementations, configurations, models: `single_call` with `extraction-single-call` (Claude Opus 5.5 for everything, relate included; `carry_individuals: 50`), `find_then_type` with `extraction-find-then-type` (Claude Haiku 5.5). Temperature 0.
- Documents: the ten of the benchmark, dev `aosa_llvm`, `edit_check`, `gitlab_architecture`, `mastodon_overview`, `mastodon_scaling`, `software_architecture`, `software_design_pattern`, `wikimedia_enterprise`; holdout `microservices`, `activitypub`.
- Harness: `scripts/benchmark_relate_prompt.py`. The *before* arm is the default target with the old text set as a stage prompt override, so it keeps replaying after the new text becomes the default. Every paid call is metered in `tests/integration/fixtures/pipelines/extraction_benchmark_relate_prompt/ledger.jsonl`, and a call whose worst case would take the ledger past the cap is not made.
- Scored on the gold as committed on 2026-12-21.

### What the recordings say before any call (free)

Replaying the default's recorded takes and reading every relate call's answer (`python scripts/benchmark_relate_prompt.py estimate`, and the same count over all four takes with the objects a prompt lists compared against the answers' objects):

| | takes | relate calls a take | triples a take | objects not among the listed individuals | relate output tokens a take |
|---|---|---|---|---|---|
| `single_call` | 1-4 | 48 | 663, 636, 579, 639 | 105, 97, 91, 119 (15-19%) | 163,720, 157,020, 147,463, 155,273 |
| `find_then_type` | 1-4 | 44-45 | 230, 213, 206, 215 | 57, 41, 49, 42 (19-25%) | 148,890, 146,153, 145,986, 145,130 |

If the model stops emitting those triples and nothing else changes, output falls by about their share: 15-19% for `single_call`, about $0.5 of a take's $4.2; about $0.01 of `find_then_type`'s $0.09. This is an upper bound on the saving the experiment can show, and a small one: the point of the change is a prompt that says what the code keeps, not the dollars. (The tally could not read 1 to 6 relate answers a `find_then_type` take as JSON; they are left out of those counts.)

### Cost estimate and cap

The owner's cap is **$10**, both implementations' recordings included (2026-12-21). Only the relate calls are paid for: with each relate call answered as the old prompt answered it, the default's recordings answer every other prompt (65 calls of 113 for `single_call` take 1, no call left over), so a take pays for the 48 relate calls and nothing else. At the old answers' recorded tokens and list prices ($4/M input, $20/M output for Opus 5.5; $0.10/M and $0.50/M for Haiku 5.5):

| take | calls | recorded relate tokens (in / out) | list-price cost |
|---|---|---|---|
| `single_call` take 1 | 48 | 250,539 / 163,720 | $4.28 |
| `single_call` take 2 | 48 | 253,217 / 157,020 | $4.15 |
| `find_then_type` takes 1-4 | 44-45 each | about 170,000 / 146,000 each | $0.09 each, $0.36 in all |
| **total** | | | **$8.79** |

That assumes the new answers are as long as the old ones; they should be 12-15% shorter, which would make it about $7.8. Two things can add to it: a third `single_call` take would cost about $4.2 more and is **not** run, because it would pass the cap ($13.0); and a relate answer that renames an individual can change the merged label and so the prompts of the attribute-fill stage, which are then paid for (49 Opus calls, about $1.85, for a whole take if every one changed). The record command prints each document's calls reused and called, so a fill call re-paid shows at once; the ledger stops the run at $10, and if that leaves `single_call` without its second take, the decision uses what is recorded and the page says so. Cut for the cap: the third and fourth `single_call` take (the carry experiment ran three, this one two) and nothing else.

## Results

_To be filled in after the paid run._

## Limits

_To be filled in after the paid run._ Known now: two takes of `single_call` cannot separate a true change of 0.02 in dev relationship recall from the 0.018 the default's takes move by on their own; the rule reads the mean against the bars, and a miss of less than that is stated as one. Relationship precision is a lower bound (gold holds the relationships the text states most plainly).

## Verdict

_To be filled in after the paid run._

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_relate_prompt.py estimate --implementation single_call --take 1   # calls a take would pay for
python scripts/benchmark_relate_prompt.py score        # both arms of every recorded pair
python scripts/benchmark_relate_prompt.py cost         # calls, tokens and dollars of the paid takes
```

## Links

- Issue: #2202 (under #2225, #2223); #1682 runs after this one, with its control on the prompt this one keeps
- Pull requests: this page's
- Related: [Carrying individuals into the relate step](2026-12-14-carry-individuals.md) (the same pairing), [Three takes](2026-12-14-three-takes.md) (the noise thresholds)
