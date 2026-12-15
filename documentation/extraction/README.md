# Extraction pipelines: current state

**As of 2026-12-15.** This is the single place that says what the extraction pipelines are, how good they are, and what is undecided. Experiments and their results are in [experiments/](experiments/README.md). When something here changes, update this page in the same pull request.

## The task

Context Studio extracts **individuals** (instances of a taxonomy's classes) and **relationships** between them from documents, and turns them into a proposal that a person reviews before anything is applied. The taxonomy in use is Documentation Robotics (DR): 193 classes in 12 layers, each with a curated definition, and a predicate catalog whose relationship types say which class pairs each predicate may connect. Schema extraction (proposing new classes) is a separate pipeline type and is not covered in depth here.

## What runs today

Individual extraction has two registered implementations (`local-server/domain/pipelines/individual_extraction/bootstrap.py`). Both subclass `IndividualExtractionOrchestrator` (`orchestrator.py`), an unregistered base that validates the input, chunks a source (skipping its boilerplate) and proposes:

| implementation | what it does | default configuration | status |
|---|---|---|---|
| **`single_call`** | One call reads the whole document (a document too long for one call: the fewest runs of chunks of at most 60,000 characters, one call each) and lists every individual with its class and a quote, against the whole class catalog with full definitions by layer (cached); then `find_then_type`'s relate step: relationships per chunk with the predicates each subject class allows, each relate call also listing up to 50 individuals typed in earlier chunks (`carry_individuals`) | `extraction-single-call`: Claude Opus 5.5, effort high and 64,000 output tokens for the individuals call; relate calls at the model's default effort and 16,000 output tokens; `carry_individuals: 50` (since 2026-12-15, #2192) | **The default** (since 2026-11-17, [the user's decision](experiments/2026-11-17-single-call-implementation.md) on the head-to-head's evidence) |
| `find_then_type` | Find mentions per chunk (no typing); merge them over the source; type each distinct mention once against the whole class catalog (first 260 characters of each definition, cached) with "none" allowed; derive relationships per chunk with the predicates each subject class allows | `extraction-find-then-type`: Claude Haiku 5.5, 16,000 output tokens per call | Kept selectable; the default from PR #1598 (2026-11-14) to 2026-11-17; about a tenth of `single_call`'s cost |

The older two-pass implementation (id `default`, configuration `extraction-default`: pass 1 found and typed individuals against a shortlist of 50 class names retrieved by embedding similarity, pass 2 derived relationships) was removed in #2182. It scored about 0.10 typed F1 on the first three documents and had no benchmark recordings since its Gemini ones were dropped with OpenRouter (#2037). A run that names implementation `default` is now refused, naming the two there are (HTTP 404 from the run API, 422 from a source's Extract call); a queued run pinned to it fails as no longer runnable; user configurations saved on it stay in the database but cannot run.

All implementations share what follows extraction: recognition of extracted individuals against existing ones (exact label, then a conservative vector match; when a preview or apply finds several existing individuals about equally close, a tie-break call asks the model the run's configuration names as `recognition_model`, Claude Haiku 5.5 in every configuration that ships), the chunk merge, and the source proposer. A run on a source with failed chunks produces a partial proposal that supersedes no other; a whole run supersedes only earlier open proposals of the same implementation (decision 3).

After `single_call` types its individuals, each one whose class or a sibling class (same scheme and parent) carries kept litmus tests has them asked in one decision-model call (`litmus.decision_model`), with its passage as the state (#1997). The answers, and the class they point to when it is not the typed one, go on the individual's create operation as evidence; the review page shows them under LITMUS TESTS and offers the suggested class first under Or a better class. The tests only advise: the class stays as extracted until a reviewer picks another. The run records the calls, failures and cost under `metadata.litmus`. A test attached both ways ("X rather than Y") counts toward the suggestion only for an individual typed into one of its classes (#2033). Measured 2026-12-05 ([Litmus tests and typing](experiments/2026-12-05-litmus-typing-payoff.md)): with the three kept tests the advice doesn't pay off on the benchmark. Taking every suggestion lowers typed F1 on the confusable individuals (dev −0.030, holdout −0.014), and 1 suggestion in 25 is right. `single_call` already types those classes right 87 to 100% of the time, so even a perfect retyper gains under the noise threshold there.

After `single_call` or `find_then_type` has typed its individuals and read their relationships, each individual whose class has attributes (its own or a parent's, such as a requirement's `priority` or `obligation`) has them read in a `fill_attributes` stage (#2071): one call per 20 individuals, given each one's passage and the attributes of its class (identifier, datatype, allowed values, description), asked to set only the values the passage states and to leave the rest unset. A value that is not an attribute of the individual's classes, or does not fit the attribute's datatype or allowed values, is dropped, and a warning counts it. The values go on the individual's create operation as `data_properties`. The stage uses the run's model; a configuration's `fill_attributes` setting (`{model, effort, max_tokens}`) may name another, and `enabled: false` turns it off. A batch that cannot be read leaves its individuals without values and a warning says so; it never fails the run. Its tokens count in the run's cost, and the run's metadata records it under `attribute_values` (individuals asked, filled and not read). It has not been measured: the benchmark gold records no attribute values, so how often the values are right waits for gold that does (#2084).

A run on a source counts its progress in chunks (`items_done` of `items_total`). A `single_call` or `find_then_type` run counts a chunk as done only once its relationships are read, so it also reports the stage it is in and how far through it, as `stage`, `stage_done` and `stage_total` on the run: `single_call` is in `find_individuals` (sections of the text read, one for most documents), then `derive_relationships` (chunks read); `find_then_type` in `find_mentions` (chunks searched), `type_mention` (distinct mentions typed), then `derive_relationships`. The Extract page, the sources list and the MCP `get_run` tool show it. A schema extraction run (the default pipeline) reports `candidate_identification` (chunks read), `definition_synthesis`, `placement`, `connection_proposal` and `disambiguation`, each as classes done of classes to do.

Schema extraction has one implementation, `default` (Claude Haiku 5.5, configuration `schema-extraction-default`).

`open_v1`, the spaCy-based implementation of both pipeline types (parses, clustering and vector retrieval), was deleted in #2038 with its clusterer, its cassettes and the scripts only it used. It never met the floors; its history is in [Before the benchmark](experiments/2026-05-to-09-before-the-benchmark.md).

Anthropic is the only LLM provider (#2037): every configuration names a Claude model, and the key is `llm.anthropic_api_key` in `config.json`. The Gemini 3 Flash results below were measured through OpenRouter before that change and are kept as history.

## How a pipeline is selected

One method everywhere (PRs #1596 to #1599, #1597):

- A run is selected by **(pipeline type, implementation, configuration)**. The configuration carries the model, temperature, output-token limit and stage prompts.
- **Defaults are registry facts**: each pipeline type has one default implementation, each implementation one default configuration. One resolver, `local-server/domain/pipelines/selection.py`, serves every entry point (run API, batch route, source extraction, chat and MCP tools, `scripts/run_pipeline.py`). A `model`, `temperature` or `max_tokens` named in a run's input overrides the configuration's. The output limit is capped at 64,000 tokens (20,000 until 2026-11-17, when the Anthropic provider began streaming any request for more than 20,000; its client refuses larger requests that do not stream).
- User-created configurations inherit any temperature or output limit they leave unset from their implementation's default configuration. A queued run whose configuration is edited or deleted before a server restart fails, saying so.
- The API states the defaults (`is_default`, `default_configuration`, `extracts_sources` on implementations; `is_default` on configurations), and the UI uses one shared implementation-and-configuration picker on every surface that starts a run.
- The benchmark scripts and the refinement loop select the same way, with `--implementation` and `--configuration`.

## How quality is measured

**The extraction benchmark** (`local-server/tests/integration/fixtures/pipelines/extraction_benchmark/`): ten real documents with gold extractions (seven added on 2026-12-05, #1968). The holdout is `microservices` and `activitypub`, which nobody prompts against; the other eight are dev, including `wikimedia_enterprise`, the holdout until 2026-12-05. A run goes through the path a user's source takes and is scored on what would reach the review queue (`local-server/tests/integration/pipelines/_harness/benchmark.py`): found F1 (individual found, any class), typed F1 (found with an accepted class), core recall, precision, type accuracy, relationship recall, and (since 2026-11-17) relationship precision, a lower bound because gold holds only the plainly stated relationships. The external harness also counts relationships that are not an allowed relationship type for the classes of their ends.

```bash
# from local-server/, offline and free: replay recorded LLM calls
python scripts/benchmark_replay.py                                   # the default, single_call
python scripts/benchmark_replay.py --implementation find_then_type
python scripts/benchmark_replay.py --all
python scripts/benchmark_external.py replay                      # the head-to-head's saved takes
python scripts/benchmark_relationships.py report                 # the relationship experiment's
```

How much to trust it:

- **The gold was drafted by models and then checked by a person.** It was drafted by Claude Fable 5.2 from the DR definitions, re-extracted blind by a second model pass and adjudicated by a model; a person then checked every element on the Review page's gold mode (`edit_check` on 2026-11-18, `gitlab_architecture` and `wikimedia_enterprise` on 2026-12-04, the other seven by 2026-12-13), and the spurious items the recorded runs proposed for `gitlab_architecture` and `wikimedia_enterprise` (2026-12-13). The drafting may still favour approaches that, like it, read whole documents with full definitions, and the person confirmed the model's reading more often than they changed it (see below).
- **It is still small:** ten documents, 836 gold individuals (376 core) and 395 relationships, 68 of the 193 classes represented. The tables below were measured on the first three documents, with `wikimedia_enterprise` as the holdout, except the ten-document scores, which are means of three takes on the checked gold.
- **Noise threshold: 0.08 typed F1.** A smaller difference between two approaches is not a result. The independent review put the threshold for a real difference at about 0.08, when `find_then_type` typed F1 ranged 0.395-0.446 on dev and 0.396-0.484 on the holdout over three takes of three documents. It still holds on ten documents ([three takes](experiments/2026-12-14-three-takes.md)): over four takes, no implementation's mean typed F1 moved by more than 0.033 on dev or 0.053 on the holdout, though one document's typed F1 moves by up to 0.13. This is the one place the threshold is stated; the [rules for recording an experiment](experiments/README.md#recording-an-experiment) refer to it.
- **Noise thresholds for relationships: recall 0.02 dev and 0.06 holdout; precision 0.10 dev and 0.12 holdout.** Measured the same way on `single_call`'s four takes ([three takes](experiments/2026-12-14-three-takes.md)): a split's mean relationship recall moved by at most 0.018 on dev and 0.051 on the holdout, and its precision by 0.096 and 0.110. Unlike the typed F1 threshold, each split has its own bar, its range rounded up to the next 0.01, as the loop's gate margins do: dev decides and the holdout only vetoes, so a dev difference is read against dev's own noise. A paired comparison, whose two arms share their individuals, uses the same bars as an upper bound; a tighter paired bar would need paid takes. These bars were measured with `carry_individuals` off. With it on (the default since #2192), the same four takes' relationship recall moves by 0.034 on dev and 0.083 on the holdout, so a comparison against the new default uses recall bars of 0.04 dev and 0.09 holdout. Set on 2026-12-15 (#2192), after the [`carry_individuals` result](experiments/2026-12-14-carry-individuals.md#second-reading-a-threshold-for-relationships-2026-12-15) was seen.

To have a person check a gold file and write the verdicts back (`extraction_benchmark.py check`, review, `write-gold`, re-score), see "Checking the gold" in the [benchmark README](../../local-server/tests/integration/fixtures/pipelines/extraction_benchmark/README.md). What the recorded runs extract that matches nothing in gold (their spurious items) is checked the same way, with `check --spurious` (#1982; "Checking the spurious items" there), and gold individuals that say the same thing are folded into one, its other titles kept as aliases, with `check --duplicates` (#2155; "Folding near duplicates" there).

**Review value** (the Pipelines › Review value page, `GET /api/review-value`, #1616) measures what normal reviews say instead of a benchmark: for each implementation, configuration version and model, the share of proposed individuals a person kept, retyped or rejected, the individuals they added, minutes of review per kept element (over reviews that recorded time), what a run cost (over runs that recorded a cost) and the rejection reasons, for the last 30 days or all time. It counts a person's decisions on individual creates only, and totals only, so a holdout document never shows element by element. Decisions recorded before they copied their proposal's origin count under the proposal's. Gold checks show as their own `gold_check` row. The baseline is a from-scratch review (#1974): a person starts one from a source's Extract page ("Review from scratch", `POST /api/sources/{id}/from-scratch`), which opens an empty review of the source with no pipeline, and adds every element by hand. Its additions are timed and decided like any review's, under the origin `from_scratch`, and show as the first row, marked baseline, left out of the totals.

An older corpus of short test passages (`fixtures/pipelines/individual_extraction/`) was the guard for the two-pass implementation. Its texts and gold are kept as data, with no recordings of a current implementation (#2182); it does not represent real documents (see [Before the benchmark](experiments/2026-05-to-09-before-the-benchmark.md)). The same holds for the multi-document recognition episodes (`fixtures/pipelines/individual_recognition/`), whose test runs from ground-truth mentions without a model.

## Best current numbers

**On all ten documents** ([three takes](experiments/2026-12-14-three-takes.md), mean of takes 2-4 on the checked gold; the pinned scores are the committed take): `single_call` typed F1 0.598 dev, 0.608 holdout, relationship recall 0.296 / 0.079 (0.341 / 0.176 with `carry_individuals: 50`, the default since 2026-12-15), about $0.67 a document; `find_then_type` 0.347 dev, 0.248 holdout, relationship recall 0.072 / 0.010, about $0.10 a document. `single_call` leads by 0.250 on dev and 0.360 on the holdout, every take. `find_then_type` proposes nothing on `software_design_pattern` in any take: its typing answers "none" to every mention. These are not comparable with the three-document numbers below.

On the first three documents: three takes per arm, mean typed F1, from the [head-to-head](experiments/2026-11-15-head-to-head.md) unless noted.

| approach | typed F1 dev | typed F1 holdout | relationship recall dev / holdout | cost per document |
|---|---|---|---|---|
| `single_call`, Opus 5.5, then the relate step (the app's default; three takes, [R1 against `single_call`](experiments/2026-12-04-r1-against-single-call.md)) | 0.560 | 0.607 | 0.274 / 0.139 | $0.7-1.5 |
| `find_then_type`, Haiku 5.5 | 0.427 | 0.444 | 0.167 / 0.018 | $0.08-0.12 |
| One Claude Opus 5.5 call per document, full catalog and definitions | 0.581 | 0.659 | 0.039 / 0.012 | $0.64-0.90 |
| One Claude Sonnet 5.5 call | 0.358 | 0.449 | 0.008 / 0.006 | $0.21-0.27 |
| One Claude Haiku 5.5 call | 0.396 | 0.442 | 0.008 / 0.018 | about $0.02 |
| Two-pass `default`, Gemini 3 Flash (one take, [baseline](experiments/2026-11-13-two-pass-baseline-and-stronger-models.md); removed in #2182, kept as history) | 0.101 | 0.157 | 0.018 / 0.000 | |

All three documents' gold is now person-checked, so every number above is scored against it.

**What the checks changed:**
- `edit_check` (2026-11-18): 7 of 76 individuals got another class (six risks from `motivation.assessment` to `motivation.driver`, one principle to `motivation.goal`), 3 were excluded with the 8 relationships that used them. It now holds 73 individuals and 45 relationships.
- `gitlab_architecture` (2026-12-04): all 205 elements confirmed; one individual (the CI artifact) got another class (`technology.artifact`, not `business.businessobject`). 122 individuals, 83 relationships.
- `wikimedia_enterprise` (2026-12-04): 3 individuals excluded (the Chief Product and Technology Officer, a combined "LLC reports and official documents" item, and the October 2021 launch), 2 added (the LLC reports and the official documents, now two), and 1 relationship dropped with the excluded items. 98 individuals, 55 relationships.
- So the person mostly confirmed the model's reading: on the two documents checked on 2026-12-04 they changed 6 of those documents' 221 individuals. The scores moved by about 0.01 typed F1 at most (the typing change on `edit_check` is the large one: `single_call` 0.467 to 0.384 there).

Re-scoring each implementation's saved recordings costs nothing. `edit_check` only, one take each, before and after its check:

| implementation | typed F1, model-made gold | typed F1, checked gold | type accuracy | relationship recall |
|---|---|---|---|---|
| `single_call` | 0.467 | 0.384 | 0.913 → 0.791 | 0.207 → 0.222 |
| `find_then_type` | 0.389 | 0.350 | 0.897 → 0.838 | 0.094 → 0.111 |
| two-pass `default` | 0.068 | 0.042 | 0.263 → 0.176 | 0.000 → 0.000 |

- **Typing is what changed on `edit_check`.** The pipelines type risks the way the model-made gold did.
- **Recall and the ranking hardly move**, here or on the other two documents.

Replay with `python scripts/benchmark_replay.py --all` from `local-server/`.

In user terms, in its first take `single_call` finds about 65% of what the gold holds (87% of core items on dev), about 44% of what it proposes on dev matches nothing in gold, and it finds about a third of the gold relationships on dev and a sixth on the holdout. `find_then_type` finds about 56% on dev and 49% on the holdout (82% of core items on dev), about half of what it proposes matches nothing in gold, and it proposes almost no correct relationships on the holdout.

**Relationships**, from the [relationship experiment](experiments/2026-11-17-relationships.md) (three takes, every arm limited to the allowed relationship types; precision against gold is a lower bound):

| approach | rel. recall dev / holdout | rel. precision dev / holdout | invalid types listed | cost per document |
|---|---|---|---|---|
| `find_then_type` as shipped (relate per chunk over its own individuals) | 0.167 / 0.018 | 0.31 / 0.05 | 0% | $0.08-0.12 |
| `single_call` as shipped: Opus single call for individuals, then the per-chunk relate step on Opus 5.5 ([R1 against `single_call`](experiments/2026-12-04-r1-against-single-call.md)) | 0.274 / 0.139 | 0.23 / 0.18 | 0% | $0.76-1.17 |
| Opus single call for individuals, then the per-chunk relate stage on Haiku 5.5 (R0) | 0.164 / **0.152** | 0.33 / 0.30 | 0% | $0.33-0.60 |
| One Opus call for individuals and relationships, given the allowed types (R1) | **0.316** / 0.115 | 0.35 / 0.20 | 0% (0 of 466) | $0.29-0.60 |
| Opus single call for individuals, then one Opus relate call over the whole document (R2-opus) | 0.299 / 0.134 | 0.27 / 0.28 | 0% | $0.48-0.90 |
| The same with Haiku as the relate call (R2-haiku) | 0.045 / 0.107 | 0.31 / 0.34 | 0% | $0.33-0.59 |
| One Opus call given the predicates only ([head-to-head](experiments/2026-11-15-head-to-head.md) arm B) | 0.038 / 0.012 | 0.03 / 0.01 | 92-95% | $0.32-0.58 |

## What we know

- **The pipeline's shape mattered more than the model.** A stronger model in the two-pass shape did not help (typed F1 0.09-0.18); finding first and then typing against the whole catalog did (0.47). Embedding shortlists hold the right class for only about half of gold individuals.
- **For individuals, one strong-model call beats our pipeline.** Opus 5.5 in one call leads `find_then_type` by +0.15 (dev) and +0.22 (holdout) typed F1, every take ahead by at least 0.13, at 5-8 times the cost. Sonnet and Haiku in one call do not beat it; decomposition is what gives Haiku its recall.
- **As an implementation, the single call holds up** (three takes on the checked gold, typed F1 0.560 dev and 0.607 holdout): through the app's path it scores within noise of the head-to-head's single call and above every `find_then_type` take. It listed more individuals than the head-to-head's call did, trading precision for recall; why is not established.
- **Relationships are unsolved, but the relate step after the single call is the best yet.** A single call proposes 92% schema-invalid relationships when it is not told which class pairs each predicate allows, though it links the right pairs more often than the pipeline. The schema-constrained relate step on Opus after the single call reaches relationship recall 0.27 dev and 0.14 holdout (three takes), against near zero for every approach before it; one Opus call given the allowed types (R1) is within noise of it (+0.04 dev, −0.02 holdout). The [relationship experiment](experiments/2026-11-17-relationships.md) separates part of it: the same per-chunk step on Haiku over Opus's individuals scored 0.164 dev (three takes), so Opus in the relate step roughly doubles dev recall.
- **Relationships follow the individuals, and a model given the allowed types keeps to them.** The per-chunk relate stage scores holdout recall 0.018 over `find_then_type`'s individuals and 0.152 over Opus's. A single call given only the predicates proposes 92% invalid relationships; given the allowed (source class, predicate, target class) types it proposed none in 466, and dev recall rose from 0.04 to 0.32. Given the gold individuals, a whole-document Opus call recovers 0.65-0.77 of gold relationships, the per-chunk Haiku stage 0.31-0.61: what limits relationships now is mostly the individuals.
- **Typing says "none" too often** for about a quarter of gold-named mentions on the first three documents, partly because each mention is typed from its first occurrence only. Rewording the rule trades misses for mistypes. Whole definitions did not help. On the ten documents it is worst where a document describes a general subject rather than one system: the three encyclopedia articles keep a sixth or less of the gold individuals the find stage surfaced, and `software_design_pattern` none ([ten-document benchmark](experiments/2026-12-05-ten-document-benchmark.md#why-find_then_type-proposes-nothing-on-software_design_pattern)).
- **Decision models (Clef)** type worse than Haiku against the full catalog and did not help as a final chooser. Agreement between two models identifies a subset (63-70% of mentions) that is about 90% right; this gating has not been built.
- **Local NLP mention finding** (spaCy, GLiNER2) finds many candidates at low precision and cannot type; [parse, shortlist, pick](experiments/2026-11-14-parse-shortlist-pick.md) scored 0.13.

## The refinement loop

The agent-driven refinement loop (Loop C, `.claude/workflows/karpathy-loop.js`, `documentation/karpathy_loop_design.md`, `local-server/experiments/README.md`) can target any implementation and configuration (PR #1597) that it has a backlog and gate margins for: only `find_then_type`, not `single_call`, so it must be told which. It measures by replaying the benchmark (`scripts/benchmark_replay.py`); the tournament and the knob sweep it once ran inside (Loops B and A) went with the two-pass implementation in #2182. It has never run an iteration on the extraction benchmark. Its four past accepts optimised the short-passage corpus. Its accept margins for `find_then_type` are measured on the ten documents (ε 0.03, holdout slack 0.04, [three takes](experiments/2026-12-14-three-takes.md)). The direction review recommends keeping it paused until the gold is human-checked. When it runs, each campaign records itself: one page under [experiments/](experiments/README.md) with its iterations generated from the ledger, and, on an accept, a line under the leads below. Its decision rule is its accept gate, fixed in code before a campaign starts.

## Leads from the refinement loop

A loop accept is one take judged by a margin below the noise threshold: a lead, not a result. It is listed here, and no number on this page moves, until a three-take experiment confirms it; then that experiment's page updates the numbers above and removes the line. The loop writes the lines between the markers (`local-server/experiments/campaign.py`).

<!-- loop:leads:start -->
None yet.
<!-- loop:leads:end -->

## Open decisions

1. **Decided 2026-11-17: one Opus 5.5 call finds and types individuals.** The user adopted it as the default (`single_call`) on the head-to-head's evidence (it won by the rule set in advance), at about $0.7-1.5 a document with its relate step against about $0.10 for `find_then_type`. The review's caution stands as a check on the decision, not a block: the gold was drafted by models and may favour single calls. Person-checked gold (2026-12-04) moved the scores by at most 0.01 on two of the three documents, which does not support that worry.
2. **Relationships:** decided by the user (2026-11-17): the pipeline keeps a step that limits relationships to the allowed relationship types, and `single_call` runs it on Opus 5.5 (cost accepted), because a Haiku relate step roughly halved relationship recall in the [relationship experiment](experiments/2026-11-17-relationships.md). That experiment also found that one Opus call extracting individuals and relationships together, given the allowed types (R1), keeps to them completely and doubles dev recall over the Haiku relate step (0.316 against 0.164, every take), but does not beat it on the holdout (0.115 against 0.152). Decided 2026-12-04 by the rule set in advance: R1 does not beat the Opus relate step that `single_call` ships with by the noise threshold (dev +0.042, holdout −0.024, three paired takes on checked gold; [R1 against `single_call`](experiments/2026-12-04-r1-against-single-call.md)), so `single_call` keeps its relate step. R1 was more precise against gold (+0.12 dev) at about half the cost; worth measuring again on a larger benchmark.
3. **Proposals across implementations:** decided 2026-11-17, each implementation is its own pipeline. Every proposal a pipeline run makes (source extraction, schema extraction and refinement runs alike) records its origin: pipeline type, implementation, configuration, configuration version, and a digest of what that version made the run do (settings, the stage prompts the implementation resolved, defaults included, and the model, temperature and output limit it ran with). The digest exists because a built-in configuration stays at version 1 when its JSON file or a default prompt changes in code. It does not cover the implementation's own code, prompts that live in code included (all of the refinements' prompts). The origin is kept in the proposal's `client_metadata.origin`, returned as `origin` by the proposals API, and shown as a chip in the review queue, on the proposal page and on the source's Extract page. A whole run on a source supersedes only the open proposals of the same implementation, so proposals of different implementations stay open side by side for comparison. A proposal from before this change is treated as its run's implementation, and is left alone when its run is gone. Code: `PipelineSelection.origin` (`selection.py`), recorded for every implementation by `create_selected_run` through `ProposalService.recording`; the supersession rule is in `source_proposals.py`.

## Recommended next steps

From the [direction review](experiments/2026-11-14-direction-review.md), the [head-to-head](experiments/2026-11-15-head-to-head.md) and the [relationship experiment](experiments/2026-11-17-relationships.md), in order. The core's adoption (step 3, in part) and both relationship measurements (step 2) are done.

1. **Grow the benchmark:** the gold of all three documents is person-checked (2026-12-04). Next the benchmark grows to 10 or more documents with human-confirmed gold and a real holdout nobody prompts against. Relationship gold needs it most: the measured gain is on dev only.
2. **Relationships in `single_call`:** done 2026-12-04, [R1 against `single_call`](experiments/2026-12-04-r1-against-single-call.md): `single_call` keeps its Opus relate step. Look again at R1 (more precise, half the cost) once the benchmark has grown (step 1). Relationships between individuals in different chunks (#1572) are still missed by the per-chunk step: [measured](experiments/2026-12-14-cross-chunk-relationships.md) on 2026-12-14 at 16.2% of gold relationships (29.6% of those whose ends `single_call` finds). The relate step's `carry_individuals` setting lists individuals of earlier chunks in each relate call. [Measured](experiments/2026-12-14-carry-individuals.md) at 50 on three paired takes: relationship recall +0.045 dev and +0.097 holdout, precision a little higher, typed F1 unchanged, about $0.04 more a document. The dev gain is under the 0.08 the rule set in advance; read against the relationship thresholds set afterwards (0.02 dev), it passes, and `extraction-single-call` carries 50 by default since 2026-12-15 (#2192).
3. **The extraction core:** `single_call` was adopted on 2026-11-17 (decision 1). It is confirmed on the ten checked documents ([three takes](experiments/2026-12-14-three-takes.md), 2026-12-14): typed F1 0.598 dev and 0.608 holdout, ahead of `find_then_type` by 0.250 and 0.360, every take. `open_v1` went in #2038 and the two-pass implementation, with Loops A and B, in #2182. `find_then_type` stays selectable (a seventh of the cost, and the loop's backlog).
4. **Measure value to a reviewer**, not only F1: time and acceptance when reviewing a proposal against modelling from scratch. The Review value page measures both: the proposals' side (#1616) and the from-scratch baseline row (#1974). What it needs now is from-scratch reviews of the same sources pipelines are reviewed on.
5. **An optional LLM review stage before the person:** it reviews the extraction before a person does, and reasons through two questions: is this extraction one item or several, and is this class the best fit for this node compared with the others? Gate D's [review of two real documents](experiments/2026-11-21-gate-d-real-documents.md) turned on these questions in 15 of the 29 changes the person made (4 splits, 11 retypes) (2026-11-22, the user's direction). [Assessed on 2026-11-22](experiments/2026-11-22-pre-review-stage.md): inconclusive. It catches seeded errors but cut none of the real edits, because the stage shares the extractor's reading of the class definitions behind the real mistypes. It stays an optional configuration (`pre_review`), off by default.

Stop doing: drawing conclusions from single recordings or differences under the noise threshold; scoring prompt experiments on the holdout; building more variants and tournament machinery before the measurement is trustworthy.

## Known gaps

Found in [Gate D](experiments/2026-11-21-gate-d-real-documents.md) (2026-11-21):

- **A PDF with no detected headings defeats the boilerplate skip.** The refrigerator manual came in with none, so its French and Spanish copies and its warranty would have been extracted; a page range chosen by hand worked around it. A run now warns when a long source (20,000 characters or more) has fewer than 3 detected headings: the warning is in the run's `warnings` (schema extraction: `text_ingestion` parse warnings) and in the log (#1680). The skip itself still can't see those sections.
- **The boilerplate skip knows English only.** Its section patterns are English, so before it runs it checks the whole source is English by its share of common English words (stopwords: at least 5% of the words; the benchmark documents have 19-30%, French, Spanish, German, Italian and Portuguese prose under 3%). A source that isn't English has nothing skipped, and its runs and the Extract call warn that the skip doesn't support its language, rather than pass it silently. No language detector is added: patterns for another language come when a use case needs them (#1791).
- **Run cost.** An individual extraction run (`single_call`, `find_then_type`) and a schema extraction run record in `llm_metadata` the tokens of every model call, split into input, cache reads and output (`tokens_in`, `tokens_cached`, `tokens_out`, with `tokens_used` their sum) and `cost_usd` when the model has a price (`domain/pipelines/pricing.py`; configurations list that price, which the Extract page's estimate uses). Tokens written to the prompt cache count as input, so a run that writes the cache is priced a little under its bill. Runs recorded before #1573 have no split, and the definition and connection refinement runs and the open pipelines do not record one yet. The Extract page's estimate reads the configuration's `price` (input and output only, so it ignores caching and reads a little high); the `price_per_mtok_in` and `price_per_mtok_out` configuration parameters it used before are gone.

## Where things live

| what | where |
|---|---|
| Implementations | `local-server/domain/pipelines/individual_extraction/` (`orchestrator.py` the shared base, `find_then_type.py`, `single_call.py`), `local-server/domain/extraction/` (`services.py`, `find_then_type.py`, `single_call.py`, `prompts.py`) |
| Configurations | `local-server/configs/*.json`, `local-server/domain/pipelines/*/configurations/` |
| Selection | `local-server/domain/pipelines/selection.py`, `registry.py` |
| Benchmark and scorer | `local-server/tests/integration/fixtures/pipelines/extraction_benchmark/`, `local-server/tests/integration/pipelines/_harness/benchmark.py` |
| Recordings | `local-server/tests/integration/fixtures/cassettes/extraction_benchmark*/`, `local-server/tests/integration/fixtures/pipelines/extraction_benchmark_external/` |
| Review value | `local-server/domain/pipelines/review_value.py`, `ux/src/components/proposals/value/` |
| From-scratch reviews | `local-server/domain/pipelines/from_scratch.py`, `ux/src/components/sources/ExtractSourcePage.tsx` |
| Benchmark scripts | `local-server/scripts/benchmark_replay.py`, `benchmark_external.py`, `benchmark_relationships.py` |
| Refinement loop | `.claude/workflows/karpathy-loop.js`, `documentation/karpathy_loop_design.md`, `local-server/experiments/` |
| Experiments | [experiments/](experiments/README.md) |

## Keeping this page current

How experiments are recorded, and when this page changes with them, is in [Recording an experiment](experiments/README.md#recording-an-experiment). In short: a verdict that changes anything stated here updates this page and its "As of" date in the same pull request as the experiment's page. The refinement loop changes only its leads and the date: its accepts are one take each, so they never move the numbers on this page.
