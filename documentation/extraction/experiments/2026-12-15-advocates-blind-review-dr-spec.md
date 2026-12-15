---
date: 2026-12-15
kind: experiment
implementations: []
models: [claude-sonnet-5-5, claude-haiku-5-5]
takes: 3
cost_usd: 0.85
verdict: open
reproducible: partly
---

# Do advocate opinions point at what a person rejects in a schema pipeline's proposal? (2026-12-15)

## Question

[Advocate opinions on the DR spec's schema](2026-12-15-advocate-opinions-dr-spec-schema.md) found the five starter advocates a useful signal on a hand-made set of good and bad schema changes, with taxonomy lookups on. Its bad changes were made to fail, and its limits named the open question: does the panel catch the subtler faults of a real proposal?

This experiment asks it on one. A schema pipeline proposes changes to the Documentation Robotics (DR) spec taxonomy; the owner decides every operation without seeing any advocate opinion (#2214); then the panel is asked about the same operations and its oppose and concern opinions are scored against the owner's decisions (#2198). The owner's decisions are the reference, and their share of rejections is the base rate the panel has to beat.

The design is the usual one for judging a review aid, its precision and recall against decisions made without it, as in the two earlier measurements, so the three can be read side by side. The blind order (the person first, the aid after) is what keeps the reference from leaning on the aid.

This page is written in two steps: the rule and the pipeline's run (#2213), committed before any paid call; then the panel's results and the verdict (#2198).

## Why relationship reflection

Three schema pipelines can propose changes to an existing taxonomy: definition refinement, connection refinement and relationship reflection. Most of the spec gaps DR has landed from Context Studio were relationship types (113 created, 50 renamed and 169 deleted between 2026-11-05 and 2026-12-08, by DR's `spec/tools/data/cs-decisions/`), so relationship reflection, which questions each relationship type, asks the panel about the kind of change the spec most often gets. It is also the pipeline built for a whole taxonomy: one call per relationship type over a scope, where the two refinement pipelines take one class or one set of connections a run and would need many runs to make a proposal of this size.

It asks the decision model three sorting questions per relationship type, "if not this, then what?" (the best source for the predicate and target, the best target for the source and predicate, the best predicate between the two), a port of DR's own `triage-reflect.ts`. A type whose answers name a concrete alternative becomes one operation (a rename, a reversal, a retarget, a duplicate removed, or a combination); one whose answers reproduce it, or find nothing better, proposes nothing.

**The size of the proposal, counted before any paid call.** The refreshed `dr-spec` demo bundle (DR spec 0.21.0, #2199) has 1,092 relationship types in 13 schemes. The count of operations depends on the model's answers, so it can't be known without asking; two things bound it:

- `reflect_dr_spec.py estimate` builds every prompt the run would send and counts it (no call): about 2,050 input tokens a relationship type, so a scheme of about 105 types projects at $0.70 to $1.18 with Claude Sonnet 5.5, and the whole taxonomy at $7.23 to $11.05.
- DR's own run of the same questions on its spec (Clef, `cli/scripts/spec-enrich/data/triage/reflect/clef/`) found a concrete alternative for 706 of 1,160 relationship claims, and planned a change for 424 of the triples it asked about. That spec has since been cleaned by those plans, so the share now should be lower, but likely not below one in ten.

So the whole taxonomy would propose somewhere between about 100 and 550 operations, mostly past the 150 a person can decide in one sitting, and one scheme between about 10 and 60. **The run is scoped one scheme at a time**, in an order drawn in advance, until the operations reach 50:

- Schemes in the draw: the five with at least 90 relationship types that a person has not already walked. DR's maintainers walked the earlier plan's rows for `api`, `application` and `business` (`walk-*.jsonl` there), so those carry a person's recent decisions and are left out.
- Order (Python `random.Random(2026).shuffle` of the sorted names): **security, ux, testing, technology, apm**.
- The pipeline runs on `security`; if its proposal has fewer than 50 operations, on `ux` as well, and so on, at most three schemes. Each run is its own proposal (one layer each, as a real spec gap is usually one topic); the owner decides every operation of each. Total expected: 50 to about 160 operations.

## Decision rule (set in advance)

Written before any paid run, and before the pipeline has proposed anything.

- **The reference.** The owner's decision on each operation, made in the app with no advocate opinion recorded on the proposal (#2214). An operation counts as **rejected** when the owner rejects it, and as **changed** when the owner accepts it with an edit (another predicate, direction, source or target, or a delete turned into an update) or replaces it with a different operation. **Bad = rejected or changed**; good = accepted as proposed. An operation the owner leaves undecided is left out of the scores and counted. The base rate is bad / (good + bad).
- **Flagged**, read twice, for the panel (any advocate) and for each advocate:
  - **oppose**: at least one advocate opposes the operation. The earlier measurement recommended reading oppose as the signal, so this reading is judged first;
  - **oppose or concern**: at least one advocate opposes or raises a concern. Also judged.
- **The measures**, the mean of the takes for each reading:
  - precision: of the operations flagged, the share that are bad;
  - recall: of the bad operations, the share flagged, also split into rejected and changed;
  - good flagged: of the good operations, the share flagged.
  - Reported, not judged: each advocate's precision and recall, the lookups made, the stances by plan kind (rename, reverse, retarget, duplicate, compound, conflict), and how many rationales on a flagged bad operation give the owner's reason.
- **The bars**, set against the base rate `b` so that they mean the same whatever the owner rejects:
  - **useful** when precision is at least `b + 0.5 × (1 − b)` (halfway from the base rate to perfect) and recall is at least 0.5;
  - **not useful** when precision is under `b + 0.2 × (1 − b)`;
  - **inconclusive** between the two, or when recall is under 0.5 with precision over the lower bar.
  - At a base rate of 0.30, the earlier measurement's, these are 0.65 and 0.44, close to its 0.60 and 0.42.
  - **Too few to judge**: when the owner calls fewer than 10 operations bad, or fewer than 10 good, the verdict is inconclusive by design and the numbers are reported only.
- **Lookups on**, the default (4 rounds), and no briefing-alone arm: the earlier measurement found no difference by its rule, and lookups flagged fewer good changes. The output limit is the default, 16,000 tokens (#2205).
- **Three takes**, paired over the same operations, each the whole proposal or proposals.
- **Briefings of at most 40 operations.** A proposal over 40 is split into consecutive runs by operation order, in the fewest runs of at most 40, as even as possible (95 operations: 32, 32 and 31), each run naming its operations (`seqs`). Each proposal is split on its own. Every take uses the same split.
- **The panel**: the five starter advocates the `dr-spec` dataset seats, without stated bars, temperature 0, context policy `summary`.
- **The recommendation** follows the misses, as before: if the advocates who miss the owner's bad operations say the change is outside their concern or raise as a concern what the owner rejected, the personas need a stated bar (#1960); if they engage but lack a fact the briefing doesn't carry and look nothing up, the briefing or the lookup prompt does. Changing the personas, their bars or the starter data is the owner's decision.

## Budget

A cap of **$30 for the milestone**, this run and #2198's panel runs together, each paid step put to the owner with its estimate first.

- **The pipeline run: at most $5.** Projected $0.70 to $1.18 a scheme, so $0.70 to $3.50 for one to three schemes.
- **The panel: what is left, about $25.** The earlier measurement's lookups runs cost $1.37 a run of five advocates on 40 operations whose briefing was 3,400 characters an operation. A reflection operation carries its sorting answers and up to five evidence items, so its briefing is likely 1.0 to 1.8 times as long: about $0.035 to $0.062 an operation a take, so $5 to $9 for 50 operations over three takes, $10 to $19 for 100 and $16 to $28 for 150. #2198 counts the real briefings' tokens at staging before any call; if three takes would pass what is left of the cap, whole briefings are dropped, by a seeded draw, until they fit (never takes), and the page says which.

## Method

- Pipeline: `schema_relationship_reflection`, default implementation and configuration (top 8 options a question, context policy `summary`).
- **Decision model: Claude Sonnet 5.5** through the LLM provider. The pipeline asks the configured default decision model; the workspace config names none, and the default instance `config.example.json` gives (Clef on Workers AI) needs credentials this machine's config doesn't hold, so the run takes that instance's fallback, `claude-sonnet-5-5`, priced at $2 and $10 a million tokens in and out so the run records its cost. DR's earlier plan was Clef's; a different model will propose different alternatives.
- Taxonomy: the `dr-spec` demo dataset as it ships (DR spec 0.21.0, #2199), loaded into fresh databases in a folder of their own outside every checkout, `~/workspace/context-studio-runs/2213-dr-spec-reflection/`, so the proposal outlives this worktree and the owner can open it.
- The app runs in the script's process with `CONFIG_PATH` naming the main checkout's `config.json`, so the API key is never copied into a worktree or the run folder. The databases' paths in that config are relative, which the app reads from its working directory: the script runs from the run folder.
- Script: `local-server/scripts/reflect_dr_spec.py`: `migrate` (the run folder's databases to the schema's head), `estimate` (no call), `run --scope SCHEME --spend` (relationship reflection) and `refine --scope SCHEME --spend` (definition refinement, scoped). `run` prints and keeps the run's counts and ids only, so nothing describes the operations before the owner has decided them.
- The proposals stay pending and carry no advocate opinions. The starter advocates are seated on the taxonomy's panel by the dataset, but nothing asks them until #2198.

## The pipeline's run

**`security`, 2026-12-15** (run `3c0d90cf-a258-49e1-8b51-be1c9ceb1ee3`, proposal `69d5208f-beab-46a6-8945-dd33f3b19a3d`): 106 relationship types asked about; **4 operations** proposed, none refused; **$0.76** (106 calls, 76 seconds).

- 101 types answered, 97 of them reproduced or with nothing better. One relationship type in 25 drew a concrete alternative, not the one in ten assumed above: the spec DR cleaned with its own reflection plan holds up under the same questions.
- 5 calls failed with "no usable answer in the response", and 4 more answered only the first of the three questions. The error didn't say why, and nothing recorded the reply. The likely cause is a reply cut off at the decision model's 2,000 output tokens; the error now says when that happens (#2217).
- At this rate the three layers the rule allows would give about 12 operations, and the whole taxonomy about 40 for $7 to $11: relationship reflection can't make a proposal of 50 to 150 operations within the budget. The layers after `security` were not run.

**Amendment, approved by the owner before any further paid call** (2026-12-15; the owner's answer on #2213: if relationship reflection doesn't give 50 to 150 operations, pick definition or connection refinement and say why):

- **Definition refinement**, its scoped mode (definition enrichment, #1517), default configuration (Claude Haiku 5.5): one call per class, and each class whose definition, siblings to tell it from, standard or evidence signals come back different becomes one class update. The count is close to the number of classes in scope, known before the run. Connection refinement proposes subclass-of and property-of changes for one scope at a time, and the DR spec's classes hardly use either, so it would propose little.
- **Scope**, by the same drawn order: `security` (29 classes) and `ux` (23), 52 classes; `testing` (17) as well if they propose fewer than 50 updates.
- **The 4 relationship operations from `security` stay in the review** and are scored with the rest, and reported apart.
- Every class in the bundle already has DR's operational definition, written by DR's own enrichment and accepted by a person, so each update proposes a rewording of a definition a person accepted. Expect a higher base rate of rejections than a fresh taxonomy would give; the bars move with it.
- Everything else in the decision rule stands.

**Definition refinement, 2026-12-15** (`reflect_dr_spec.py refine`):

| scheme | run | proposal | classes | operations | cost |
|---|---|---|---|---|---|
| `security` | `8ca4af35-f4f8-416d-9b6d-b86d6b2074a5` | `eea0e086-a9bb-48fd-85b7-e3fffe450814` | 29 | 29 | $0.05 |
| `ux` | `efa017a8-5172-48b3-833c-14730851ade8` | `2fefb96f-546b-4359-9ffb-f37939ffd2b1` | 23 | 23 | $0.04 |

Every class proposed an update; none failed or was refused. 52 updates reach the 50, so `testing` was not run.

**The proposal under review: 56 operations in three pending proposals** on the `dr_spec` taxonomy (4 relationship changes, 29 and 23 class updates), with no advocate opinion recorded and no advocate review run. **Actual cost of the pipeline step: $0.85** ($0.76 reflection, $0.09 definitions), against $3.50 approved and the $5 cap; $29.15 is left for #2198, whose panel on 56 operations (two briefings for the 29- and 23-update proposals, one for the 4) projects at $6 to $10 over three takes.

The databases were copied to `before-review/` in the run folder before the owner's review: accepting an operation in the app applies it to the taxonomy, and #2198 asks the advocates about the taxonomy as the proposals found it.

### How the owner opens the proposals (#2214)

From the main checkout, once this page's pull request is merged and pulled:

1. Build the UI to be served by the local server: `cd ux && npm run build:desktop`
2. Start the server on the run folder, from the checkout's root: `local-server/.venv/bin/python local-server/desktop_entry.py --data-dir ~/workspace/context-studio-runs/2213-dr-spec-reflection --log-dir ~/workspace/context-studio-runs/2213-dr-spec-reflection/logs --ui-dir ux/dist`. It prints `CS_READY {"port": 8765}` when it listens (another port if 8765 is taken), and writes a `config.json` with defaults, no API key, into the folder: leave it so, so nothing in the window can ask a model.
3. Open `http://127.0.0.1:8765/app/proposals`. If the app asks for a workspace, choose **Open folder…** and give the run folder's path (the server already holds it; the browser only remembers the choice).
4. The three open proposals are the review. Open each and decide every operation: accept, reject, or edit and accept. Leave none undecided.
   - `http://127.0.0.1:8765/app/proposals/69d5208f-beab-46a6-8945-dd33f3b19a3d` (Reflection: Security Layer)
   - `http://127.0.0.1:8765/app/proposals/eea0e086-a9bb-48fd-85b7-e3fffe450814` (Definition enrichment, 29 classes)
   - `http://127.0.0.1:8765/app/proposals/2fefb96f-546b-4359-9ffb-f37939ffd2b1` (Definition enrichment, 23 classes)
5. Don't open the Advocates page's review or ask the panel: the review stays blind until #2198.

Checked before the review, on a copy of the databases: the server starts, the app lists the three proposals as open with every operation awaiting a decision, and it says no API key is set.

## Results

_#2198._

## Limits

- One person's decisions are the reference. A second reviewer would disagree on some operations, and the panel may raise a fair doubt about an operation the owner accepted.
- The decision model's alternatives are one model's (Sonnet 5.5), not Clef's, the default the pipeline is designed around; the definitions are Haiku 5.5's, definition refinement's default.
- Most of the proposal (52 of 56 operations) rewords definitions a person already accepted in DR, not new changes a spec gap would bring.
- Two layers of one taxonomy, one run of each pipeline. No attributes or new classes are proposed.
- The share of bad operations is not known in advance; the bars move with it, and below 10 bad or 10 good operations the verdict is inconclusive by design.

## Verdict

_#2198._

## Reproduce

From an empty folder outside the workspace, with the server's venv and `CONFIG_PATH` naming a config that holds an Anthropic key (outside the worktree):

1. `python <local-server>/scripts/reflect_dr_spec.py migrate`
2. `python <local-server>/scripts/reflect_dr_spec.py estimate` loads the `dr-spec` demo dataset and prints the table of prompts per scheme (no call).
3. `python <local-server>/scripts/reflect_dr_spec.py run --scope security --out run-security.json --spend` (relationship reflection), then `refine --scope security --out refine-security.json --spend` and `refine --scope ux --out refine-ux.json --spend` (definition refinement).

Temperature 0 doesn't make a decision model repeat exactly, so a second run proposes a somewhat different set. The proposals and the owner's decisions are in the run folder's databases, not committed.

## Links

- Issues: #2213 (this run), #2217 (a reply cut off at the output limit, unexplained), #2214 (the owner's blind review), #2198 (the panel and the scores), #2215 (the decision it informs), #2199 (the demo bundle), #2205 (the output limit), #1960 (stated bars)
- Pages: [Advocate opinions on the DR spec's schema](2026-12-15-advocate-opinions-dr-spec-schema.md), [Advocate opinions](2026-12-03-advocate-opinions.md)
- Pull requests: (this page's)
