# Extraction experiments

One page per experiment or review, oldest first. The current state they led to is in [../README.md](../README.md).

Read the numbers with these limits in mind: from 2026-11 to 2026-12-12 everything was measured on a three-document benchmark whose gold was drafted by models and checked by a person (`edit_check` on 2026-11-18, `gitlab_architecture` and `wikimedia_enterprise` on 2026-12-04; pages before those dates were scored against the model-made versions, and moved by about 0.01 typed F1 at most for the last two); since 2026-12-13 it has ten documents, all checked by a person, and scores over three and over ten documents are not comparable; on that benchmark a difference under the noise threshold stated in [the current state](../README.md#how-quality-is-measured) is noise. Results before 2026-11 were measured on a different corpus and are not comparable. How to add a page: [Recording an experiment](#recording-an-experiment).

| date | page | question | result | verdict |
|---|---|---|---|---|
| 2026-05 to 09 | [Before the benchmark](2026-05-to-09-before-the-benchmark.md) | How do the pipelines do on short test passages? (Text2KGBench stub, `open_v1`, Loop C, `grounded_v1`) | Two-pass reached strict F1 0.94 on the short-passage corpus; `open_v1` about 0.07; `grounded_v1` 0.03 | The corpus flattered the pipeline: the same pipeline scored 0.11 on real documents |
| 2026-11-13 | [Two-pass baseline and stronger models](2026-11-13-two-pass-baseline-and-stronger-models.md) | How does the two-pass pipeline do on real documents, and does a stronger model help? | Typed F1 0.114 dev (Gemini Flash); Haiku 0.09, Sonnet 0.18, Opus 0.15 | A stronger model does not help; the shape does not work |
| 2026-11-13 | [Typing and decision-model probes](2026-11-13-typing-and-decision-model-probes.md) | Can Clef rate candidate classes with an LLM backstop? Where does typing fail? | Typing with the full catalog: Clef 75%, Haiku 80%, Opus 89%; embedding shortlists hold the right class for only about half; find-then-type prototype 0.43 (Haiku) / 0.55 (Opus) | Find first, then type against the whole catalog; Clef adds nothing as the final typer |
| 2026-11-13 | [`find_then_type` implementation](2026-11-13-find-then-type-implementation.md) | Does the prototype hold up as a real implementation? | Typed F1 0.465 dev, 0.481 holdout, about $0.10 a document | Adopted as the default implementation (2026-11-14) |
| 2026-11-14 | [Typing-catalog experiments](2026-11-14-typing-catalog-experiments.md) | Do whole class definitions help typing? How noisy is typing? | Whole definitions 0.446 vs 0.465; 16.5% of typing answers change between takes; rewording the "none" rule trades misses for mistypes | No change adopted |
| 2026-11-14 | [Parse, shortlist, pick](2026-11-14-parse-shortlist-pick.md) | spaCy units, top-5 classes by embedding, then Clef or Haiku picks with the chunk as context | Typed F1 0.13 (Haiku), 0.10 (Clef) vs 0.54 on the same document | Not worth pursuing; the shortlist and the parse lose most of the answers |
| 2026-11-14 | [Direction review](2026-11-14-direction-review.md) | An independent, deliberately critical review against the literature and off-the-shelf tools | "Narrow, don't replace": 0.11 to 0.47 repaired a broken baseline; the measurement is thin; the real competitor is one strong-model call | Recommendations listed in [../README.md](../README.md#recommended-next-steps) |
| 2026-11-15 | [Head-to-head](2026-11-15-head-to-head.md) | `find_then_type` against one call per document to Claude, three takes per arm | One Opus 5.5 call: typed F1 0.62 / 0.66 vs 0.45 / 0.44, but worse on relationships and 5-8 times the cost; one Sonnet or Haiku call does not win | Opus single call wins on individuals by the rule set in advance; adopted for individuals on 2026-11-17 as `single_call`, relationships kept with the pipeline's relate step |
| 2026-11-17 | [`single_call` implementation](2026-11-17-single-call-implementation.md) | How does the head-to-head's Opus single call do as the app's implementation, followed by the schema-constrained relate step? | One take: typed F1 0.576 dev, 0.625 holdout (within noise of the head-to-head's single call, above every `find_then_type` take); relationship recall 0.32 / 0.16; $0.7-1.5 a document | Adopted as the default (the user's decision on the head-to-head's evidence) |
| 2026-11-17 | [Relationships](2026-11-17-relationships.md) | Constrained to the allowed relationship types: per-chunk relate stage over Opus individuals (R0), one Opus call for individuals and relationships given the types (R1), or a whole-document relate call (R2)? Three takes per arm | R1 dev relationship recall 0.315 vs R0 0.159 (+0.156, every take), precision no worse, 0 invalid of 466; R2-opus +0.141; R2-haiku worse; on the holdout none beats R0 (0.113-0.131 vs 0.149) | R1 recommended over R0 (a Haiku relate step) by the rule set in advance, on dev only; `single_call` shipped with the relate step on Opus 5.5 instead (the user's decision), which R1 was not measured against |
| 2026-11-21 | [Gate D: real documents](2026-11-21-gate-d-real-documents.md) | How does the default pipeline do on real material outside the benchmark, judged by the person who reviews it? (a DR platform README and a House manual, one take each) | 233/246 individuals accepted (11 retyped), 146/158 relationships applied; 15 of the person's 29 changes were splitting a node that was several items or picking the better class; spend at most $4.57 | n/a (a gate measurement); recommends an optional LLM review stage before the person |
| 2026-11-22 | [Pre-review stage](2026-11-22-pre-review-stage.md) | Can an optional LLM stage before the person split merged elements and retype misfits, cutting the reviewer's changes without losing quality? | Seeded errors: Haiku and Opus pass both gates (retype recovery 0.86 / 0.83, split 0.94 / 0.91). Inside single_call, three paired takes: 0% cut in targeted edits on the human-checked document, no loss; the stage shares the extractor's reading of the definitions behind the real mistypes; $10.02 | Inconclusive: stays optional, off by default |
| 2026-12-03 | [Advocate opinions](2026-12-03-advocate-opinions.md) | Do the starter advocates' oppose and concern opinions land on what a person rejected or retyped, and do taxonomy lookups help? (the `edit_check` gold check, 40 operations, three takes per arm) | Oppose: precision 0.82-0.95, but only on 6 of 10 changed operations (one kind of retype); oppose or concern: recall 0.97, precision 0.49-0.50 (a third of kept operations flagged); lookups hardly used (1-3 per run), no difference; $3.91 | Inconclusive by the rule (on the threshold); tune the personas for proposals of individuals, not the briefing |
| 2026-12-04 | [R1 against `single_call`](2026-12-04-r1-against-single-call.md) | Does R1 (one Opus call for individuals and relationships, given the allowed types) beat the Opus relate step `single_call` ships with? Three paired takes each, already recorded, scored on checked gold | Dev relationship recall +0.042 for R1 (every take ahead, by 0.003-0.088), holdout −0.024; R1 more precise (+0.120 dev) at about half the cost; $0 | Rejected by the rule: `single_call` keeps its relate step |
| 2026-12-05 | [Litmus drafting on the DR spec](2026-12-05-litmus-drafting-dr-spec.md) | Does the `litmus_drafting` pipeline (#1996) propose measured tests for the DR spec's confusable class pairs? (one take) | 80 pairs found, 8 with enough gold; 3 tests reach the keep bar (Goal/Principle 1.00, TechnologyInterface/TechnologyService 1.00, TechnologyProcess/Feature 0.92); Driver/Assessment 0.50; $0.05 | n/a (the issue's done-when, met) |
| 2026-12-05 | [Litmus tests and typing](2026-12-05-litmus-typing-payoff.md) | Does taking the litmus tests' suggestions improve typed F1 on individuals of confusable classes past the noise threshold? Three kept tests, `single_call`'s three recorded takes, checked gold | Dev −0.030, holdout −0.014 (a perfect retyper: +0.034 on both); 1 of 25 suggestions right; found the suggestion rule counting contrastive tests for third classes (#2033, 314 of 333 suggestions, fixed); $0.02 | Rejected: doesn't pay off; the benchmark leaves typing on these classes no room |
| 2026-12-05 | [The ten-document benchmark](2026-12-05-ten-document-benchmark.md) | How do `single_call` and `find_then_type` score on the benchmark grown to ten person-checked documents (#1968)? (one take each) | Typed F1 dev / holdout: `single_call` 0.574 / 0.581, `find_then_type` 0.367 / 0.219; `find_then_type` proposes nothing on `software_design_pattern`, because its typing answers "none" to every mention | n/a (the new pinned baseline) |

## Recording an experiment

These rules apply to people and agents alike.

**What needs a page.** Any run that spends money to measure extraction; any measured change to an extraction pipeline's stages, prompts or configurations; every refinement-loop campaign; any review of the direction. A free replay of existing recordings does not.

**The page.** Name it `YYYY-MM-DD-short-name.md` and start from [`_template.md`](_template.md), keeping its sections: question, decision rule, method, results, limits, verdict, reproduce, links.

**The metadata header.** Every page opens with a small header between `---` lines, so the catalogue can be listed and checked by a script:

| field | holds |
|---|---|
| `date` | the day it started, `YYYY-MM-DD`, matching the file name |
| `kind` | `experiment`, `loop-campaign`, `review` or `history` |
| `implementations` | the implementations it ran, as a list (`[]` for a prototype outside the registry) |
| `models` | the models it called, as a list |
| `takes` | takes per arm, or `null` when that does not apply |
| `cost_usd` | what it spent in dollars, or `null` when not recorded |
| `verdict` | `adopted`, `rejected`, `inconclusive`, `lead` (a loop accept), `open` (decision pending), `running` or `n/a` |
| `reproducible` | `yes` (replays from the repository), `partly`, `no` (scratch) or `n/a` |

Values are a word or date, a number, `null`, or a list in brackets. Keep `verdict` and `cost_usd` current as the experiment goes. From `local-server/`, `python experiments/page_metadata.py list` prints the catalogue and `python experiments/page_metadata.py check` checks every header; a unit test runs the same check, so a page with a missing or invalid header fails CI. The refinement loop writes and refreshes its campaign pages' headers itself.

**The decision rule comes first.** Write it on the page before the first paid run: the measure, the splits, and which difference adopts, rejects or is inconclusive.

**Evidence.**

- At least three takes for any claimed gain, with paired deltas against the incumbent (same document, same take index).
- A difference under the noise threshold stated in [the current state](../README.md#how-quality-is-measured) is not a result.
- The holdout document is never used for tuning: no prompt or rule is written or chosen by its score.
- A single take is labelled as one wherever its number appears.

**Data.** Commit what must replay, and put the command that replays it on the page. Anything else is named on the page with "scratch; not reproducible from the repository."

**Same pull request.** The page, its row in the table above, and, when the verdict changes anything [the current state](../README.md) says, that page and its "As of" date go in the same pull request.

**Nowhere else.** Extraction results do not go in `claudes_thoughts` reports, and not only in PR descriptions, scratch folders or session notes: link to the page from those instead.

**The refinement loop follows these rules by itself.** Each campaign (consecutive iterations against one implementation and configuration, from one driver) gets one page, `YYYY-MM-DD-loop-<implementation>[-<configuration>].md` (the configuration only when it is not the implementation's default; `-2`, `-3` for a second campaign the same day). The loop's record step (`local-server/experiments/campaign.py`) creates it on the campaign's first recorded iteration, regenerates its results table and verdict from the ledger at every iteration and when the loop stops, and keeps its row above current. These edits are committed with the ledger entries on the loop's integration branch and reach `main` with its promotion. An experimenter may not write under `documentation/extraction/`: only the record step does.

**A loop accept is a lead, not a result.** The loop's decision rule is its accept gate, fixed in code before the campaign starts. An accept is one take judged by a margin below the noise threshold, so it does not meet the evidence rules above: the record step lists it under "Leads from the refinement loop" on [the current state](../README.md#leads-from-the-refinement-loop) and updates its "As of" date, and no number there moves until a three-take experiment, with its own page, confirms it. A candidate that passed the gate but could not be merged is recorded as `accept_unmerged`, and is not a lead.
