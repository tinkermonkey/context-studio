---
date: 2026-12-05
kind: experiment
implementations: [single_call]
models: [clef]
takes: 3
cost_usd: 0.02
verdict: rejected
reproducible: yes
---

# Do litmus tests improve the typing of confusable individuals? (2026-12-05)

Paths below are under `local-server/`. Harness: `scripts/benchmark_litmus.py`.

**In short:** no. With every suggestion taken, the three kept litmus tests lower typed F1 on the confusable individuals on dev (−0.030) and on the holdout (−0.014). Of the 25 suggestions, 1 was right. The tests could not have paid off on this benchmark anyway. `single_call` already types these classes right 87 to 100% of the time. A perfect retyper would lift their typed F1 by only +0.034 on dev and on the holdout, under the +0.08 noise threshold. The run also found a defect in how the advice picks a suggestion (#2033). As built, 314 of its 333 suggestions were for individuals of a third class the test does not separate, and 3 of the 333 were right. The defect is fixed in the same pull request.

## Question

Litmus tests are yes/no questions that tell two confusable classes apart (design #1333). A decision model answers them against a passage. Since #1997, `single_call` asks the kept tests about each typed individual and suggests a class when the answers point elsewhere. The suggestion is advice only, for the reviewer. Does taking that advice improve typing where it is meant to help, on the individuals whose class has a confusable sibling? The reading answers the House gate "Workbench extraction pays off".

## Decision rule (set in advance)

From #1998 and the design agreed on 2026-12-04, coded in `summarize` before any answer was recorded:

- **Pays off** when the mean paired Δ typed F1 on the confusable individuals (after − before, same take) is at least +0.08 on dev, and the holdout's is not below −0.08.
- **Doesn't pay off** otherwise.

The confusable individuals are the gold individuals whose class is one of the six classes the tests sit on. Type accuracy on them, and how often a suggestion is right, are reported beside the rule.

## Method

- **Extraction:** `single_call` as shipped (configuration `extraction-single-call`, Opus 5.5), replayed from its three recorded takes through the app's path (`scripts/benchmark_replay.py`). The takes are the ones [R1 against `single_call`](2026-12-04-r1-against-single-call.md) scored. No LLM call was made.
- **Tests:** the three the [drafting run](2026-12-05-litmus-drafting-dr-spec.md) proposed, copied into `tests/integration/fixtures/pipelines/extraction_benchmark_litmus/tests.json` and kept in the benchmark ontology:
  - Goal / Principle (`goal_not_principle`)
  - TechnologyInterface / TechnologyService (`technologyinterface_not_technologyservice`)
  - TechnologyProcess / Feature (`technologyprocess_not_feature`)
- **Advice:** the app's own advice step (`LitmusAdvisor`, #1997) wired into the replayed run. Clef (`litmus.decision_model`, else the decision models' default) answers.
- **Arms:** *before* is the extraction as it is. *After* is the same extraction with every suggested class taken, as a reviewer who always took them would leave it. *Oracle* is the ceiling for retyping. A prediction matched to a gold individual of those classes gets its gold class. A prediction typed into one of them wrongly, matched to a gold individual of another class, gets its gold class too. A prediction typed into them that gold accepts stays as it is.
- **Measures:** typed F1 over the confusable individuals, read as the benchmark reads typing. Recall is over the gold individuals of the six classes. Precision is over the predictions typed into them. The same measure is also reported without the gold individuals the tests' examples came from ("unseen"). Each suggestion is judged against gold: right, wrong (the extraction was right), wrong (neither class), or on an individual gold doesn't hold.
- **Documents:** `edit_check`, `gitlab_architecture` (dev), `wikimedia_enterprise` (holdout), all with person-checked gold. Confusable individuals: 15, 20 and 23. Of them, 5, 8 and 14 are not the tests' own examples.
- **Takes:** three, paired by take index.
- **Cost:** 366 Clef calls, $0.0205 (estimated $0.01 beforehand, against a $1 cap Austin approved).

## Results

With the suggestion rule fixed (#2033):

| split | take | confusable typed F1 before | after | Δ | oracle | unseen before | after | overall typed F1 before | after |
|---|---|---|---|---|---|---|---|---|---|
| dev | 1 | 0.518 | 0.492 | −0.026 | 0.583 | 0.381 | 0.370 | 0.535 | 0.527 |
| dev | 2 | 0.561 | 0.522 | −0.039 | 0.583 | 0.391 | 0.357 | 0.557 | 0.546 |
| dev | 3 | 0.590 | 0.565 | −0.026 | 0.604 | 0.430 | 0.377 | 0.587 | 0.577 |
| **dev** | **mean Δ** | | | **−0.030** | **+0.034** | | **−0.033** | | **−0.010** |
| holdout | 1 | 0.625 | 0.625 | 0 | 0.694 | 0.456 | 0.456 | 0.618 | 0.618 |
| holdout | 2 | 0.769 | 0.728 | −0.042 | 0.792 | 0.673 | 0.608 | 0.634 | 0.624 |
| holdout | 3 | 0.538 | 0.538 | 0 | 0.549 | 0.375 | 0.375 | 0.570 | 0.570 |
| **holdout** | **mean Δ** | | | **−0.014** | **+0.034** | | **−0.022** | | **−0.004** |

The oracle column is the oracle's typed F1. Its mean Δ is against before.

Type accuracy on the confusable individuals found: 0.87 to 1.00 before, −0.013 (dev) and −0.018 (holdout) after.

The suggestions, over the nine document-takes:

| | right | wrong, extraction was right | wrong, neither | not in gold | all |
|---|---|---|---|---|---|
| fixed rule (#2033) | 1 | 11 | 1 | 12 | 25 |
| as built in #1997 | 3 | 133 | 23 | 174 | 333 |

The one right suggestion retypes "Minimize false positives, evolve heuristic per project" in `edit_check` from Principle to Goal. The rest repeat across takes:

- In `edit_check`, "Moderators must be empowered to configure Edit Check", typed Principle (which gold accepts), is suggested as a Goal in every take.
- In `wikimedia_enterprise`, "Democratize data…", typed Principle, is suggested as a Goal. Gold's class is Goal, but it accepts Principle too, so the suggestion counts as wrong where the extraction was right.
- In `gitlab_architecture`, the goal "Alleviate pressure from Puma" is suggested as a Principle. It is one of the Goal test's own examples. "Log responsibly" is suggested as a Principle too, but gold doesn't hold it.
- TechnologyProcess individuals (database migrations, the release process, a Rake task) are suggested as Features.
- Features such as compressed dumps and hourly batches are suggested as TechnologyProcesses.

The TechnologyProcess test answers backwards on real passages, though it agreed on 0.92 of its examples. No benchmark gold individual has TechnologyProcess as its class. Two `gitlab_architecture` individuals accept it as an alternative, and no suggestion toward it was right.

**Applying the rule:** dev mean Δ −0.030 against +0.08 needed. **Doesn't pay off.**

### The suggestion rule as built (#2033)

The advice asks each individual the kept tests on its class *or a sibling class*. As built in #1997, every answer counted toward the suggestion. A test attached both ways ("a goal rather than a principle?") presumes the thing is one of its two classes. Its *no*, asked about an Assessment or an Outcome, pushed it toward Principle. A Milestone or a Persona was pushed toward Feature by "not a build process". 314 of the 333 suggestions were for individuals of a third class. With every one taken, typed F1 on the confusable individuals fell by 0.184 (dev) and 0.152 (holdout), and overall typed F1 by 0.093 and 0.140. The scores are in `benchmark-as-built-rule.json`.

The fix: a test attached both ways counts only for an individual typed into one of its classes. Its answer still shows as evidence. A test attached one way ("is it X?") still speaks to siblings. The answers recorded for this run are the same under both rules, because the same tests are asked. Only the suggestion changes.

## Limits

- Three tests on six classes, about 58 gold individuals per take, half of them the tests' own examples. The "unseen" subset is 27 individuals.
- The benchmark cannot show a payoff at this size. The oracle ceiling is below the threshold because `single_call` already types these classes well. Its errors on them are finding and spurious individuals, which retyping can't fix.
- "After" takes every suggestion. A reviewer who checks each one would take fewer, so the after column is the worst case for following the advice. The suggestion table is the better guide to what a reviewer would see: 1 useful suggestion in 25.
- The tests were drafted and measured on short gold snippets. The extraction's passages are its own quotes, often longer. A test measured reliable on snippets can answer differently on them, as the TechnologyProcess test did.
- One decision model (Clef), one set of answers.

## Verdict

**Rejected: the litmus tests don't pay off on the benchmark.** By the rule, typed F1 on confusable individuals falls (dev −0.030, holdout −0.014). Even a perfect retyper could not reach +0.08 here. That is the reading for the gate "Workbench extraction pays off": not shown by typing on this benchmark, which leaves the tests no room to help.

Changed in the same pull request: the advice's suggestion rule (#2033). Nothing else changes. The tests stay advisory (v1 never retypes). The three drafted tests stay proposals for review. The TechnologyProcess test should not be accepted on this evidence.

## Reproduce

```bash
# from local-server/, offline and free: every answer is recorded
python scripts/benchmark_litmus.py report
# what a new recording would send, free
python scripts/benchmark_litmus.py estimate
# record what is missing (costs; needs the decision model configured in config.json)
python scripts/benchmark_litmus.py record --spend
```

Recordings: the decision model's answers in `tests/integration/fixtures/pipelines/extraction_benchmark_litmus/decisions.json`. `single_call`'s cassettes are those of [R1 against `single_call`](2026-12-04-r1-against-single-call.md).

## Links

- Issues: #1998, the defect #2033, design #1333
- Results: `tests/integration/fixtures/pipelines/extraction_benchmark_litmus/benchmark.json` (fixed rule), `benchmark-as-built-rule.json` (as built)
