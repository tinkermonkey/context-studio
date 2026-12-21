---
date: 2026-12-21
kind: experiment
implementations: [single_call]
models: [claude-opus-5-5]
takes: 2
cost_usd: null
verdict: running
reproducible: yes
---

# The reviewer's own decisions as examples for `single_call` (2026-12-21)

Paths below are under `local-server/`. Harness: `scripts/benchmark_decision_examples.py`.

**Status: pre-registered, no paid call yet.** This section and the rule were written on 2026-12-21 before the first paid call; the results sections are filled in as the runs finish.

## Question

Do the reviewer's own retype decisions, offered to `single_call` as examples in its cached system prompt, cut the individuals it types with a class the person would change (#1682)?

The [pre-review stage](2026-11-22-pre-review-stage.md) found that the person's typing changes on DR text are not slips a second look catches: they come from how the model reads the class definitions. Its verdict named two places to act, the definitions themselves (#1681) and examples of the person's own decisions. The gold checks of the benchmark's documents hold such decisions: for each individual the person retyped, the class the drafted gold gave it, the class the person chose and the passage that says what it is.

How much room there is: on the control's four recorded takes, the five dev documents scored below hold 13-16 individuals a take that are found and typed with a class gold does not accept (type accuracy 0.94-0.97), and the two holdout documents 11-15 (0.89-0.92). Typed F1 is mostly a matter of finding the individuals (found F1 0.59-0.63 on dev), so fixing a handful of types moves it by about 0.01, under its noise (0.035 over four takes). The experiment therefore reads the count of mistyped individuals, the thing the person edits, and reports typed F1 as a guard.

## Decision rule (set in advance)

Written on 2026-12-21, before the first paid call.

**The arm.** `single_call` with its find-individuals system prompt carrying a block of decisions after the class catalog (so inside the cached prefix) and before "What to extract". Nothing else changes. The block is printed by `python scripts/benchmark_decision_examples.py examples`; its text is one variant, written before any score, and no other wording is tried. It opens by saying these are decisions on other documents and say nothing about this one, then lists each decision as: the individual's title, the class it was first given, the class the reviewer chose, and the passage that says what it is (the gold's first evidence passage, at most 300 characters).

**Which decisions.** The retypes the person made when checking the dev documents' gold, read from the gold files before and after each check (the commits of #1642 and of #2150): `edit_check` 7, `aosa_llvm` 5, `mastodon_overview` 3, `software_architecture` 1, `gitlab_architecture` 1. Chosen by class pair: the pairs the person decided at least twice, and for each the first decision, in gold order, of each document it came from:

| class pair (first given, chosen) | decisions by the person | example |
|---|---|---|
| `motivation.assessment`, `motivation.driver` | 6 in `edit_check`, 1 in `aosa_llvm` | one from each document |
| `application.applicationcomponent`, `technology.systemsoftware` | 3 in `aosa_llvm` | one |
| `technology.artifact`, `technology.node` | 3 in `mastodon_overview` | one |

Four examples. A pair decided once (principle to goal, system software to application component, principle to driver) is an anecdote, not an example. The holdout's decisions (`microservices`, `activitypub`) are never used: the holdout is never used to write a prompt.

**Hold out.** The documents the examples came from, `edit_check`, `aosa_llvm` and `mastodon_overview`, are not scored, so the arm is not scored on its own answers. Scored: dev `gitlab_architecture`, `mastodon_scaling`, `software_architecture`, `software_design_pattern`, `wikimedia_enterprise`; holdout `microservices`, `activitypub`.

**Control and pairing.** The control is `single_call` as it is on `main` (the relate prompt #2202 kept; the find prompt unchanged). Take *n* of the arm is paired with take *n* of the control, the default's recorded take *n* (take 1 the committed recording, take 2 from the takes experiment). The examples change the find call, so everything after it changes too, and a full take would cost about $8: the experiment measures what the change touches, the individuals the find call returns. Both arms are scored on those individuals alone: the relate stage is answered with no triples and the attribute fill is off, for both, and relationship and attribute scores are not measured. The control's find calls are the same whichever relate prompt a take was recorded with.

**Measures**, as `scripts/benchmark_replay.py` scores them, over the scored dev documents (five) and the scored holdout documents (two): **mistyped**, the individuals found with a class gold does not accept, summed over the split's documents (this is what a reviewer changes); typed F1; found F1; type accuracy (reported); and the find calls' output tokens.

**Takes.** Two paired takes (the cap allows no more: a take of the arm on the seven scored documents is estimated at $2.1-2.3, and a full recording to make if the arm is kept is about $6-8; the third take the rules ask for is cut). The control's four takes give the noise of each measure on these seven documents, measured before any paid call:

| measure (control, four takes) | dev | holdout |
|---|---|---|
| mistyped | 13, 14, 16, 13 (range 3) | 13, 15, 11, 15 (range 4) |
| typed F1 | 0.566-0.601 (range 0.035) | 0.581-0.634 (range 0.053) |
| found F1 | 0.592-0.628 (range 0.037) | 0.652-0.690 (range 0.038) |

**Keep** the examples when all hold, each a difference *arm minus control* over the paired takes:

1. Dev mistyped is lower by at least 3 in each take (the control's range of dev mistyped over four takes is 3).
2. Mean dev typed F1 and mean dev found F1 are each not below −0.04 (their ranges, rounded up to 0.01).
3. The holdout only vetoes: its mean typed F1 is not below −0.06, its mean found F1 not below −0.04, and its mean mistyped does not rise by more than 4 (their ranges, rounded up).
4. The find calls' output tokens are not more than 10% above the control's in the mean (the examples add about 600 input tokens to a cached prefix; the output is the cost).

**Reject** otherwise, and the page says which condition failed. **Stop early:** a take whose dev mistyped is not lower by at least 3 fails condition 1 on its own, so if take 1 does, take 2 is not recorded and the arm is rejected. A gain in typed F1 is not claimed whatever it measures: the change is made, if it is, for the individuals a reviewer no longer has to retype.

**What keeping means.** The block goes into the find prompt of the `extraction-single-call` configuration, the committed recordings of `single_call` are made again with it (a full take, the find calls of take 1 reused), and the scores pinned where the benchmark pins them are updated, as #2202 did. If the cap does not pay for the recordings, the work stops there and the owner is asked for the rest: nothing is merged with recordings that no longer replay.

## Method

- Implementation, configuration, model: `single_call` with `extraction-single-call` (Claude Opus 5.5 for the find call, effort high, temperature 0).
- Documents: as above.
- Harness: `scripts/benchmark_decision_examples.py`; both arms replayed with `FindOnly` answering the relate stage with no triples. Every paid call is metered in `tests/integration/fixtures/pipelines/extraction_benchmark_decision_examples/ledger.jsonl`, and a call whose worst case would take the ledger past the cap is not made.
- Scored on the gold as committed on 2026-12-21.
- Budget: the owner's cap is **$10** (2026-12-21).

## Results

_Filled in as the runs finish._

## Limits

_Filled in with the results._

## Verdict

_Open._

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_decision_examples.py examples   # the block the arm adds to the prompt
python scripts/benchmark_decision_examples.py control    # the control's four takes on the scored documents
python scripts/benchmark_decision_examples.py estimate --take 1
```

## Links

- Issue: #1682 (under #2225, #2223); its control is the relate prompt [#2202 kept](2026-12-21-relate-prompt-without-concept-objects.md)
- Pull requests: this page's
- Related: [Pre-review stage](2026-11-22-pre-review-stage.md) (the verdict this follows), [Three takes](2026-12-14-three-takes.md) (the noise thresholds)
