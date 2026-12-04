---
date: 2026-12-03
kind: experiment
implementations: []
models: [claude-sonnet-5-5]
takes: 3
cost_usd: 3.91
verdict: inconclusive
reproducible: partly
---

# Do advocate opinions point at what a person rejects? (2026-12-03)

## Question

A taxonomy's advocates (personas that each speak for one constituent: the Senior Ontologist, the Senior Software Architect and three more) give an opinion on each operation of a proposal before a person reviews it. If their oppose and concern opinions land on the operations the person goes on to reject or change, they could point a reviewer at what needs a closer look; if they land just as often on operations the person keeps, they are noise the reviewer has to read past.

This experiment asks the starter panel about operations a person has already decided, and compares its opinions with the person's verdicts, in two arms: the briefing alone (one call per advocate), and the briefing with taxonomy lookups (each advocate may search the taxonomy and read entities and relationships for up to four rounds before answering). It is the first measure of whether advocates help review, part of measuring review value per pipeline (#1616).

## Decision rule (set in advance)

Written before the first paid run.

- **The verdicts.** The `edit_check` gold check: a person reviewed the benchmark's gold extraction of that document as one proposal on 2026-11-18 (the Review page's gold mode). Of its 129 operations, the person kept 111, retyped 7 individuals (applied with another class) and rejected 3 individuals as too generic. 8 relationships were rejected only because one of their ends was; they are not a verdict on the relationship and are left out. An operation is **changed** when the person rejected or retyped it.
- **The sample.** One briefing covers at most 40 operations, so each run asks about the same 40: all 10 changed operations and 30 kept ones drawn at random (seed 1785), individuals and relationships in the proportion they were kept. The base rate of changed operations in the sample is 10 / 40 = 0.25.
- **The measures,** for the panel (an operation counts as flagged when any advocate flags it) and for each advocate, with "flagged" read twice, as oppose and as oppose or concern:
  - precision: of the operations flagged, the share the person changed;
  - recall: of the 10 changed operations, the share flagged (also split into the 3 rejected and the 7 retyped);
  - kept flagged: of the 30 kept operations, the share flagged.
- **Is an arm a useful signal?** Yes if, in the mean of its takes, the panel's oppose-or-concern precision is at least twice the base rate (0.50) with recall at least 0.5. No if precision is under 0.35 (close to flagging at random). Between the two is inconclusive.
- **Lookups against the briefing alone.** Three takes per arm, paired by take. Lookups are better if their panel oppose-or-concern recall is higher in every take by at least 2 of the 10 changed operations, and kept flagged is no more than 3 of 30 higher on average. Worse by the mirror rule. Anything else is no difference.
- **Personas or briefing.** The recommendation follows the rationales of the opinions on the changed operations: if the advocates that miss them say the change is outside their concern, or judge the class definitions rather than the individual, the personas need tuning; if they engage with the operation but lack what the person used (the source passage's context, the competing classes), the briefing does.

## Method

- Pipeline: `advocate_review`, default implementation and configuration (Claude Sonnet 5.5, temperature 0, 8,000 output tokens, context policy `summary`); the briefing-alone arm with `lookup_rounds` 0, the lookups arm with 4 (the default).
- Panel: the five starter advocates (`local-server/datafiles/starter_advocates.json`), all asked in every run, seated on the DR taxonomy's panel.
- Proposal: a pending copy of the `edit_check` gold check proposal, with each operation as it was proposed (its classes, evidence and relationship ends) and without the person's decisions or the gold's tier notes, so no advocate sees the verdict.
- Takes per arm: 3, run on 2026-12-03, paired by take index.
- Budget and actual cost: the whole proposal would take four briefings per advocate, so each run asks about the 40-operation sample, one briefing per advocate. Six runs cost $3.91 at list price, counting every input token as uncached (an upper bound): $0.60 to $0.78 a run of five advocates.

## Results

Three takes per arm, the five advocates asked about the same 40 operations in every run (10 changed by the person, 30 kept). "Flagged" counts an operation once, however many advocates flag it.

**The panel, oppose only:**

| arm | take | flagged | precision | recall (of 10 changed) | rejected (of 3) | retyped (of 7) | kept flagged (of 30) |
|---|---|---|---|---|---|---|---|
| briefing | 1 | 7 | 0.86 | 0.60 | 0 | 6 | 1 |
| briefing | 2 | 7 | 0.86 | 0.60 | 0 | 6 | 1 |
| briefing | 3 | 8 | 0.75 | 0.60 | 0 | 6 | 2 |
| lookups | 1 | 6 | 1.00 | 0.60 | 0 | 6 | 0 |
| lookups | 2 | 6 | 1.00 | 0.60 | 0 | 6 | 0 |
| lookups | 3 | 7 | 0.86 | 0.60 | 0 | 6 | 1 |

**The panel, oppose or concern** (the measure the decision rule uses):

| arm | take | flagged | precision | recall (of 10 changed) | rejected (of 3) | retyped (of 7) | kept flagged (of 30) |
|---|---|---|---|---|---|---|---|
| briefing | 1 | 21 | 0.48 | 1.00 | 3 | 7 | 11 |
| briefing | 2 | 19 | 0.47 | 0.90 | 2 | 7 | 10 |
| briefing | 3 | 18 | 0.56 | 1.00 | 3 | 7 | 8 |
| lookups | 1 | 18 | 0.50 | 0.90 | 2 | 7 | 9 |
| lookups | 2 | 21 | 0.48 | 1.00 | 3 | 7 | 11 |
| lookups | 3 | 20 | 0.50 | 1.00 | 3 | 7 | 10 |
| **briefing, mean** | | 19.3 | **0.50** | 0.97 | | | 9.7 (0.32) |
| **lookups, mean** | | 19.7 | **0.49** | 0.97 | | | 10.0 (0.33) |

Paired by take, lookups minus briefing: changed operations flagged -1, +1, 0; kept operations flagged -2, +1, +2.

**Each advocate, oppose or concern, three takes pooled** (precision; changed operations flagged, of 30; kept operations flagged, of 90):

| advocate | briefing | lookups |
|---|---|---|
| Senior Ontologist | 0.60; 29; 19 | 0.55; 24; 20 |
| Senior Software Engineer | 0.57; 25; 19 | 0.58; 21; 15 |
| Senior Quality Assurance Engineer | 0.74; 25; 9 | 0.88; 29; 4 |
| Senior Software Architect | 0.57; 20; 15 | 0.71; 20; 8 |
| Senior Product Manager | 0.58; 19; 14 | 0.68; 21; 10 |

**Runs** (Claude Sonnet 5.5):

| arm | take | opinions | oppose / concern / support / no view | lookups made | tokens in / out | cost |
|---|---|---|---|---|---|---|
| briefing | 1 | 203 | 14 / 60 / 109 / 20 | 0 | 138,133 / 35,478 | $0.63 |
| briefing | 2 | 203 | 14 / 55 / 102 / 32 | 0 | 138,133 / 35,310 | $0.63 |
| briefing | 3 | 203 | 14 / 46 / 108 / 35 | 0 | 138,133 / 32,843 | $0.60 |
| lookups | 1 | 205 | 6 / 52 / 106 / 41 | 1 | 178,613 / 27,218 | $0.63 |
| lookups | 2 | 205 | 6 / 59 / 101 / 39 | 2 | 179,266 / 27,550 | $0.63 |
| lookups | 3 | 204 | 8 / 56 / 97 / 43 | 3 | 248,804 / 28,661 | $0.78 |

What the numbers show:

- **An oppose is a precise signal, and a narrow one.** 75-100% of the operations the panel opposes are ones the person changed, and at most 2 of the 30 kept operations draw an oppose. But the opposes all land on the same six operations: risks the proposal typed as `motivation.assessment` that the person retyped as `motivation.driver`. The advocates give the person's reason: DR's definition of a driver covers a risk stated before it is analysed. No advocate opposes the three operations the person rejected as too generic, or the seventh retype (a principle the person made a goal).
- **A concern catches nearly everything, and a third of what is right.** Counting concerns, the panel flags 9 or 10 of the 10 changed operations in every take, and about 10 of the 30 kept ones, so half of what it flags is something the person kept. On the three rejections the advocates engage with the operation and say something close to the person's reason (the title names the experiment, not the finding; "activation conditions" is a bundle of several things), but as a concern, not an oppose.
- **The kept operations it flags are few and the same each time.** 15 of the 30 kept operations draw a concern in at least one of the six runs, and four draw most of them: a product measure typed `apm.metricinstrument` (23 concerns over six runs; DR defines the class as an OpenTelemetry instrument, which the benchmark's rules deliberately stretch), "Suggestion" beside the features of the same name (22), a requirement whose title joins two things (16) and an outcome with two ends (16). These are doubts a reviewer could reasonably share; the person settled them the other way.
- **The lookups made no difference, because the advocates hardly used them.** Given four rounds, the five advocates made 1, 2 and 3 lookups in all over the three runs (6 lookups in 15 advocate answers, 11 of which made none; half the lookups were the Quality Assurance Engineer's). Every measure is within one or two operations of the briefing alone, in both directions. The correct opposes rest on the class definitions the briefing already carries.
- **Advocates differ more in precision than in what they find.** The Quality Assurance Engineer is the most precise (0.74 and 0.88) and flags the fewest kept operations; the Senior Ontologist and the Senior Software Engineer flag the most of both. All five tend to flag the same operations.

## Limits

- One document, one person, one review. 10 changed operations is a small number: a difference of one or two operations is within what a second take could change.
- The proposal is a gold extraction, which a model made with care and a person then checked; a pipeline's proposal has more wrong operations (about 40% of `single_call`'s proposals match nothing in gold). The panel is measured here on the harder case, where most operations are right.
- The starter advocates were written for schema changes (classes, relationship types, definitions). A proposal of individuals asks them about instance data, which only some of their perspectives speak to.
- The person's verdicts are the reference, not the truth: a retype the person made can be arguable, and an operation an advocate opposes can be one the person was right to keep.

## Verdict

**Inconclusive by the rule set in advance, with a clear lead.**

- **Is the panel a useful signal?** With oppose or concern as the flag, the briefing arm's mean precision is 0.50 with recall 0.97, which meets the "useful" bar exactly; the lookups arm's is 0.49, just under it, so inconclusive. Both sit on the threshold, and the 0.01 between them is one operation: read together, a concern is about as likely to be on a kept operation as on a changed one. Read as oppose alone, the panel is a strong signal on what it catches (mean precision 0.82 briefing, 0.95 lookups; at most 2 kept operations flagged in a run), but it catches only one kind of change (6 of 10, all the same retype).
- **Lookups against the briefing alone:** no difference by the rule (paired changes of -1, +1 and 0 changed operations). The lookups cost about the same (+$0.06 a run on average) and the advocates hardly call them.
- **Tune the personas, not the briefing.** The briefing carried what every correct oppose turned on: the class definitions, quoted back in the rationales. The advocates also engaged with the three rejected operations and named roughly the person's reason; what they lacked was a bar for when a doubt is an oppose. The starter personas say when to oppose a schema change (overlap, a circular definition, a false is-a) and nothing about an individual: whether it is one thing, whether its class's definition admits it, whether it is too generic to be an element. Concern then becomes the answer to any doubt, and half the flags land on kept operations. The next step is personas, or a panel instruction, that give advocates on proposals of individuals a stated bar (oppose when the class definition excludes the individual or the item is not one element; concern only for a named, checkable doubt), measured again on this sample. The lookups need no tuning yet: advocates do not reach for them on a proposal whose classes the briefing already defines. A schema proposal, which these personas were written for, is where they would be tested.

Nothing in the app changed: advocates and their defaults are as they were, and the extraction [current state](../README.md) is not affected (advocates are not an extraction pipeline).

## Reproduce

Partly reproducible: the person's verdicts are in the workspace database (the gold check proposal of `edit_check`, whose outcome is in `local-server/tests/integration/fixtures/pipelines/extraction_benchmark/edit_check/gold.json`), and the runs call the LLM. From a git worktree, against a QA copy of the workspace:

```bash
./dev.sh --worktree --from-workspace           # then stop its back end: the script runs the app itself
cd local-server
export CONFIG_PATH=$PWD/../.qa-instance/config.json
python scripts/measure_advocate_opinions.py stage --proposal <gold check proposal id> --out ../.qa-instance/measure
python scripts/measure_advocate_opinions.py ask --out ../.qa-instance/measure --arm briefing --take 1 --spend
python scripts/measure_advocate_opinions.py ask --out ../.qa-instance/measure --arm lookups --take 1 --spend
python scripts/measure_advocate_opinions.py score --out ../.qa-instance/measure
```

With seed 1785 and the workspace of 2026-12-03, `stage` samples seqs 3, 4, 7, 10, 13, 15, 20, 22, 23, 24, 26, 28, 32, 37, 40, 51, 52, 53, 55, 57, 58, 59, 60, 61, 62, 65, 66, 75, 82, 84, 94, 95, 96, 100, 101, 103, 112, 115, 120 and 122. Each run's opinions were kept in its `run-*.json` (scratch; not reproducible from the repository).

## Links

- Issues: #1785 (this experiment), #1616 (review value per pipeline), #1779 (the briefing), #1782 (the lookups)
- Pull requests: (this page's)
