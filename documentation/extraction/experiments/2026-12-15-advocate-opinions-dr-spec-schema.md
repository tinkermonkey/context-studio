---
date: 2026-12-15
kind: experiment
implementations: []
models: [claude-sonnet-5-5]
takes: 3
cost_usd: null
verdict: open
reproducible: partly
---

# Do advocate opinions point at bad changes to the DR spec's schema? (2026-12-15)

## Question

The starter advocates (the Senior Ontologist, the Senior Software Architect, the Senior Product Manager, the Senior Software Engineer and the Senior Quality Assurance Engineer) were written to judge changes to a taxonomy's schema: its classes, relationship types, attributes and definitions. Their first measurement, [Advocate opinions](2026-12-03-advocate-opinions.md), could only ask them about a proposal of *individuals*, the one kind of proposal a person had already decided in full. Its verdict was inconclusive, and it named a schema proposal as the place to test the personas and their taxonomy lookups.

This experiment asks the same panel about a proposal of schema changes to the Documentation Robotics (DR) spec taxonomy, where some changes are known to be good and some known to be bad, and compares the panel's opinions with those labels in two arms: the briefing alone, and the briefing with taxonomy lookups. If the advocates' oppose and concern opinions land on the bad changes and not on the good ones, they could point a person reviewing a spec gap at what needs a closer look; if they land on both alike, they are noise to read past.

The idea follows the usual way review aids are judged, by their precision and recall against decisions made without them, and the first measurement's design, so the two can be read side by side.

## Where schema proposals with a verdict can come from

A test needs operations whose right answer is known before the advocates are asked. Three sources were looked at.

| source | what exists | what an advocate's opinion would be measured against | used here |
|---|---|---|---|
| The schema pipelines (definition refinement, connection refinement, relationship reflection, schema extraction) run on the DR spec taxonomy | Nothing yet: no run of any schema pipeline on the DR spec, in the workspace or a QA copy | A person's review of every operation the run proposes, made without seeing the opinions (blind) | No: the most realistic source, but it needs a paid pipeline run and a person to decide every operation before the advocates can be scored; a follow-up once this test says whether the panel is worth that review |
| Spec gaps the practice routes to Context Studio as proposals | 62 proposals a person decided and DR landed between 2026-11-05 and 2026-12-08, recorded in DR's `spec/tools/data/cs-decisions/` (113 relationship types created, 50 renamed, 169 deleted, plus attribute, enum-value and definition changes the records name by title) | The person's decision on each operation. DR keeps only what landed, so these are the decisions to accept; the operations the person rejected or changed lived in the Context Studio workspace of the time, which is not on this machine (its main checkout has no workspace database) | Yes, as the **known-good** changes: each is removed from a QA copy of the taxonomy and proposed again |
| A hand-made set of known-good and known-bad changes | Built for this test | The label given when it was built, each bad change tied to a rule it breaks in DR's design charter (`spec/DESIGN_CHARTER.md`, "How to judge a proposed change") or to an oppose condition a persona states, and the whole set checked by the owner before any paid run | Yes, as the **known-bad** changes |

Combining the second and third gives good changes a person really decided and bad changes whose fault is named, at no pipeline cost. Its weakness is that the bad changes are made for the test (see Limits).

## Decision rule (set in advance)

Written before any paid run, and before the sample is built.

- **The sample: 40 operations in one proposal** (one briefing per advocate covers at most 40), **28 known-good and 12 known-bad**, so the base rate of bad operations is 12 / 40 = 0.30.
  - **Known-good (28)**, from the landed proposals in DR's `spec/tools/data/cs-decisions/` at DR commit `2df2213e`, drawn with seed 2026 and at most 2 from any one proposal, in four kinds: 14 relationship types the records list as created; 8 attribute or enum-value additions; 3 classes created; 3 definition rewordings (the text before is DR's at the record's `source_revision`). The bulk relationship rules passes (renames and deletes) are left out, because their earlier state is gone from the taxonomy. A drawn change the current `dr_spec` bundle does not hold is replaced by the next draw.
  - **Known-bad (12)**, each breaking one stated rule:
    - 4 **inverses of landed decisions**: the opposite of a change the person accepted, where the charter says the opposite is a defect (say, making a free-text attribute required again after the person removed the requirement, or reversing a `serves` the person set provider -> consumer);
    - 5 **charter or persona faults visible in the briefing**: one concept declared in two places (a near-duplicate class or attribute in the same layer); two predicates with one meaning between the same pair of classes; a `composes` or `aggregates` running part -> whole; a definition that is circular or a list of examples; a required attribute an engineer can't fill from the code;
    - 3 **faults only a lookup can find**: the class, attribute or relationship type the change duplicates or contradicts is outside the operation's neighbourhood in the briefing (checked at staging: the briefing text does not name it).
  - **Every operation gets a one-sentence rationale** in the same form ("Adds X so that a model can say Y"), written before any run, so that neither the landed proposal's longer argument nor a made-up one gives the label away. The owner checks the 40 labels and rationales before the first paid run, and may swap any item; the swaps are listed on this page.
- **Amended while building the sample, before any paid run** (2026-12-15). The counts and the rule above stay as written except:
  - **No classes among the known-good.** A class proposed again without the relationship types and attributes that landed with it is a bare class, which the Senior Software Architect would fairly question; its label would no longer be the person's decision. The 3 class slots go to relationship types and attribute changes: **16 relationship types, 9 attribute changes** (7 enum values added, 1 attribute added, 2 attributes made optional) **and 3 definition rewordings**.
  - **Two values a mapping rule names were dropped from the draw**: the `c4` mapping between the DR spec and C4 names `developer-tool` and `library` of `technology.systemsoftware.software_type`, so the taxonomy refuses to remove them (`mapping_in_use`) and they can't be proposed again. The next draws took their place.
  - **Known-bad by kind: 4 inverses, 4 visible, 4 lookup-only**, not 4, 5 and 3. The attribute `method` on `api.operation` (duplicating `http_method`) was written as visible, but at staging the briefing of a new attribute did not list its class's other attributes, so only a lookup shows the duplicate. Recall is reported by kind as 4, 4 and 4.
  - **The rationales are one template per kind** ("Adds the relationship type A serves B, so a model can record it.", "Rewords the definition of X."), the same for good and bad.
- **The measures**, as in the first measurement, for the panel (an operation counts as flagged when any advocate flags it) and for each advocate, with "flagged" read twice, as oppose and as oppose or concern:
  - precision: of the operations flagged, the share that are known-bad;
  - recall: of the 12 known-bad, the share flagged, also split by kind (4 inverses, 5 visible, 3 lookup-only);
  - good flagged: of the 28 known-good, the share flagged;
  - reported, not judged: support on known-good operations, the lookups each advocate made, and how many rationales on a flagged known-bad operation name the rule or the conflicting identifier.
- **Is an arm a useful signal?** Yes if, in the mean of its takes, the panel's oppose-or-concern precision is at least twice the base rate (0.60) with recall at least 0.5. No if its precision is under 0.42 (1.4 times the base rate, the same ratio as the first measurement's 0.35 to 0.25). Between the two is inconclusive.
- **Lookups against the briefing alone.** Three takes per arm, paired by take. Lookups are better if their panel oppose-or-concern recall is higher in every take by at least 2 of the 12 known-bad, and good flagged is no more than 3 of 28 higher on average. Worse by the mirror rule. Anything else is no difference. The 3 lookup-only faults are too few to decide on and are reported.
- **Personas, briefing or lookups.** The recommendation follows the rationales on the known-bad operations the panel misses: if the advocates that miss them say the change is outside their concern, or raise the fault as a concern where the charter calls it a defect, the personas need a stated bar (#1960); if they engage but lack a fact the briefing doesn't carry and make no lookup, the briefing or the lookup prompt does. A recommendation to change the personas, their stated bars or the starter data is the owner's decision, not this page's.

## Method

- Pipeline: `advocate_review`, default implementation and configuration (Claude Sonnet 5.5, temperature 0, 8,000 output tokens, context policy `summary`); the briefing arm with `lookup_rounds` 0, the lookups arm with 4 (the default).
- Panel: the five starter advocates (`local-server/datafiles/starter_advocates.json`, no stated bar), the panel the `dr-spec` demo dataset seats on the DR spec taxonomy.
- Taxonomy: fresh databases in the worktree with the `dr-spec` demo dataset (#1938) loaded as it ships (its bundle is behind the DR spec, #2199, so only changes it holds were drawn), then each known-good change removed by one applied proposal of the items' `revert` operations, so the pending proposal adds back what the spec has today. The app runs in the script's process from the worktree's `local-server/`, with `CONFIG_PATH` naming the main checkout's `config.json`, so the databases land in the worktree and the API key is never copied into it (a `./dev.sh --worktree` instance writes its own config, key included, into the worktree).
- Items: `local-server/experiments/advocate_opinions/dr_spec_items.json`, each item with its label, kind, fault, operation, rationale, the revert that removes a known-good change, and where it comes from (the landed proposal, or the rule a known-bad one breaks).
- Proposal: one pending, review-only proposal of the 40 operations in a shuffled order (seed 2026), titled "DR spec gaps", from the `user` source (as a spec gap DR proposes is), with the one-sentence rationales and no labels.
- Takes per arm: 3, paired by take index.
- Scoring: `local-server/scripts/measure_advocate_opinions.py`, extended with `stage --items` to stage a proposal from the items file (labels and faults from the file instead of from a person's review), to write the briefing every advocate reads for checking, and to split recall by kind of fault.
- Budget: the first measurement cost $0.60 to $0.78 a run of five advocates on 40 operations of individuals. A schema operation's briefing carries its class's evidence pack and neighbourhood, so a run is expected at $0.80 to $1.20 with the briefing alone and $1.00 to $2.50 with lookups, if advocates use them on a schema proposal: **about $6 to $11 for the six runs, capped at $15**. `stage` counts the briefing's tokens before any call; if that projects past the cap, the test stops and asks again.
- At staging the briefing came to 134,970 characters, about 34,000 tokens. Five advocates each reading it is about 170,000 input tokens a run ($0.34 at $2 a million) and up to 40,000 output tokens ($0.40), so about $0.75 a run with the briefing alone; with lookups each of up to 4 more rounds sends it again, at most about $2.20 a run. Six runs project at $3 to $9, under the $15 cap.
- Actual cost: not yet run.

## Results

Not yet run.

## Limits

- The known-bad changes are made for the test. They are faults the charter names, which a real spec gap may make less plainly; a panel that catches them may still miss the subtler faults of a real proposal. The blind review of a schema pipeline's proposal is the test that would say that.
- The known-good changes are ones a person accepted, but a reviewer's acceptance is the reference, not the truth: an advocate may raise a fair doubt about a change that landed.
- One proposal of 40 unrelated operations is larger and more mixed than a real spec gap (1 to 31 operations, usually one topic).
- 12 known-bad operations is a small number: a difference of one or two is within what a second take could change.
- The DR taxonomy in the QA copy is today's spec with the known-good changes removed, not the spec as it was when each was proposed; later changes that build on them stay.

## Verdict

Open: the test has not run.

## Reproduce

Not yet run. The items file, the staging and the commands will be listed here with the results.

## Links

- Issues: #2197 (this experiment), #2198 (the blind review that follows), #1785 (the first measurement), #1960 (stated bars), #1938 (the DR spec demo dataset)
- Pages: [Advocate opinions](2026-12-03-advocate-opinions.md)
- Pull requests: (this page's)
