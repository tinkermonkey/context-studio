---
date: 2026-12-15
kind: experiment
implementations: [single_call, find_then_type]
models: [claude-opus-5-5, claude-haiku-5-5]
takes: 4
cost_usd: 7.84
verdict: n/a
reproducible: yes
---

# Measuring the attribute fill (2026-12-15)

## Question

Since #2071, each individual whose class has attributes (a requirement's `priority`, a system software's
`software_type`, a work package's `status`) has them read in a `fill_attributes` stage. How often are the
values it sets right, and how many of the values a source states does it set? Until now the benchmark could
not say: its gold recorded no attribute values (#2084).

## Decision rule (set in advance)

A measurement, not a comparison: nothing is adopted or rejected on it. What was fixed before the paid calls
(the owner's approval, 2026-12-15) is how it is scored, so the scores could not be shaped by the results:

- **Gold:** the values each source states for its gold individuals, drafted by models, then checked by a
  person against the passage that states each one. A value the person rejected is removed, or corrected
  when their note gives the right value.
- **What is scored:** values with one answer: an allowed value, a boolean, a number, a date, a short string.
  Objects, lists and prose attributes (`documentation`, `description`, `summary`, `examples`, `example`) are
  not scored.
- **Matching:** booleans and numbers exactly; text, enums and dates included, ignoring case and runs of
  whitespace. For an enum that is the same as exact, since both gold's value and the fill stage's must be
  one of the allowed values.
- **Over found individuals only,** so a missed individual counts once, in found F1, not again here:
  - attribute precision = correct values ÷ values the run set on found individuals (a value for an
    attribute gold has no value for counts as wrong);
  - attribute recall = correct values ÷ gold's values on found individuals;
  - `attribute_recall_all` = correct values ÷ every gold value, reported;
  - values on predictions that match no gold individual are counted, not scored.
- **Takes and budget:** the fill stage's calls for takes 1-4 of both implementations, every other call
  answered from the takes already recorded, capped at $15.

## Method

- **Implementations:** `single_call` (configuration `extraction-single-call`, Claude Opus 5.5; the fill
  stage uses the run's model) and `find_then_type` (`extraction-find-then-type`, Claude Haiku 5.5).
  `carry_individuals` is 50, the default since #2192.
- **Documents:** the ten of the benchmark, dev eight and holdout two (`microservices`, `activitypub`).
- **Gold:** 193 values on 9 documents (`software_design_pattern` has none). Per document: `activitypub` 23,
  `aosa_llvm` 14, `edit_check` 26, `gitlab_architecture` 33, `mastodon_overview` 3, `mastodon_scaling` 31,
  `microservices` 10, `software_architecture` 31, `wikimedia_enterprise` 22. Each value has the quote that
  states it (`data_evidence`), so the check showed the passage beside the value.
- **The check:** one review per document (`extraction_benchmark.py check --attributes`), an update per
  individual carrying its values, the class, each attribute's definition and allowed values. The person
  accepted 191 values and rejected 2 (`gitlab-runner` and `gitlab-agent`, whose `type` is `internal`, not
  `external`: both are parts of the platform the document describes); the corrections were written back by
  hand. All 193 are checked.
- **Takes:** four per implementation. Take 1 is the committed recording, takes 2-4 those of
  [three takes](2026-12-14-three-takes.md). Each take's recorded answers were replayed and only the fill
  calls were new (`benchmark_takes.py fill`); answers to prompts that changed when `carry_individuals` came
  on were recorded the same way.
- **Budget and actual cost:** $15 cap; $7.84 for 347 fill calls (`single_call` $7.65, about $0.19 a
  document; `find_then_type` $0.19, about half a cent a document).

## Results

Measures pooled over a split's documents (the counts summed, then divided), per take:

| implementation | take | dev precision | dev recall | holdout precision | holdout recall |
|---|---|---|---|---|---|
| `single_call` | 1 | 0.667 | 0.412 | 0.526 | 0.476 |
| | 2 | 0.719 | 0.479 | 0.538 | 0.636 |
| | 3 | 0.696 | 0.490 | 0.600 | 0.273 |
| | 4 | 0.721 | 0.449 | 0.833 | 0.476 |
| | **mean** | **0.701** | **0.458** | **0.625** | **0.465** |
| `find_then_type` | 1 | 0.500 | 0.132 | 1.000 | 0.125 |
| | 2 | 0.438 | 0.108 | 0.000 | 0.000 |
| | 3 | 0.562 | 0.136 | 1.000 | 0.111 |
| | 4 | 0.429 | 0.098 | 1.000 | 0.100 |
| | **mean** | **0.482** | **0.119** | **0.750** | **0.084** |

Over every gold value (`attribute_recall_all`), `single_call` sets a correct value for 0.25-0.30 of them
on dev, and `find_then_type` for 0.04-0.06: `single_call` finds more individuals and fills more of the
ones it finds.

Per document, `single_call`'s take 1 (gold values on found individuals / values set / correct): `gitlab_architecture`
23 / 26 / 17, `mastodon_scaling` 25 / 22 / 16, `activitypub` 18 / 9 / 7, `edit_check` 18 / 4 / 2,
`software_architecture` 9 / 2 / 2, `wikimedia_enterprise` 14 / 1 / 1, `aosa_llvm` 5 / 3 / 0,
`microservices` 3 / 10 / 3, `mastodon_overview` 3 / 2 / 2.

Where the values go wrong, over the four takes of `single_call`:

- **A wrong value is rare:** 9 in four takes. Five are an `artifact_type` of `file` where gold has
  `configuration` (`userlist.txt`, a Redis configuration), four a work package's `status` one step off
  (`planned` for `delivered`).
- **Most of the loss is a value left unset:** `status` 57 times, `category` 43, `type` 22, `format` 18,
  `priority` 16. The stage is told to leave unset what the passage it is given does not state, and the
  passage it is given is the individual's own, so a status stated in a table or a later section is not seen.
- **Values gold has none for** cost precision: `category` 28, `type` 13, `target_collection` 8,
  `requirement_type` 7. Some may be right and missing from gold (see Limits).

`find_then_type` sets few values (0 to 8 per document) and sets no wrong value for an attribute gold has;
its precision loss is all values gold lacks, among them four for a `title` attribute.

## Limits

- **Gold is complete only as far as its drafting.** The person checked that each drafted value is stated
  and right; they did not search the documents for values the drafting missed. A value a run sets that gold
  lacks counts as wrong, so precision is a lower bound.
- **It is small, and the holdout smaller:** 160 values on dev and 33 on the holdout, of which a take's
  found individuals carry 21-23 for `single_call` and 8-10 for `find_then_type`. Over four takes,
  `single_call`'s holdout recall moves by 0.36, and `find_then_type`'s holdout precision is 1.0 or 0.0 on
  one or two values. On dev, `single_call`'s measures move by at most 0.077 and `find_then_type`'s by
  0.134. Only a dev difference well past those ranges is a result.
- **Recall depends on the individuals found** only through which gold values are counted; a run that finds
  more individuals is not rewarded here (that is found F1's job), but is in `attribute_recall_all`.
- **The two implementations differ in their models** (the fill stage uses the run's model), so this does
  not say whether Haiku would fill `single_call`'s individuals as well as Opus does.

## Verdict

n/a (a measurement). The benchmark now scores attribute values: gold records 193 person-checked values,
`benchmark.py` scores attribute precision and recall, and the committed take of each implementation is
pinned in `COMMITTED_SCORES` (`single_call` dev 0.667 / 0.412, holdout 0.526 / 0.476; `find_then_type`
dev 0.500 / 0.132, holdout 1.000 / 0.125). `benchmark_replay.py` and `benchmark_takes.py` run the fill
stage and report the measures. What it suggests trying next, not measured here: giving the fill stage more
of the document than the individual's own passage, since most of the loss is values left unset.

## Reproduce

From `local-server/`, offline and free:

```bash
python scripts/benchmark_takes.py score                         # takes 1-4 of both, with the attribute measures
python scripts/benchmark_replay.py --all                         # the committed take, as COMMITTED_SCORES pins it
python scripts/extraction_benchmark.py validate                  # gold, including each value's passage
```

Recording the fill calls again (paid; `CONFIG_PATH` pointing at a config with an Anthropic key):
`python scripts/benchmark_takes.py fill --implementation single_call --take 2 --spend`.

**Since 2026-12-21 (#2202):** the relate prompt changed, so the takes this page measured (take 1 re-recorded; takes 2 and up recorded with the old prompt) no longer replay with `benchmark_takes.py score`: it reports every take but the committed one as stale. The old prompt's takes replay as the *before* arm of `python scripts/benchmark_relate_prompt.py score` ([Relate prompt without concept-objects](2026-12-21-relate-prompt-without-concept-objects.md)), takes 1-2 of `single_call` and 1-4 of `find_then_type`; the rest need the repository as of the merge before #2202.

## Links

- Pull requests: #2084's pull request (this page, the gold values, the scoring)
- Issues: #2084 (gold attribute values), #2071 (the `fill_attributes` stage), #2194 (editing a value on the
  review page)
- Ledger entries: none (the refinement loop's accept rule is typed F1; no score it reads moved)
