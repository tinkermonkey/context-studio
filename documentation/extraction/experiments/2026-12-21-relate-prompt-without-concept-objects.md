---
date: 2026-12-21
kind: experiment
implementations: [single_call, find_then_type]
models: [claude-opus-5-5, claude-haiku-5-5]
takes: 2
cost_usd: 7.47
verdict: adopted
reproducible: yes
---

# A relate prompt that no longer invites concept-objects (2026-12-21)

Paths below are under `local-server/`. Harness: `scripts/benchmark_relate_prompt.py`.

**In short:** with the invitation removed, `single_call`'s relate answers have no object outside the listed individuals (0 of 525 and 0 of 531 triples; the old prompt's had 105 of 663 and 97 of 636), its relate output falls by 18% (−32,922 and −25,074 tokens a take) and its relate step costs 13-16% less at list prices, while relationship recall and precision do not move past the noise thresholds: paired mean +0.001 dev recall, +0.009 dev precision, +0.032 holdout recall, +0.002 holdout precision, typed F1 unchanged. `find_then_type` is the same: output −26%, dev recall −0.018 against a veto bar of −0.07. **Kept by the rule set in advance**: the new prompt is the default and the committed recordings replay it. The paid runs cost **$7.47** of the $10 cap.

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
- Actual cost **$7.47** by the ledger of every paid call: `single_call` takes 1 and 2, 50 calls each ($3.58 and $3.61: the 48 relate calls and 2 attribute-fill calls on `activitypub`), and `find_then_type` takes 1-4, 45-47 calls each ($0.07 each, $0.28 in all). The estimate below was $8.79 at the old answers' length.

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

### `single_call`: two paired takes

Split means (relationship recall R, relationship precision P; typed F1 is the same in both arms, 0.576 / 0.581 in take 1 and 0.610 / 0.599 in take 2):

| take | arm | dev R | dev P | holdout R | holdout P |
|---|---|---|---|---|---|
| 1 | before | 0.345 | 0.330 | 0.107 | 0.106 |
| 1 | after | 0.342 | 0.315 | 0.186 | 0.117 |
| 2 | before | 0.354 | 0.321 | 0.188 | 0.091 |
| 2 | after | 0.358 | 0.353 | 0.173 | 0.084 |

Paired differences, *after* minus *before*:

| take | dev R | dev P | holdout R | holdout P | typed F1 | relate output tokens | relate cost (list prices) |
|---|---|---|---|---|---|---|---|
| 1 | −0.003 | −0.015 | +0.079 | +0.011 | 0 | −32,922 (−20.1%) | −$0.69 (−16%) |
| 2 | +0.004 | +0.032 | −0.015 | −0.007 | 0 | −25,074 (−16.0%) | −$0.53 (−13%) |
| **mean** | **+0.001** | **+0.009** | **+0.032** | **+0.002** | 0 | **−28,998 (−18%)** | **−$0.61** |

What the relate calls held, per take (48 calls each; tokens as the recordings report them): *before* 663 and 636 triples, 105 and 97 of them with an object that is not a listed individual, 163,720 and 157,020 output tokens, $4.28 and $4.15; *after* 525 and 531 triples, **none** with such an object, 130,798 and 131,946 output tokens, $3.59 and $3.62. The input is 7,584 tokens shorter a take (the prompt is shorter). Besides the concept triples, the new prompt's answers hold 33 and 8 fewer triples between listed individuals (−6% and −1%), which moves no score past noise.

### `find_then_type`: four paired takes

| take | dev R before / after | dev P before / after | holdout R before / after | relate output tokens before / after | unlisted objects before / after |
|---|---|---|---|---|---|
| 1 | 0.064 / 0.061 | 0.112 / 0.113 | 0 / 0 | 148,890 / 105,647 | 57 / 0 of 230 / 139 triples |
| 2 | 0.048 / 0.034 | 0.128 / 0.100 | 0 / 0.015 | 146,153 / 105,307 | 41 / 0 of 213 / 123 |
| 3 | 0.059 / 0.056 | 0.121 / 0.109 | 0.015 / 0.030 | 145,986 / 112,880 | 49 / 1 of 206 / 138 |
| 4 | 0.110 / 0.060 | 0.205 / 0.136 | 0.015 / 0.030 | 145,130 / 107,099 | 42 / 0 of 215 / 140 |
| **mean difference** | **−0.018** | **−0.027** | **+0.011** | **−38,807 (−26%)** | |

Typed F1 is the same in both arms (0.368 dev, 0.219 holdout in take 1). Take 4's dev recall falls by 0.049 because the *before* arm's take 4 was its highest (0.110, against 0.048-0.064 in the other three); the *after* arm's four takes range 0.034-0.061. The relate step costs about $0.09 a take on Haiku, $0.02 less with the new prompt.

### The rule

| condition | bar | result | holds |
|---|---|---|---|
| `single_call` mean dev relationship recall | not below −0.02 | +0.001 | yes |
| `single_call` mean dev relationship precision | not below −0.10 | +0.009 | yes |
| `single_call` mean holdout relationship recall | not below −0.06 | +0.032 | yes |
| `single_call` mean holdout relationship precision | not below −0.12 | +0.002 | yes |
| `single_call` typed F1, dev and holdout | not below −0.08 | 0, 0 | yes |
| `single_call` relate output tokens fall in each take; cost does not rise | falls | −32,922 and −25,074; −$0.69 and −$0.53 | yes |
| `find_then_type` mean dev relationship recall | not below −0.07 | −0.018 | yes |

### Attribute values: a side effect of two re-paid calls

The new relate answers named two individuals of `activitypub` slightly differently from the old ones in each `single_call` take (and `find_then_type` take 4), which changed two attribute-fill prompts; those were called again (the 2 extra calls above, about $0.07). On the committed take 1 that moves `single_call`'s holdout attribute precision from 0.526 to 0.476 (10 of 19 values set on found individuals were right, now 10 of 21: two more values set, neither in gold; recall is 0.476 as before). The holdout's attribute scores rest on 8-23 values a take and move by tenths between takes ([attribute fill](2026-12-15-attribute-fill.md)); the pin in `tests/integration/pipelines/test_extraction_benchmark_replay.py` is updated. Nothing else pinned changed: dev typed F1 0.576, found F1 0.609, dev attribute precision 0.667 and recall 0.412, holdout typed F1 0.581, and `find_then_type`'s.

## Limits

- Two takes of `single_call`: they cannot separate a true change of 0.02 in dev relationship recall from the 0.018 the default's takes move by on their own, so the rule's reading is a bound, not a measurement. The measured differences are far inside it (+0.001 dev recall; take 1 −0.003 and take 2 +0.004), but the page claims no gain and no equality, only that nothing fell past the bars. A third take was left out for the cap ($4 more).
- The two arms share their individuals, so the difference is the relate step's alone; with another set of individuals the prompts could interact differently.
- Holdout relationship recall of `single_call` moved +0.079 in take 1 and −0.015 in take 2: two documents, which is noise on a holdout that only vetoes. Nothing is claimed from it.
- `find_then_type` finds too few relationships (dev recall 0.03-0.11, holdout recall 0.00-0.03) for its precision or its holdout to say anything; only its dev recall is read, against a bar taken from its own range.
- The cost columns use list prices on the recorded tokens (every input token at the uncached rate), so they run a little above what the ledger meters.
- The tally that counts unlisted objects could not read 1 to 6 relate answers a `find_then_type` take as JSON (before and after alike); they are left out of those counts.

## Verdict

**Adopted, by the rule set in advance.** Every condition holds. The new relate prompt is the default in `domain/extraction/prompts.py`: it names the listed individuals as a relationship's subject and object and no longer invites a new concept as the object. The committed recordings of `single_call` and `find_then_type` are the new take 1, re-recorded for $3.58 and $0.07 (the old committed take 1 is kept as `before_take1/`, so the pair still replays). Takes 2-4 of the earlier experiments and the carry takes were recorded with the old prompt and now replay only as the *before* arm here (`python scripts/benchmark_relate_prompt.py score`, takes 1 and 2 of `single_call`, 1-4 of `find_then_type`); `benchmark_takes.py` and `benchmark_carry.py` report the others as stale. The [current state](../README.md) says so and states the cost.

The saving is small in dollars: about $0.07 a document on `single_call` ($0.61 a take of ten documents, against about $6.7), and under $0.01 on `find_then_type`. What the change settles is that the prompt says what the code keeps. #1682 (`single_call` with the reviewer's own decisions as examples) runs its control on this prompt.

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_relate_prompt.py score        # both arms of every recorded pair
python scripts/benchmark_relate_prompt.py cost         # calls, tokens and dollars of the paid takes
python scripts/benchmark_relate_prompt.py estimate --implementation single_call --take 2   # calls a new take would pay for
python scripts/benchmark_replay.py --all               # the committed recordings, which now replay the new prompt
```

The new prompt's takes are under `tests/integration/fixtures/cassettes/extraction_benchmark_relate_prompt/<implementation>/take<n>/` (take 1 is the committed recording, and the old take 1 is `before_take1/`), and the ledger of paid calls in `tests/integration/fixtures/pipelines/extraction_benchmark_relate_prompt/ledger.jsonl`. A further take of the new prompt is `record --implementation single_call --take 3 --spend` (about $3.6), made against the default's take 3, which was recorded with the old prompt; `score` pairs the takes listed in the script's `TAKES`.

## Links

- Issue: #2202 (under #2225, #2223); #1682 runs after this one, with its control on the prompt this one keeps
- Pull requests: this page's
- Related: [Carrying individuals into the relate step](2026-12-14-carry-individuals.md) (the same pairing), [Three takes](2026-12-14-three-takes.md) (the noise thresholds)
