---
date: 2026-12-05
kind: experiment
implementations: [litmus_drafting/default]
models: [claude-sonnet-5-5, clef]
takes: 1
cost_usd: 0.05
verdict: n/a
reproducible: partly
---

# Drafting litmus tests on the DR spec (2026-12-05)

## Question

Does the `litmus_drafting` pipeline (#1996) propose measured litmus tests for the DR spec taxonomy's confusable class pairs? This is the run the issue names as its done-when. It was made once, before merging, to see what the pipeline drafts on real gold.

Litmus tests follow the design in #1333: a yes/no question about a passage that tells two confusable classes apart, kept only once a decision model answers it as its examples expect.

## Decision rule (set in advance)

The run passes when it proposes at least one test that the keep rule would keep, meaning 85% agreement on at least 10 gold passages it was not shown. This is a check that the pipeline does what the issue asks. It is not a measure of whether tests help typing; that is #1998.

## Method

- **Pipeline:** `litmus_drafting`, default implementation and configuration. Drafts come from Claude Sonnet 5.5 at temperature 0. They are measured with the default decision model (Clef). Each class shows the LLM 2 passages and measures the draft on up to 8 others. The keep rule is 85% on at least 10 examples, and min_similarity is 0.75.
- **Data:** the DR spec taxonomy (197 classes) in a copy of the workspace database taken on 2026-12-05. Its gold is the 675 decisions people made on extracted individuals. Nothing was excluded.
- **Takes:** one (a single take).
- **Cost:** $0.046 in all.

## Results

The run found 80 confusable pairs: 6 that people retyped one into the other, and 74 close siblings. Of those, 8 had enough gold to draft and measure; the other 72 were skipped for too little gold. It proposed 3 tests (one take):

| pair | why a pair | agreement | examples | outcome |
|---|---|---|---|---|
| Goal / Principle | retyped | 1.00 | 16 | proposed |
| TechnologyInterface / TechnologyService | close siblings | 1.00 | 10 | proposed |
| TechnologyProcess / Feature | retyped | 0.92 | 13 | proposed |
| Requirement / Constraint | close siblings | 0.83 | 12 | not kept |
| Artifact / BusinessObject | retyped | 0.69 | 16 | not kept |
| BusinessRole / BusinessActor | close siblings | 0.67 | 15 | not kept |
| Outcome / Goal | close siblings | 0.62 | 13 | not kept |
| Driver / Assessment | retyped | 0.50 | 16 | not kept |

Most of the drafts that were not kept fail on one side. The decision model answers no to most expected-yes passages (Driver / Assessment, BusinessRole / BusinessActor, Outcome / Goal), or yes to the expected-no ones (Artifact / BusinessObject). Driver / Assessment is the pair the pre-review experiment found people and models read the same definitions differently on, and its draft did no better than chance.

## Limits

- This is one take, on gold people decided, much of it from three benchmark documents.
- The agreement is measured on 10 to 16 passages, so one passage moves it by 6 to 10 points.
- Only 8 of the 80 pairs had enough gold to measure a draft, so most confusable pairs got no test.
- Whether a kept test improves typing is not measured here (#1998).

## Verdict

n/a: the run met the issue's done-when, proposing 3 tests that the keep rule would keep. The proposal was made in a copy of the workspace, not the live one. Nothing in the current state changes.

## Reproduce

Scratch; not reproducible from the repository (a copy of the workspace database). From `local-server/`, with a config pointing at a workspace database:

```
echo '{"taxonomy_id": "<dr_spec taxonomy id>"}' > input.json
python scripts/run_pipeline.py --type litmus_drafting --input input.json --output output.json
```

## Links

- Pull requests: #2014
- Issues: #1996, design #1333, typing measurement #1998
