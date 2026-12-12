# Pinned DR spec snapshots

Tests and benchmarks that use the DR taxonomy as a corpus read a snapshot of it as a
schema-only Context Studio bundle, `dr_spec_<version>.bundle.json.xz`, and import it through the
standard bundle import (`import_dr_spec_bundle` in
`tests/integration/pipelines/_harness/dr_spec.py`), so they hold nothing DR-specific and
their expected row counts and prompt-hashed cassettes never drift with the live sibling
checkout. Each bundle was exported from the ontology `scripts/dr_ontology_loader.py` built from
that spec version's snapshot (below), so importing it builds the same classes, definitions,
relationship types and predicates the loader did, and the recorded cassettes replay unchanged.
The bundles list schemes, classes, relationship types and predicates in the order the loader built
them, because the extraction prompts list classes in that order, and `import_dr_spec_bundle` drops
the reference of the bundle's own source (`dr_spec`) that an import adds ahead of the DR one, as
prompts name a class by its first reference. A bundle carries no DR references on attribute
definitions, nor `distinguish_from`, `evidence_signals` or `standard_reference` (the format has
none); only DR's own importers read them.

Each `dr_spec_<version>.tar.xz` is the subset of the `documentation_robotics` spec
that `scripts/dr_ontology_loader.py` reads (`spec/schemas/{nodes,relationships,base}/`
and `spec/dist/manifest.json`). The tests of that loader, and of the DR importers that read
the spec itself, extract them via `tests/integration/pipelines/_harness/dr_spec.py`.
`scripts/import_dr_ontology.py` still reads the live sibling checkout by default.

| Snapshot | Source commit | Used by |
|---|---|---|
| `dr_spec_0.8.4` (bundle and tar) | `89f87e94` ("Bump spec version to 0.8.4") | `PINNED_DR_SPEC_VERSION`: the bundle is the DR ontology of the integration tests and of `scripts/record_recognition_episode_cassettes.py`; the tar is read by the DR loader tests |
| `dr_spec_0.10.0` (bundle and tar) | `9aaf1317` ("spec: retire supports-goals and fulfills-requirements; fix 18 four-part relationship ids") | `GOLDEN_DR_SPEC_VERSION`: the DR golden tests, whose fixtures DR made from this spec. The bundle is the ontology of `test_evidence_pack_dr_golden.py` and `test_claims_file.py`; `test_dr_claims.py`, `test_dr_drift.py` and `test_notes_to_claims_dr_golden.py` test DR importers that read DR's own references, so they still read the tar |
| `dr_spec_0.11.0.bundle.json.xz` | `a06f0564` (the commit the workspace's DR taxonomy mirrored when the extraction benchmark was made) | `BENCHMARK_DR_SPEC_VERSION` in `scripts/benchmark_replay.py`: the ontology the benchmark documents are extracted against. `test_extraction_benchmark_replay.py` checks it builds the same classes, definitions and relationship types as `fixtures/pipelines/extraction_benchmark/dr_spec.bundle.json.xz`. It has no tar: nothing reads that spec directly |
| `dr_spec_0.21.0.tar.xz` | `1e239a29` (tag `spec-v0.21.0`, "Merge pull request #1891 from tinkermonkey/release-spec-0.21.0") | `MODEL_DR_SPEC_VERSION`: `test_dr_model_import.py` and `test_dr_model_type_changes.py`, which import Context Studio's own DR model (`documentation-robotics/model/`) |

Moving `PINNED_DR_SPEC_VERSION` to a new spec version means updating the expected
counts and re-recording the cassettes. Moving `MODEL_DR_SPEC_VERSION` needs
a snapshot that matches the model's `spec_version`, the expected counts in
`test_dr_model_import.py`, and relationship types in `test_dr_model_type_changes.py`
that the model still uses (and, for the rename, reverse and retarget, types the
spec does not have yet). `GOLDEN_DR_SPEC_VERSION` stays put until the golden
fixtures are regenerated from a newer spec.

To regenerate a bundle, import the spec's taxonomy into a workspace and export it:

```bash
python scripts/export_bundle.py dr_spec --schema-only --output dr_spec_<version>.bundle.json
xz -9e dr_spec_<version>.bundle.json
```

To regenerate a snapshot, or add one for a new spec version, run from the
`documentation_robotics` checkout:

```bash
git archive --format=tar <commit> \
  spec/schemas/nodes spec/schemas/relationships spec/schemas/base spec/dist/manifest.json \
  | xz -9e > <context-studio>/local-server/tests/integration/fixtures/dr_spec/dr_spec_<version>.tar.xz
```
