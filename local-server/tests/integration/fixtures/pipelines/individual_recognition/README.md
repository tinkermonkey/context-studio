# Individual-recognition episodes (issue #1142)

Multi-document episodes for measuring cross-document entity recognition (dedup):
each episode is a set of ordered documents that mention shared entities with
surface variants, plus `expected_entities.json` — the coreference gold (which
mentions across docs are the same entity).

## What recognition does and does not resolve (measured finding)

Recognition = exact-label match, then a conservative vector match (title
embedding, class-scoped, threshold 0.90 + ambiguity margin), biased toward "new
node". Measured against the imported DR ontology with real embeddings:

- **Surface variants — resolved perfectly** (`surface_variants` episode:
  precision 1.0, recall 1.0). Casing (`Kubernetes`/`kubernetes`), pluralization
  (`RAPL Counter`/`RAPL counters`, `Data Object`/`data objects`), punctuation —
  the casing/pluralization problem that motivated recognition. Surface variants
  embed at ~0.97 cosine (or match exactly), so they merge; nothing false-merges.

- **Abbreviation-aliases — NOT resolved, by design** (`kubernetes_energy`
  episode: precision 1.0, recall ~0.33). The embedding model (all-MiniLM) does
  not know `K8s` = `Kubernetes` (cosine ~0.39, near-random) or that
  `the Nextflow engine` = `Nextflow` (~0.80). No threshold can accept these
  without merging unrelated entities, so recognition correctly leaves them
  separate. Precision (the safety metric) stays 1.0.

Resolving true aliases would need a separate mechanism — a curated/accrued alias
registry (persist confirmed variants as `external_references`) or LLM
adjudication (out of scope: needs a per-(mention, candidate) cassette scheme).
It is a distinct problem from the casing/pluralization one recognition solves.

## What is kept, and what runs

The episodes' documents and `expected_entities.json` are kept as data. Level 1,
`tests/integration/pipelines/test_individual_recognition_episode.py`, feeds
recognition the ground-truth mentions directly and needs no model.

There are no recordings of a current extraction implementation. Level 2 ran
each document through the two-pass pipeline from cassettes
(`<episode>/cassettes/doc_NN.json`, replayed by `_harness/episode_runner.py`,
recorded by `scripts/record_recognition_episode_cassettes.py`). The cassettes,
the runner, the recorder and their tests were removed with the two-pass
implementation in #2182.

## Level 2 results (issue #1142 Phase 2, history)

The Level 2 cassettes were authored, not recorded from a live model: each
document's pass-1/pass-2 responses were written by reading the fixture text
against the exact prompts the two-pass pipeline built, then run through its
orchestrator wrapped in `RecordingLLMProvider`, so every code path after the
model call ran as it would against a live model. Their typing mirrored the
ground-truth surfaces in `expected_entities.json` exactly.

**Level 2 (full pipeline, cassettes) vs. Level 1 (GT-mention-only)**,
measured with real embeddings:

| Episode | Level | precision | recall | node_count_ratio |
|---|---|---|---|---|
| `surface_variants` | 1 (GT mentions) | 1.0 | 1.0 | 1.0 |
| `surface_variants` | 2 (full pipeline) | 1.0 | 1.0 | 1.0 |
| `kubernetes_energy` | 1 (GT mentions) | 1.0 | ~0.33 | — |
| `kubernetes_energy` | 2 (full pipeline) | 1.0 | 0.3333 | 1.5 |

No divergence: the LLM cassettes extract every ground-truth mention in both
episodes (zero `extraction_misses`), so Level 2 feeds recognition the same
mention set Level 1 feeds it directly, and — since recognition is the same
non-LLM code either way — produces the same clustering. `kubernetes_energy`'s
recall gap versus `surface_variants` is the same already-documented
abbreviation-alias limitation above (`K8s`/`Kubernetes`, `the Nextflow
engine`/`Nextflow`), not a new one introduced by the full pipeline.

ADR-1 (cassette hashes are independent of prior documents' graph state) was
checked by a test of the Level 2 replay, which rebuilt a document's pass-1 prompt
before and after materializing an individual into the graph and found the
prompt text, and so its cassette key, unchanged.
