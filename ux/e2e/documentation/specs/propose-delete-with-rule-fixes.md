# Test Plan: Propose a Delete with its Rule Fixes (issue #1870)

## Overview

Deleting a class that a mapping rule names would break the rule, and the server refuses such a delete on its own (`mapping_in_use`, #1753). Since #1870 the class drawer checks this before anything is sent. On the Classes page (`/app/schema/classes`), selecting a class opens the class drawer (`class-inspector`). Its row menu (`inline-inspector-row-menu`, Heimdall `RowMenu`, item `Delete`) calls `onDelete`. When `GET /api/mappings/uses?entity_id=<class id>` (and its attribute ids) lists any rule, Delete opens the Propose delete drawer (`propose-delete`, `ProposeDeleteDrawer.tsx`) instead of the type-to-confirm dialog. The drawer dry-runs the proposal it would create (`POST /api/proposals?dry_run=true`, class delete at seq 1) and lists each rule that names the class through `BlockedChangeFixes` in draft mode (`review-blocked-fix-<i>`, with `-remove`, `-retarget-<j>`, `-edit`). Choosing a fix holds it in the drawer (nothing is written); the dry run reruns with the fix and the rule reads `-fixed` ("Fixed by a change this proposal will make first.") with `-undo`. `propose-delete-summary` says whether rules are still unfixed or the proposal arrives unblocked. `propose-delete-submit` creates one proposal holding the delete (seq 1) and each held fix at the seq the server suggested (0 here, the free seq ahead of the delete). `propose-delete-done` then links to it (`propose-delete-proposal-link`). A class no rule names still gets the type-to-confirm dialog (`type-confirm-dialog`).

No LLM call is made. As in `review-blocked-rule-fixes.md`, a mapping with one element rule naming the class is seeded through `POST /api/proposals` (`source: "user"`) and applied. Every drawer action hits the real isolated backend (:8888); results are verified through `GET /api/proposals/{id}`, `GET /api/mappings/{id}` and `GET /api/classes/{id}`.

Follows `ux/e2e/tests/proposals/review-blocked-rule-fixes.spec.ts`: fixtures from `../../fixtures/app-test` and `../../fixtures/test-helpers`, `apiRequest` from `../../fixtures/api-client`, `page.request.get` on `http://localhost:8888` for the 404 check, local `readProposal` / `bySeq` helpers. Suggested file: `ux/e2e/tests/proposals/propose-delete-with-rule-fixes.spec.ts`.

## Scope

- **Entities involved**: Taxonomy (two), ConceptScheme (two), Class (three in the mapped seed: the deleted source class, an unmapped sibling for Test Case 4, and one target), Mapping, MappingRule (`element`), ChangeProposal / ProposedOperation (`mapping_in_use`, `MappingUse.fixed_by_seq`, `SuggestedFix.in_this_proposal`, `SuggestedFix.operation.seq`)
- **Pages involved**: `/app/schema/classes` (class drawer, Propose delete drawer, type-to-confirm dialog), `/app/proposals/$proposalId` (reached through `propose-delete-proposal-link`)
- **External dependencies** (isolated test backend):
  - Seed: `POST /api/taxonomies`, `POST /api/taxonomies/{id}/schemes`, `POST /api/schemes/{id}/classes` (factories), `POST /api/proposals`, `POST /api/proposals/{id}/apply`
  - Page reads: `GET /api/classes` (table), `GET /api/mappings/uses?entity_id=...` (class drawer), `POST /api/proposals?dry_run=true` (drawer preview, reruns on each held fix or undo), `GET /api/mappings/{id}/choices` (retarget names, only if a retarget is offered), `GET /api/proposals/{id}` (review page)
  - Page writes (UI): `POST /api/proposals` (Propose delete). Nothing else is written by the drawer.
  - Verification and cleanup: `GET /api/proposals/{id}`, `GET /api/mappings/{id}`, `GET /api/classes/{id}` (status via `page.request.get`; `apiRequest` throws on non-2xx), `POST /api/proposals/{id}/apply` (Test Case 3), `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal)
- **DB state**: `fixtures/app-test` runs `clearTestData` before each test. No approval policy on the new taxonomy, so the created proposal stays open with both operations pending.

## Shared Test Data

A local helper `seedMappedClass(page)` run at the start of Test Cases 1 to 3 (Test Case 4 seeds its own, see there). Titles prefixed `E2E Propose Delete`.

| Ref              | How                                                                                                                           | Notes                                                                                      |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `sourceTaxonomy` | `createTaxonomy(page, { title: "E2E Propose Delete Source" })`                                                                | the class's taxonomy; the created proposal is on it                                        |
| `sourceScheme`   | `createConceptScheme(page, sourceTaxonomy.id, { title: "E2E Propose Delete Layer" })`                                         |                                                                                            |
| `sourceClass`    | `createClass(page, sourceScheme.id, { title: "E2E Propose Delete Persona" })`                                                 | root class (no parent), so no `parent` retarget is suggested; the class the drawer deletes |
| `targetTaxonomy` | `createTaxonomy(page, { title: "E2E Propose Delete Target" })`                                                                | the mapping's `target_taxonomy_id`                                                         |
| `targetScheme`   | `createConceptScheme(page, targetTaxonomy.id, { title: "E2E Propose Delete Target Layer" })`                                  |                                                                                            |
| `targetClass`    | `createClass(page, targetScheme.id, { title: "E2E Propose Delete Person" })`                                                  | the rule's `target_class`                                                                  |
| `seedProposal`   | `POST /api/proposals` (body below), then `POST /api/proposals/{id}/apply` with `{ operation_ids: [mappingOp.id, ruleOp.id] }` |                                                                                            |

Seed body (ids from the factories, never typed in), the shape used by `review-blocked-rule-fixes.spec.ts`:

```
{ taxonomy_id: sourceTaxonomy.id, title: "E2E propose delete seed", source: "user",
  operations: [
    { seq: 1, op: "create", kind: "mapping", ref: "e2e_map",
      fields: { identifier: "e2e_propose_delete_mapping", title: "E2E Persona as Person",
                target_taxonomy_id: targetTaxonomy.id } },
    { seq: 2, op: "create", kind: "mapping_rule",
      fields: { mapping_id: "$e2e_map", kind: "element",
                params: { source_class: sourceClass.id, target_class: targetClass.id } } } ] }
```

Guard through the API before any UI step: after the apply, `GET /api/proposals/${seedProposalId}` has both operations `applied`; `mappingId = mappingOp.result_entity_id`, `ruleId = ruleOp.result_entity_id`; `GET /api/mappings/${mappingId}` has one rule `ruleId` with the seeded params. Record `seedProposalId` in the describe-scoped cleanup variable as soon as it exists.

Returns `{ sourceTaxonomy, sourceClass, targetClass, mappingId, ruleId }`.

### Opening the class drawer and its Delete (shared helper `openClassDelete(page, cls)`)

1. Register `page.waitForResponse(r => r.url().includes("/api/mappings/uses") && r.url().includes(cls.id) && r.ok())` **before** step 2.
2. `page.goto("/app/schema/classes")`; wait for `classes-page`.
3. In `selectable-table`, find the row by role whose name matches the class id's first 8 characters (as `schema-crud-current-ui.spec.ts` does; never by a hardcoded id), and click its title cell (the seeded title, exact).
4. `class-inspector` is visible. Await the `/api/mappings/uses` response from step 1 (the drawer decides Delete from it, so clicking before it resolves would test nothing).
5. Click the trigger button inside `inline-inspector-row-menu` (role `button`, name `Entity actions`); click `getByRole("menuitem", { name: "Delete" })` (Heimdall portals the menu; the `data-action` attribute used in Vitest comes from a mock, the real `RowMenu` renders `role="menuitem"` — fixed app label, the same pattern as `schema-crud-current-ui.spec.ts`).

## Test Cases

### Test Case 1: Delete opens the Propose delete drawer, listing the rule and its fixes, none chosen

- **Preconditions**: `seedMappedClass(page)`; `openClassDelete(page, sourceClass)`.
- **Steps**:
  1. `propose-delete` is visible (`role="dialog"`, accessible name `Propose deleting E2E Propose Delete Persona`). `type-confirm-dialog` has count 0.
  2. `propose-delete-form` and `propose-delete-callout` are visible; the callout contains `Mapping rules name this class`.
  3. Wait for `propose-delete-loading` to have count 0; `propose-delete-preview-error` has count 0.
  4. `review-blocked-fixes` (inside `propose-delete`) is visible and holds one rule: `review-blocked-fix-0` visible, `review-blocked-fix-1` count 0. `review-blocked-fix-0` contains `element rule #1 of mapping e2e_propose_delete_mapping (source_class)` (app-generated from the seeded identifier).
  5. Fixes offered, none chosen: `review-blocked-fix-0-remove` enabled with text `Remove rule`; `review-blocked-fix-0-edit` enabled with text `Edit rule`; `review-blocked-fix-0-retarget-0` count 0 (root class: no parent, no successor, no same-named sibling). `review-blocked-fix-0-fixed`, `-0-undo`, `-0-elsewhere`, `-0-closed`, `-0-none` all count 0. `review-blocked-fixes-error` count 0.
  6. `propose-delete-summary` has text `1 rule still to fix, here or in review.`
  7. `propose-delete-title` has value `Delete class E2E Propose Delete Persona`; `propose-delete-submit` is enabled with text `Propose delete`.
  8. Nothing was written: `GET /api/mappings/${mappingId}` still lists `ruleId`; `page.request.get` of `/api/classes/${sourceClass.id}` has status 200.
  9. Click `propose-delete-cancel`; `propose-delete` has count 0 (Heimdall `Drawer` unmounts when closed); `class-inspector` is still visible.
- **Expected Result**: a class a rule names opens the Propose delete drawer, not the confirm dialog; the drawer lists the one rule with Remove rule and Edit rule and picks none; cancelling writes nothing.
- **Selectors Used**: `classes-page`, `selectable-table`, `class-inspector`, `inline-inspector-row-menu`, `propose-delete`, `propose-delete-form`, `propose-delete-callout`, `propose-delete-loading`, `propose-delete-preview-error`, `propose-delete-title`, `propose-delete-summary`, `propose-delete-submit`, `propose-delete-cancel`, `review-blocked-fixes`, `review-blocked-fixes-error`, `review-blocked-fix-*` (`-0`, `-1`, `-0-remove`, `-0-edit`, `-0-retarget-0`, `-0-fixed`, `-0-undo`, `-0-elsewhere`, `-0-closed`, `-0-none`), `type-confirm-dialog`
- **Invariants Verified**: a delete that would break a mapping rule is never sent directly, it goes in as a proposal; the fixes are the server's suggestions and none is chosen for the user; the drawer's dry run writes nothing.

### Test Case 2: Remove rule holds the fix; Undo fix takes it back; Remove rule again

- **Preconditions**: `seedMappedClass(page)`; `openClassDelete(page, sourceClass)`; wait for `review-blocked-fix-0-remove` to be enabled.
- **Steps**:
  1. Click `review-blocked-fix-0-remove`.
  2. `review-blocked-fix-0-fixed` has text `Fixed by a change this proposal will make first.`; `review-blocked-fix-0-undo` is enabled with text `Undo fix`; `review-blocked-fix-0-remove` and `-0-edit` have count 0. `propose-delete-summary` has text `Every rule here is fixed: the proposal arrives unblocked.`
  3. Nothing was written: `GET /api/mappings/${mappingId}` still lists `ruleId`; no proposal on the taxonomy was created (assert through `GET /api/mappings/${mappingId}` and the class status 200; the drawer only holds the fix).
  4. Click `review-blocked-fix-0-undo`.
  5. `review-blocked-fix-0-fixed` and `-0-undo` have count 0; `review-blocked-fix-0-remove` and `-0-edit` are enabled again; `propose-delete-summary` has text `1 rule still to fix, here or in review.`
  6. Click `review-blocked-fix-0-remove` again.
  7. `review-blocked-fix-0-fixed` has text `Fixed by a change this proposal will make first.`; `review-blocked-fix-0-undo` visible; `propose-delete-summary` has text `Every rule here is fixed: the proposal arrives unblocked.`; `review-blocked-fixes-error` and `propose-delete-preview-error` have count 0.
  8. Click `propose-delete-cancel`; `propose-delete` has count 0; the rule still exists (`GET /api/mappings/${mappingId}` lists `ruleId`).
- **Expected Result**: choosing Remove rule marks the rule fixed and the proposal unblocked, held in the drawer only; Undo restores the choice; choosing again holds it again (the latest choice replaces the earlier one at the same seq, so no duplicate).
- **Selectors Used**: `class-inspector`, `inline-inspector-row-menu`, `propose-delete`, `propose-delete-summary`, `propose-delete-cancel`, `propose-delete-preview-error`, `review-blocked-fixes-error`, `review-blocked-fix-*` (`-0-remove`, `-0-edit`, `-0-fixed`, `-0-undo`)
- **Invariants Verified**: a fix chosen before the proposal exists is held, not written; a rule is fixed when another operation of the (draft) proposal stops it naming the class; one fix per rule.

### Test Case 3: Propose delete creates one proposal with the delete and the fix; review shows it fixed; applying both deletes the class

- **Preconditions**: `seedMappedClass(page)`; `openClassDelete(page, sourceClass)`; wait for `review-blocked-fix-0-remove` to be enabled.
- **Steps**:
  1. Click `review-blocked-fix-0-remove`; wait for `propose-delete-summary` to have text `Every rule here is fixed: the proposal arrives unblocked.`
  2. Fill `propose-delete-rationale` with `E2E: personas are retired`.
  3. Click `propose-delete-submit`.
  4. `propose-delete-done` is visible and contains `with 1 rule fix applied ahead of the delete`; `propose-delete-form` has count 0. `propose-delete-proposal-link` has text `Delete class E2E Propose Delete Persona` and an `href` matching `/^\/app\/proposals\/[^/?]+$/`. Parse `createdProposalId` from the href and record it in the cleanup variable immediately.
  5. Verify through the API: `GET /api/proposals/${createdProposalId}` has `taxonomy_id` `sourceTaxonomy.id`, `status` `open`, and two operations, both `pending`. By seq (`bySeq`): seq 0 (`fixOpId`) has `op` `delete`, `kind` `mapping_rule`, `target_id` `ruleId`; seq 1 (`deleteOpId`) has `op` `delete`, `kind` `class`, `target_id` `sourceClass.id`, `rationale` `E2E: personas are retired`, and `mapping_in_use.uses[0].fixed_by_seq` 0. The stored rule is untouched: `GET /api/mappings/${mappingId}` still lists `ruleId`; the class status is 200.
  6. Click `propose-delete-proposal-link`; wait for `proposal-page` (URL `/app/proposals/${createdProposalId}`). `review-row-${deleteOpId}` and `review-row-${fixOpId}` are visible.
  7. Click `review-row-${deleteOpId}`; it has `aria-selected="true"`. In `review-inspector`: `review-mapping-in-use-callout` contains `this proposal fixes each of them first`; `review-blocked-fix-0-fixed` has text `Fixed by operation #0, which applies first.`; `review-blocked-fix-0-remove` has count 0.
  8. Apply both through the API: `POST /api/proposals/${createdProposalId}/apply` with `{ operation_ids: [deleteOpId, fixOpId] }`.
  9. `expect.poll` on `GET /api/proposals/${createdProposalId}` until both operations are `applied`; proposal `status` is `done`; no operation is `failed`; seqs still `[0, 1]` for `[fixOpId, deleteOpId]`.
  10. Both landed: `GET /api/mappings/${mappingId}` has `rules` of length 0; `page.request.get` of `/api/classes/${sourceClass.id}` has status 404.
- **Expected Result**: Propose delete creates exactly one proposal with the class delete at seq 1 and the held rule delete at seq 0, open and unblocked; the review page shows the delete's rule as fixed by #0; applying both removes the rule and the class.
- **Selectors Used**: `propose-delete`, `propose-delete-form`, `propose-delete-summary`, `propose-delete-rationale`, `propose-delete-submit`, `propose-delete-done`, `propose-delete-proposal-link`, `review-blocked-fix-*` (`-0-remove`, `-0-fixed`), `proposal-page`, `review-row-*`, `review-inspector`, `review-mapping-in-use-callout`
- **Invariants Verified**: one proposal carries the delete and every fix chosen in the drawer; each fix keeps the seq the server suggested; the stored data changes only on apply; applied together, the delete runs after its fix.

### Test Case 4: A class no rule names opens the type-to-confirm dialog, not the drawer

- **Preconditions**: own seed, no mapping: `createTaxonomy(page, { title: "E2E Propose Delete Free" })`, `createConceptScheme(page, taxonomy.id, { title: "E2E Propose Delete Free Layer" })`, `createClass(page, scheme.id, { title: "E2E Propose Delete Loner" })`. Guard: `apiRequest` on `/api/mappings/uses?entity_id=${freeClass.id}` returns `uses` of length 0. `openClassDelete(page, freeClass)` (it awaits the uses response before clicking Delete, so the branch is decided on loaded data).
- **Steps**:
  1. `type-confirm-dialog` is visible; `type-confirm-input` and `type-confirm-button` are visible.
  2. `propose-delete` has count 0.
  3. Click `type-confirm-cancel`; `type-confirm-dialog` has count 0; the class still exists (`page.request.get` of `/api/classes/${freeClass.id}` has status 200).
- **Expected Result**: with no rule naming the class, Delete keeps its type-to-confirm path; the Propose delete drawer never opens.
- **Selectors Used**: `classes-page`, `selectable-table`, `class-inspector`, `inline-inspector-row-menu`, `type-confirm-dialog`, `type-confirm-input`, `type-confirm-button`, `type-confirm-cancel`, `propose-delete`
- **Invariants Verified**: only a delete that would break a mapping rule is routed through a proposal; other deletes are unchanged.

## Coverage Analysis

### CRUD Coverage

- **Create**: the proposal with the class delete and the rule fix, through the drawer (TC3). Seed mapping, rule and classes through the API (not under test).
- **Read**: the rule and its fixes in the drawer (TC1), the held fix and the summary (TC2), the created proposal and its fixed rule on the review page (TC3), the empty uses list leading to the confirm dialog (TC4).
- **Update**: none (Edit rule and retarget in draft mode are covered by Vitest `ProposeDeleteDrawer.test.tsx` / `BlockedChangeFixes.test.tsx`; retarget end to end is in `review-blocked-rule-fixes.spec.ts`).
- **Delete**: the rule and the class, applied from the created proposal (TC3). The plain delete path is reached and cancelled (TC4); its confirm flow is covered elsewhere.

### Edge Cases

- **Delete decided before the uses load**: guarded by awaiting `/api/mappings/uses` before clicking Delete (both branches, TC1 and TC4).
- **Undo then choose again**: TC2 (one fix per rule; no duplicate operation, confirmed by the two-operation count in TC3's same flow).
- **Fix seq ahead of the delete** (delete fixed at seq 1, fix at 0): TC3.
- **Rule of another taxonomy** (`-elsewhere`, summary "must be fixed there first") and **preview refusal** (`propose-delete-preview-error`), **create refusal** (`propose-delete-error`): asserted absent; covered by Vitest.
- **Relationship type (property) delete** through the same drawer (`PropertyDrawer.tsx`): out of scope here, covered by Vitest.
- Concurrency (version mismatch): not applicable; the drawer creates a new proposal.
- Cascade deletes / orphaned relationships / reference integrity: the point of the feature; the backend refuses the class delete alone while the rule exists (`mapping_in_use`); TC3 shows the pair applies cleanly.

### Cleanup (afterEach)

Proposals have no delete route and `clearTestData` does not drain mappings. Describe-scoped `createdProposalId` and `seedProposalId`, each reset to `null` before its call:

1. If `createdProposalId` is set: `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal) (done: its reversal restores the class and the rule; open: withdrawn).
2. If `seedProposalId` is set: `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal) (removes the mapping and its rule; after step 1 so the rule exists again).
3. `await clearTestData(page)`.

### Anti-Pattern Validations

- ✓ No fixed timeouts without conditions: waits are on testids, text, `aria-selected`, the `/api/mappings/uses` response, drawer count 0 and `expect.poll` on the API.
- ✓ No hardcoded UUIDs: ids come from factories, `result_entity_id`, the proposal link's href and `GET /api/proposals/{id}`.
- ✓ No invented selectors (see Selector Check). The row-menu item is reached by role `menuitem` named `Delete` and the trigger by role `button` named `Entity actions` (fixed app labels, existing pattern).
- ✓ No vacuous assertions: every assertion reads text, a value, an attribute, a count, an HTTP status or an API field; every count-0 check sits beside a positive one.
- ✓ No text-based selectors for mutable content: elements are found by testid or role; text is asserted only for seeded titles and fixed app strings (`Remove rule`, `Undo fix`, `Fixed by a change this proposal will make first.`, `Every rule here is fixed: the proposal arrives unblocked.`, `1 rule still to fix, here or in review.`).

### Selector Check (against `ux/selector-registry.yaml`)

Registered: `classes-page`, `selectable-table`, `class-inspector`, `inline-inspector-row-menu`, `type-confirm-dialog`, `type-confirm-input`, `type-confirm-button`, `type-confirm-cancel`, `propose-delete`, `propose-delete-form`, `propose-delete-callout`, `propose-delete-loading`, `propose-delete-preview-error`, `propose-delete-title`, `propose-delete-rationale`, `propose-delete-error`, `propose-delete-summary`, `propose-delete-cancel`, `propose-delete-submit`, `propose-delete-done`, `propose-delete-proposal-link`, `review-blocked-fixes`, `review-blocked-fixes-error`, `review-blocked-fix-*`, `proposal-page`, `review-row-*`, `review-inspector`, `review-mapping-in-use-callout`.

Registry note: the `review-blocked-fix-*` description lists "fixed, elsewhere, closed, none, remove, edit, retarget-N ..." but not `undo`, which `BlockedChangeFixes.tsx` renders as `review-blocked-fix-<i>-undo` in draft mode. It matches the wildcard, so the plan proceeds; the description should name `undo` (a one-word registry doc fix for the caller).

## Open Questions

No selector the steps need is missing. For the caller and the generator:

1. **Brief gap between the uses response and the render.** `openClassDelete` awaits the `/api/mappings/uses` response before clicking Delete; React Query sets the data a tick later. If TC1 ever opens the confirm dialog instead, that is the race; the fix is to also wait for `class-inspector` to settle, not a timeout.
2. **`row-menu` testids from Heimdall.** Heimdall's `RowMenu` renders `row-menu-trigger` and `row-menu-action-<id>`, which are not in the registry; the plan uses roles (`button` "Entity actions", `menuitem` "Delete") instead, as the existing schema specs do.
3. **`ux/e2e/documentation/app-context.md` and `ux/e2e/reports/` do not exist** in this worktree, so invariants come from the code, the backend behavior and the sibling plan, and `selector_coverage.gaps` was not used.

## Factory Usage

From `ux/e2e/fixtures/factories.ts` (re-exported by `test-helpers.ts`): `createTaxonomy`, `createConceptScheme`, `createClass`, `clearTestData` (`afterEach`). `apiRequest` from `fixtures/api-client.ts` for the seed proposal and apply, the guard and verification GETs, TC3's apply and the reverts; `page.request.get` for class status checks. No new factory: `seedMappedClass` and `openClassDelete` are local helpers in the spec, like `seedBlockedDelete` in `review-blocked-rule-fixes.spec.ts`.
