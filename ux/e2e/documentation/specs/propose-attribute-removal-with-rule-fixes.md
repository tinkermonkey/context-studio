# Test Plan: Propose an Attribute Removal with its Rule Fixes (issue #1949)

## Overview

A mapping rule can name an attribute in a guard (`when: {attribute, in | not_in}`, `local-server/domain/mapping/rules.py` `_guard`). Removing that attribute, or one of the allowed values the guard tests, would break the rule. Since #1949 the class drawer's view mode lists the class's attributes (`class-attributes`, `AttributeRemovals.tsx`), each with Remove (`attribute-remove-<id>`) and, when the attribute allows two or more values, a × per value (`attribute-value-remove-<id>-<index>`).
The decision is made from the drawer's `GET /api/mappings/uses` lookup (the class id and every attribute id): when a use names the attribute, the removal opens the Propose delete drawer (`propose-delete`, `ProposeDeleteDrawer.tsx`, as in #1870) on the removal, seq 1 being `{op: "update", kind: "attribute", fields: {allowed_values: <the rest>}}` for a value or `{op: "delete", kind: "attribute"}` for the attribute; otherwise a Heimdall `ConfirmDialog` (role `dialog`, titled `Remove attribute` or `Remove allowed value`, confirm button `Remove`), then `DELETE` or `PUT /api/attribute-definitions/{id}` directly. The server only counts a value removal as breaking a rule when a guard tests that value, so removing an untested value opens the drawer with no rule listed and the summary `No mapping rule tests what it removes: the proposal arrives unblocked.`

No LLM call is made. The seed follows `propose-delete-with-rule-fixes.md`: taxonomies, schemes and classes through the factories, attributes through `POST /api/classes/{class_id}/attribute-definitions`, and a mapping with one guarded element rule through an applied `source: "user"` proposal. Every drawer action hits the real isolated backend (:8888); results are verified through `GET /api/proposals/{id}`, `GET /api/mappings/{id}` and `GET /api/attribute-definitions/{id}`.

Follows `ux/e2e/tests/proposals/propose-delete-with-rule-fixes.spec.ts` (fixtures from `../../fixtures/app-test` and `../../fixtures/test-helpers`, `apiRequest` from `../../fixtures/api-client`, `page.request.get` on `http://localhost:8888` for status checks, local `readProposal` / `bySeq` helpers). Suggested file: `ux/e2e/tests/proposals/propose-attribute-removal-with-rule-fixes.spec.ts`.

## Scope

- **Entities involved**: Taxonomy (two), ConceptScheme (two), Class (source and target), AttributeDefinition (two on the source class: one a rule's guard names, one no rule names), Mapping, MappingRule (`element` with a `when` guard), ChangeProposal / ProposedOperation (`mapping_in_use`, `MappingUse.fixed_by_seq`, `SuggestedFix`)
- **Pages involved**: `/app/schema/classes` (class drawer view mode with its Attributes section, Propose delete drawer, attribute confirm dialog)
- **External dependencies** (isolated test backend):
  - Seed: `POST /api/taxonomies`, `POST /api/taxonomies/{id}/schemes`, `POST /api/schemes/{id}/classes` (factories), `POST /api/classes/{class_id}/attribute-definitions`, `POST /api/proposals`, `POST /api/proposals/{id}/apply`
  - Page reads: `GET /api/classes` (table), `GET /api/classes/{id}/attribute-definitions` (drawer), `GET /api/mappings/uses?entity_id=...` (drawer; asked again with the attribute ids once they load), `POST /api/proposals?dry_run=true` (drawer preview, reruns on a held fix)
  - Page writes (UI): `POST /api/proposals` (Propose removal, Test Case 1), `DELETE /api/attribute-definitions/{id}` (confirm, Test Case 3)
  - Verification and cleanup: `GET /api/proposals/{id}`, `GET /api/mappings/{id}`, `GET /api/attribute-definitions/{id}` (status via `page.request.get`; `apiRequest` throws on non-2xx), `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal)
- **DB state**: `fixtures/app-test` runs `clearTestData` before each test. No approval policy on the new taxonomy, so the created proposal stays open with its operations pending.

## Shared Test Data

A local helper `seedGuardedAttribute(page)` run at the start of every test case. Titles prefixed `E2E Attribute Removal`.

| Ref              | How                                                                                                                                                                                                                        | Notes                              |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------- |
| `sourceTaxonomy` | `createTaxonomy(page, { title: "E2E Attribute Removal Source" })`                                                                                                                                                          | the proposal's taxonomy            |
| `sourceScheme`   | `createConceptScheme(page, sourceTaxonomy.id, { title: "E2E Attribute Removal Layer" })`                                                                                                                                   |                                    |
| `sourceClass`    | `createClass(page, sourceScheme.id, { title: "E2E Attribute Removal Ticket" })`                                                                                                                                            | the class whose drawer is opened   |
| `statusAttr`     | `apiRequest` POST to `/api/classes/<sourceClass.id>/attribute-definitions`, body `{ identifier: "e2e_status", title: "E2E Status", datatype: "string", is_required: false, allowed_values: ["open", "done", "archived"] }` | the attribute the guard names      |
| `noteAttr`       | same route, body `{ identifier: "e2e_note", title: "E2E Note", datatype: "string", is_required: false }`                                                                                                                   | no rule names it (Test Case 3)     |
| `targetTaxonomy` | `createTaxonomy(page, { title: "E2E Attribute Removal Target" })`                                                                                                                                                          | the mapping's `target_taxonomy_id` |
| `targetScheme`   | `createConceptScheme(page, targetTaxonomy.id, { title: "E2E Attribute Removal Target Layer" })`                                                                                                                            |                                    |
| `targetClass`    | `createClass(page, targetScheme.id, { title: "E2E Attribute Removal Issue" })`                                                                                                                                             | the rule's `target_class`          |
| `seedProposal`   | `POST /api/proposals` (body below), then `POST /api/proposals/{id}/apply` with `{ operation_ids: [mappingOp.id, ruleOp.id] }`                                                                                              |                                    |

Seed body (ids from the factories and the attribute response, never typed in):

```
{ taxonomy_id: sourceTaxonomy.id, title: "E2E attribute removal seed", source: "user",
  operations: [
    { seq: 1, op: "create", kind: "mapping", ref: "e2e_map",
      fields: { identifier: "e2e_attribute_removal_mapping", title: "E2E Ticket as Issue",
                target_taxonomy_id: targetTaxonomy.id } },
    { seq: 2, op: "create", kind: "mapping_rule",
      fields: { mapping_id: "$e2e_map", kind: "element",
                params: { source_class: sourceClass.id, target_class: targetClass.id,
                          when: { attribute: statusAttr.id, in: ["done"] } } } } ] }
```

Guards through the API before any UI step: after the apply, both seed operations are `applied`; `mappingId = mappingOp.result_entity_id`, `ruleId = ruleOp.result_entity_id`; `GET /api/mappings/<mappingId>` has one rule `ruleId` whose `params.when` is `{ attribute: statusAttr.id, in: ["done"] }`; `GET /api/mappings/uses?entity_id=<statusAttr.id>` lists one use (rule `ruleId`) and `?entity_id=<noteAttr.id>` lists none. `GET /api/attribute-definitions/<statusAttr.id>` has `allowed_values` `["open", "done", "archived"]` (the order the value indexes below rely on). Record `seedProposalId` in the describe-scoped cleanup variable as soon as it exists.

Returns `{ sourceTaxonomy, sourceClass, statusAttr, noteAttr, mappingId, ruleId }`.

### Opening the class drawer's Attributes (shared helper `openClassAttributes(page, cls, attributeIds)`)

1. Register a `page.waitForResponse` for a response whose URL contains `/api/mappings/uses` and every id in `attributeIds`, and is ok, **before** step 2. The drawer first asks with the class id alone and asks again once the attributes load (a new query key, so `uses` is undefined in between and Remove only toasts "Still checking which mapping rules name this attribute. Try Remove again in a moment."); the decision must be made on the second answer.
2. `page.goto("/app/schema/classes")`; wait for `classes-page`.
3. In `selectable-table`, find the row by role whose name matches the class id's first 8 characters and click its title cell (the seeded title, exact), as `openClassDelete` does in the #1870 spec.
4. `class-inspector` is visible; await the response from step 1.
5. `class-attributes` (inside `class-inspector`) is visible; `attribute-row-<statusAttr.id>` and `attribute-row-<noteAttr.id>` are visible; `attribute-row-<statusAttr.id>` contains `e2e_status`.

## Test Cases

### Test Case 1: Removing the value the guard tests proposes it with the rule fix; nothing is applied

- **Preconditions**: `seedGuardedAttribute(page)`; `openClassAttributes(page, sourceClass, [statusAttr.id, noteAttr.id])`.
- **Steps**:
  1. `attribute-value-<statusAttr.id>-1` contains `done`. Click `attribute-value-remove-<statusAttr.id>-1` (aria-label `Remove allowed value done of e2e_status`).
  2. `propose-delete` is visible with role `dialog` and accessible name `Propose removing done from e2e_status`. No dialog named `Remove allowed value` is present (count 0).
  3. `propose-delete-callout` contains `removing its allowed value done directly could break the ones that test it`.
  4. Wait for `propose-delete-loading` to have count 0; `propose-delete-preview-error` has count 0.
  5. `review-blocked-fixes` (inside `propose-delete`) is visible and holds one rule: `review-blocked-fix-0` visible, `review-blocked-fix-1` count 0. `review-blocked-fix-0` contains `element rule #1 of mapping e2e_attribute_removal_mapping (when.attribute)`.
  6. Fixes offered, none chosen: `review-blocked-fix-0-remove` enabled with text `Remove rule`; `review-blocked-fix-0-edit` enabled with text `Edit rule`; `review-blocked-fix-0-fixed` and `-0-undo` count 0. (No Narrow the guard fix: the guard tests only `done`, so narrowing would leave it matching nothing and the server offers none.)
  7. `propose-delete-summary` has text `1 rule still to fix, here or in review.`; `propose-delete-title` has value `Remove allowed value done of attribute e2e_status`; `propose-delete-submit` is enabled with text `Propose removal`.
  8. Click `review-blocked-fix-0-remove`; `review-blocked-fix-0-fixed` has text `Fixed by a change this proposal will make first.`; `propose-delete-summary` has text `Every rule here is fixed: the proposal arrives unblocked.`
  9. Fill `propose-delete-rationale` with `E2E: done is folded into archived`; click `propose-delete-submit`.
  10. `propose-delete-done` is visible and contains `with 1 rule fix applied ahead of the removal`; `propose-delete-form` has count 0. `propose-delete-proposal-link` has text `Remove allowed value done of attribute e2e_status` and an `href` matching `/^\/app\/proposals\/[^/?]+$/`. Parse `createdProposalId` from the href and record it in the cleanup variable immediately.
  11. Verify through the API: `GET /api/proposals/<createdProposalId>` has `taxonomy_id` `sourceTaxonomy.id`, `status` `open`, and exactly two operations, both `pending`. The op at seq 1 (`removalOp`) has `op` `update`, `kind` `attribute`, `target_id` `statusAttr.id`, `fields.allowed_values` `["open", "archived"]`, `rationale` `E2E: done is folded into archived`, and `mapping_in_use.uses` of length 1 whose `rule_id` is `ruleId` and whose `fixed_by_seq` is set. The other op (`fixOp`) has `op` `delete`, `kind` `mapping_rule`, `target_id` `ruleId`, and `seq` equal to that `fixed_by_seq` (expected 0, the free seq ahead of the removal, as in #1870).
  12. Nothing was applied: `GET /api/attribute-definitions/<statusAttr.id>` still has `allowed_values` `["open", "done", "archived"]`; `GET /api/mappings/<mappingId>` still lists `ruleId`.
- **Expected Result**: removing a value a guard tests never goes straight to the attribute; the drawer lists the rule with Remove rule and Edit rule, holds the chosen fix, and Propose removal creates one open proposal with the attribute update at seq 1 and the rule delete at its suggested seq; the stored attribute and rule are unchanged.
- **Selectors Used**: `classes-page`, `selectable-table`, `class-inspector`, `class-attributes`, `attribute-row-*`, `attribute-value-*`, `attribute-value-remove-*`, `propose-delete`, `propose-delete-callout`, `propose-delete-loading`, `propose-delete-preview-error`, `propose-delete-title`, `propose-delete-rationale`, `propose-delete-summary`, `propose-delete-submit`, `propose-delete-form`, `propose-delete-done`, `propose-delete-proposal-link`, `review-blocked-fixes`, `review-blocked-fix-*` (`-0`, `-1`, `-0-remove`, `-0-edit`, `-0-fixed`, `-0-undo`)
- **Invariants Verified**: a change that would break a mapping rule is never sent directly, it goes in as a proposal; the fixes are the server's suggestions and none is chosen for the user; a held fix keeps the seq the server suggested; stored data changes only on apply.

### Test Case 2: Removing a value no guard tests opens the drawer with no rule to fix; Cancel writes nothing

- **Preconditions**: `seedGuardedAttribute(page)`; then collect writes with `page.on("request", ...)`: every `POST` whose URL path is `/api/proposals` without a `dry_run` query parameter, and every `PUT` or `DELETE` to `/api/attribute-definitions/`; then `openClassAttributes(page, sourceClass, [statusAttr.id, noteAttr.id])`.
- **Steps**:
  1. `attribute-value-<statusAttr.id>-2` contains `archived`. Click `attribute-value-remove-<statusAttr.id>-2`.
  2. `propose-delete` is visible with accessible name `Propose removing archived from e2e_status` (a rule names the attribute, so the drawer opens rather than the confirm). No dialog named `Remove allowed value` is present.
  3. Once `propose-delete-loading` is gone, `propose-delete-callout` (info) reads `Mapping rules name this attribute, but none breaks if the removal goes ahead. It goes in as a proposal, to apply in review.`
  4. Wait for `propose-delete-loading` to have count 0; `propose-delete-preview-error` has count 0.
  5. `propose-delete-summary` has text `No mapping rule tests what it removes: the proposal arrives unblocked.`; `review-blocked-fixes` has count 0 (the dry run lists no use).
  6. `propose-delete-title` has value `Remove allowed value archived of attribute e2e_status`; `propose-delete-submit` is enabled with text `Propose removal`.
  7. Click `propose-delete-cancel`; `propose-delete` has count 0; `class-attributes` is still visible and `attribute-value-<statusAttr.id>-2` still contains `archived`.
  8. Nothing was written: the collected write list is empty; `GET /api/attribute-definitions/<statusAttr.id>` still has `allowed_values` `["open", "done", "archived"]`; `GET /api/mappings/<mappingId>` still lists `ruleId`.
- **Expected Result**: when a rule names the attribute but no guard tests the value, the removal still goes through the drawer, which says the proposal arrives unblocked; cancelling writes nothing.
- **Selectors Used**: `classes-page`, `selectable-table`, `class-inspector`, `class-attributes`, `attribute-row-*`, `attribute-value-*`, `attribute-value-remove-*`, `propose-delete`, `propose-delete-callout`, `propose-delete-loading`, `propose-delete-preview-error`, `propose-delete-summary`, `propose-delete-title`, `propose-delete-submit`, `propose-delete-cancel`, `review-blocked-fixes`
- **Invariants Verified**: the server counts a value removal as breaking a rule only when a guard tests the value; the drawer's dry run writes nothing.

### Test Case 3: An attribute no rule names is removed directly after a confirm

- **Preconditions**: `seedGuardedAttribute(page)` (the rule names the class and `statusAttr`, not `noteAttr`); `openClassAttributes(page, sourceClass, [statusAttr.id, noteAttr.id])`.
- **Steps**:
  1. `attribute-row-<noteAttr.id>` contains `e2e_note`. It has no allowed values, so `attribute-value-remove-<noteAttr.id>-0` has count 0.
  2. Register a `page.waitForResponse` for a `DELETE` whose URL contains `/api/attribute-definitions/<noteAttr.id>`. Click `attribute-remove-<noteAttr.id>` (aria-label `Remove attribute e2e_note`).
  3. `page.getByRole("dialog", { name: "Remove attribute" })` is visible and contains `Remove the attribute e2e_note? This cannot be undone.`; `propose-delete` has count 0.
  4. Click the dialog's `getByRole("button", { name: "Remove", exact: true })`; await the DELETE response from step 2 (status 204).
  5. The dialog has count 0; `attribute-row-<noteAttr.id>` has count 0; `attribute-row-<statusAttr.id>` is still visible.
  6. Verify through the API: `page.request.get` of `/api/attribute-definitions/<noteAttr.id>` has status 404; `GET /api/attribute-definitions/<statusAttr.id>` still has `allowed_values` `["open", "done", "archived"]`; `GET /api/mappings/<mappingId>` still lists `ruleId`.
- **Expected Result**: an attribute no rule names keeps the plain path, a confirm then a direct delete; the Propose delete drawer never opens, even though a rule names its class.
- **Selectors Used**: `classes-page`, `selectable-table`, `class-inspector`, `class-attributes`, `attribute-row-*`, `attribute-remove-*`, `attribute-value-remove-*`, `propose-delete`; the confirm dialog by role `dialog` named `Remove attribute` and its `Remove` button (fixed app labels; see Open Questions 1)
- **Invariants Verified**: only a removal of an attribute a rule names is routed through a proposal; other removals are unchanged; the decision is per attribute, not per class.

## Coverage Analysis

### CRUD Coverage

- **Create**: the proposal holding the attribute update and the rule fix, through the drawer (TC1). Seed mapping, rule, classes and attributes through the API (not under test).
- **Read**: the Attributes section and its values (all), the rule and its fixes in the drawer (TC1), the "no rule tests it" summary (TC2), the created proposal (TC1, API).
- **Update**: the allowed-value removal, proposed as an attribute update (TC1). The direct `PUT` path (a value of an attribute no rule names) is covered by Vitest `AttributeRemovals.test.tsx`.
- **Delete**: the attribute no rule names, deleted directly after the confirm (TC3). Deleting an attribute a rule names (`{op: "delete", kind: "attribute"}`) through the drawer is covered by Vitest; the drawer path itself is exercised by TC1 and TC2.

### Edge Cases

- **Decision before the lookup answers**: guarded by awaiting the `/api/mappings/uses` response that includes every attribute id before any click. The "Still checking" toast is covered by Vitest.
- **Guard left matching nothing**: TC1 (the guard tests only `done`, so no Narrow the guard fix is offered; Remove rule is the fix).
- **Rule names the attribute but not the value**: TC2.
- **Rule names the class but not the attribute**: TC3.
- **Last allowed value**: the × is hidden when fewer than two values exist (TC3 asserts its absence for an attribute with none; the one-value case is Vitest).
- **Relationship-type edge attributes** (`property-edge-attributes` in `PropertyDrawer.tsx`): same component, out of scope here, covered by Vitest `PropertyDrawer.test.tsx`.
- Concurrency (version mismatch): not applicable; the drawer creates a new proposal.
- Cascade deletes / orphaned relationships / reference integrity: the point of the feature; TC1 shows the removal and its fix arrive together, TC3 that the unnamed attribute's delete leaves the rule intact.

### Cleanup (afterEach)

Proposals have no delete route and `clearTestData` does not drain mappings. Describe-scoped `createdProposalId` and `seedProposalId`, each reset to `null` before its call:

1. If `createdProposalId` is set: `undoProposal(page, createdProposalId)` (open: withdrawn).
2. If `seedProposalId` is set: `undoProposal(page, seedProposalId)` (its reversal removes the mapping and its rule).
3. `await clearTestData(page)` (removes taxonomies, classes and their attributes).

### Anti-Pattern Validations

- ✓ No fixed timeouts without conditions: waits are on testids, text, input values, dialog counts, and the `/api/mappings/uses` and `DELETE` responses.
- ✓ No hardcoded UUIDs: ids come from factories, the attribute create response, `result_entity_id` and the proposal link's href.
- ✓ No invented selectors (see Selector Check). The confirm dialog is reached by role `dialog` and its accessible name, its button by role and the fixed label `Remove`.
- ✓ No vacuous assertions: every assertion reads text, a value, a count, an HTTP status, a collected request list or an API field; every count-0 check sits beside a positive one.
- ✓ No text-based selectors for mutable content: elements are found by testid or role; text is asserted only for seeded identifiers and values and fixed app strings.

### Selector Check (against `ux/selector-registry.yaml`)

Registered: `classes-page`, `selectable-table`, `class-inspector`, `class-attributes`, `attribute-row-*`, `attribute-remove-*`, `attribute-value-*`, `attribute-value-remove-*`, `propose-delete`, `propose-delete-form`, `propose-delete-callout`, `propose-delete-loading`, `propose-delete-preview-error`, `propose-delete-title`, `propose-delete-rationale`, `propose-delete-summary`, `propose-delete-cancel`, `propose-delete-submit`, `propose-delete-done`, `propose-delete-proposal-link`, `review-blocked-fixes`, `review-blocked-fix-*`.

## Open Questions

None blocks the plan. For the caller and the generator:

1. **`attribute-remove-confirm` is registered but never rendered.** `AttributeRemovals.tsx` passes `data-testid="attribute-remove-confirm"` to Heimdall's `ConfirmDialog`, but `ConfirmDialog` (`node_modules/@tinkermonkey/heimdall-ui/dist/components/ConfirmDialog.js`) destructures only its named props and forwards nothing else to `Modal`, so the attribute never reaches the DOM. The plan uses the dialog's role and accessible name (`Remove attribute`, the Modal title via `aria-labelledby`) instead. Either drop the prop and the registry entry, or have Heimdall forward rest props; until then `getByTestId("attribute-remove-confirm")` finds nothing.
2. **The uses lookup is asked twice.** The first `/api/mappings/uses` request carries only the class id; the second, after the attributes load, carries them too. A wait on the class id alone (as `openClassDelete` does) can resolve on the first answer, after which Remove toasts "Still checking ...". Wait for the request naming every attribute id.
3. **Fix seq**: TC1 checks the fix's seq equals `fixed_by_seq` on the removal op and expects 0, as #1870 found for the class delete. If the server suggests another free seq for an attribute update, the equality still holds; only the literal 0 would change.
4. **`ux/e2e/documentation/app-context.md` and `ux/e2e/reports/` do not exist** in this worktree, so invariants come from the code, the server behavior and the #1870 plan, and `selector_coverage.gaps` was not used.

## Factory Usage

From `ux/e2e/fixtures/factories.ts` (re-exported by `test-helpers.ts`): `createTaxonomy`, `createConceptScheme`, `createClass`, `clearTestData` (`afterEach`). There is no attribute factory: the two attributes are created with `apiRequest` on `POST /api/classes/{class_id}/attribute-definitions` inside the local `seedGuardedAttribute` helper (fields `identifier`, `title`, `datatype`, `is_required`, `allowed_values` from `AttributeDefinitionCreateRequest`). `apiRequest` from `fixtures/api-client.ts` also serves the seed proposal and apply, the guards, the verification GETs and the reverts; `page.request.get` for the 404 check. `seedGuardedAttribute` and `openClassAttributes` are local helpers in the spec, like `seedMappedClass` and `openClassDelete` in `propose-delete-with-rule-fixes.spec.ts`.
