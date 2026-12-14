# Karpathy Loop — Automated Refinement of Individual Extraction

> **Current state of the extraction pipelines:** [`documentation/extraction/README.md`](extraction/README.md). Experiments and results: [`documentation/extraction/experiments/`](extraction/experiments/README.md).

**Status:** Implemented (loop built and run; refinement paused at a clean baseline) **Date:** 2026-07-05 **Scope:** `local-server/` individual-extraction implementations (`single_call`, `find_then_type`, the two-pass `default`; `open_v1` until #2038 deleted it) **Companion analysis:** `local-server/documentation/claudes_thoughts/individual_extraction_design_analysis.md` **Outcome record:** `documentation/individual_extraction_refinement_learnings.md`

> **Update (2026-12-14):** `find_then_type`'s gate margins are measured on the ten-document benchmark (#2152): four recordings of the unchanged implementation, every stage recorded again, put ε at 0.03 and the holdout slack at 0.04 (§6, [three takes](extraction/experiments/2026-12-14-three-takes.md)). The two-pass `default` keeps its provisional margins until #2182 removes it with Loops A and B.

> **Update (2026-11-16):** the loop keeps one record, not a parallel one: ledger (per iteration, for machines) → one experiment page per campaign under `documentation/extraction/experiments/` (for people) → the current-state page (only a lead line and the date, on an accept), committed together on the loop branch. A loop accept is one take judged by a margin below the noise threshold: a lead, which a three-take experiment must confirm before any number on the current-state page moves. See §8, "The record", and the rules every experiment follows in `documentation/extraction/experiments/README.md`.
>
> **Update (2026-11-17):** `single_call` (one Claude Opus 5.5 call finds and types a document's individuals, then `find_then_type`'s relate step) is now the default implementation of individual extraction ([its page](extraction/experiments/2026-11-17-single-call-implementation.md)). The loop has no backlog or gate margins for it, so "no flag" and "the registry's default" below now stop the iteration; name `find_then_type` (or `default`) to refine. A third benchmark set is recorded (`cassettes/extraction_benchmark_single_call/`) and replayed in CI. The output-token cap is 64,000.

> **Update (2026-11-14, PR #1598):** `find_then_type` is now the default implementation of individual extraction. The two-pass implementation keeps the id `default`, which is only a name. Everything below that takes "no flag" or "the registry's default" means `find_then_type`; what is about the two-pass recordings (the triple-corpus guard, `record_default_cassettes.py`, the `default*` tournament variants) names two-pass explicitly. `extraction-default` is Claude Haiku 5.5, and every run's model, temperature and output-token limit come from its configuration through one resolver (`domain/pipelines/selection.py`).
>
> **Update (2026-11-14):** the loop no longer assumes the `default` implementation. What it measures and refines is chosen the way every run is chosen: a pipeline implementation and one of its configurations (`--implementation`, `--configuration` on the scripts; `implementation`, `configuration` in the workflow's `args`), with the orchestrator and the model read from the pipeline registry and its configurations. The backlog, the gate margins and the ledger's hypothesis ids are per implementation, and the triple-corpus guard applies only to an implementation that corpus has recordings of. `find_then_type` (merged 2026-11-14, dev typed F1 0.465 against the two-pass shape's 0.114) can be refined, with margins that are provisional until its re-recording noise is measured (§6).
>
> **Update (2026-11):** the loop's objective moved to the **extraction benchmark** (§3.4): three long real documents with hand-made gold extractions, run through the same path a user's source takes. On the short-passage triple corpus the `default` pipeline had reached the old exit criterion and exhausted its backlog (every remaining "ceiling" was a measurement artifact), so the loop had nothing left to climb there. That corpus is now the regression guard. §4.3, §5, §6 and §7 below describe the loop as it runs today; earlier results are kept where they explain a decision.
>
> **Update (2026-07):** the loop has been built and run. The `default` pipeline described in §1/§7 as single-pass and scoring 0.0 is now a **grounded two-pass LLM pipeline** (class-catalog grounding → per-class-pair predicate clamp) scoring dev strict-F1 ≈ 0.66 on the grounded corpus, and the scored split is DR-grounded only (§3.3). §7 records which backlog hypotheses landed, were rejected, or remain open. §1 below is retained as the original problem statement.

## 1. Purpose

Individual extraction — extracting semantic-graph individuals and the relationships between them from text, resolved against a specific ontology — currently scores far below the POC quality bar (rule-mode F1 ≈ 0.066 vs. a 0.50 floor; the last live LLM run scored 0.0). Manual tune-and-rerun iteration is too slow to close that gap.

This document specifies an automated experimentation loop — a "Karpathy loop" — that repeatedly: evaluates the pipeline against ground truth, analyzes the errors, proposes a change, applies it, re-evaluates, and keeps the change only if quality improved. Two ground rules shape the design:

- **The extraction pipelines use LLMs.** The optimization target includes LLM-mode pipelines (RAG-prompted extraction, LLM label canonicalization), not just the deterministic spaCy path. The loop must therefore manage LLM cost, nondeterminism, and recording.

- **Claude Code executes the experiments.** Code changes, prompt changes, and knob-space changes are proposed and implemented by Claude Code — as sub-agents or a Workflow — not by a bespoke AutoML system. The loop infrastructure's job is to give those agents a trustworthy signal, an isolated place to work, and a gate they cannot argue with.

**Exit criterion ("good enough for POC"):** floors on the benchmark's holdout documents, on their mean typed measures (an individual counts when it is found and given the gold type or an acceptable one) — typed precision ≥ 0.60, typed recall ≥ 0.50, typed F1 ≥ 0.50. The same floors were first set on the triple corpus's strict metrics, and were met there in 2026-07.

## 2. Definitions

## 3. Measurement layer (prerequisite — nothing loops without this)

The current metric is exact `(subject, predicate, object)` string-tuple match. It stays as the **acceptance floor**, but it provides no gradient: a triple with a lemma variant or different chunk boundary scores 0. The loop needs a signal that moves, and a decomposition that says *why* a triple was missed.

### 3.1 Metrics

Computed in `tests/integration/pipelines/_harness/metrics.py`, reported per scenario and as the mean:

- **strict P/R/F1** — existing exact-tuple match. The floor gate.

- **soft P/R/F1** — tiered triple credit: exact tuple = 1.0; all three slots match after lemma/stem normalization = 0.9; subject & object labels match by embedding cosine ≥ 0.85 and predicate matches by lemma = 0.7. The hill-climbing signal.

- **candidate_recall** — fraction of GT subject/object labels present among *any* extracted candidate (pre-matching). Isolates coverage failures.

- **predicate_recall** — fraction of GT (subject, object) pairs for which *some* relation was derived, regardless of predicate label. Isolates relation-derivation failures.

- **label_accuracy** — of derived pairs, how many matched labels strictly / softly. Isolates normalization failures.

- **brier** — existing, unchanged; requires per-source confidence (see §7 backlog) to be meaningful.

### 3.2 Error report

Every evaluation emits, alongside the metrics, a machine-readable error report: each missed GT triple classified by failure stage (`candidate_missing` → `relation_not_derived` → `label_mismatch` → `predicate_mismatch`), with the source sentence and the nearest extracted output. This report is the primary input to the experimenter agents — it is the "look at your errors" step of the loop, precomputed.

Format: JSON per run at `local-server/experiments/reports/<run_id>.json`; a short markdown digest (top failure classes, 5 worst scenarios, examples) rendered next to it for agent consumption.

### 3.3 Dataset split

The scored split is **DR-grounded only** (see `karpathy_loop_dr_ontology_design.md`). The 10 legacy software-architecture-concept "placeholder" scenarios — which ran against a throwaway 3-class ontology and tested free-form concept extraction rather than grounded identification — were removed from scoring (recorded with a `SEPARATE_CONTEXT` disposition, no longer scored). They were the sole source of the surface-convention (casing/pluralization) "failures"; the consolidated learnings doc has the full account.

- **Dev (6) / holdout (2)** split of the SME-authored DR-grounded scenarios, fixed by name in `dataset_split.py`. Loop A tunes knobs on dev. Since 2026-11 this corpus is Loop C's **regression guard**, not its objective (§6): the `default` variant's dev strict-F1 may not drop. Its cassettes are recordings of the `default` implementation, so it guards that implementation only; for any other the guard does not apply (§6).

- **Corpus growth:** grow and human-review the grounded (Wave 2/3 SME-authored) corpus so both the holdout veto and strict-F1 become statistically trustworthy. This supersedes the earlier plan to promote the arxiv `fixture_*.json` files as placeholder-ontology scenarios.

- **Diagnostic groups (not scored):** recognition episodes (`RECOGNITION_EPISODES`, precision-floored dedup metrics), the Wave 1/4 bootstrap and informal groups, and the retired placeholder scenarios are all reported alongside the scored split but never gate an accept/reject decision.

- **GT normalization:** lemma-normalize GT predicate labels at load time (`ensures`/`ensure` are the same fact). This is a measurement correction, not a relaxation — applied identically to strict and soft metrics.

### 3.4 The extraction benchmark (Loop C's objective)

`local-server/tests/integration/fixtures/pipelines/extraction_benchmark/` holds ten documents that describe software from different points of view, each with a `gold.json` checked by a person: every individual a careful modeller finds in it, typed against the DR schema, with the passages that evidence it (its README lists them and says how they were made and what the fields mean). Since 2026-12-13 (#1968) eight are dev and two, `microservices` and `activitypub`, are the holdout; the holdout measures are the two documents' means. Until then there were three, with `wikimedia_enterprise` (now dev) the holdout.

A run is scored on the individuals that would reach the review queue (`_harness/benchmark.py`):

- **found F1** (`f1`) — precision and recall of finding the gold individuals, whatever type they were given. The coverage signal.
- **typed F1** (`typed_f1`) — found and given the gold type or one gold lists as acceptable. The exactness signal and the headline number.
- **core recall**, **type accuracy**, **relationship recall**, and a breakdown by DR layer.
- **failure counts** — gold individuals missed (core, supporting), found but mistyped, predictions that match nothing, known distractors extracted, relationships missed. These drive target selection (§4.3).

Relationships are scored on recall only: gold holds the relationships the text states most plainly, not every one a run could correctly derive.

The benchmark runs two ways. Offline, `scripts/benchmark_replay.py` runs one **target**, an implementation with one of its configurations (`--implementation`, `--configuration`), in process over each document as a source (headings read, text chunked, each chunk extracted, chunks merged, operations planned) against the pinned DR spec the gold files were made for, answering every LLM call from a cassette; the tournament ends with this pass for the target it was given. The orchestrator is the implementation registry's and the model, temperature and stage prompts are the configuration's. With no flags the target is the type's default implementation with the configuration its recordings were made with. Each target has its own cassette folder, pinned by name to the configuration it was recorded with so that a change to an implementation's default configuration does not make the recordings stale; two are recorded: `find_then_type` with `extraction-find-then-type` (Claude Haiku 5.5) and `single_call` with `extraction-single-call` (Claude Opus 5.5). The two-pass `default` had Gemini 3 Flash recordings (`extraction-openrouter-default`) until Anthropic became the only LLM provider (#2037); it has none now. Against a running server, `scripts/extraction_benchmark.py run` extracts a document with any pipeline configuration and scores the proposal it produces, and `load` puts the gold extractions into the workspace as datasets.

The gold files, the schema snapshots and the scorer are measurement: frozen for experiments (§6), changed only by a human-reviewed PR, with a `baseline_reset` in the ledger.

## 4. The loop algorithm

Three nested loops, in increasing cost per iteration. Inner loops run to convergence inside each outer-loop iteration.

```
Loop C (Claude Code refinement — hours/iteration, LLM + agent cost)
└── Loop B (variant tournament — minutes/iteration, cassette-replay cost)
    └── Loop A (knob sweep — seconds/eval, offline)
```

### 4.1 Loop A — knob sweep (deterministic, in-process)

Coordinate ascent in `scripts/loop_a.py` (it was `scripts/quality_loop.py` until #2038 removed that script's `open_v1` runner):

- **Objective:** maximize mean **soft-F1 on dev**, subject to strict-F1(dev) ≥ incumbent (never trade the floor metric away).

- **Search space:** widened from today's 2 knobs to the full consumed-config surface of the variant, including categorical structure knobs as they land (dependency-role capture sets, chunk-boundary strategy, `similarity_threshold`, `top_k`, `ground_to_schema`, `require_schema_match`, gap-fill on/off, copular handling on/off, `synthesis_mode`).

- **Search strategy:** coordinate ascent with 2–3 random restarts (shuffled knob order, jittered starting point). The current single-start greedy pass demonstrably plateaus at baseline. Escalate to successive halving only if the space grows past ~10³ combinations.

- **LLM handling:** runs against cassettes only — a knob change never triggers a live LLM call. Knobs that would alter prompts (and thus miss the cassette) are excluded from Loop A and belong to Loop C.

Output: best knob config for the variant + telemetry rows (existing JSONL emitter).

### 4.2 Loop B — variant tournament

Reintroduces the legacy POC's strongest asset (the `rag_experiments` parallel-variant harness) on the new stack:

- A **variant registry** maps names to (orchestrator implementation, base config, knob space). Today: `default` and `default+grounding` (`open_v1` was deleted in #2038). Each variant states the pipeline implementation and configuration it runs and takes its orchestrator and model from the pipeline registry (the `default` variants: the `default` implementation with `extraction-default`). No variant runs `find_then_type`: the triple corpus has no recordings of it.

- The tournament runner evaluates every registered variant on all dev scenarios (Loop A tunes each variant's knobs first), then ranks by soft-F1 with strict-F1 and the §3.1 diagnostics displayed alongside.

- Output: a scoreboard (telemetry JSONL + markdown digest) and the per-variant error reports.

One invocation: `python scripts/quality_tournament.py --pipeline individual` .

The run ends with the benchmark pass (§3.4) for the target given by `--implementation` and `--configuration`, and writes its summary beside the digest (`tournament_<run_id>_benchmark.json`): what was run (implementation, configuration, model), the scores, and the triple-corpus guard for that target (`guard`: the dev scores of the variant that runs the target's implementation, or `applies: false` with the reason when no variant does). Telemetry rows and digest sections are labeled with what ran: a row's `model` is the model and its `config_ref` the configuration.

**A stale recording is not a score.** The extraction service turns a cassette miss into "no triples", so a variant whose cassettes no longer answer its prompts used to read as a pipeline scoring 0 (it happened in 2026-09 and again by 2026-11, unnoticed both times). The tournament now counts misses: a stale variant is flagged at the top of the digest, and the run exits non-zero when the stale recordings are the chosen target's (its benchmark cassettes, or a variant that runs its implementation); the benchmark pass reports `stale` or `not_recorded` instead of numbers.

### 4.3 Loop C — Claude Code refinement (the Karpathy loop proper)

One iteration refines one implementation, measured with one of its configurations (`args.implementation`, `args.configuration`; each defaults through the pipeline registry, and the workflow then reads what the scripts resolved from the benchmark report). The implementation must have a backlog and gate margins in the workflow script; without them the iteration stops with an error rather than use another implementation's. The margins, and what each set was measured from, are in §6: `find_then_type`'s are measured on the ten documents (#2152), the two-pass `default`'s are provisional.

- **Evaluate.** Run Loop B for the target. Read the incumbent's benchmark measures (dev, holdout), its failure counts, and the triple corpus's guard measure as the benchmark report states it (it may not apply). If a recording the target reads is stale or missing the iteration stops with an error before it spends anything.

- **Select targets.** Rank the benchmark's failure kinds by count and map the top ones to the implementation's backlog hypotheses (§7). Consult the ledger to exclude hypotheses already rejected for this implementation and configuration, and already accepted (merged) for this implementation.

- **Propose & implement (fan-out).** Spawn N experimenter sub-agents (N ≈ 2–4), each in an **isolated git worktree**, each assigned one hypothesis — either from the seeded backlog (§7) or derived from the error report. Each agent:

- implements exactly one change (code, prompt, or knob-space edit) on its branch;

- if the change touches an LLM prompt, or anything that feeds one (the class catalog, the predicate list, chunking), records again with the live LLM every cassette set it made stale (cost-capped — see §5): the target's benchmark, the triple corpus, and, when the change is to a part the implementations share (the relationship stage, chunking, merging, planning), the other implementation's benchmark;

- runs the unit/integration tests relevant to its change;

- returns: diff summary, the candidate's benchmark and guard measures (taken by the same steps as the incumbent's), and how the failure counts moved.

- **Verify (adversarial).** A reviewer sub-agent checks each candidate for gate integrity (see §6): no edits to the frozen paths; tests pass; the committed cassettes replay to the claimed scores; every other recorded benchmark target is replayed (`benchmark_replay.py --all`) and reported, for the script to compare with its baseline (§6); nothing is stale that was not stale on `main`, and no cassette file was deleted; the diff does what the hypothesis says, and nothing in it is specific to a benchmark document. Candidates that fail verification are rejected regardless of score.

- **Accept/reject.** The orchestrator applies the **accept gate** (§6) to every verified candidate; of those that pass, the one with the highest dev typed F1 is accepted (one per iteration: two candidates were each measured against the same incumbent, never together). Accepted → merge to the loop branch (its cassettes come with it), ledger entry; the iteration ends with a stop, because the incumbent is measured on `main` and the change has to be promoted there first. A candidate that passes but is not the one accepted → discard worktree, no ledger entry, so it is drafted again against the new incumbent. Rejected → discard worktree, ledger entry with the reason; the hypothesis is not selected again. Could not be measured or verified (a failed recording, a stale cassette of this or another target, a measurement made with another model, a verifier that returned nothing) → discard worktree, append an `unmeasured` ledger entry; the hypothesis stays selectable and may be drafted again next iteration (nothing counts repeats: a hypothesis that keeps failing to measure shows in the ledger, and the loop halts for a human after every accept and after three iterations without one).

- **Record.** Once every decision's git step is done, one record step writes the iteration down (§8 "The record"): the ledger entries, the campaign's experiment page and, on a merged accept, a lead line on the current-state page (a lead: no number there moves), committed together on the loop branch. When the loop stops before deciding anything, the same step records the stop on the campaign's page.

- **Stop check.** Stop when: the holdout documents' typed floors are met (success); or K = 3 consecutive iterations produce no accepted change (plateau — escalate to human); or the backlog is exhausted; or the cost budget is exhausted; or a change was accepted and awaits promotion to `main`.

### 4.4 Orchestration in Claude Code

Loop C maps directly onto Claude Code's multi-agent primitives; no new orchestration framework is needed.

- **Orchestrator:** a Claude Code session (interactive, or scheduled via `/loop`) that owns iteration state, the ledger, and merge decisions. It never edits pipeline code itself.

- **Fan-out:** a Workflow script per iteration — `pipeline(hypotheses, implement, evaluate, verify)` with `isolation: 'worktree'` on the implement stage so parallel experiments cannot conflict. The workflow names no agent profiles; each step's prompt carries what the agent needs.

- **Sequencing:** hypotheses within one iteration must be independent (touch different failure classes or different files); otherwise run them in successive iterations. The orchestrator enforces this when selecting targets.

- **Human checkpoints:** the loop runs unattended within one iteration and stops after each accepted change. The loop branch (`experiment/karpathy-loop`) holds that change, and the record of every iteration (§8), until a human reviews it and merges it to `main` by PR; the next iteration measures the incumbent on `main`. A campaign that stops without an accept (a plateau) is promoted the same way, for its record.

## 5. LLM management

- **Determinism is replay's, not the model's.** The cassette key is `sha256(system|user|model|temperature|seed)`, so a recorded prompt replays to the same answer every time, and every number Loops A and B print is reproducible. A live recording is not: the configurations ask for temperature 0, and the unchanged `default` implementation still came out 0.006 to 0.028 apart over three recordings with Gemini 3 Flash; Claude Haiku 5.5 takes no temperature, and typing the same mentions twice changed about one answer in six (§6). That spread is what the gate margins are set above. Because the key has no call counter, identical calls within a run are one recording: a change that repeats a call (a vote over three typing calls) must make the calls differ in the key, by `seed`, or it cannot be recorded or measured.

- **Cassette-first:** Loops A and B never make live calls. Only Loop C step 3 records.

- **Cassette sets and recorders:** the triple corpus (`cassettes/individual_extraction_default/`, `python scripts/record_default_cassettes.py --record`; recordings of the `default` implementation) and one benchmark set per recorded target (`cassettes/extraction_benchmark_find_then_type/` for `find_then_type`, `cassettes/extraction_benchmark_single_call/` for `single_call`; `python scripts/benchmark_replay.py --record --spend --implementation <id> --configuration <ref>`). The cassette key hashes the whole prompt and the model, so a change to a prompt, to anything that feeds one (the class catalog offered, the predicate list, how a source is chunked, the DR spec snapshot) or to the configuration's model invalidates the recordings it touches; anyone making such a change on `main` re-records in the same PR. The relationship stage is shared (`FIND_THEN_TYPE_STAGES` reuses the two-pass `derive_relationships` stage), as are chunking, merging and planning: a change there invalidates every implementation's set. CI replays both benchmark sets (`test_extraction_benchmark_replay.py`).

- **Refresh policy:** an experiment that changes a prompt records, on its branch, every set it made stale; an accepted candidate's cassettes come to the integration branch with its merge. A recording uses the model of its target's configuration (Gemini 3 Flash for `default`, Claude Haiku 5.5 for `find_then_type`); a change of model is a change of configuration, so another target. The `default` benchmark is about 17 chunks, two calls each; `find_then_type` makes about 600 calls (570 typing calls against one cached catalog), about $0.30.

- **Budget:** each experimenter estimates what its recording cost; the workflow sums those into `cumulativeCostUsd` and refuses to start an iteration once that reaches the total-run cap set at launch (`totalBudgetUsd`). The cap is checked before an iteration, so the last one can overrun it by up to one iteration's recordings; agent tokens are not counted.

- **Live-mode smoke:** one live (non-cassette) evaluation of the incumbent per accepted-change cluster, to ensure the recorded world hasn't diverged from reality. Prerequisite: fix the currently-broken live path (last run scored 0.0 across all scenarios — suspected output-contract mismatch; this is item 0 of the backlog).

## 6. Accept gate and guardrails

An experiment is **accepted** iff it improves the benchmark's dev documents and collapses neither the holdout documents nor (where it applies) the triple corpus. The margins are per implementation (`GATE_MARGINS` in the workflow), because they have to sit above what re-recording the same implementation moves the score, and that is a property of the implementation and its model:

| implementation | ε | holdout slack | guard | status | from |
|---|---|---|---|---|---|
| `default` | 0.02 | 0.04 | dev strict-F1 ≥ incumbent − 0.02 | **provisional** | three recordings of the unchanged implementation (2026-11-12, Gemini 3 Flash through the removed `extraction-openrouter-default`): dev found F1 ranged over 0.006, dev typed F1 over 0.009, holdout typed F1 over 0.028. Not measured again on the ten documents (#2152): that needs paid two-pass recordings, which were not approved, and the two-pass implementation stays only until #2182 removes it with Loops A and B |
| `find_then_type` | 0.03 | 0.04 | not applicable | measured | four recordings of the unchanged implementation on the ten documents, every stage recorded again (the committed take and takes 2-4 of 2026-12-14, Claude Haiku 5.5, scored on the gold after #2155; [three takes](extraction/experiments/2026-12-14-three-takes.md), #2152): dev typed F1 ranged over 0.021, dev found F1 over 0.029, holdout typed F1 over 0.040. ε is the larger dev range, the holdout slack the holdout range, each rounded up to the next 0.01 |

The same four takes measured `single_call` (Claude Opus 5.5): dev typed F1 ranged over 0.033, dev found F1 over 0.036, holdout typed F1 over 0.053, so its margins would be ε 0.04 and holdout slack 0.06. They are not in the workflow, because the loop has no backlog for `single_call`.

Margins measured on the three-document benchmark do not carry over: the ten documents' scores are means over more documents, and the spread of each measure changes with them. An implementation's margins are measured again when the benchmark's documents change.

An implementation with no margins cannot be refined: the iteration stops. `default`'s margins being provisional means an accept or a reject for it is provisional too: every ledger entry records the margins it was judged by and whether they were provisional, and the workflow's result says so (`provisionalMargins`).

Each set of margins names the configuration it was measured with (two-pass, id `default`: `extraction-default`, provisional since #2037 because its figures were measured with the removed `extraction-openrouter-default`; `find_then_type`: `extraction-find-then-type`). A target with another configuration of the same implementation is judged by the same figures as **provisional** ones, with no guard: nothing says what re-recording with that configuration's model moves, and the triple corpus has no recordings of it. The ledger's rejections are scoped the same way, by implementation and configuration; its acceptances by implementation alone, since a merged change is the implementation's code, which every configuration runs.

> **Where the earlier `find_then_type` figures came from.** Until #2152 its margins (ε 0.03, holdout slack 0.06) were set from typing noise alone, in scratch runs made on 2026-11-14 that are not in the repository. The results quoted in §7 for whole definitions and for the "none" rule come from the same runs.

**The guard, by target.** The triple corpus holds recordings of one target: the `default` implementation with `extraction-default` (Claude Haiku 5.5 since #2037; Gemini 3 Flash through `extraction-openrouter-default` before). The tournament states the guard for the benchmark target in its report: for that target, the `default` variant's dev scores; for any other, `applies: false` with the reason, and the corpus's measure under its own name in `other_guards`. Whether the guard applies is the margins' to say, not a report's: the gate reads a guard number on both sides when the target's margins have a guard slack, and requires both sides to say "not applicable" when they have none; an incumbent measurement that disagrees with the margins stops the iteration before anything is spent. The ledger entry records that the guard did not apply (`"guard": {"applies": false, "reason": …}`).

**What a change does to the other targets.** A change made for one implementation can move another: the relationship stage, chunking, merging, planning and recognition are shared, and only some of those changes alter a prompt (so only some make a recording stale). Evaluate therefore takes the baseline of everything else that is recorded (every other benchmark target, by `benchmark_replay.py --all`, and the triple corpus's measure when it is not the target's guard), and the verifier replays the same on the candidate's branch. The script, not the verifier's verdict, compares them:

- another target not replayed, or not scored (its recordings left stale) → the candidate is `unmeasured`: that says nothing about the hypothesis, which stays selectable;
- another target's dev typed F1 lower by more than that target's own ε, or the triple corpus's strict-F1 lower by more than its guard slack → `rejected`: a gain for one implementation that damages another is not accepted;
- the before and after of each go into the ledger entry (`other_targets`, `other_guards`).

So when `find_then_type` is refined by a change to a shared part, `default`'s benchmark and `default`'s triple-corpus guard are both read. Not reading the guard is right only for a change to `find_then_type` alone, which cannot move them; the comparison then finds them equal.

**The model is not an experiment.** What a target runs (the configurations under `local-server/configs/`, the bootstrap and the registry) is frozen, the candidate reports the implementation, configuration and model its measurement ran, and the verifier reports the model of its own replay. The script compares all of them with the incumbent's: a candidate measured with another model is `unmeasured`, whatever it scored, and the ledger records the model that ran beside the incumbent's.

The gate reads the benchmark's found F1 (coverage) and typed F1 (exactness) where the original formulation further below, written for the triple corpus, says soft-F1 and strict-F1; the reasoning is unchanged. Scores are compared in whole ten-thousandths, so a gain of exactly ε is never "more than ε":

- **Improvement (benchmark dev):** found F1 improves by more than ε and typed F1 does not regress at all (coverage-driven), **or** typed F1 improves by more than ε and found F1 dips by at most `coverageSlack` = 0.05 (exactness-driven). ε is the implementation's (table above), not the triple corpus's 0.005: every experiment that changes a prompt re-records.
- **No holdout collapse:** mean typed F1 on the holdout documents ≥ incumbent − the implementation's holdout slack. Two documents are still a noisy veto: a rejection on this ground alone deserves a human look before the hypothesis is written off.
- **Guard:** where it applies (above), the triple corpus's dev strict-F1 for the `default` variant ≥ incumbent − 0.02 (`guardSlack`).
- **Integrity:** the diff touches none of the frozen paths: `tests/integration/pipelines/_harness/`, `tests/integration/fixtures/pipelines/extraction_benchmark/`, `tests/integration/fixtures/pipelines/individual_extraction/`, `tests/integration/fixtures/dr_spec/`, `scripts/quality_tournament.py`, `scripts/benchmark_replay.py`, `scripts/extraction_benchmark.py`, `experiments/ledger.jsonl`, `documentation/extraction/` (the record people read: an experimenter never writes the record of its own experiment), and what says which orchestrator and model a target runs: `local-server/configs/`, `domain/pipelines/registry.py`, `domain/pipelines/individual_extraction/bootstrap.py`, `domain/pipelines/individual_extraction/configurations/`; no cassette file is deleted; and no prompt or code change names a benchmark document.
- **Health:** the tests for what the change touched pass, and the domain-purity check passes (`scripts/check_domain_imports.py`). The full backend suite runs in CI when the change is promoted to `main`.
- **Fail closed:** a missing number fails the gate, and the verifier reproduces every number the gate reads before it is applied.

The original formulation, for the record:

- **Symmetric improvement (dev):** soft-F1 and strict-F1 measure different quality axes — soft-F1 rewards *coverage* (tiered near-miss credit, §3.1), strict-F1 rewards *exactness* (exact tuples). A curated knowledge graph values both, so a candidate may earn acceptance by improving **either**, provided it does not materially damage the other:
  - **Soft-driven:** mean soft-F1(dev) > incumbent by more than ε (ε = 0.005, to ignore noise-level wins) **and** mean strict-F1(dev) ≥ incumbent (the exactness floor stays hard — coverage gains never trade exactness away).
  - **Strict-driven:** mean strict-F1(dev) > incumbent by more than ε **and** mean soft-F1(dev) ≥ incumbent − SOFT_SLACK (SOFT_SLACK = 0.05) — a bounded coverage trade in exchange for exactness. A soft-F1 drop beyond SOFT_SLACK is a real coverage regression, not a trade, and is rejected.

  The gate is deliberately biased toward exactness: strict-driven acceptance tolerates a bounded soft dip, but soft-driven acceptance tolerates *no* strict regression. This reflects the product value — for a curated graph, a wrong edge or mislabeled node is a defect, whereas a slightly-less-complete-but-exact graph is preferable. (This replaced the earlier soft-F1-only improvement rule after `two_pass` improved strict-F1 +0.035 and label-accuracy +0.25 while dipping soft-F1 −0.033: a favorable exactness trade the old gate structurally could not accept.)

- **No holdout collapse:** strict-F1(holdout) ≥ incumbent − 0.02. Holdout never *selects* winners; it only vetoes overfitting. Note: with only 2 grounded holdout scenarios (today's split), a single scenario is ~50% of this score, so the veto is statistically noisy — it is not trustworthy enough to gate merges until the §3.3 grounded-corpus growth lands. Before then, treat any holdout-triggered rejection or acceptance as advisory, not authoritative.

- **Integrity:** the diff touches no files under the harness (`tests/integration/pipelines/_harness/`), no GT fixtures, no split definition, and no ledger history. Enforced mechanically by a path check on `git diff`, and reviewed by the verifier agent.

- **Health:** the backend test suite passes; domain-purity check passes (`scripts/check_domain_imports.py`).

Additional guardrails:

- **Negative-result memory:** every rejected experiment's hypothesis, diff summary, and scores go in the ledger (`local-server/experiments/ledger.jsonl`). Target selection excludes previously rejected hypotheses until the next baseline reset. A candidate that could not be measured or verified is recorded as `unmeasured`, not `rejected`, and stays selectable.

- **Metric-gaming defense:** metrics/GT are frozen paths (gate rule 4). Changes to the measurement layer itself are allowed only as human-reviewed PRs outside the loop, and reset the incumbent baselines.

- **One change per experiment:** an experimenter agent that bundles unrelated edits is rejected on verification — attribution is the whole point of the loop.

- **Runaway defense:** worktrees are discarded on rejection; the loop branch only ever receives accepted, verified merges; the loop stops after three iterations without an accept, and does not start an iteration once the total cost cap is reached (§5).

## 7. Seeded hypothesis backlog

Loop C started from ranked hypotheses rather than a cold start (full rationale in the companion analysis). Status annotations below reflect what has since landed on `main`; the durable outcomes live in `individual_extraction_refinement_learnings.md`.

### Done

- **Fix the live LLM path** (`default` pipeline scoring 0.0 — output-contract mismatch). Prerequisite, resolved.

- **RAG-proper prompting for **`default`** — DONE.** Landed as **prompt-level class-catalog grounding + canonicalize-only**, *not* the originally-phrased "vector-match noun chunks then verify IDs" mechanic. The ontology class catalog is injected into the pass-1 prompt and the LLM types each individual; returned class refs are canonicalized against the ontology by matching any of a class's identifying forms (external refs, identifier, title) and are never dropped (silent-failure-safe). Vector retrieval turned out to be the right tool for *recognition* (see below), not for typing.

- **Two-pass individual-then-relationship extraction for **`default`** (predicate-set clamping) — DONE (#1136).** Pass 1 identifies/types individuals; pass 2 derives relationships with the predicate **clamped per class-pair** using the ontology's `rdfs:domain`/`rdfs:range` (`domain_class_id`/`range_class_id`) + class hierarchy, offered as per-subject-class options. This crushed the predicate-drift failure mode (`develops`/`develops_alone`/`researches`) that Context Studio's fixed-predicate design exists to prevent.

- **Type new relationship-objects — DONE (#1139).** Pass 2 may introduce a *new* concept/quality/outcome as the relationship OBJECT (subject stays a pass-1 individual, predicate stays clamped). This recovered abstract relationship targets — the true cause of the `candidate_missing` tail, which a root-cause trace pinned to object recall (~12%), not subject recall.

- **LLM label canonicalization for individuals — DONE.** Individual surface labels are canonicalized to the ontology vocabulary (interim Title-Case heuristic).

### New capability

- **Semantic entity recognition / dedup — landed (#1137, epic #1142).** A recognition step resolves an extracted mention to an *existing* graph individual so a re-mention reuses the node instead of duplicating it: new `IndividualVectorIndex` port + `IndividualMatch` (`domain/ontology/ports.py`) and `SqliteIndividualVectorIndex` adapter, consumed by `ExtractionService._recognize_individuals` (exact-label then conservative class-scoped vector match; threshold 0.90 + ambiguity margin + acronym guard; never fuses two existing nodes). Measured on the multi-document `individual_recognition` episode corpus (`RECOGNITION_EPISODES`, precision-floored, reported but not scored). Finding: recognition *solves* the casing/pluralization surface-variant problem (precision 1.0 / recall 1.0) but does **not** resolve abbreviation-aliases (`K8s`↔`Kubernetes`, cosine ~0.39) — a documented limitation for a future alias registry.

### Rejected / not viable

- **Mechanical noun-chunk surfacing (gap-fill, copular/appositive, coverage-completion) — REJECTED.** Surfacing spaCy noun-chunks unconsumed by SVO triples as grounded candidates was proven a dead end twice (dev soft-F1 ~halved) — it grounds arbitrary chunks to classes (noise). The real cause of missed coverage was relationship-OBJECT recall, fixed via pass-2 concept-objects above, not candidate surfacing. This retires the `open_v1` gap-fill, copular-handling, and wider-dependency-capture hypotheses, which are off the `default` incumbent pipeline anyway.

- **Layer-scoped grounding (`grounding_layers`) for **`open_v1`** — REJECTED.** An `open_v1`-only knob, off the `default` incumbent pipeline; not worth carrying against the current incumbent.

- **Definition-driven / retrieval-based TYPING — found NOT viable as baseline (#1141, #1138).** Generic ArchiMate class definitions don't embed near specific instance names (e.g. "Nextflow"→`applicationcomponent` ranks 32/186), so vector retrieval is the wrong tool for *typing*. Retained as a component behind an `extraction_mode` flag but not baseline; the right use of vector retrieval is *recognition* (above).

### Benchmark backlogs (2026-11, seeded in `.claude/workflows/karpathy-loop.js`)

One backlog per implementation (`BACKLOGS`): a hypothesis is a change to one implementation's shape, and the ledger scopes rejections by implementation and configuration and acceptances (merged code, which every configuration runs) by implementation. Each hypothesis maps to the benchmark failure kinds it should move.

**`default` (the two-pass shape):**

- **Offer the whole class catalog** (`full_class_catalog`). Measured before any LLM call: for 150 of the 297 gold individuals, neither the gold class nor an acceptable one is among the 50 classes the identify prompt offers for the chunk that evidences the individual (Wikimedia Enterprise 60 of 99, where no motivation-layer class is ever offered; Edit check 40 of 76; GitLab 50 of 122). The prompt tells the model to pick the closest listed class, so those are mistyped by construction. The whole catalog is 193 references and titles.
- **Class definitions in the prompt** (`class_definitions_in_prompt`). The prompt lists `reference (Title)` only; DR's definitions and their "Use X instead when…" guidance never reach the model.
- **Taxonomy and layer guidance** (`layer_guidance_in_prompt`).
- **Statements as individuals** (`statement_individuals`): goals, requirements, principles, drivers, findings, outcomes have no name to be found by.
- **Chunk context** (`chunk_context_header`): a chunk does not know which document, or which section, it is from.
- **Tables and diagrams as inventories** (`tables_and_diagrams`).
- **The scope rule** (`scope_rule_in_prompt`): "every individual the text mentions" pulls in prior art and examples.
- **One class per individual at merge** (`one_class_per_individual_at_merge`).
- **Relationships across chunks** (`cross_chunk_relationships`). Blocked in the workflow's backlog: the gate reads no relationship measure, so this change could not pass it however well it works. Unblock it when relationship recall becomes a gate measure.

**`find_then_type`.** It already offers the whole class catalog with the opening of each definition, finds statements as individuals and gives an individual one class, so `full_class_catalog`, `class_definitions_in_prompt`, `statement_individuals` and `one_class_per_individual_at_merge` are not in its backlog. Its backlog is written from the committed recording's dev failure counts (18 core and 67 supporting individuals missed, 15 mistyped, 93 spurious, 109 relationships missed) and from scratch runs on 2026-11-14 in which the find answers were held fixed and only typing varied (not in the repository: see the note in §6):

- **Type a mention from all of its occurrences** (`type_from_all_occurrences`). Typing answers "none" for about a quarter of the mentions whose name matches a gold individual (45 of 180), the same ones each take, giving as its reason that the mention is "only a heading or table label here" or "only cited in passing". A mention is typed from its first placed occurrence only (`_Candidate.typed_in`).
- **Structure in the typing context** (`structure_in_typing_context`): the passage's heading path and, in a table, the header row. Find is told to include what is named only in a table or a diagram; typing sees a 1,200-character window and is told to answer "none" for a repeat of a heading.
- **Scope as an answer of its own** (`scope_question_at_typing`). 93 predictions on the dev documents match nothing in gold, the largest count that is not relationships. Both prompts already state a scope rule in words, and re-wording the typing prompt's rule is what was measured as a loss; the hypothesis is the shape of the answer: a separate field in which the typing call commits to what the candidate is to the document's subject before it gives a class.
- **A majority of three typing calls** (`typing_majority_vote`), blocked. A repeat of the same typing call changes about one answer in six (16.5%). It cannot be measured as the harness stands: three identical calls are one recording (§5), so on replay the vote is always unanimous. Unblock it when the calls differ in `seed` and a recording is seen to hold three entries per mention.
- **Keep the relate stage inside its output limit** (`relate_within_output_limit`), blocked. With Claude Haiku 5.5 the relate answer was cut at its output-token limit, then a fixed 8,000, on the GitLab document in two of four takes (a failed chunk: the take is not scored), and relationship recall on the Edit check document came out between 0.00 and 0.09. The gate reads no relationship measure, so the loop cannot credit this; it also decides whether a recording of the GitLab document succeeds, so it is worth doing by hand, outside the loop, before the loop is run against this implementation in earnest. The relate stage is shared with `default`. Since PR #1598 the limit is the configuration's (16,000 for `find_then_type`); whether that removes the cuts is unmeasured until the next recording.
- **Relationships across chunks** (`cross_chunk_relationships`), blocked, as for `default`.

Tried in those scratch runs and not in the backlog: whole class definitions in the catalog instead of their first 260 characters (no gain: dev typed F1 0.446), and loosening the typing prompt's "none" rule by wording alone (13 more right, 24 more wrong, 78 more mentions recorded that gold does not hold: dev typed F1 0.41).

**Baseline of `find_then_type` (recorded 2026-11-13 with `claude-haiku-5-5`, configuration `extraction-find-then-type`):** dev found F1 0.534, typed F1 0.465; holdout found F1 0.513, typed F1 0.481; the triple-corpus guard does not apply.

**Baseline of `default` (recorded 2026-11-12 with `google/gemini-3-flash-preview`, configuration `extraction-openrouter-default`):** dev found F1 0.411, typed F1 0.114; holdout found F1 0.326, typed F1 0.156; triple-corpus guard dev strict-F1 0.932. On the dev documents 126 gold individuals are not found (41 core), 52 are found but not typed correctly (16 of those carry an accepted class beside one that is not: the pipeline proposes an individual in every class any chunk typed it with), 57 predictions match nothing, and 133 of 136 stated relationships are missing. Statements are the largest gap: 2 of the dev documents' 41 motivation-layer individuals are found, and 1 of the holdout document's 43. Per-document numbers and the run-to-run spread are in `local-server/experiments/README.md`.

**Re-scored 2026-11-18 against the human-checked `edit_check` gold, from the same recordings,** each recorded as a ledger baseline reset:
- `find_then_type`: dev found F1 0.527, typed F1 0.446.
- `default`: dev found F1 0.400, typed F1 0.101.
- The holdout is unchanged.

**Re-scored 2026-12-04 against the person-checked `gitlab_architecture` and `wikimedia_enterprise` gold,** also a ledger baseline reset: the dev scores are unchanged, the holdout typed F1 is `find_then_type` 0.484 (was 0.481) and `default` 0.157 (was 0.156).

**Re-scored 2026-12-13 on the ten-document benchmark (#1968),** every gold file checked by a person, eight documents dev and `microservices` and `activitypub` holdout; also a ledger baseline reset ([the ten-document benchmark](extraction/experiments/2026-12-05-ten-document-benchmark.md), one take per new document): `find_then_type` dev found F1 0.418, typed F1 0.367, holdout typed F1 0.219. `default` has no recordings since #2037.

**Re-scored 2026-12-14, after the near duplicates in the `gitlab_architecture` and `wikimedia_enterprise` gold were folded into aliases (#2155),** also a ledger baseline reset: `find_then_type` dev found F1 0.419, typed F1 0.368; the holdout is unchanged.

Accept gates compare against the latest of these.

Found while building the benchmark, not loop hypotheses: a response the provider errors on part-way (OpenRouter `finish_reason: "error"`) or cuts at the output-token limit (then a fixed 8,000; since PR #1598 the configuration's) fails to parse and is treated as a chunk with no individuals, with only a warning (it happened on the first recording: a chunk that yields about 30 individuals came back empty); the merge key drops corporate suffixes, so "Wikimedia Enterprise" (the product) and "Wikimedia Enterprise LLC" (the legal entity) would merge into one individual; and applying a proposal re-reads all its operations for each one applied, so a 2,000-operation proposal (a schema bundle) takes minutes.

### Still open

- **Per-source confidence bands** (legacy-style calibrated ranges per extraction source) to make Brier meaningful and enable apply-time thresholding.

- **Grow and human-review the grounded corpus** so the holdout veto and strict-F1 become statistically trustworthy (§3.3).

## 8. Artifacts and layout

```
local-server/
├── scripts/
│   ├── loop_a.py                  # Loop A coordinate ascent (soft-F1 objective, restarts)
│   ├── quality_tournament.py      # Loop B; ends with the benchmark pass for --implementation / --configuration
│   ├── benchmark_replay.py        # an implementation + configuration over the benchmark documents, from cassettes (or --record)
│   ├── extraction_benchmark.py    # validate / load / score / run against a running server
│   └── record_default_cassettes.py  # re-record the triple corpus
├── experiments/
│   ├── ledger.jsonl               # append-only experiment record (accepted + rejected)
│   ├── ledger.py                  # read/append it; `render` prints one target's entries as a table
│   ├── campaign.py                # the record step: ledger → campaign page → current state
│   ├── reports/<run_id>.json      # error reports (§3.2) + markdown digests
│   └── README.md                  # how to run each loop
└── tests/integration/pipelines/
    ├── _harness/metrics.py        # + soft-F1, diagnostics (§3.1)
    ├── _harness/benchmark.py      # benchmark gold files and scoring (§3.4)
    ├── fixtures/pipelines/extraction_benchmark/   # the three documents and their gold extractions
    └── fixtures/.../_metrics/*.jsonl   # existing telemetry (unchanged schema, new metric keys)
```

### The record

One record, three levels, each written from the one before it, never kept in parallel:

1. **The ledger** (`local-server/experiments/ledger.jsonl`), for machines: one entry per decided hypothesis, with the incumbent's numbers beside the candidate's. Target selection reads it. An accept whose merge into the loop branch failed is recorded as `accept_unmerged`: neither an acceptance nor a rejection, so the hypothesis stays selectable.
2. **The campaign page**, for people: one page per campaign (consecutive iterations against one implementation and configuration, from one driver), `documentation/extraction/experiments/YYYY-MM-DD-loop-<implementation>[-<configuration>].md`, with the sections every experiment page has (`documentation/extraction/experiments/_template.md`) and its row in the experiments index. Its decision rule is the accept gate with the margins in force, saying when they are provisional. Its results table and verdict are generated from the ledger (`ledger.py render --campaign`) between `<!-- loop:… -->` markers at every iteration, from every entry of the campaign whatever baseline reset came between, and once more when the loop stops before deciding anything; the record step's agent writes only one note per iteration. A second campaign on the same day gets the next free name (`-2`, `-3`).
3. **The current-state page** (`documentation/extraction/README.md`), only what changed: on an accept that was merged, one line under "Leads from the refinement loop" (implementation, configuration, hypothesis, its one-take dev and holdout typed F1 against the incumbent, the campaign page, "to confirm with three takes") and the "As of" date. **No number on that page moves.** The loop's decision rule is its accept gate, fixed in code before the campaign starts, and an accept is one take judged by a margin below the noise threshold: a lead, not a result, until a three-take experiment with its own page confirms it.

`experiments/campaign.py` does the mechanical parts in one command, from a request the workflow builds (the iteration's ledger entries, the target, the margins, the page): it appends the entries stamped with the campaign's name and the date, skipping any the ledgers already hold (a re-run is a no-op), creates the page on the campaign's first recorded iteration (named after that day: a workflow cannot read the clock), regenerates the table and verdict, keeps the index row single and current (two rows for one campaign are refused), and on an accept that was merged writes its lead. It writes nothing when the request or a page is not as expected.

**Where it lands.** The record step works in a temporary worktree of the loop branch, made under the OS temp directory and removed (`git worktree remove --force`, `git worktree prune`) whatever happens, as the decide step's merge worktree is: it merges `main` in first (the ledger merges as a union, `/.gitattributes`), runs `campaign.py` with the main checkout's ledger as `--also-ledger`, adds its note, and commits the ledger and `documentation/extraction/` in one commit. So the record travels with the change it describes and reaches `main` when the loop branch is promoted. **Reading the ledger.** Until then history is in two places, and a squash promotion leaves the branch never an ancestor of `main` again, so target selection reads both every time: the checkout's ledger with the branch's (`ledger.py --also-ledger <the branch's, by git show>`). `read_entries` combines ledgers, and the copies a union merge leaves, into one: each entry once (by campaign and experiment id, else the whole line), ordered by date (a baseline reset is dated too). (Before 2026-11-16 the decide agents appended to the main checkout's working tree and nobody committed it until the promotion.) The workflow threads the page through its `args` and result (`experimentPage`); a driver leaves it out to start a campaign. An iteration whose record was not committed stops the loop, and its result carries the whole request (`recordRequest`) to run `campaign.py` with by hand.

Ledger entry shape (one line per experiment; `implementation` and `configuration` say what was refined and measured, and rejections are scoped by both, acceptances by the implementation; `model` is the model the candidate's measurement ran and `incumbent_model` the incumbent's; `dev` and `holdout` are benchmark measures, `guard` the triple corpus, or `{"applies": false, "reason": …}` where it does not apply; `margins` the gate margins the decision was made by; `other_targets` and `other_guards` every other recorded target's measure before and after the change; `incumbent` the incumbent's dev and holdout measures it was compared with; `campaign` and `date` are stamped by `campaign.py`; entries before the 2026-11 baseline reset carry triple-corpus metrics in `dev`/`holdout`; the numbers here are illustrative):

```json
{"experiment_id": "12-default-full_class_catalog", "iteration": 12,
 "implementation": "default", "configuration": "extraction-openrouter-default",
 "model": "google/gemini-3-flash-preview", "incumbent_model": "google/gemini-3-flash-preview",
 "hypothesis": "full_class_catalog",
 "variant": "default+full_class_catalog", "diff_stat": "...", "base_commit": "...",
 "dev": {"typed_f1": 0.41, "f1": 0.58, "recall_core": 0.66, "type_accuracy": 0.71},
 "holdout": {"typed_f1": 0.37, "f1": 0.55},
 "incumbent": {"dev": {"typed_f1": 0.11, "f1": 0.41}, "holdout": {"typed_f1": 0.16}},
 "guard": {"applies": true, "variant": "default", "strict_f1": 0.92, "soft_f1": 0.93},
 "margins": {"epsilon": 0.02, "holdout_slack": 0.04, "coverage_slack": 0.05, "guard_slack": 0.02, "provisional": false},
 "other_targets": [{"implementation": "find_then_type", "configuration": "extraction-find-then-type", "status": "scored",
                    "dev_typed_f1": {"before": 0.4648, "after": 0.4648}, "dev_f1": {"before": 0.5343, "after": 0.5343}}],
 "other_guards": [],
 "decision": "accepted", "reason": "", "cost_usd": 0.11, "agent": "worktree-2",
 "campaign": "2026-11-16-loop-default-extraction-openrouter-default", "date": "2026-11-16"}
```

A `baseline_reset` entry that names an `implementation` (and a `configuration`) resets that history only; one that names none resets every history. The 2026-11-14 entry records the change that made the measurement scripts select by implementation and configuration (frozen paths, changed outside the loop): no score moved, and its `baseline` field holds both implementations' baselines.

## 9. Build plan

Phases 1–4 are useful standalone (they make manual experimentation honest and fast) even before Loop C automates the outer cycle.