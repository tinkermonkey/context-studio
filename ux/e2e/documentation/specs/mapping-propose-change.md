# Test Plan: Proposing a Mapping Rule Change from the Mapping Page (issue #1874)

## Overview

A mapping changes only through proposals on its source taxonomy. Since #1874 the mapping page (`/app/schema/mappings/$id`) lets a person start that change where they read the rule: each rule row has "Propose a change" and "Propose delete", which open the `propose-mapping-change` drawer. "Propose a change" holds a rule editor (`rule-editor`, one field per param, entity pickers that offer only what the mapping's side has). The drawer starts a new proposal on the source taxonomy with a `mapping_rule` update or delete operation, or, when the person picks one, adds it to one of the people's (`source: "user"`) open proposals there, and then shows a callout linking to the proposal with the new operation selected. Class pages' "Used by mapping rules" panel links each use to its rule on the mapping page (`?rule=<ruleId>`), which highlights the rule and scrolls to it.

No LLM call is made. As in `mapping-rule-review.md`, the mapping and its element rule are seeded through the public API (`POST /api/proposals`, `source: "user"`) and applied through `POST /api/proposals/{id}/apply`. That proposal is then `done`, so the source taxonomy starts with no open proposal. Every drawer submit hits the real isolated backend (:8888) and is verified through `GET /api/proposals/{id}` and `GET /api/mappings/{id}`.

Follows the pattern of `ux/e2e/tests/proposals/mapping-rule-review.spec.ts` (fixtures from `../../fixtures/app-test` and `../../fixtures/test-helpers`, `apiRequest` from `../../fixtures/api-client`). Heimdall `EntityPicker` and `Select` are driven the way existing specs already drive them (see "Driving Heimdall controls").

## Scope

- **Entities involved**: Taxonomy (two), ConceptScheme (two), Class (three: one source, two target), Mapping, MappingRule (`element`), ChangeProposal / ProposedOperation
- **Pages involved**: `/app/schema/classes/$id` (Used by mapping rules panel), `/app/schema/mappings/$id` (with and without `?rule=`), `/app/proposals/$proposalId` (landing page of the done callout's link only)
- **External dependencies** (isolated test backend):
  - Seed: `POST /api/taxonomies`, `POST /api/taxonomies/{id}/schemes`, `POST /api/schemes/{id}/classes` (factories), `POST /api/proposals`, `POST /api/proposals/{id}/apply`
  - Page reads: `GET /api/mappings/{id}`, `GET /api/mappings/{id}/check`, `GET /api/mappings/{id}/choices` (new), `GET /api/mappings/uses`, `GET /api/proposals?taxonomy_id=&status=open`
  - Drawer writes (UI): `POST /api/proposals` (Start a new proposal), `POST /api/proposals/{id}/amend` with `add` (an open proposal)
  - Verification and cleanup: `GET /api/proposals/{id}`, `GET /api/proposals?taxonomy_id=<source>&status=open`, `GET /api/mappings/{id}`, `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal)
- **DB state**: `fixtures/app-test` runs `clearTestData` before each test. Proposals have no delete route; address them by id, or list them filtered by the test's own source taxonomy, never by global counts. Mappings have no delete route and `clearTestData` does not drain them (see Cleanup). With no approval policy on the new taxonomy, nothing auto-applies, so every operation the drawer adds stays `pending`.

## Shared Test Data

A local helper in the spec, `seedAppliedMapping(page)`, run at the start of each test. Titles are prefixed `E2E Propose`.

| Ref              | How                                                                                   | Notes                                                    |
| ---------------- | ------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| `sourceTaxonomy` | `createTaxonomy(page, { title: "E2E Propose Source" })`                               | proposals are made on it                                 |
| `sourceScheme`   | `createConceptScheme(page, sourceTaxonomy.id, { title: "E2E Propose Source Layer" })` |                                                          |
| `sourceClass`    | `createClass(page, sourceScheme.id, { title: "E2E Propose Persona" })`                | the rule's `source_class`                                |
| `targetTaxonomy` | `createTaxonomy(page, { title: "E2E Propose Target" })`                               | the mapping's `target_taxonomy_id`                       |
| `targetScheme`   | `createConceptScheme(page, targetTaxonomy.id, { title: "E2E Propose Target Layer" })` |                                                          |
| `targetClass`    | `createClass(page, targetScheme.id, { title: "E2E Propose Person" })`                 | the rule's `target_class` as seeded                      |
| `otherTarget`    | `createClass(page, targetScheme.id, { title: "E2E Propose Agent" })`                  | the class Test Case 2 changes the rule to                |
| `seedProposal`   | `POST /api/proposals` (body below), then `POST /api/proposals/{id}/apply`             | `{ operation_ids: [mappingOp.id, ruleOp.id] }`, one call |

Seed body (ids from the factories, never typed in), the same shape as `mapping-rule-review.md`:

```
{ taxonomy_id: sourceTaxonomy.id, title: "E2E propose seed", source: "user",
  operations: [
    { seq: 1, op: "create", kind: "mapping", ref: "e2e_map",
      fields: { identifier: "e2e_propose_mapping", title: "E2E Persona as Person",
                target_taxonomy_id: targetTaxonomy.id } },
    { seq: 2, op: "create", kind: "mapping_rule",
      fields: { mapping_id: "$e2e_map", kind: "element",
                params: { source_class: sourceClass.id, target_class: targetClass.id } } } ] }
```

After the apply, read the seed proposal back: both operations `applied`, its `status` is `done`, `mappingId = mappingOp.result_entity_id`, `ruleId = ruleOp.result_entity_id`. Assert `GET /api/mappings/${mappingId}` has one rule with `id` `ruleId` and the seeded params (guards the seed, so a later failure is not blamed on the UI).

The helper returns `{ sourceTaxonomy, sourceClass, targetClass, otherTarget, seedProposalId, mappingId, ruleId }` and records `seedProposalId` and `sourceTaxonomy.id` in the describe-scoped cleanup variables as soon as each exists.

## Driving Heimdall controls (no unregistered testids)

- **Entity picker** (`rule-editor-<key>-input` is the `EntityPicker` wrapper): type into `getByRole("combobox")` inside it. Its listbox is portaled to `body`; reach the options through the combobox's `aria-controls` id, as `pickerOptions()` in `proposal-review-page.spec.ts` does. Pick the option whose accessible name is the seeded class title (seeded text, so stable). Do not use the library's internal `entity-picker-input` / `entity-picker-result-*` ids; they are not in the registry.
- **Select** (`propose-mapping-change-proposal` is the Heimdall `Select` wrapper, not a native `<select>`): read the chosen value with `toContainText` on the wrapper (the trigger shows the chosen item's label). To change it, click `.select__trigger` inside the wrapper, then `page.getByRole("option", { name: ... })`, as `selectOption()` in `schema-crud-current-ui.spec.ts` does. "Start a new proposal" is a fixed label.
- **Drawer**: Heimdall's `Drawer` unmounts when closed, so "closed" is `propose-mapping-change` with count 0. Open, it is `role="dialog"` named by its title.

## Test Cases

### Test Case 1: A class's "Used by mapping rules" link opens the mapping page on the rule, highlighted

- **Preconditions**: `seedAppliedMapping(page)`.
- **Steps**:
  1. Navigate to `/app/schema/classes/${sourceClass.id}`. Wait for `class-page`, then `mapping-used-by`.
  2. Inside `mapping-uses`, locate `mapping-use-${ruleId}-${sourceClass.id}`. Inside it, `mapping-use-link-${ruleId}-${sourceClass.id}` has `href` equal to `/app/schema/mappings/${mappingId}?rule=${ruleId}` and text `element rule #1` (app-generated from kind and position, not mutable data).
  3. Click `mapping-use-link-${ruleId}-${sourceClass.id}`.
  4. Wait for the URL to match `/app/schema/mappings/${mappingId}` with `rule=${ruleId}` in the query, and for `mapping-page`.
  5. Assert `mapping-rule-${ruleId}` has `data-highlighted="true"`, `aria-current="location"` and class `mapping-rule--highlighted` (`toHaveClass(/mapping-rule--highlighted/)`), and is in the viewport (`toBeInViewport()`).
  6. Assert `mapping-settings` carries no highlight: its wrapper is not asserted by testid; instead assert `page.locator('[data-highlighted="true"]')` has count 1 (only the rule).
  7. Negative control: navigate to `/app/schema/mappings/${mappingId}` with no query. Wait for `mapping-rule-${ruleId}`; assert it has no `data-highlighted` attribute (`not.toHaveAttribute("data-highlighted")`) and no `aria-current`.
  8. Cancel leaves nothing behind: click `mapping-rule-actions-${ruleId}-change`. Wait for `propose-mapping-change` (visible, `role="dialog"`, accessible name `Propose a change to element rule #1`). Click `propose-mapping-change-cancel`. Assert `propose-mapping-change` has count 0. Then `GET /api/proposals?taxonomy_id=${sourceTaxonomy.id}&status=open` returns `total` 0.
- **Expected Result**: the used-by link names the rule and carries `?rule=`; the mapping page marks exactly that rule as the current location and brings it into view; without the query nothing is highlighted; opening and cancelling the drawer proposes nothing.
- **Selectors Used**: `class-page`, `mapping-used-by`, `mapping-uses`, `mapping-use-*`, `mapping-use-link-*` (covered by `mapping-use-*`), `mapping-page`, `mapping-rule-*`, `mapping-rule-actions-*-change` (covered by `mapping-rule-*`), `propose-mapping-change`, `propose-mapping-change-cancel`
- **Invariants Verified**: a deep link names one rule and the page highlights only it; opening a proposal drawer and cancelling changes nothing (no proposal stored).

### Test Case 2: Propose a change, then a settings change into the now-open proposal

One `test(...)` with `test.step` blocks: Step C depends on the proposal Step B opens.

- **Preconditions**: `seedAppliedMapping(page)`. Navigate to `/app/schema/mappings/${mappingId}`, wait for `mapping-page` and `mapping-rule-${ruleId}`.

#### Step A: The drawer opens on the rule as it is

1. Click `mapping-rule-actions-${ruleId}-change`. Wait for `propose-mapping-change` (accessible name `Propose a change to element rule #1`).
2. `propose-mapping-change-before`: `propose-mapping-change-before-source-chip` has text `E2E Propose Persona`, `propose-mapping-change-before-target-chip` has text `E2E Propose Person`.
3. `rule-editor` has `data-kind="element"`.
4. Wait for the pickers to be enabled (they are disabled until `/choices` loads): inside `rule-editor-source_class`, the `rule-editor-source_class-picked` chip has `data-entity-id` `sourceClass.id` and text `E2E Propose Persona`; `rule-editor-target_class-picked` has `data-entity-id` `targetClass.id` and text `E2E Propose Person`; `rule-editor-target_class-remove` is enabled.
5. `propose-mapping-change-delete` has count 0 (this is a change, not a delete).

#### Step B: Pick another target class, start a new proposal

1. Click `rule-editor-target_class-remove`. Assert `rule-editor-target_class-picked` has count 0 and `rule-editor-target_class-input` is visible (a single pick shows its search only when empty).
2. Validation before the pick: click `propose-mapping-change-submit`. Assert `propose-mapping-change-missing` is visible and contains `Target class`. Then `GET /api/proposals?taxonomy_id=${sourceTaxonomy.id}&status=open` still has `total` 0 (nothing was sent).
3. Type `Agent` into the combobox in `rule-editor-target_class-input`. Pick the option named `E2E Propose Agent` (via `aria-controls`, see above). Assert `propose-mapping-change-missing` has count 0 (it clears on change).
4. Assert `rule-editor-target_class-picked` has `data-entity-id` `otherTarget.id`. Assert the preview: `propose-mapping-change-after-target-chip` has text `E2E Propose Agent` and `propose-mapping-change-after-source-chip` has text `E2E Propose Persona`.
5. Fill `propose-mapping-change-rationale` with `E2E: personas map to agents`.
6. The proposal select: `propose-mapping-change-proposal` contains `Start a new proposal` (the seed proposal is `done`, so no open proposal is listed). `propose-mapping-change-title` is visible with value `Fix mapping e2e_propose_mapping`; fill it with `E2E propose change`. `propose-mapping-change-submit` has text `Start the proposal`.
7. Click `propose-mapping-change-submit`.
8. Wait for `propose-mapping-change-done`; `propose-mapping-change-form` has count 0. The done callout contains `operation #1` and `Review it there to apply it` (nothing auto-applies without an approval policy).
9. `propose-mapping-change-proposal-link` has text `E2E propose change` and an `href` matching `^/app/proposals/([^?]+)\?selected=(.+)$`. Capture `changeProposalId` and `changeOpId` from it, and record `changeProposalId` for cleanup at once.
10. Verify through the API: `GET /api/proposals/${changeProposalId}` has `taxonomy_id` `sourceTaxonomy.id`, `status` `open`, `title` `E2E propose change`, and exactly one operation with `id` `changeOpId`, `seq` 1, `op` `update`, `kind` `mapping_rule`, `target_id` `ruleId`, `status` `pending`, `rationale` `E2E: personas map to agents`, and `fields` equal to `{ params: { source_class: sourceClass.id, target_class: otherTarget.id } }` (`toEqual`, so the editor sent no empty optional params such as `when`, `set` or `match`).
11. The stored rule is unchanged: `GET /api/mappings/${mappingId}` rule `ruleId` still has `params.target_class` equal to `targetClass.id` (a proposal, not an edit).
12. Click `propose-mapping-change-close`. Assert `propose-mapping-change` has count 0. On the page, `mapping-rule-line-${ruleId}-target-chip` still reads `E2E Propose Person`.

#### Step C: A settings change, added to the open proposal by picking it

A proposal holds one operation per target: the server refuses a second operation on the rule seq 1 already changes (422, "… is also changed by seq 1"). So the second change is to the mapping's settings.

1. Click `mapping-settings-actions-change`. Wait for `propose-mapping-change` (accessible name `Propose a change to the settings`); `rule-editor` has `data-kind="settings"`.
2. Fill `rule-editor-fold_depth` with `3`.
3. The drawer defaults to a new proposal: `propose-mapping-change-submit` has text `Start the proposal`. Click `.select__trigger` in `propose-mapping-change-proposal` and pick the option named `Add to: E2E propose change` (the select lists people's open proposals, prefixed `Add to: `). Then `propose-mapping-change-proposal` contains `E2E propose change`, `propose-mapping-change-submit` has text `Add to the proposal`, and `propose-mapping-change-title` has count 0.
4. Click `propose-mapping-change-submit`.
5. Wait for `propose-mapping-change-done`; it contains `operation #2`. `propose-mapping-change-proposal-link` `href` starts with `/app/proposals/${changeProposalId}?selected=`; capture `settingsOpId`.
6. Verify through the API: `GET /api/proposals/${changeProposalId}` has two operations, both `pending`: seq 1 unchanged from Step B, and seq 2 with `id` `settingsOpId`, `op` `update`, `kind` `mapping`, `target_id` `mappingId`, `fields` `{settings: {fold_depth: 3}}`. `GET /api/proposals?taxonomy_id=${sourceTaxonomy.id}&status=open` has `total` 1 (no second proposal was started).
7. The mapping still has its rule: `GET /api/mappings/${mappingId}` lists `ruleId`.
8. Follow the link: click `propose-mapping-change-proposal-link`. Wait for the URL to match `/app/proposals/${changeProposalId}` with `selected=${settingsOpId}`, and for `proposal-page`. Assert `review-row-${settingsOpId}` has `aria-selected="true"` and `review-row-${changeOpId}` is visible.

- **Expected Result**: the editor starts from the rule's params, refuses to submit with a required field empty, and sends exactly the edited params; a new proposal holds the update; the next proposal from the page amends that open proposal when the person picks it; the stored mapping does not change until review; the done link lands on the proposal page with the new operation selected.
- **Selectors Used**: `mapping-page`, `mapping-rule-*` (and its `-actions-<id>-change`, `-actions-<id>-delete`), `mapping-rule-line-*` (child `-target-chip`), `propose-mapping-change`, `propose-mapping-change-*` (`-form`, `-before` with `-source-chip`/`-target-chip`, `-after` with `-source-chip`/`-target-chip`, `-delete`, `-missing`, `-rationale`, `-proposal`, `-title`, `-submit`, `-done`, `-proposal-link`, `-close`), `rule-editor`, `rule-editor-*` (`-source_class-picked`, `-target_class-picked`, `-target_class-remove`, `-target_class-input`), `proposal-page`, `review-row-*`
- **Invariants Verified**: a mapping changes only through a proposal on its source taxonomy (stored rule unchanged after submit); an operation targets an existing rule by id (`target_id`); an amend adds at the next seq and keeps earlier operations; without an approval policy nothing auto-applies; the editor sends only non-empty params and names only entities the mapping's side offers.

#### Step D: A second change to the rule warns first, then edits the first (#1934)

1. Reload the mapping page, open `mapping-rule-actions-${ruleId}-change`, and pick "Add to: E2E propose change" (the proposal from Step B, which already holds operation #1 on the rule).
2. `propose-mapping-change-existing` shows: "This proposal already changes this rule", `propose-mapping-change-existing-link` reads "operation #1", and `propose-mapping-change-existing-line-target-chip` reads "E2E Propose Agent". `propose-mapping-change-submit` is disabled.
3. Click `propose-mapping-change-edit-existing`. The warning goes, `propose-mapping-change-replacing` reads "Editing operation #1", the target picker holds the Agent class, and the rationale holds Step B's.
4. Change the rationale to "E2E: edited in place". Submit reads "Replace operation #1"; submit.
5. Done reads "Edited operation #1". The API shows the proposal still has 2 operations, and operation #1 keeps its id and fields, with the new rationale.

### Test Case 4: A rule an open proposal would orphan is flagged, with its fix there (#1868)

1. Seed the applied mapping, then `POST /api/proposals` on the source taxonomy (source `user`, title "E2E drop persona"): seq 1 deletes the source class. It stays pending.
2. On the mapping page:
   - `mapping-at-risk` reads "1 rule is at risk".
   - `mapping-rule-at-risk-${ruleId}` reads "At risk", and the row has `data-at-risk="true"`.
   - `mapping-rule-risks-${ruleId}-${deleteOpId}` reads "Deletes class E2E Propose Persona in E2E drop persona (operation #1, pending)".
   - Its `-link` goes to `/app/proposals/<id>?selected=<deleteOpId>`.
3. Click its `-delete` ("Propose delete there"). The drawer opens titled "Propose deleting element rule #1", with "E2E drop persona" already picked. Submit reads "Add to the proposal".
4. Submit. Done reads "operation #0 of E2E drop persona". The API shows the proposal's operations in seq order, with the rule delete first:
   - seq 0: delete of the mapping_rule.
   - seq 1: delete of the class.
5. Close the drawer. The risk item now reads "Operation #0 there already fixes this rule.", and its `-delete` button is gone.

### Test Case 3 (not planned): Propose a suggested fix

A suggested fix appears only on a rule with a check problem (a broken reference). As `mapping-rule-review.md` Test Case 2 found, a class named by an applied rule cannot be deleted through the public API (in-use refusal, #1753), so no rule can be broken cleanly. `mapping-rule-fixes-*` is covered by Vitest (`ux/src/routes/app/schema/__tests__/-mappings.test.tsx`, `ux/src/components/mappings/editor/__tests__/ProposeMappingChangeDrawer.test.tsx`). See Open Questions item 3.

## Coverage Analysis

### CRUD Coverage

- **Create**: a change proposal, through the drawer's "Start a new proposal" (TC2 Step B). Mapping and rule are created by the API seed, not under test here.
- **Read**: used-by panel and its rule link (TC1), mapping page with and without `?rule=` (TC1), the rule in the drawer's Now line and editor (TC2 Step A), proposal page landing (TC2 Step C).
- **Update**: a `mapping_rule` update operation with new params (TC2 Step B); the proposal amended with a `mapping` settings update (TC2 Step C).
- **Delete**: "Propose delete" is covered by Vitest (`ProposeMappingChangeDrawer.test.tsx`); the E2E's second operation is a settings update, since a proposal holds one operation per target.
- **Settings** (`mapping-settings-actions-*`): not covered in E2E; the drawer path is the same component with `kind="settings"`, covered by Vitest. Can be added later as one more step.

### Edge Cases

- **Required field left empty**: submit with no target class shows `propose-mapping-change-missing` and sends nothing (TC2 Step B.2).
- **Open-proposals list**: the drawer always defaults to a new proposal, so the list loading later never changes the choice; Step C picks the open proposal, waiting on its option by name.
- **Cancel**: no proposal is created (TC1 step 8).
- Concurrency (version mismatch): not covered; rule operations carry no version the drawer edits. An amended operation's `amended_at` check applies at review, out of scope.
- Cascade deletes: not exercised; the delete is only proposed.
- Orphaned relationships / reference-integrity violations: cannot be produced through the public API (TC3). The update's `target_id` and params are checked to name the rule and classes the test seeded.

### Cleanup (afterEach)

`clearTestData` does not drain mappings, and a class named by a rule cannot be deleted while the rule exists. Describe-scoped variables: `sourceTaxonomyId`, `seedProposalId`. In `afterEach`, each step guarded on its variable and reset to `null` before calling:

1. If `sourceTaxonomyId` is set: `GET /api/proposals?taxonomy_id=${sourceTaxonomyId}&status=open` and `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal) for each item. These are the proposals the drawer made; withdrawing closes them (nothing of theirs was applied). Listing by the test's own taxonomy catches a proposal made even when the test failed before reading its id.
2. If `seedProposalId` is set: `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal) (removes the mapping and rule). It runs after step 1 so no open operation still targets the rule.
3. `await clearTestData(page)`.

`fixtures/app-test` also runs `clearTestData` before the next test.

### Anti-Pattern Validations

- ✓ No fixed timeouts without conditions: waits are on testids, attributes (`data-highlighted`, `aria-selected`, enabled pickers), button text, URLs, or `expect.poll` on the API.
- ✓ No hardcoded UUIDs: ids come from factories, `result_entity_id`, and the done link's `href`.
- ✓ No invented selectors (see Selector Check). Heimdall internals are reached by role and `aria-controls`, as existing specs do.
- ✓ No vacuous assertions: every assertion reads text, an attribute, a count or an API field, and each zero-count check sits beside a positive one.
- ✓ No text-based selectors for mutable content: elements are found by testid. Text is asserted, and options are picked by name, only for seeded titles (`E2E Propose Agent`, `E2E propose change`) or fixed app labels (`Start a new proposal`, `Add to the proposal`, `element rule #1`, drawer titles).

### Selector Check (against `ux/selector-registry.yaml`)

Registered: `class-page`, `mapping-used-by`, `mapping-uses`, `mapping-use-*` (description names `mapping-use-link-*`), `mapping-page`, `mapping-settings`, `mapping-rule-*` (description names `-fixes-<id>` and `-actions-<id>`), `mapping-rule-line-*`, `rule-editor`, `rule-editor-*`, `propose-mapping-change`, `propose-mapping-change-*`, `proposal-page`, `review-row-*`. The `-source-chip` / `-target-chip` suffixes come from `RuleLine.tsx` and fall under the `propose-mapping-change-*` and `mapping-rule-line-*` wildcards.

## Open Questions

No selector the steps need is missing. For the caller:

1. **The existing `mapping-rule-review.spec.ts` will fail on this branch.** Its Step D asserts `ruleRow.getByRole("button")` has count 0 ("read-only mapping page"), but every rule row now has the two propose buttons. Its plan (`mapping-rule-review.md` Step D.5) says the same. Both need updating (for example: the row has `mapping-rule-actions-${ruleId}-change` and `-delete`, and no other button), in the same PR.
2. **The brief called `propose-mapping-change-proposal` a native select.** It is a Heimdall `Select` (button trigger, portaled `role="option"` buttons). The plan drives it as `schema-crud-current-ui.spec.ts` does; the generator must not use `selectOption()`.
3. **Suggested fixes have no E2E path.** Producing a broken reference needs a way the public API refuses (deleting an in-use class). If E2E coverage of `mapping-rule-fixes-*` is wanted, a seeding route or fixture that breaks a rule would be needed; not planned here.
4. **`ux/e2e/documentation/app-context.md` is absent** in this worktree, and **`ux/e2e/reports/` does not exist**, so invariants and flow alignment come from `mapping-rule-review.md`, the code and the backend tests, and `selector_coverage.gaps` was not used (same as the plan this one follows).
5. **Drawer title text** (`Propose a change to element rule #1`, `Propose deleting element rule #1`) assumes the seeded rule has no `identifier` and position 0; if the generator finds an identifier in the response, the title gains ` '<identifier>'`, so assert with a regex anchored at the start.

## Factory Usage

From `ux/e2e/fixtures/factories.ts` (re-exported by `test-helpers.ts`): `createTaxonomy` (twice), `createConceptScheme` (twice), `createClass` (three times), `clearTestData` (`afterEach`). `apiRequest` from `fixtures/api-client.ts` for the seed proposal and its apply, the verification GETs and the reverts. No new factory: `seedAppliedMapping` is a local helper in the spec, like the inline seed in `mapping-rule-review.spec.ts`.
