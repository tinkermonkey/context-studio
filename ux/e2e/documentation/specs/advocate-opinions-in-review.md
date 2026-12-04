# Test Plan: Advocate Opinions in the Proposal Review

## Overview

A reviewer opens an open proposal on `/app/proposals/$proposalId` whose taxonomy has advocates on its panel (GitHub #1784). They press "Ask the advocates" (`ask-advocates`), which POSTs `/api/proposals/{id}/opinions/runs` and starts an `advocate_review` pipeline run. While the run is pending or running the panel shows a progress line (`advocate-panel-running`) and the button is disabled. When the run ends the page re-reads `GET /api/proposals/{id}/opinions` and shows: one stance chip per advocate on each operation row, a tally in the panel (`advocate-panel-summary`, `advocate-panel-count-<stance>`), opinions on the whole proposal (`advocate-panel-proposal-opinions`), and, for the selected operation, the full opinions in the inspector (`review-advocates`: rationale, citations, suggested change, lookups). A stale opinion (its operation was amended after) is dimmed and says "given before the last amendment". Opinions are advice only: they never disable or change a decision control.

### How opinions are produced without an LLM (decision)

Opinions exist only as the output of an `advocate_review` run, which calls an LLM. The e2e backend has no LLM key, and neither `fixtures/pipeline-runs.ts` nor `seed_pipeline_run.py` can seed an `advocate_review` run or opinion rows (they only support `schema_extraction` / `individual_extraction`, and `seed_pipeline_run.py` would need a new opinion-writing path, which is application-adjacent and out of scope for a plan). So:

- **Real backend, through the public API**: taxonomy, scheme, class, advocates (`POST /api/advocates`), the panel (`PUT /api/taxonomies/{id}/advocates`) and the proposal (`POST /api/proposals`). The panel read (`GET /api/taxonomies/{id}/advocates`), the proposal read and every decision (`POST /api/proposals/{id}/apply`, `/reject`) hit the real isolated backend (:8888).
- **Mocked with `page.route` (three endpoints only)**: `POST **/api/proposals/{id}/opinions/runs` (fulfil 202 with a run `{ id, status: "pending" }`), `GET **/api/pipelines/runs/{runId}` (the run the mocked POST returned: `running` until the test releases it, then `completed`), `GET **/api/proposals/{id}/opinions` (a `ProposalOpinions` body the test controls: empty before the run completes, populated after). Routes are scoped to the seeded proposal id and run id so no other request is intercepted. Seeding through `apiRequest` uses `page.request`, which `page.route` does not intercept, so seeding is unaffected.
- The mocked bodies are typed with `Opinion`, `ProposalOpinions` and `PipelineRun` from `src/api/services/advocates.ts` (generated types), and the operation ids and advocate ids inside them come from the real seed responses, never literals. Opinion ids (`opn-*`) are test-local labels for mocked rows, not entity UUIDs.
- This is the same pattern `tests/shell/chat-panel.spec.ts` uses for `page.route`. Because the mock hides the real run and opinions routes, the contract between `useAskAdvocates` and the backend is covered by the backend tests, not by this spec.

## Scope

- **Entities involved**: Taxonomy, ConceptScheme, Class, Advocate, Panel, ChangeProposal / ProposedOperation, Opinion (mocked), PipelineRun (mocked)
- **Pages involved**: `/app/proposals/$proposalId`; the empty-panel link goes to `/app/advocates`
- **External dependencies**:
  - Seed (real): `POST /api/taxonomies`, `POST /api/taxonomies/{id}/schemes`, `POST /api/schemes/{id}/classes` (factories), `POST /api/advocates` (`name`, `constituent`, `perspective`), `PUT /api/taxonomies/{id}/advocates` (`advocate_ids`), `POST /api/proposals`
  - Page reads (real): `GET /api/proposals/{id}`, `GET /api/taxonomies/{id}/advocates`
  - Mocked: `POST /api/proposals/{id}/opinions/runs`, `GET /api/pipelines/runs/{runId}`, `GET /api/proposals/{id}/opinions`
  - Decisions (real): `POST /api/proposals/{id}/apply`; verified with `GET /api/proposals/{id}`
- **DB state**: `fixtures/app-test` wipes ontology data before each test; advocates and proposals are **not** wiped (no proposal delete route, advocates can only be retired). Address everything by seeded ids, give advocates unique names per test (names are unique in the workspace, retired included, so suffix with a per-run value such as `Date.now()`), and never assert global counts.

## Shared Test Data

`seedAdvocateReview(page)`: a local helper in the spec, not a new factory.

| Ref                       | How                                                                                                                                           | Notes                                                                                                                                                                                                                                                                             |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `taxonomy`                | `createTaxonomy(page, { title: "E2E Advocates Taxonomy" })`                                                                                   |                                                                                                                                                                                                                                                                                   |
| `scheme`                  | `createConceptScheme(page, taxonomy.id, { title: "E2E Advocates Layer" })`                                                                    |                                                                                                                                                                                                                                                                                   |
| `appService`              | `createClass(page, scheme.id, { title: "E2E Advocates Application Service", description: "A service an application exposes to its users." })` | class of both elements                                                                                                                                                                                                                                                            |
| `ontologist`, `architect` | `apiRequest(page, "/api/advocates", { method: "POST", body: { name, constituent, perspective } })`                                            | two advocates; `name` has a unique suffix                                                                                                                                                                                                                                         |
| `panel`                   | `apiRequest(page, \`/api/taxonomies/${taxonomy.id}/advocates\`, { method: "PUT", body: { advocate_ids: [ontologist.id, architect.id] } })`    |                                                                                                                                                                                                                                                                                   |
| `proposal`                | `apiRequest(page, "/api/proposals", { method: "POST", body })`                                                                                | `source: "pipeline"`, `title: "E2E advocate review"`, two `create` / `individual` operations (`seq` 1 "E2E Billing Service", `seq` 2 "E2E Mail Gateway", `fields: { title, class_ids: [appService.id] }`), `probability` set. Assert both operations are `pending` in the helper. |
| `ops`                     | by `seq` from `proposal.operations`                                                                                                           | `billing`, `gateway`: the `ProposedOperationResponse.id` values; every locator is built from these                                                                                                                                                                                |

Whether a pipeline proposal without evidence or a `dataset_id` renders the review rows is not verified here; if the generator finds it does not, it must copy the seed shape from `specs/proposal-review-page.md` (dataset plus source), not invent a different one.

Mocked opinions (`opinionsAfterRun`), shaped as `ProposalOpinions` (`proposal_id`, `proposal`, `operations: [{ operation_id, seq, opinions }]`, `total`, `stale`) with `Opinion` rows (`id`, `advocate_id`, `advocate_name`, `advocate_version`, `advocate_digest`, `run_id`, `operation_id`, `seq`, `stance`, `rationale`, `cited_ids`, `suggested_change`, `tool_calls`, `created_at`, `stale`, `stale_reasons`):

| Opinion | advocate     | on                                                 | stance    | stale                                       | other                                                                                                                                                                                         |
| ------- | ------------ | -------------------------------------------------- | --------- | ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `opn-1` | `ontologist` | `ops.billing`                                      | `support` | no                                          | rationale text, `cited_ids: [appService.id]`, `suggested_change: "Add a definition."`, one `tool_calls` entry (`name: "search_entities"`, `input`, `summary: "3 matches"`, `is_error: false`) |
| `opn-2` | `architect`  | `ops.billing`                                      | `oppose`  | no                                          | rationale text                                                                                                                                                                                |
| `opn-3` | `ontologist` | `ops.gateway`                                      | `concern` | yes, `stale_reasons: ["operation_amended"]` | rationale text                                                                                                                                                                                |
| `opn-4` | `architect`  | whole proposal (`operation_id: null`, `seq: null`) | `concern` | no                                          | rationale "Too much at once."                                                                                                                                                                 |

Expected tally: 2 advocates; current ones 1 support, 1 oppose, 1 concern (the proposal-level one); 1 stale. The generator derives the expected counts from how `summarize()` in `opinionModel.ts` counts (it treats stale ones separately); confirm against `opinionModel.test.ts` rather than guessing.

## Test Cases

### Test Case 1: Ask the advocates, follow the run, see opinions on rows

- **Preconditions**: `seedAdvocateReview`; the opinions GET mock returns empty (`proposal: []`, `operations: []`, `total: 0`, `stale: 0`) until released; the runs POST mock records its call and fulfils 202 with a run id derived from the test (not a literal UUID); the run GET mock returns `running` until released, then `completed`.
- **Steps**:
  1. Open `/app/proposals/${proposal.id}`.
  2. Wait for `advocate-panel-seated` to contain both advocate names and for `ask-advocates` to be enabled.
  3. Assert `advocate-panel-summary` is absent and no `opinion-chips-*` exist.
  4. Click `ask-advocates`.
  5. Assert `advocate-panel-running` is visible (role status) and `ask-advocates` is disabled.
  6. Release the opinions and run mocks (flip both together: opinions populated, run `completed`).
  7. Wait for `advocate-panel-running` to disappear.
- **Expected Result**: the runs POST was called exactly once, its path contains the seeded proposal id. `ask-advocates` is enabled again. `opinion-chip-<ops.billing>-<ontologist.id>` has `data-stance="support"`, `opinion-chip-<ops.billing>-<architect.id>` has `data-stance="oppose"`, and both sit inside `review-row-<ops.billing>`. `advocate-panel-summary` and `advocate-panel-count-support` / `-oppose` / `-concern` / `-stale` show the expected counts. `advocate-panel-failure` is absent. The polling interval is 2s, so use an `expect` timeout of about 10s on the disappearance, not a fixed wait.
- **Selectors Used**: `advocate-panel`, `advocate-panel-seated`, `ask-advocates`, `advocate-panel-running`, `advocate-panel-summary`, `advocate-panel-count-support`, `advocate-panel-count-oppose`, `advocate-panel-count-concern`, `advocate-panel-count-stale`, `opinion-chips-{opId}`, `opinion-chip-{opId}-{advocateId}`, `review-row-{opId}`
- **Invariants Verified**: advice appears only after a run; chips carry `data-stance` and `data-stale` rather than being identified by text.

### Test Case 2: The inspector shows rationale, citations, suggested change and lookups

- **Preconditions**: as Test Case 1, opinions already populated (mock returns `opinionsAfterRun` from the start); open `/app/proposals/${proposal.id}?selected=${ops.billing}`.
- **Steps**:
  1. Wait for `review-advocates` to be visible.
  2. Read the `review-advocate-opinions` list.
  3. Open the lookups disclosure `opinion-lookups-opn-1` (click its summary) and read it.
  4. Select `review-row-<ops.gateway>` (plain click) and read the inspector again.
- **Expected Result**: within `review-advocates` for the billing operation, `opinion-rationale-opn-1` has the mocked rationale, `opinion-cites-opn-1` contains `appService.id`, `opinion-suggestion-opn-1` contains the suggested change, `opinion-lookups-opn-1` says "1 lookup" and, opened, contains `search_entities` and "3 matches". `opinion-stance-opn-1` and `opinion-stance-opn-2` both exist. Newest first: assert the order of the two cards by comparing `opinion-*` positions (the list is reversed from the API's oldest-first order). For the gateway operation the inspector shows only `opn-3`. `advocate-panel-proposal-opinions` contains `opn-4`'s rationale (assert the testid's own text, which is the mocked text, not a locator by text).
- **Selectors Used**: `review-advocates`, `review-advocate-opinions`, `opinion-{id}`, `opinion-stance-{id}`, `opinion-rationale-{id}`, `opinion-cites-{id}`, `opinion-suggestion-{id}`, `opinion-lookups-{id}`, `advocate-panel-proposal-opinions`, `review-row-{opId}`
- **Invariants Verified**: the inspector shows only the selected operation's opinions.

### Test Case 3: A stale opinion is dimmed and says why

- **Preconditions**: as Test Case 2, opening the gateway operation (`?selected=${ops.gateway}`).
- **Steps**: wait for `review-advocates`; read `opinion-chip-<ops.gateway>-<ontologist.id>`, `opinion-opn-3`, `opinion-stale-opn-3`.
- **Expected Result**: the chip and the card both have `data-stale="true"`; `opinion-stale-opn-3` contains "given before the last amendment"; the current opinion `opn-1` on the billing operation has no `data-stale` attribute (assert with `not.toHaveAttribute`). `advocate-panel-count-stale` shows 1.
- **Selectors Used**: `opinion-chip-{opId}-{advocateId}`, `opinion-{id}`, `opinion-stale-{id}`, `advocate-panel-count-stale`
- **Invariants Verified**: stale opinions are marked, not dropped.
- **Note**: the staleness comes from the mocked body. A real amendment is not exercised here (it would need an LLM-made opinion to go stale).

### Test Case 4: Opinions never disable or change a decision

- **Preconditions**: opinions populated, including `oppose` on `ops.billing`; open `?selected=${ops.billing}`.
- **Steps**:
  1. Wait for `opinion-chip-<ops.billing>-<architect.id>` (data-stance `oppose`).
  2. Assert `review-correct` is enabled and `proposal-tally` reads that operations need a decision.
  3. Click `review-correct`.
  4. Poll `GET /api/proposals/${proposal.id}` with `expect.poll` until the billing operation is `applied`.
- **Expected Result**: the real apply succeeded despite the oppose; the `proposal-tally` count changed accordingly (one fewer needs a decision); the billing operation's opinion chip is still present (opinions are not removed by a decision).
- **Selectors Used**: `review-correct`, `proposal-tally`, `opinion-chip-{opId}-{advocateId}`, `review-inspector`
- **Invariants Verified**: advice is not a control; decisions go through the real apply route.

### Test Case 5: Empty panel offers nothing to ask

- **Preconditions**: the seed but with no `PUT` panel call (taxonomy has no advocates seated); no opinion mocks beyond an empty opinions body.
- **Steps**: open the proposal page; wait for `advocate-panel-empty`.
- **Expected Result**: `advocate-panel-empty` is visible and contains a link to `/app/advocates`; `ask-advocates` is disabled; `advocate-panel-seated` is absent; no runs POST was made. Optionally click the link and assert the URL path is `/app/advocates`.
- **Selectors Used**: `advocate-panel-empty`, `ask-advocates`, `advocate-panel-seated`
- **Invariants Verified**: nothing to ask means nothing is sent.

### Test Case 6: Asking fails, and the page says why

- **Preconditions**: the seed with a panel; the runs POST mock fulfils `503` with `{ detail: "Background pipeline runs are not available" }`. Add `test.use({ allowedConsoleErrors: [...] })` for the browser's logged failed-resource message if it appears (the fixture fails the test on console errors; confirm the exact message when generating, do not guess).
- **Steps**: open the proposal; wait for `ask-advocates` enabled; click it.
- **Expected Result**: `advocate-panel-failure` (role alert) contains the detail text; `advocate-panel-running` is absent; `ask-advocates` is enabled again.
- **Selectors Used**: `ask-advocates`, `advocate-panel-failure`, `advocate-panel-running`
- **Invariants Verified**: a failed ask does not leave the panel busy.

### Test Case 7 (optional): A failed run reports its reason

- **Preconditions**: the runs POST returns 202; the run GET returns `status: "failed"` with a `failure_reason`.
- **Expected Result**: `advocate-panel-failure` contains the failure reason, `advocate-panel-running` goes away.
- **Selectors Used**: `ask-advocates`, `advocate-panel-failure`, `advocate-panel-running`

## Coverage Analysis

### CRUD Coverage

- **Create**: Advocate, Panel (set) and ChangeProposal are created through the real API in the seed; the opinion run is _started_ from the UI (Test Case 1), with the run itself mocked. Opinions are never created by the test directly (mocked response only).
- **Read**: panel (real), proposal (real), opinions and the run (mocked): Test Cases 1-3.
- **Update**: a decision on an operation (Test Case 4, real). Advocate and panel edits belong to the Advocates page, out of scope here.
- **Delete**: nothing is deleted by the UI under test. Cleanup only (see below).

### Edge Cases

- Concurrency (version mismatch): not applicable (no `version` field is sent from this panel; the opinions endpoint is read-only). Stale opinions (`stale_reasons`) are the equivalent: Test Case 3. Only `operation_amended` is covered; `operation_withdrawn`, `proposal_changed` and `advocate_edited` are exercised by the unit tests and the generator may add one row per reason only if `staleText()` gives each its own text (check `opinionModel.ts` first).
- Cascade deletes: none involved.
- Orphaned relationships: none. A mocked opinion naming an operation not on the page is not planned (the unit tests do not cover it either).
- Reference-integrity violations: not applicable.
- Failure paths: empty panel (Test Case 5), ask rejected (Test Case 6), run failed (Test Case 7).
- Not covered here: `advocate_review` run correctness and opinion persistence (backend tests); real LLM answers.

### Cleanup

- `afterEach`: `clearTestData(page)` (taxonomies, schemes, classes, properties). Retire each advocate the test created with `DELETE /api/advocates/{id}` (best-effort, `apiRequest` in a try/catch, ids from the seed). Remove the `page.route` handlers with `page.unroute` where a test replaces them (the page fixture is per test, so routes do not leak). Proposals cannot be deleted and are addressed only by their seeded id.
- Because advocate names stay reserved after retirement, the unique-per-run suffix on the name is required.

### Anti-Pattern Validations

- ✓ No fixed timeouts without conditions: the 2s run poll is waited out with `expect(...).toBeHidden({ timeout })` on `advocate-panel-running`, never `waitForTimeout`.
- ✓ No hardcoded UUIDs (factory and API-response IDs only; `opn-*` labels are mock-only, run ids are test-generated).
- ✓ No invented selectors: every one below is in `ux/selector-registry.yaml` (Advocate opinions section, plus `review-row-*`, `review-correct`, `review-inspector`, `proposal-tally`).
- ✓ No vacuous assertions: each case asserts attributes (`data-stance`, `data-stale`), counts or the real proposal state.
- ✓ No text-based selectors for mutable content: locators are `data-testid`s built from seeded ids; text is only asserted as content of a testid'd element, and the stale text "given before the last amendment" is fixed product copy.

## Selectors (all verified present in `ux/selector-registry.yaml`)

`advocate-panel`, `ask-advocates`, `advocate-panel-seated`, `advocate-panel-empty`, `advocate-panel-running`, `advocate-panel-failure`, `advocate-panel-summary`, `advocate-panel-count-*` (support, concern, oppose, no_view, stale), `advocate-panel-proposal-opinions`, `opinion-chips-*`, `opinion-chip-*`, `review-advocates`, `review-advocate-opinions`, `opinion-stance-*`, `opinion-stale-*`, `opinion-rationale-*`, `opinion-cites-*`, `opinion-suggestion-*`, `opinion-lookups-*`, `opinion-*`, plus existing `review-row-*`, `review-correct`, `review-inspector`, `proposal-tally`.

## Open Questions

1. **`ux/e2e/documentation/app-context.md` does not exist in this worktree**, and `ux/e2e/reports/` is absent (no run reports, so no `selector_coverage.gaps` were consulted). The planner's contract requires both. This plan took its invariants and flow from the implementation, the unit tests and the sibling specs instead. The caller should decide whether to restore or create those documents (the doc-maintainer's job) before the generator relies on named "Invariants Verified" items; I did not write them.
2. No selector is missing from the registry. Note that `opinion-chip-*` and `opinion-*` in the registry are broad patterns: `opinion-*` also matches `opinion-chips-...`, `opinion-stance-...` etc. Locators should always use the full suffixed id, and an `^opinion-chip-` regex must not be used to count opinion cards.
3. Whether a proposal seeded without evidence or `dataset_id` renders review rows (see Shared Test Data). Resolve by copying the seed from `proposal-review-page.md` if not.

## Factory Usage

From `ux/e2e/fixtures/factories.ts` (re-exported by `test-helpers.ts`): `createTaxonomy`, `createConceptScheme`, `createClass`, `clearTestData`. From `ux/e2e/fixtures/api-client.ts`: `apiRequest` for advocates, panel, proposals and proposal reads. No new shared factory is proposed. `seedAdvocateReview` is local to the spec, as `seedReviewProposal` is in `proposal-review-page.spec.ts`. The advocate API has no factory in `factories.ts` (checked); using `apiRequest` directly is the existing pattern.
