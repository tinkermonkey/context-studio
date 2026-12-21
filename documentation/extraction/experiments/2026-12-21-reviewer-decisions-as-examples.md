---
date: 2026-12-21
kind: experiment
implementations: [single_call]
models: [claude-opus-5-5]
takes: 1
cost_usd: 2.10
verdict: rejected
reproducible: yes
---

# The reviewer's own decisions as examples for `single_call` (2026-12-21)

Paths below are under `local-server/`. Harness: `scripts/benchmark_decision_examples.py`.

**In short:** with the reviewer's four retype decisions in its find prompt, `single_call` mistyped 12 individuals of the five scored dev documents in take 1, against 14 for the control: a fall of 2, short of the 3 the rule set in advance asks of each take (the control's own four takes range over 3). By the rule's early stop that take fails the first condition on its own, so the arm is **rejected** and take 2 was not recorded. The other conditions held in take 1 (typed F1 +0.021 dev, +0.055 holdout, found F1 +0.024 and +0.044, find output −2%), and none of those differences is outside the control's noise. Only 2 of the control's 14 dev mistypes were of a class the examples show, so there was little for the examples to fix; and two new dev mistypes (`software_design_pattern`) read specific problems as drivers, the direction the examples teach. The paid run cost **$2.10** of the $10 cap.

The rule and the decision were written on 2026-12-21; the rule before the first paid call (commit `549baa75`).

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

One paired take (take 1: the control is the default's committed recording). Single take; the second was not recorded, by the rule's early stop.

Split means over the scored documents (five dev, two holdout), and the individuals found with a class gold does not accept ("mistyped", summed over the split):

| | typed F1 dev | found F1 dev | type accuracy dev | mistyped dev | typed F1 holdout | found F1 holdout | mistyped holdout |
|---|---|---|---|---|---|---|---|
| control | 0.566 | 0.592 | 0.965 | 14 | 0.581 | 0.652 | 13 |
| arm | 0.587 | 0.615 | 0.930 | 12 | 0.636 | 0.696 | 11 |
| arm − control | +0.021 | +0.024 | −0.035 | **−2** | +0.055 | +0.044 | −2 |

Mistyped by document, control then arm: `gitlab_architecture` 6, 4; `mastodon_scaling` 0, 0; `software_architecture` 1, 2; `software_design_pattern` 0, 2; `wikimedia_enterprise` 7, 4; `activitypub` 7, 6; `microservices` 6, 5. The find calls wrote 66,872 tokens against the control's 68,442 (−2.3%).

### The rule

| condition | bar | take 1 | holds |
|---|---|---|---|
| 1. dev mistyped lower in each take | by at least 3 | −2 | **no** |
| 2. dev typed F1 and found F1 | not below −0.04 | +0.021, +0.024 | yes |
| 3. holdout typed F1, found F1, mistyped | not below −0.06, −0.04; mistyped not up by more than 4 | +0.055, +0.044, −2 | yes |
| 4. find output tokens | not more than 10% above | −2.3% | yes |

Condition 1 fails in take 1, so by the rule's early stop the arm is rejected and take 2 (about $2.3) was not recorded.

### What the examples touched (reported, not decided on)

`python scripts/benchmark_decision_examples.py mistyped --take 1` lists the mistyped individuals of both arms. The examples show three classes the reviewer chose: `motivation.driver`, `technology.systemsoftware` and `technology.node`.

- Of the control's 14 dev mistypes, 2 have one of those classes in gold: Logrotate in `gitlab_architecture` (typed with a stray goal beside system software) and "Make decisions at the last responsible moment" in `software_architecture` (a principle for gold's driver). The arm fixed the first and still mistyped the second. On the dev documents the examples had almost nothing to correct.
- The arm made new mistypes the control did not: `software_design_pattern`, which the control typed without a mistake, now has "Inappropriate pattern use increases complexity" and "Indirection may decrease runtime performance" typed as drivers where gold has assessments. That is the reviewer's rule about risks turned the wrong way round: gold types a risk stated in general as a driver and a specific problem as an assessment ([benchmark README](../../../local-server/tests/integration/fixtures/pipelines/extraction_benchmark/README.md), rule 7), and the examples show only the first half. `wikimedia_enterprise` moved the other way ("Content hard for machines to segment and understand", an assessment for gold's driver). One take cannot say whether this is the examples or the model's variation.
- The holdout's mistypes are mostly classes no example shows (the `activitypub` collections and endpoints; `microservices` antipatterns that gold has as meanings, which the person retyped in a decision the experiment may not use).

## Limits

- **One take.** The rule stops after a take that fails its first condition, so this is one arm take against the control's committed recording. A difference of 2 in a count of 14 is inside the control's own spread (13-16 over four takes), so the result is not "the examples do not help" but "they did not clear the bar set in advance, and in the one take there was little to fix". A second take would have cost about $2.3.
- **Little room.** The control types 94-97% of the dev individuals it finds with a class gold accepts, and only 2 of its 14 dev mistypes are of a class the four examples show. Examples drawn from the held-out documents cover the reviewer's decisions on those documents, which are the ones where the person changed the most (`edit_check` 7, `aosa_llvm` 5); the scored documents hold few such cases. The documents the examples came from could not be scored without scoring the arm on its own answers.
- **Four examples**, one per class pair and document, the first in gold order: a different choice (a better passage than a table cell for "Edit quality decreases", a decision with its reason) is another arm and was not tried.
- **Only individuals are scored.** The relate stage answers with no triples and the attribute fill is off, in both arms: relationships and attribute values are not measured. Typed F1 on these documents moves mostly with how many individuals a run finds (found F1 +0.024 here), which is noise of the same size as the control's.
- **The examples name DR classes.** They would fit a DR-spec extraction only; another taxonomy would need its own decisions. A feature that offers a workspace's own decisions to the extractor is a different thing from this block, and was not measured.
- **Gold.** The decisions are the person's checks of model-drafted gold, `drafted` read from the gold files before each check; the reviewer's reasons are not recorded, so the examples show the change and not why.

## Verdict

**Rejected, by the rule set in advance.** Condition 1 failed in take 1: dev mistyped fell by 2, the bar was 3. The find prompt is unchanged, no recordings were re-made, and nothing in the current-state page moves. The experiment's code stays as the harness (`scripts/benchmark_decision_examples.py`) with take 1 of the arm's find answers, so the result replays.

What the evidence points to, as the [pre-review stage](2026-11-22-pre-review-stage.md) said: the lever is the class definitions themselves (#1681), for example where Assessment and Driver draw their line on risks. The one place the examples visibly changed typing was this line, and they changed it in the wrong direction on `software_design_pattern` because the reviewer's rule is two-sided and an example shows one side.

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_decision_examples.py examples   # the block the arm adds to the prompt
python scripts/benchmark_decision_examples.py control    # the control's four takes on the scored documents
python scripts/benchmark_decision_examples.py estimate --take 1   # what a take of the arm would cost
python scripts/benchmark_decision_examples.py score              # both arms, paired, take 1
python scripts/benchmark_decision_examples.py mistyped --take 1  # which individuals each arm mistyped
python scripts/benchmark_decision_examples.py cost               # the ledger of the paid call
```

The arm's find answers are under `tests/integration/fixtures/cassettes/extraction_benchmark_decision_examples/take1/<document>.json`, the control's are the default's recorded takes, and the ledger of the paid calls is `tests/integration/fixtures/pipelines/extraction_benchmark_decision_examples/ledger.jsonl`. A second take of the arm is `record --take 2 --spend` (about $2.3), which needs a working Anthropic key (a worktree names the main checkout's `config.json` with `CONFIG_PATH`).

## Links

- Issue: #1682 (under #2225, #2223); its control is the relate prompt [#2202 kept](2026-12-21-relate-prompt-without-concept-objects.md)
- Pull requests: this page's
- Related: [Pre-review stage](2026-11-22-pre-review-stage.md) (the verdict this follows), [Three takes](2026-12-14-three-takes.md) (the noise thresholds)
