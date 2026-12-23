# Changelog

What changed in each version of Context Studio, for the person using the app or building it. Each line ends with its GitHub issue.

## 0.4.4 — 2026-12-23

The background run executor stops filling the traces with spans while it is idle.

### Server

- The background run executor's idle poll makes no spans. A worker looking for a pending run no longer exports a SQLite `connect` and `SELECT` span every 2 seconds (about 40,000 spans a day on an idle instance): the claim runs with OpenTelemetry instrumentation suppressed. The run it claims still exports its spans, as does every request (#2275)

## 0.4.3 — 2026-12-23

The UI moves to Heimdall 0.27.0's document-flow `ShellLayout`, and the health check stops filling the traces with spans.

### Server

- The health check makes no spans. `GET /api/v1/admin/health` and the routes under it are excluded from request tracing, and the database probe behind them runs with OpenTelemetry instrumentation suppressed, so the container health check and monitoring no longer fill the traces with SQLite `connect` and `SELECT` spans (about 52,000 of 62,700 spans a day on the shared instance). Every other request still exports its server span and database spans (#2269)

### Interface

- The UI runs on Heimdall 0.27.0's `ShellLayout`, which is an ordinary web page: the window scrolls, not the canvas, and the titlebar, topbar, statusbar and sidebar stay in view. Table headers and the schema inspector stick under the topbar, find in page and the keyboard scroll the whole page, and the router restores scroll position. The graph pages and any page with the chat panel docked fill the window and scroll their own regions (#2240)
- The proposal review's source and list panes fill the window between the topbar and statusbar in CSS, without measuring the page (#2240)
- The command palette takes its text from the app through Heimdall's own `query` prop, since 0.26.0 draws the palette in a portal (#2240)

## 0.4.2 — 2026-12-22

The server exports spans: a deployed server with `telemetry.enabled` now sends request and database spans as well as logs.

### Server

- The server exports request spans over OTLP. The FastAPI instrumentor ran in the app's lifespan, after Starlette had built its middleware stack, so it never applied and a server with `telemetry.enabled` sent logs but no spans. `app.py` now instruments the app when it creates it (only when telemetry is enabled) (#2264)
- The SQLAlchemy instrumentor loads again and database spans are exported. `opentelemetry-instrumentation-sqlalchemy` 0.62b1 accepted SQLAlchemy below 2.1 only, and the server pins 2.1, so it refused to load with a `DependencyConflict` at start. The OpenTelemetry packages move together to SDK 1.46.2 and instrumentation 0.67b2 (0.67 is the first to accept SQLAlchemy 2.1); the log bridge uses the logging handler from `opentelemetry-instrumentation-logging`, since 1.46 removed the SDK's own, and `greenlet` is now a requirement, because the instrumentor imports `sqlalchemy.ext.asyncio`, which SQLAlchemy 2.1 no longer installs it for. An instrumentor that does not load is now logged as a failure instead of "activated" (#2264)

## 0.4.1 — 2026-12-21

The first release that publishes the server image: Context Studio runs on a shared host from `ghcr.io/tinkermonkey/context-studio`, and agents reach its MCP endpoint through a gateway.

### Server

- The MCP endpoint answers at `/mcp/` and `/mcp/<path>` as well as `/mcp`, with the same bearer-token rule and no redirect. A gateway that forwards to `<origin>/mcp/` and does not follow redirects reaches it (#2248)
- `desktop_entry.py --port N` holds exactly that port (1 to 65535) over `server.port` in config.json, and exits 1 with a message naming the port when it cannot be bound. Without it nothing changes: the desktop shell passes none, and a taken port still falls back to a free one (#2249)

### Server image

- `Dockerfile` builds the server as a container image: `desktop_entry.py` on port 8765 as user 10001, the same-origin UI and the offline embedding model inside, `/data` and `/logs` the only volumes, and a health check on `/api/v1/admin/health`. `local-server/scripts/check_server_image.py` is its smoke check (#2250)
- The README's "Run the server on a shared host" gives the run command, the `Host` header a proxy must send (the server still binds loopback only and refuses any other host), `server.ui_base_url`, where the MCP token is, and what the REST API exposes without a login, so the UI's hostname needs an access policy (#2252)
- A release tag (`vX.Y.Z`) builds the server image, runs `local-server/scripts/check_server_image.py` against it with the tag's version, and only then publishes `ghcr.io/tinkermonkey/context-studio:X.Y.Z` and `:latest` (linux/amd64) from `.github/workflows/server-image.yml`. The check now also fails when `/openapi.json` reports a version other than the tag's, so a tag that does not match the code publishes nothing. A pull request that changes the `Dockerfile` or its `Dockerfile.dockerignore`, its pinned packages, the check script or the workflow builds and checks the image the same way and pushes nothing. The package must be public for a host to pull it without a token; the run fails after the push if it is not (#2251)

## 0.4.0 — 2026-12-21

Leaner extraction, easier review: the unused extraction record, repository and four-layer API are removed, two prompt experiments are recorded (one kept, one rejected), and a reviewer can correct an attribute value before accepting it.

### Datasets

- The `dr-spec` demo dataset holds DR spec 0.21.0 (was the spec of 2026-12-03): 198 classes and 1,092 relationship types, with the 43 relationship types, the `motivation.pattern` class and the `obligation` attribute DR landed since. `datafiles/dr_spec.source.json` records the spec version and commit, a unit test pins the bundle to it, and `python scripts/check_dr_spec_bundle.py` checks it against a DR checkout (#2199)

### Extraction

- The two-pass individual extraction implementation (id `default`, configuration `extraction-default`) is removed, with the Loop A and Loop B (variant tournament) scripts and its recordings. It scored about 0.10 typed F1 and had no benchmark recordings. `single_call` stays the default and `find_then_type` stays selectable. A run that names `default` is refused as an unknown implementation, and a configuration saved on it no longer runs. The triple corpus and the recognition episodes are kept as data. The Karpathy loop's Evaluate replays the benchmark through `benchmark_replay.py` directly (#2182)
- `single_call` now lists up to 50 individuals from earlier chunks in each chunk's relate call (`carry_individuals: 50` in `extraction-single-call`), so it can propose relationships between individuals in different chunks. Over four paired takes on the benchmark it adds 0.048 dev and 0.072 holdout relationship recall on average (precision up too, typed F1 unchanged), for about $0.04 a document. The committed recording gained the new relate answers ($3.51), so the benchmark replays the new default. Relationship comparisons have their own noise thresholds, measured from four takes: recall 0.02 dev and 0.06 holdout, precision 0.10 and 0.12 (#2192)
- The benchmark scores the attribute values extraction sets. The gold records 193 values on nine of the ten documents, each with the passage that states it, all checked by a person in the app's attribute check (`extraction_benchmark.py check --attributes`, then `write-gold`). Attribute precision and recall are scored over the gold individuals a run found and pooled over a split's documents, and pinned for `single_call` and `find_then_type`. Over four takes `single_call` sets a right value 70% of the time on dev and 63% on the holdout, and sets about 46% of the values a source states: most of the loss is values left unset, not wrong ones ($7.84) (#2084)
- The relate stage's prompt no longer invites the model to name a new concept as a relationship's object: `relate()` keeps only relationships between two typed individuals, so those triples (15-19% of `single_call`'s relate triples, 19-25% of `find_then_type`'s) were always dropped. Over two paired takes of `single_call` and four of `find_then_type`, relate output falls 18% and 26% (about $0.07 a document of `single_call`'s $0.67), relationship recall and precision stay within the noise thresholds (dev recall +0.001 and −0.018, precision +0.009 and −0.027, typed F1 unchanged), and every object is now a listed individual. Kept by the rule set in advance; both committed recordings replay the new prompt, and `single_call`'s holdout attribute precision pin moved 0.526 to 0.476 on two re-asked attribute prompts ($7.47) (#2202)
- Measured and rejected: giving `single_call` four of the reviewer's own retype decisions (the class first given, the class chosen, the passage) as examples in its find prompt. In the one paired take the rule set in advance allowed, dev mistyped individuals fell from 14 to 12 against a bar of 3, so the prompt is unchanged; the harness and take stay as `scripts/benchmark_decision_examples.py` ($2.10) (#1682)
- The `ExtractionRun` record, its repository and the `extraction_runs` table are removed; the migration drops the table. Nothing has written one since the two-pass extraction went. Extraction runs stay on record as pipeline runs (`pipeline_runs` and `individual_extraction_runs`), which hold the configuration, status, times, failure reason, model and token metadata and the proposal each run made (#2200)
- The four-layer extraction API is removed: `ExtractionService.extract`, `analyze_text` and `enrich_from_references`, the `/api/extract`, `/api/analyze_text` and `/api/enrich_from_references` routes with their schemas, `domain/extraction/layers/`, and the tests that only covered them. No client called them. `ExtractionService` now does individual extraction only and no longer takes `nlp`, `reference_sources`, `event_publisher`, `extraction_repo` or `similarity_threshold`; the NLP processor and reference sources stay for the metrics collector, grounding and refinement (#2201)
- The extraction repository, the `extraction_results` table, `ExtractedEntity`, `ExtractionResult`, `ExtractionLayerResult` and the `ExtractionCompleted` event with its change recorder handler are removed; nothing called or published them after #2201, and the migration drops the table. The refinement traversal's `get_usages` hook, which nothing implemented or called, goes with them. Refinement prompts are unchanged (#2239)

### Advocates

- Advocate opinions measured on schema changes to the DR spec: 40 operations, 28 changes a person accepted and 12 made to fail, three takes with lookups and three without. With lookups (the default) the panel's oppose-or-concern opinions are right 66% of the time and catch every bad change; its opposes alone are right 97% of the time. Without lookups precision is 0.57, inconclusive by the rule set before the run. Lookups make no difference by that rule. Nothing changes in the app ($7.71) (#2197)
- A decision model reply cut off at its output limit says so: the error names the stop reason and the output tokens used, and a reply cut off after some answers keeps them with a warning. Before, it failed with "no usable answer in the response" and nothing recorded why (#2217)
- `scripts/reflect_dr_spec.py` runs relationship reflection on the `dr-spec` demo taxonomy one scheme at a time, from fresh databases in a folder of their own: `estimate` counts every prompt and projects the cost with no model call, `run --spend` proposes the change plan with Claude Sonnet 5.5 when no default decision model is configured, and `refine --spend` runs definition refinement on a scheme instead. The blind review of its proposal, and the advocates' scores against it, are pre-registered on the experiment page (#2213)
- `advocate_review` gives each advocate 16,000 output tokens by default (was 8,000). On a 40-operation schema proposal, four of the five starter advocates ran out at 8,000 and recorded no opinions; at 16,000 they used 4,400 to 12,200. Only the tokens used are paid for (#2205)

### Review

- Selecting an individual operation on the Review page shows the individual's class and its definition, and each attribute value it sets with that attribute's definition and allowed values, the chosen value marked (#2193)
- The apply API takes a reviewer's corrected attribute values: an individual create's edit may set `data_properties` beside `title` and `class_ids`, and an individual update's edit may set `data_properties` only. The edited values replace the proposed ones and are checked as proposed values are (attributes of the individual's classes, own or inherited, datatype, allowed values); a misfit fails only that operation as `invalid_edit`, naming the attribute. The decision records the corrected values (#2194)
- A reviewer can correct an individual's attribute values on the Review page before accepting a create or update: Edit on a value row opens a select of its allowed values, or a text, number, true/false or date field. A corrected row reads "Changed from" the proposed value, with Undo. Any accept of the operation (Correct, a class, another title, key A) sends the whole corrected set as its edit, and a value the server refuses says why on its row (#2228)
- On an update operation, the source pane highlights the passages it cites, and "Show in source" and clicking a quote scroll to them. Before, they did nothing on updates (#2084)

### Mappings

- A mapping has a `placement` rule kind: a relationship type that says which element hosts which (`relationship_type`, `host` as the `source` or `target` end, and the `target_class` of each instance) makes one instance element per host, so an element on three hosts is three instances, each with its host as parent. It is checked like the other kinds (the relationship type and class must exist on their sides, `host` is one of the two ends), proposed and reviewed like them (a rule line on the mapping page and the Review page, and the rule editor), and carried unchanged in a bundle's `mappings` on import and export. The database's rule kind check gains `placement` in a migration (#2018)

### Desktop app

- `desktop_entry.py` warns in the log at start when `--ui-dir` holds a UI built for another API origin than the address it serves on, naming both and the fix (`npm run build:desktop`). A plain `npm run build` bakes `VITE_API_BASE_URL` (`http://localhost:8100` from `.env`) into the UI, which then loaded on port 8765 and failed every page with a bare Network Error. The UI build now records its API origin in `api-origin.json`, which the entry reads; a build without it is left alone (#2220)
- The version number is now 0.4.0 in the desktop shell, the back end, the UX header and the API's OpenAPI document (#2227)

### Developer setup

- `./dev.sh --worktree --setup` gives the worktree's gitignored `local-server/config.json` the main checkout's Anthropic key (created with just that key when absent, a blank key filled, a key already set kept; never printed), so the paid benchmark scripts run in a worktree. With no key to carry it says so and carries on. The scripts' "No Anthropic API key" error now names `CONFIG_PATH` as the way to use another config (#2237)
- The Documentation Robotics model is reconciled with the code before 0.4.0: the DR spec reflection script and bundle drift check, current descriptions for the decision model, advocate review and extraction-run elements, 18 reviewed links, and the House milestone mirror (#2222)

### Dependencies

- The UX moves from Heimdall 0.24.1 to 0.25.0, which changes only the orthogonal graph layout: edge ends take their side, order and spacing from one port rule, so the Orthogonal drawings on the data graph and schema graph look different. The graph views use no `sidePorts` (now deprecated and without effect). Checked on both graph views in both canvas modes. The field guide's Pages build takes the same version (#2231)

## 0.3.0 — 2026-12-14

Extraction you can trust on real documents: the default extraction implementation confirmed on the ten-document benchmark, its gate margins measured, and the proposal tools consistent. No DMG is attached to this version.

### MCP tools

- `mark_proposal_landed`, `amend_proposal`, `withdraw_proposal`, `get_proposal` and `flag_schema_change` take `proposal_id`, as the other proposal tools already did. `id` is no longer accepted: a call that sends it is refused with "'proposal_id' must be a non-empty string" (#2161)

### Extraction quality

- Near-duplicate gold items are folded into aliases of one individual, in 17 sets (6 in `gitlab_architecture`, 11 in `wikimedia_enterprise`), so a run that finds one wording is no longer scored as missing the others. The ten documents go from 849 to 836 individuals (#2155)
- `single_call` is confirmed as the default over three takes on the ten documents: typed F1 (mean of three takes) is 0.598 on dev and 0.608 on the holdout, against 0.347 and 0.248 for `find_then_type`, and it leads in every take. The 0.08 noise threshold holds: a split's mean moved by at most 0.033 (dev) and 0.053 (holdout) across four takes (#1969)
- `find_then_type` has measured gate margins (ε 0.03, holdout slack 0.04, coverage slack 0.05). The two-pass `default` implementation's stay provisional, because measuring them needs paid recordings that were not approved (#2152)
- Why `find_then_type` found nothing on `software_design_pattern`: its typing step answered `none` to all 138 typing prompts, reading an encyclopedia article's mentions as generic terms. The find step works (it surfaces 14 of the 20 gold individuals). Nothing was changed, since a different rule or model needs new paid recordings (#2151)
- Relationships across chunks, measured: 64 of 395 gold relationships (16.2%) join two individuals that `single_call` found but placed in no common chunk, on 7 of the 10 documents. The relate step that `single_call` and `find_then_type` share takes a `carry_individuals` setting, which lists up to that many individuals from earlier chunks in each chunk's relate call. It is off by default (#1572)
- `carry_individuals: 50` measured over three paired `single_call` takes: dev relationship recall rises by 0.045 on average (every take rises), relationship precision by 0.036, and typed F1 is unchanged, for about $0.04 more a document. The setting stays off by default, because the rule set before the run asked for a 0.08 recall gain (#2183)

### Desktop app

- The version number is now 0.3.0 in the desktop shell, the back end, the UX header and the API's OpenAPI document (#2177)
- `local-server/config.example.json` ships with telemetry export off and the localhost collector endpoints, instead of a private collector address; the README says how to turn export on (#2171)

### Dependencies

- Reference API Buddy moves from 0.5.3 to 0.6.0 in `requirements.txt`, `requirements-runtime.txt` and `constraints.txt`. It forwards `PATCH` and fixes the bodies of write-method requests (#2177)
- `npm audit` in `ux/` reports no critical or high findings: 47 findings (2 critical, 15 high) become 14 (13 moderate, 1 low). The rest have no fix inside the allowed versions or sit in a dev tool (#2176)
- The UX stays on Heimdall 0.24.1, the latest release (#2177)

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
- A review can conclude that the schema needs to change. The flag is recorded as a claim on the taxonomy, linked from the decision and kept with the extracted data, and the element is still decided under today's schema. Flag it from the review inspector, with `schema_change` on apply or reject, with `POST /api/proposals/{proposal_id}/operations/{operation_id}/schema-change`, or with the `flag_schema_change` MCP tool (#2131)
- Review has one duplicate workflow: the separate "Possible duplicate" alert is gone, and individuals that landed since a create was proposed join that create's near-match choice, each with how it matched and where it landed from. Hovering or focusing a candidate shows a card with its classes, other names and relationships (#2135)
- An extracted individual can be split after it has been accepted or rejected. The split replaces the decision (undone and kept in the history), and the parts take the classes it was accepted with (#2137)
- Undoing a split takes in only the relationships its own split carried, not those carried by the split of the element's other end (#2145)

### Extraction benchmark

- The extraction benchmark grows from three documents to ten, each gold file checked by a person: 849 individuals, 395 relationships and 68 of DR's 193 classes covered at the time (#1968)
- The spurious items that recorded runs proposed for `gitlab_architecture` and `wikimedia_enterprise` were checked: 29 aliases, 55 new supporting individuals and 7 exclusions (#1982)
- `write-gold` keeps a gold individual as the split part that keeps its title, instead of excluding the element and losing that part (#2139)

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
- The `dev.sh --setup` tests build their scratch checkout with a `constraints.txt`, which `dev.sh` has installed with since #2129; they failed without one (#2141)

## 0.1.0

The version number the desktop shell and back end carried before this changelog. It was not tagged or released.
