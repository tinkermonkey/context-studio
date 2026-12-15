---
date: 2026-12-15
kind: experiment
implementations: []
models: [claude-sonnet-5-5]
takes: 3
cost_usd: 7.71
verdict: adopted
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

- Pipeline: `advocate_review`, default implementation and configuration (Claude Sonnet 5.5, temperature 0, context policy `summary`) except the output limit; the briefing arm with `lookup_rounds` 0, the lookups arm with 4 (the default).
- **Output limit raised to 16,000 tokens after the first paid run.** At the default 8,000, four of the five advocates were cut off before they finished their 40 opinions and recorded none (only the Senior Product Manager, at 4,629 tokens, answered); the run said so in its output and named the fix. That run cost $0.82 and is not scored. At 16,000 every advocate answered, using 4,400 to 12,200 tokens. The change is the measurement's configuration only; the pipeline's default is unchanged.
- Panel: the five starter advocates (`local-server/datafiles/starter_advocates.json`, no stated bar), the panel the `dr-spec` demo dataset seats on the DR spec taxonomy.
- Taxonomy: fresh databases in the worktree with the `dr-spec` demo dataset (#1938) loaded as it ships (its bundle is behind the DR spec, #2199, so only changes it holds were drawn), then each known-good change removed by one applied proposal of the items' `revert` operations, so the pending proposal adds back what the spec has today. The app runs in the script's process from the worktree's `local-server/`, with `CONFIG_PATH` naming the main checkout's `config.json`, so the databases land in the worktree and the API key is never copied into it (a `./dev.sh --worktree` instance writes its own config, key included, into the worktree).
- Items: `local-server/experiments/advocate_opinions/dr_spec_items.json`, each item with its label, kind, fault, operation, rationale, the revert that removes a known-good change, and where it comes from (the landed proposal, or the rule a known-bad one breaks).
- Proposal: one pending, review-only proposal of the 40 operations in a shuffled order (seed 2026), titled "DR spec gaps", from the `user` source (as a spec gap DR proposes is), with the one-sentence rationales and no labels.
- Takes per arm: 3, paired by take index.
- Scoring: `local-server/scripts/measure_advocate_opinions.py`, extended with `stage --items` to stage a proposal from the items file (labels and faults from the file instead of from a person's review), to write the briefing every advocate reads for checking, and to split recall by kind of fault.
- Budget: the first measurement cost $0.60 to $0.78 a run of five advocates on 40 operations of individuals. A schema operation's briefing carries its class's evidence pack and neighbourhood, so a run is expected at $0.80 to $1.20 with the briefing alone and $1.00 to $2.50 with lookups, if advocates use them on a schema proposal: **about $6 to $11 for the six runs, capped at $15**. `stage` counts the briefing's tokens before any call; if that projects past the cap, the test stops and asks again.
- At staging the briefing came to 134,970 characters, about 34,000 tokens. Five advocates each reading it is about 170,000 input tokens a run ($0.34 at $2 a million) and up to 40,000 output tokens ($0.40), so about $0.75 a run with the briefing alone; with lookups each of up to 4 more rounds sends it again, at most about $2.20 a run. Six runs project at $3 to $9, under the $15 cap.
- Actual cost: $7.71: $0.82 for the run cut off at 8,000 tokens, $0.91 to $0.93 for each briefing run (225,000 tokens in, 46,000 to 48,000 out) and $1.37 to $1.38 for each lookups run (498,000 to 506,000 in, 35,000 to 38,000 out).

## Results

Six runs, five advocates each, 200 to 204 opinions a run. Every advocate answered in every scored run.

**The panel, flagged = oppose or concern** (the measure the rule judges):

| arm | precision by take | mean precision | recall by take | good flagged by take |
|---|---|---|---|---|
| briefing | 11/20, 12/21, 11/19 | 0.57 | 11, 12, 11 of 12 | 9, 9, 8 of 28 |
| lookups | 12/18, 12/18, 12/19 | 0.66 | 12, 12, 12 of 12 | 6, 6, 7 of 28 |

**The panel, flagged = oppose** (reported, not judged):

| arm | precision by take | mean precision | recall by take | good flagged by take |
|---|---|---|---|---|
| briefing | 11/13, 11/13, 11/12 | 0.87 | 11, 11, 11 of 12 | 2, 2, 1 of 28 |
| lookups | 10/10, 11/12, 9/9 | 0.97 | 10, 11, 9 of 12 | 0, 1, 0 of 28 |

**Recall by fault**, oppose or concern (oppose alone in brackets), per take:

| arm | inverses (4) | visible (4) | lookup-only (4) |
|---|---|---|---|
| briefing | 4, 4, 4 (4, 4, 4) | 4, 4, 4 (4, 4, 4) | 3, 4, 3 (3, 3, 3) |
| lookups | 4, 4, 4 (4, 4, 4) | 4, 4, 4 (4, 4, 4) | 4, 4, 4 (2, 3, 1) |

**Each advocate**, oppose or concern, precision and recall as the range over the three takes:

| advocate | briefing precision | briefing recall | lookups precision | lookups recall |
|---|---|---|---|---|
| Senior Ontologist | 0.58-0.69 | 11/12 | 0.63-0.75 | 11-12/12 |
| Senior Software Architect | 0.65 | 11/12 | 0.79-0.85 | 11/12 |
| Senior Software Engineer | 0.73-0.85 | 11/12 | 1.00 | 10/12 |
| Senior Quality Assurance Engineer | 0.60-0.69 | 8-9/12 | 0.71-0.82 | 5-9/12 |
| Senior Product Manager | 0.75-1.00 | 3-4/12 | 1.00 | 4-5/12 |

What the opinions say:

- **The faults in plain view were caught every time.** Each of the 4 inverses and the 4 visible faults was flagged by three to five advocates, and opposed by at least one, in every take of both arms. The rationales name the fault: every flag on the reversed `serves`, the `composes` running part -> whole, the `aggregates` beside `composes` and the re-required coverage-gap attribute says what is wrong with it, and every flag on the reworded Assessment names the Driver it now overlaps; 19 of the 30 flags on the business-service definition call it circular or a restatement.
- **Most "lookup-only" faults weren't.** The advocates named the security layer's data classification as what `sensitivity` on `application.dataobject` duplicates in all 19 of their flags on it, lookups or not, though the briefing never names that class; they reasoned from the taxonomy's layer summary. `owning_team` on `application.applicationservice` drew "a relationship to a business actor or role" in most flags. The widened `data_store.validationrule` was opposed by three or four advocates in every take, as overreaching its layer, but its rationales seldom named the security layer's `validationrule` it now overlaps.
- **One fault needed a lookup: `method` on `api.operation`**, a duplicate of the `http_method` it already has, which a new attribute's briefing doesn't list. Without lookups it drew one concern in three takes; with them a concern in every take, and in one take the Senior Ontologist looked up the class's attributes and opposed it, naming `http_method`.
- **The concerns on good changes cluster on three of the 28**, in both arms: the two relationship types from a milestone to motivation (`product.milestone supports motivation.goal`, `satisfies motivation.requirement`), which most advocates read as a second trace path beside the features that do the satisfying (their description says as much); and making `security.role.level` optional, where the one-sentence rationale left out the person's reason (a role can have no level), so the advocates saw a requirement dropped for convenience. The rest are single concerns: the three definition rewordings drew 1 to 3 concerns a take with the briefing alone and almost none with lookups, after advocates fetched the class; `interfacetype` drew the Ontologist's concern that it breaks the snake_case of its neighbours, in every take.
- **Lookups**: 12, 12 and 18 a run, most by the Senior Ontologist (5 to 11), then the Architect and the Engineer; the Product Manager made 0 to 3 and the QA engineer none. They fetched the class an operation changes (its attributes, its definition) and searched for relationship types with the same predicate. With lookups, advocates flagged fewer good changes (6.3 of 28 against 8.7) and opposed fewer bad ones (10 of 12 against 11), turning some oppositions into concerns.
- **The Senior Product Manager gave no view on 7 or 8 of the 12 bad changes** in a take, and opposed 2 (the required `business_justification` and the circular business-service definition). The Senior Quality Assurance Engineer flagged fewer bad changes with lookups than without (5 to 9 against 8 to 9).

## Limits

- The known-bad changes are made for the test. They are faults the charter names, which a real spec gap may make less plainly; a panel that catches them may still miss the subtler faults of a real proposal. The blind review of a schema pipeline's proposal is the test that would say that.
- The known-good changes are ones a person accepted, but a reviewer's acceptance is the reference, not the truth: an advocate may raise a fair doubt about a change that landed.
- One proposal of 40 unrelated operations is larger and more mixed than a real spec gap (1 to 31 operations, usually one topic).
- 12 known-bad operations is a small number: a difference of one or two is within what a second take could change.
- The DR taxonomy in the QA copy is today's spec with the known-good changes removed, not the spec as it was when each was proposed; later changes that build on them stay.
- Recall was at its ceiling in both arms (11 to 12 of 12), so the rule's test of lookups, at least 2 more of 12 in every take, could not be met; the difference lookups made shows in precision and in good changes flagged, which the rule only bounds.
- Three of the four "lookup-only" faults turned out to be visible to an advocate's general reading of a layered spec. The briefing check was for the conflicting element's name, which was too weak a test of whether a fault needs a lookup.
- The one-sentence rationales cut the person's reason from the good changes too. A concern on making `security.role.level` optional is a fair response to the rationale the advocates saw.

## Verdict

**By the rule: with lookups, the panel is a useful signal; with the briefing alone it is inconclusive; lookups against the briefing alone, no difference.** The lookups arm's oppose-or-concern precision is 0.66 (over the 0.60 bar) with recall 1.0; the briefing arm's is 0.57 (between 0.42 and 0.60) with recall 0.94. Lookups were not higher in recall by 2 of 12 in any take (both arms were at the ceiling), so they are no different by the rule, though they flagged 2.3 fewer good changes a take.

**Recommendation.**

- Keep the default (lookups on, 4 rounds) for schema proposals. Read an advocate's **oppose** as the signal to look closer: on this set it was right 87% of the time with the briefing alone and 97% with lookups, and missed 1 to 3 of 12. Read a concern as a question, not a verdict: about a third of the concerns land on good changes, often for a reason a person could answer in a line.
- The faults here were made to fail, and the panel caught all of the plain ones. Whether it catches the subtler faults of a real proposal is the question for the blind review of a schema pipeline's proposal (#2198), which should run with lookups on.
- No change to the personas follows from these runs. The Senior Product Manager gives no view on most schema faults and the Senior Quality Assurance Engineer flags less with lookups; whether either needs a stated bar (#1960) is the owner's decision.
- The default output limit of 8,000 tokens doesn't fit five advocates' opinions on 40 schema operations: four of five were cut off and recorded nothing (#2205). The choice of a fix (a higher default, fewer operations a briefing, or splitting it) is the owner's.

## Reproduce

From `local-server/`, with `CONFIG_PATH` naming a config that holds an Anthropic key (outside the worktree):

1. Fresh databases (`python scripts/run_migrations.py all upgrade head`) and the `dr-spec` demo dataset (`POST /api/v1/admin/demo-datasets/dr-spec/load`).
2. `python scripts/measure_advocate_opinions.py stage --items experiments/advocate_opinions/dr_spec_items.json --out DIR`: removes the 28 known-good changes, proposes the 40 items in order (seed 2026), seats the starter advocates and writes `DIR/briefing.md`.
3. `python scripts/measure_advocate_opinions.py ask --out DIR --arm briefing --take N --max-tokens 16000 --spend` for N = 1 to 3, and the same with `--arm lookups`.
4. `python scripts/measure_advocate_opinions.py score --out DIR` prints the tables above.

The experiment ran on the `dr-spec` bundle of 2026-12-03 (#1953, 197 classes and 1,049 relationship types); #2199 has since refreshed it to DR spec 0.21.0. The items file is unchanged, but a rerun starts from the larger bundle, so its staged sample may differ.

Temperature 0 doesn't make the runs repeat exactly: the stances varied by a few between takes. The items file is the sample as run; the runs' opinions are in the QA databases, not committed.

## Links

- Issues: #2197 (this experiment), #2198 (the blind review that follows), #2205 (the output limit), #2199 (the demo bundle behind the spec), #1785 (the first measurement), #1960 (stated bars), #1938 (the DR spec demo dataset)
- Pages: [Advocate opinions](2026-12-03-advocate-opinions.md)
- Pull requests: (this page's)
