# Pinned DR spec snapshots

Tests and benchmarks that use the DR taxonomy as a corpus read a snapshot of it as a
schema-only Context Studio bundle, `dr_spec_<version>.bundle.json.xz`, and import it through the
standard bundle import (`import_dr_spec_bundle` in
`tests/integration/pipelines/_harness/dr_spec.py`), so they hold nothing DR-specific and
their expected row counts and prompt-hashed cassettes never drift with the live sibling
checkout. Each bundle was exported from the ontology the (since removed) DR spec loader built from
that spec version, so importing it builds the same classes, definitions, relationship types
and predicates, and the recorded cassettes replay unchanged. The bundles list schemes, classes,
relationship types and predicates in the order the loader built them, because the extraction prompts list classes in that order, and `import_dr_spec_bundle` drops
the reference of the bundle's own source (`dr_spec`) that an import adds ahead of the DR one, as
prompts name a class by its first reference. A bundle carries no DR references on attribute
definitions, nor `distinguish_from`, `evidence_signals` or `standard_reference` (the format has
none).

Only `dr_spec_0.10.0.tar.xz` remains: the subset of the `documentation_robotics` spec
(`spec/schemas/{nodes,relationships,base}/` and `spec/dist/manifest.json`) that
`test_evidence_pack_dr_golden.py` reads for the security node types and the predicate catalog,
extracted via `tests/integration/pipelines/_harness/dr_spec.py`.

| Snapshot | Source commit | Used by |
|---|---|---|
| `dr_spec_0.8.4` bundle | `89f87e94` ("Bump spec version to 0.8.4") | `PINNED_DR_SPEC_VERSION`: the DR ontology of the integration tests (the recognition episodes' Level 1 test among them) |
| `dr_spec_0.10.0` (bundle and tar) | `9aaf1317` ("spec: retire supports-goals and fulfills-requirements; fix 18 four-part relationship ids") | `GOLDEN_DR_SPEC_VERSION`: the DR golden tests, whose fixtures DR made from this spec. The bundle is the ontology of `test_evidence_pack_dr_golden.py`, `test_notes_to_claims_dr_golden.py` and `test_claims_file.py`; the tar is read by `test_evidence_pack_dr_golden.py` |
| `dr_spec_0.11.0.bundle.json.xz` | `a06f0564` (the commit the workspace's DR taxonomy mirrored when the extraction benchmark was made) | `BENCHMARK_DR_SPEC_VERSION` in `scripts/benchmark_replay.py`: the ontology the benchmark documents are extracted against. `test_extraction_benchmark_replay.py` checks it builds the same classes, definitions and relationship types as `fixtures/pipelines/extraction_benchmark/dr_spec.bundle.json.xz`. |

Moving `PINNED_DR_SPEC_VERSION` to a new spec version means updating the expected
counts and re-recording any cassettes recorded against it. `GOLDEN_DR_SPEC_VERSION` stays put until the golden
fixtures are regenerated from a newer spec.

To regenerate a bundle, import the spec's taxonomy into a workspace and export it:

```bash
python scripts/export_bundle.py dr_spec --schema-only --output dr_spec_<version>.bundle.json
xz -9e dr_spec_<version>.bundle.json
```

To regenerate the snapshot, or add one for a new spec version, run from the
`documentation_robotics` checkout:

```bash
git archive --format=tar <commit> \
  spec/schemas/nodes spec/schemas/relationships spec/schemas/base spec/dist/manifest.json \
  | xz -9e > <context-studio>/local-server/tests/integration/fixtures/dr_spec/dr_spec_<version>.tar.xz
```
