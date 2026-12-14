# Changelog

What changed in each version of Context Studio, for the person using the app or building it. Each line ends with its GitHub issue.

## 0.2.0 — 2026-12-13

The macOS desktop app is ready to hand to someone else, short of Apple notarization (a later milestone). No DMG is attached to this version.

### Desktop app

- The app no longer bundles PyTorch: embeddings run on ONNX Runtime with the same model, and the embedded vectors match the earlier ones (cosine ≥ 0.999). The `.app` goes from 1583 to 879 MiB and the DMG from 560 to 371 MiB. The config value `embedding.provider: sentence_transformer` is now `onnx`; an old value is reported and the default is used (#1880)
- The packages the app ships are pinned to the versions the tests run: one `constraints.txt` for the payload build and CI, so a package that is newer on build day cannot get into the app (#1858)
- The version number is now 0.2.0 in the desktop shell, the back end, the UX and the API's OpenAPI document, and a test fails if they disagree (#2127)

### Reference sources

- ConceptNet, DBpedia and Wikidata report an upstream failure instead of returning an empty result, so a source that is down no longer looks like "no results". Reference search and relations list each failed source with its reason, and grounding review shows the failed sources beside the candidates from the others (#1877)

### Demo data

- A new workspace's first run offers the demo datasets meant for users, each with a Load button; **All demo datasets** lists every dataset, and developer datasets carry a "For developers" label (#1939)

### Graph views

- The data graph's Layered layout uses Heimdall's layer-lanes layout, with cross-layer and within-layer links, predicate labels and reach highlighting (#1448)
- The Layers and Classes selectors in the graph view can be searched (#1318)
- The data graph is labelled, and a schema (ontology) graph view shows the classes and the relations between them (#1319)
- Nodes in the graph inspector link to their entity pages (#1320)

### Proposals

- A proposal can delete, or move to another class, every individual of a class in one filter, optionally within one dataset. The filter is expanded into ordinary operations when the proposal is written, and the review list shows them under one header naming the filter (#1468)
- A proposal's supersede and reversal links show as a lineage rail on its page (#2153)
- The class, taxonomy, scheme, individual and mapping pages show the entity's change history as a version timeline (#2153)

### UI fixes

- The UX is on Heimdall 0.24.1 (#2126)
- Drawer field labels are readable on the light canvas (#1545)
- Text inputs, search fields and checkboxes read correctly on both the light and dark canvases (#1321)
- Drawers show one close button instead of two, and have an accessible name (#2156)
- The header shows the app's real version, read from `ux/package.json` at build time; it showed 0.2.0 in every build since May 2026, before that was true (#2127)

### Developer setup

- `./dev.sh --worktree` gives each worktree its own Python virtual environment, so an install in one checkout no longer changes the others (#2159)
- `./dev.sh --worktree` checks `node_modules` against the lockfile instead of trusting a stale directory (#2160)
- `./dev.sh --worktree --from-workspace` works when the main checkout has no `local.db`, and a failed start no longer leaves `.qa-instance` behind (#2162)
- A fresh operations database migrates: migration `ece7e0bf5998` now alters its column in batch mode, which SQLite needs (#2147)

## 0.1.0

The version number the desktop shell and back end carried before this changelog. It was not tagged or released.
