# Test Plan: Unblock a Delete from Review (issue #1865)

## Overview

A proposal that deletes a class a mapping rule names is blocked: applying the delete alone fails with `mapping_in_use` (#1753). Since #1865 the proposal review page (`/app/proposals/$proposalId`) lets the reviewer fix the rule where they see the block. Selecting the delete shows the warn callout `review-mapping-in-use-callout` and, under it, `review-blocked-fixes` (`BlockedChangeFixes.tsx`): one `review-blocked-fix-<index>` per rule that names the class, with the server's suggested fixes as actions: `-retarget-<n>` (Point at <entity>, one per replacement candidate), `-remove` (Remove rule) and `-edit` (Edit rule, which opens the `propose-mapping-change` drawer in target mode, on this proposal). Each action POSTs `/api/proposals/{id}/amend` with the fix operation at the seq the server gives; the proposal refetches, and the rule then reads `review-blocked-fix-<index>-fixed` ("Fixed by operation #N, which applies first."). Applying the delete together with its fix succeeds even when the fix's seq is later than the delete's: the server runs a blocked change after the fixes the proposal stages for it, without moving any seq.

No LLM call is made. As in `mapping-propose-change.md`, a mapping with one element rule is seeded through the public API (`POST /api/proposals`, `source: "user"`) and applied. The blocked proposal (one class delete) is then created through `POST /api/proposals`. Every action on the review page hits the real isolated backend (:8888) and is verified through `GET /api/proposals/{id}`, `GET /api/mappings/{id}` and `GET /api/classes/{id}`.

Follows `ux/e2e/tests/proposals/mapping-propose-change.spec.ts` and `mapping-rule-review.spec.ts`: fixtures from `../../fixtures/app-test` and `../../fixtures/test-helpers`, `apiRequest` from `../../fixtures/api-client`, Heimdall `EntityPicker` driven through its combobox's `aria-controls` (`pickerOptions()` in `mapping-propose-change.spec.ts`).

## Scope

- **Entities involved**: Taxonomy (two), ConceptScheme (two), Class (four: three source, one of them the parent of the deleted class, and one target), Mapping, MappingRule (`element`), ChangeProposal / ProposedOperation (`mapping_in_use`, `MappingUse.fixed_by_seq`, `SuggestedFix`)
- **Pages involved**: `/app/proposals/$proposalId` only
- **External dependencies** (isolated test backend):
  - Seed: `POST /api/taxonomies`, `POST /api/taxonomies/{id}/schemes`, `POST /api/schemes/{id}/classes` (factories), `POST /api/proposals`, `POST /api/proposals/{id}/apply`
  - Page reads: `GET /api/proposals/{id}` (operations carry `mapping_in_use`), `GET /api/mappings/{id}`, `GET /api/mappings/{id}/choices` (Edit rule drawer, and retarget names)
  - Page writes (UI): `POST /api/proposals/{id}/amend` (Remove rule; the drawer's submit in target mode), `POST /api/proposals/{id}/apply` (Accept selected)
  - Verification and cleanup: `GET /api/proposals/{id}`, `GET /api/mappings/{id}`, `GET /api/classes/{id}` (404 once deleted, read with `page.request.get` since `apiRequest` throws on a non-2xx), `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal)
- **DB state**: `fixtures/app-test` runs `clearTestData` before each test. Proposals have no delete route and `clearTestData` does not drain mappings (see Cleanup). With no approval policy on the new taxonomy, nothing auto-applies (and the approval policy never auto-applies a `mapping_in_use` operation).

## Shared Test Data

A local helper in the spec, `seedBlockedDelete(page, deleteSeq)`, run at the start of each test. Titles are prefixed `E2E Blocked`.

| Ref               | How                                                                                                     | Notes                                                                                                           |
| ----------------- | ------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `sourceTaxonomy`  | `createTaxonomy(page, { title: "E2E Blocked Source" })`                                                 | both proposals are on it                                                                                        |
| `sourceScheme`    | `createConceptScheme(page, sourceTaxonomy.id, { title: "E2E Blocked Source Layer" })`                   |                                                                                                                 |
| `parentClass`     | `createClass(page, sourceScheme.id, { title: "E2E Blocked Analyst" })`                                  | Persona's parent: the server's `parent` retarget candidate; Test Case 3 points the rule at it                   |
| `sourceClass`     | `createClass(page, sourceScheme.id, { title: "E2E Blocked Persona", parent_class_id: parentClass.id })` | the rule's `source_class`; the class the proposal deletes                                                       |
| `otherSource`     | `createClass(page, sourceScheme.id, { title: "E2E Blocked Auditor" })`                                  | Test Case 2 points the rule at it (not a suggested candidate, so the edit is not the retarget by another route) |
| `targetTaxonomy`  | `createTaxonomy(page, { title: "E2E Blocked Target" })`                                                 | the mapping's `target_taxonomy_id`                                                                              |
| `targetScheme`    | `createConceptScheme(page, targetTaxonomy.id, { title: "E2E Blocked Target Layer" })`                   |                                                                                                                 |
| `targetClass`     | `createClass(page, targetScheme.id, { title: "E2E Blocked Person" })`                                   | the rule's `target_class`                                                                                       |
| `seedProposal`    | `POST /api/proposals` (body below), then `POST /api/proposals/{id}/apply`                               | `{ operation_ids: [mappingOp.id, ruleOp.id] }`, one call                                                        |
| `blockedProposal` | `POST /api/proposals` (body below)                                                                      | one class delete at `deleteSeq`                                                                                 |

Seed body (ids from the factories, never typed in), the shape of `mapping-propose-change.md`:

```
{ taxonomy_id: sourceTaxonomy.id, title: "E2E blocked seed", source: "user",
  operations: [
    { seq: 1, op: "create", kind: "mapping", ref: "e2e_map",
      fields: { identifier: "e2e_blocked_mapping", title: "E2E Persona as Person",
                target_taxonomy_id: targetTaxonomy.id } },
    { seq: 2, op: "create", kind: "mapping_rule",
      fields: { mapping_id: "$e2e_map", kind: "element",
                params: { source_class: sourceClass.id, target_class: targetClass.id } } } ] }
```

After the apply, read the seed back (as `mapping-propose-change.spec.ts` does): both operations `applied`, `status` `done`, `mappingId = mappingOp.result_entity_id`, `ruleId = ruleOp.result_entity_id`; `GET /api/mappings/${mappingId}` has one rule `ruleId` with the seeded params.

Blocked proposal body:

```
{ taxonomy_id: sourceTaxonomy.id, title: "E2E drop persona", source: "user",
  operations: [ { seq: deleteSeq, op: "delete", kind: "class", target_id: sourceClass.id } ] }
```

Guard the block through the API before any UI step (so a later failure is not blamed on the UI): `GET /api/proposals/${blockedProposalId}` has one operation (`deleteOpId`), `seq` `deleteSeq`, `status` `pending`, and `mapping_in_use.uses` of length 1 with `rule_id` `ruleId`, `role` `source_class`, `owner_taxonomy_id` `sourceTaxonomy.id`, no `fixed_by_seq`, and `suggested_fixes` holding one fix with `kind` `delete_rule`, `in_this_proposal` true and `operation.seq` equal to the expected fix seq (below), and one fix with `kind` `retarget_rule`, `in_this_proposal` true, `basis` `parent`, `replacement_id` `parentClass.id` and the same `operation.seq`. Keep `retargetCount` = the number of `suggested_fixes` with `kind` `retarget_rule` and `in_this_proposal` true (expected 1: the parent; the class has no successor and no same-named sibling).

The tests use different `deleteSeq` values so both seq paths the server takes are covered:

- **Test Case 1**: `deleteSeq` 0. No seq is free ahead of 0, so the fix takes the next free one: **fix seq 1**, after the delete. This is the path the #1865 server change makes work (the delete still runs after its fix).
- **Test Cases 2 and 3**: `deleteSeq` 1. Seq 0 is free ahead of it: **fix seq 0**.

The helper returns `{ sourceTaxonomy, sourceClass, parentClass, otherSource, targetClass, mappingId, ruleId, blockedProposalId, deleteOpId, fixSeq, retargetCount }`, and records `seedProposalId` and `blockedProposalId` in the describe-scoped cleanup variables as soon as each exists.

## Driving Heimdall controls (no unregistered testids)

- **Entity picker** (`rule-editor-<key>-input` wraps the `EntityPicker`): type into `getByRole("combobox")` inside it; reach the portaled options through the combobox's `aria-controls` id (`pickerOptions()`); click the option whose text is the seeded title. Never press Escape in a picker (it closes the whole drawer).
- **Drawer**: Heimdall's `Drawer` unmounts when closed, so "closed" is `propose-mapping-change` with count 0. Open, it is `role="dialog"` named by its title.
- **Bulk accept**: `review-bulk-select` (Select ▾) opens `review-bulk-select-menu`; `review-bulk-select-ready` ("All ready · N") checks the rows; `proposal-selection-bar` shows; `proposal-selection-accept` (Accept selected) applies them in one call.

## Test Cases

### Test Case 1: Remove rule, then apply the delete with its fix

One `test(...)` with `test.step` blocks.

- **Preconditions**: `seedBlockedDelete(page, 0)` (fix seq 1). Navigate to `/app/proposals/${blockedProposalId}`; wait for `proposal-page` and `review-row-${deleteOpId}`.

#### Step A: The delete reads as blocked, with its rule and fixes

1. `review-row-${deleteOpId}` contains `operation-mapping-in-use-${deleteOpId}` with text `1 mapping rule use it`.
2. Click `review-row-${deleteOpId}`; assert it has `aria-selected="true"`.
3. Inside `review-inspector`: `review-mapping-in-use-callout` is visible and contains `applying it fails until they are fixed`.
4. `review-blocked-fixes` is visible and holds exactly one rule: `review-blocked-fix-0` is visible and `review-blocked-fix-1` has count 0. `review-blocked-fix-0` contains `element rule #1 of mapping e2e_blocked_mapping (source_class)` (app-generated from the seeded identifier and the rule's role, not mutable data).
5. Its actions: `review-blocked-fix-0-remove` is enabled with text `Remove rule`; `review-blocked-fix-0-edit` is enabled with text `Edit rule`. The retarget buttons number `retargetCount` (1): `review-blocked-fix-0-retarget-0` is visible and `review-blocked-fix-0-retarget-1` has count 0. `review-blocked-fix-0-fixed`, `-elsewhere` and `-closed` have count 0. `review-blocked-fixes-error` has count 0.

#### Step B: Remove rule adds the delete_rule fix at the server's seq

1. Click `review-blocked-fix-0-remove`.
2. Wait for `review-blocked-fix-0-fixed`; it has text `Fixed by operation #1, which applies first.` `review-blocked-fix-0-remove` and `review-blocked-fix-0-edit` now have count 0. `review-blocked-fixes-error` has count 0.
3. `review-mapping-in-use-callout` now contains `this proposal fixes each of them first`.
4. Verify through the API: `GET /api/proposals/${blockedProposalId}` has two operations, both `pending`, status `open`. By seq: seq 0 is `deleteOpId` (unchanged); seq 1 (`fixOpId`) has `op` `delete`, `kind` `mapping_rule`, `target_id` `ruleId`. The delete's `mapping_in_use.uses[0].fixed_by_seq` is 1.
5. The page lists the fix: `review-row-${fixOpId}` is visible. The stored rule is untouched: `GET /api/mappings/${mappingId}` still lists `ruleId` (an amend, not an edit).

#### Step C: Apply both; the delete runs after its fix

1. Click `review-bulk-select`; in `review-bulk-select-menu`, `review-bulk-select-ready` has text `All ready · 2` (the blocked delete is ready, not left out). Click it.
2. `proposal-selection-bar` is visible; `proposal-selection-count` has text `2 selected`. Click `proposal-selection-accept`.
3. `expect.poll` on `GET /api/proposals/${blockedProposalId}` until both operations are `applied`. Then: no operation is `failed`, the proposal `status` is `done`, and the seqs are still `[0, 1]` for `[deleteOpId, fixOpId]` (no seq moved).
4. `proposal-tally` has text `All 2 decided`; `proposal-decided-counts` has text `2 applied · 0 rejected`.
5. The delete and the rule fix both landed: `GET /api/mappings/${mappingId}` has `rules` of length 0; a `page.request.get` of `/api/classes/${sourceClass.id}` on the test backend (:8888) has status 404.

- **Expected Result**: the review shows the block and the rule's fixes; Remove rule amends the proposal with a `mapping_rule` delete at seq 1 and the rule then reads as fixed by #1; accepting both applies the class delete even though its fix has the later seq.
- **Selectors Used**: `proposal-page`, `review-row-*`, `operation-mapping-in-use-*`, `review-inspector`, `review-mapping-in-use-callout`, `review-blocked-fixes`, `review-blocked-fixes-error`, `review-blocked-fix-*` (`-0`, `-1`, `-0-remove`, `-0-edit`, `-0-retarget-<n>`, `-0-fixed`, `-0-elsewhere`, `-0-closed`), `review-bulk-select`, `review-bulk-select-menu`, `review-bulk-select-ready`, `proposal-selection-bar`, `proposal-selection-count`, `proposal-selection-accept`, `proposal-tally`, `proposal-decided-counts`
- **Invariants Verified**: a change mapping rules name fails alone until each rule is fixed; a fix goes into the same proposal at the seq the server gives (one per rule); a use is fixed when another pending operation stops the rule naming the entity; applied together, the blocked change runs after its staged fixes and no seq moves; the stored mapping changes only on apply.

### Test Case 2: Edit rule opens the drawer on this proposal and adds the update at the fix seq

One `test(...)` with `test.step` blocks.

- **Preconditions**: `seedBlockedDelete(page, 1)` (fix seq 0). Navigate to `/app/proposals/${blockedProposalId}`; wait for `proposal-page`; click `review-row-${deleteOpId}` and assert `aria-selected="true"`; wait for `review-blocked-fix-0-edit` to be enabled.

#### Step A: The drawer opens in target mode, prefilled with the rule

1. Click `review-blocked-fix-0-edit`.
2. `propose-mapping-change` is visible, `role="dialog"`, accessible name matching `/^Propose a change to element rule #1/`.
3. `propose-mapping-change-target` is visible and has text `Adds to this proposal as operation #0, ahead of the change it unblocks.`
4. Target mode offers no proposal choice: `propose-mapping-change-proposal` and `propose-mapping-change-title` have count 0. `propose-mapping-change-submit` has text `Add to the proposal`.
5. `propose-mapping-change-before-source-chip` has text `E2E Blocked Persona`; `propose-mapping-change-before-target-chip` has text `E2E Blocked Person`.
6. `rule-editor` has `data-kind="element"`. Wait for `rule-editor-source_class-remove` to be enabled (pickers wait for `/choices`). `rule-editor-source_class-picked` has `data-entity-id` `sourceClass.id`; `rule-editor-target_class-picked` has `data-entity-id` `targetClass.id`.

#### Step B: Point the rule at another source class and submit

1. Click `rule-editor-source_class-remove`; `rule-editor-source_class-picked` has count 0 and `rule-editor-source_class-input` is visible.
2. Fill the combobox in `rule-editor-source_class-input` with `Auditor`; click the option with text `E2E Blocked Auditor` (via `pickerOptions()`).
3. `rule-editor-source_class-picked` has `data-entity-id` `otherSource.id`; `propose-mapping-change-after-source-chip` has text `E2E Blocked Auditor`, `propose-mapping-change-after-target-chip` has text `E2E Blocked Person`.
4. Fill `propose-mapping-change-rationale` with `E2E: auditors replace personas`.
5. Click `propose-mapping-change-submit`.
6. The drawer closes on success in target mode: `propose-mapping-change` has count 0 (no `propose-mapping-change-done` callout in this mode).

#### Step C: The rule reads as fixed; the update is at seq 0

1. `review-blocked-fix-0-fixed` has text `Fixed by operation #0, which applies first.`; `review-blocked-fix-0-edit` has count 0; `review-mapping-in-use-callout` contains `this proposal fixes each of them first`. `review-blocked-fixes-error` has count 0.
2. Verify through the API: `GET /api/proposals/${blockedProposalId}` has two operations, both `pending`, status `open`. Seq 1 is `deleteOpId` (unchanged). Seq 0 (`editOpId`) has `op` `update`, `kind` `mapping_rule`, `target_id` `ruleId`, `rationale` `E2E: auditors replace personas`, and `fields` equal (`toEqual`) to `{ params: { source_class: otherSource.id, target_class: targetClass.id } }`. The delete's `mapping_in_use.uses[0].fixed_by_seq` is 0.
3. `review-row-${editOpId}` is visible. The stored rule is unchanged: `GET /api/mappings/${mappingId}` rule `ruleId` still has `params.source_class` `sourceClass.id`.

#### Step D: Apply both; the rule now names the other class

1. `review-bulk-select` then `review-bulk-select-ready` (text `All ready · 2`); `proposal-selection-count` has text `2 selected`; click `proposal-selection-accept`.
2. `expect.poll` on `GET /api/proposals/${blockedProposalId}` until both operations are `applied`; the proposal `status` is `done`.
3. `proposal-tally` has text `All 2 decided`.
4. `GET /api/mappings/${mappingId}` has one rule `ruleId` with `params` `{ source_class: otherSource.id, target_class: targetClass.id }`; the class read (`page.request.get`, as in TC1) has status 404.

- **Expected Result**: Edit rule opens the rule editor on this proposal at the fix seq, with no proposal picker; it sends exactly the edited params as a `mapping_rule` update at seq 0, closes, and the rule reads as fixed by #0; accepting both updates the rule and deletes the class.
- **Selectors Used**: `proposal-page`, `review-row-*`, `review-inspector`, `review-mapping-in-use-callout`, `review-blocked-fixes-error`, `review-blocked-fix-*` (`-0-edit`, `-0-fixed`), `propose-mapping-change`, `propose-mapping-change-*` (`-target`, `-proposal`, `-title`, `-submit`, `-before-source-chip`, `-before-target-chip`, `-after-source-chip`, `-after-target-chip`, `-rationale`, `-done`), `rule-editor`, `rule-editor-*` (`-source_class-remove`, `-source_class-picked`, `-source_class-input`, `-target_class-picked`), `review-bulk-select`, `review-bulk-select-ready`, `proposal-selection-count`, `proposal-selection-accept`, `proposal-tally`
- **Invariants Verified**: an operation targets an existing rule by id (`target_id`); the editor sends only non-empty params; a fix goes into the proposal under review at the server's seq (not a new proposal); a rule update that stops naming the class fixes the use; the stored mapping changes only on apply.

### Test Case 3: Point at the parent class retargets the rule at the fix seq

One `test(...)` with `test.step` blocks.

- **Preconditions**: `seedBlockedDelete(page, 1)` (fix seq 0). Navigate to `/app/proposals/${blockedProposalId}`; wait for `proposal-page`; click `review-row-${deleteOpId}` and assert `aria-selected="true"`.

#### Step A: The parent is offered, with why, and nothing is picked

1. `review-blocked-fix-0-retarget-0` is enabled and has text `Point at E2E Blocked Analyst` (the name comes from the mapping's `/choices`; the assertion waits for it). `review-blocked-fix-0-retarget-0-why` has text starting `The parent class`. `review-blocked-fix-0-retarget-1` has count 0.
2. No option is pre-selected: `review-blocked-fix-0-fixed` has count 0, `-remove` and `-edit` are enabled, and `GET /api/proposals/${blockedProposalId}` still has one operation.

#### Step B: Clicking it adds the retarget at seq 0

1. Click `review-blocked-fix-0-retarget-0`.
2. `review-blocked-fix-0-fixed` has text `Fixed by operation #0, which applies first.`; `-retarget-0` has count 0; `review-blocked-fixes-error` has count 0; `review-mapping-in-use-callout` contains `this proposal fixes each of them first`.
3. Verify through the API: two operations, both `pending`, status `open`. Seq 1 is `deleteOpId`. Seq 0 (`retargetOpId`) has `op` `update`, `kind` `mapping_rule`, `target_id` `ruleId`, and `fields.params.source_class` `parentClass.id`. The delete's `mapping_in_use.uses[0].fixed_by_seq` is 0.
4. `review-row-${retargetOpId}` is visible. The stored rule still has `params.source_class` `sourceClass.id`.

#### Step C: Apply both; the rule names the parent, Persona is gone

1. `review-bulk-select`, `review-bulk-select-ready` (`All ready · 2`), `proposal-selection-count` (`2 selected`), `proposal-selection-accept`.
2. `expect.poll` until both operations are `applied`; the proposal `status` is `done`; `proposal-tally` has text `All 2 decided`.
3. `GET /api/mappings/${mappingId}` has one rule `ruleId` with `params` `{ source_class: parentClass.id, target_class: targetClass.id }`; the class read has status 404.

- **Expected Result**: the server's parent candidate shows as Point at <parent> with its basis, none is chosen for the reviewer; clicking it amends the proposal with a `mapping_rule` update at seq 0 naming the parent; accepting both moves the rule to the parent and deletes the class.
- **Selectors Used**: `proposal-page`, `review-row-*`, `review-inspector`, `review-mapping-in-use-callout`, `review-blocked-fixes-error`, `review-blocked-fix-*` (`-0-retarget-0`, `-0-retarget-0-why`, `-0-retarget-1`, `-0-fixed`, `-0-remove`, `-0-edit`), `review-bulk-select`, `review-bulk-select-menu`, `review-bulk-select-ready`, `proposal-selection-bar`, `proposal-selection-count`, `proposal-selection-accept`, `proposal-tally`
- **Invariants Verified**: each replacement candidate is its own fix and none is picked for the reviewer; a deleted class's parent is a candidate; the retarget goes in this proposal at the server's seq; the stored mapping changes only on apply.

## Coverage Analysis

### CRUD Coverage

- **Create**: the blocked proposal (API seed, not under test). The fix operations are created by the UI through `amend`: a `mapping_rule` delete (TC1) and a `mapping_rule` update (TC2).
- **Read**: the delete's in-use chip, callout and blocked-fix list (TC1 A), the fixed state (TC1 B, TC2 C, TC3 B), the retarget candidate and its basis (TC3 A), the rule in the drawer's Now line and editor (TC2 A).
- **Update**: the rule's params, proposed in the drawer and applied (TC2 B, D), and retargeted to the parent by its suggested fix (TC3 B, C).
- **Delete**: the rule (proposed by Remove rule, applied, TC1 C) and the class (applied after its fix, TC1 C, TC2 D and TC3 C).
- **Retarget (`-retarget-<n>`, `-retarget-<n>-why`)**: the `parent` basis end to end (TC3). The `successor` and `same_name` bases and the effect text are covered by Vitest (`ux/src/components/proposals/review/__tests__/BlockedChangeFixes.test.tsx`).

### Edge Cases

- **Fix seq after the change** (no seq free ahead): TC1 (delete seq 0, fix seq 1); the server applies the delete after it.
- **Fix seq ahead of the change**: TC2 and TC3 (delete seq 1, fix seq 0).
- **A mapping-blocked delete is still "ready" for bulk accept** (`mapping_in_use` is not a relationship block, `isBlocked` is false): `All ready · 2` in every test.
- **Seqs never move on apply**: TC1 C.3.
- **Refused amend** (`review-blocked-fixes-error`): asserted absent; a refusal (for example a second operation on the same rule) is covered by Vitest, not E2E.
- **A rule of another taxonomy** (`-elsewhere`) and **a closed proposal** (`-closed`): asserted absent here; covered by Vitest.
- Concurrency (version mismatch): the apply sends `amended_at` for the rows the page shows; both rows are fresh after the refetch, so it passes. Not separately tested.
- Cascade deletes: the class delete is applied; the mapping keeps no rule naming it (TC1) or a rule naming the other class (TC2).
- Orphaned relationships / reference integrity: the point of the feature; without the fix the apply fails with `mapping_in_use` (covered by the backend test `test_the_change_alone_is_still_refused_when_its_fix_is_not_chosen`).

### Cleanup (afterEach)

`clearTestData` does not drain mappings, and a class named by a rule cannot be deleted while the rule exists. Describe-scoped variables `blockedProposalId` and `seedProposalId`, each reset to `null` before its call:

1. If `blockedProposalId` is set: `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal). When the test applied it (done), this restores the class and the rule (TC1) or the rule's old params and the class (TC2); when it stopped early (open), it is withdrawn.
2. If `seedProposalId` is set: `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal) (removes the mapping and its rule). Runs after step 1 so the rule exists again and nothing open targets it.
3. `await clearTestData(page)`.

### Anti-Pattern Validations

- ✓ No fixed timeouts without conditions: waits are on testids, text, `aria-selected`, enabled pickers, drawer count 0, and `expect.poll` on the API.
- ✓ No hardcoded UUIDs: ids come from factories, `result_entity_id` and `GET /api/proposals/{id}` (`deleteOpId`, `fixOpId`, `editOpId`).
- ✓ No invented selectors (see Selector Check). Picker options are reached by role through `aria-controls`, as existing specs do.
- ✓ No vacuous assertions: every assertion reads text, an attribute, a count, an HTTP status or an API field, and each zero-count check sits beside a positive one.
- ✓ No text-based selectors for mutable content: elements are found by testid. Text is asserted, and the picker option chosen by text, only for seeded titles (`E2E Blocked Auditor`, `Point at E2E Blocked Analyst`) or fixed app strings (`Remove rule`, `Edit rule`, `Fixed by operation #N, which applies first.`, `Add to the proposal`, `All ready · 2`, `2 selected`, `All 2 decided`).

### Selector Check (against `ux/selector-registry.yaml`)

Registered: `proposal-page`, `review-row-*`, `operation-mapping-in-use-*`, `review-inspector`, `review-mapping-in-use-callout`, `review-blocked-fixes`, `review-blocked-fixes-error`, `review-blocked-fix-*` (description names fixed, elsewhere, closed, remove, edit, retarget-N and -why), `review-bulk-select`, `review-bulk-select-menu`, `review-bulk-select-ready`, `proposal-selection-bar`, `proposal-selection-count`, `proposal-selection-accept`, `proposal-tally`, `proposal-decided-counts`, `propose-mapping-change`, `propose-mapping-change-*` (description names target, proposal, title, submit, rationale, done, before, after; the `-source-chip` / `-target-chip` suffixes come from `RuleLine.tsx` under this wildcard), `rule-editor`, `rule-editor-*`.

## Open Questions

No selector the steps need is missing. For the caller and the generator:

1. **Seq 0 over the REST create.** TC1 seeds the delete at `seq` 0 (as the backend test `test_a_suggested_fix_with_no_seq_free_ahead_unblocks_the_change` does in the domain). The REST schema has no lower bound on `seq`, but no REST test creates seq 0. The seed guard asserts the stored seq and the suggested fix's `operation.seq` (1), so if the route renumbers, the test fails at the guard, not in the UI.
2. **Revert of a done proposal that deleted a class and a rule.** Cleanup step 1 assumes reverting the applied blocked proposal restores the class and the rule (or the rule's params). If it is refused (409), the seed revert in step 2 cannot remove the mapping cleanly either; the generator should confirm on the first run and, if needed, report it rather than swallow the error.
3. **Retarget (resolved).** `createClass` accepts `parent_class_id`, so Persona is seeded as a child of Analyst and TC3 covers the `parent` retarget end to end.
4. **`ux/e2e/documentation/app-context.md` and `ux/e2e/reports/` do not exist** in this worktree, so invariants come from the code, the backend tests and the sibling plans, and `selector_coverage.gaps` was not used (as with `mapping-propose-change.md`).

## Factory Usage

From `ux/e2e/fixtures/factories.ts` (re-exported by `test-helpers.ts`): `createTaxonomy` (twice), `createConceptScheme` (twice), `createClass` (four times, one with `parent_class_id`), `clearTestData` (`afterEach`). `apiRequest` from `fixtures/api-client.ts` for the seed proposal and its apply, the blocked proposal, the verification GETs and the reverts; `page.request.get` for the class 404 check. No new factory: `seedBlockedDelete` is a local helper in the spec, like `seedAppliedMapping` in `mapping-propose-change.spec.ts`.
