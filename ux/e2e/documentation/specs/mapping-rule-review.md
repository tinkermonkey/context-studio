# Test Plan: Reviewing a Mapping Rule Operation (issue #1758)

## Overview

A mapping from one taxonomy to another changes only through change proposals. This plan covers the whole round trip for one element rule. A proposal on the source taxonomy holds a `mapping` create and then a `mapping_rule` create (kind `element`, naming a source class and a target class). On the proposal page `/app/proposals/$proposalId` the rule reads as source chip -> target chip, both in its list row (compact) and in the inspector under THE CHANGE. The reviewer accepts the mapping, then the rule. After the apply, the source taxonomy page lists the new mapping in its Mappings panel. The link opens the read-only mapping page, where the rule shows under Element rules with the same chips. The source class page shows a "Used by mapping rules" panel that links back to the mapping.

No LLM call is made. The proposal is seeded through the public API (`POST /api/proposals`, `source: "user"`). Every decision hits the real isolated backend (:8888) and is verified through `GET /api/proposals/{id}` and `GET /api/mappings/{id}`.

This plan follows the pattern in `ux/e2e/tests/proposals/proposal-review-page.spec.ts` (fixtures from `../../fixtures/app-test` and `../../fixtures/test-helpers`, `apiRequest` for seeding and verification). It extends the "review a proposal" flow in `proposal-review-page.md`.

## Scope

- **Entities involved**: Taxonomy (two), ConceptScheme (two), Class (two, one per taxonomy), Mapping, MappingRule (`element` kind), ChangeProposal / ProposedOperation
- **Pages involved**: `/app/proposals/$proposalId`, `/app/schema/taxonomies/$id` (Mappings panel), `/app/schema/mappings/$id` (read-only mapping page), `/app/schema/classes/$id` (Used by mapping rules panel)
- **External dependencies** (isolated test backend):
  - Seed: `POST /api/taxonomies`, `POST /api/taxonomies/{id}/schemes`, `POST /api/schemes/{id}/classes` (via factories), `POST /api/proposals`
  - Page reads: `GET /api/proposals/{id}`, `GET /api/mappings?taxonomy_id=`, `GET /api/mappings/{id}`, the mapping check, the mapping-uses lookup behind `MappingUsedBy`
  - Decisions (UI): `POST /api/proposals/{id}/apply` (one operation per click on `review-correct`)
  - Verification and cleanup: `GET /api/proposals/{id}`, `GET /api/mappings/{id}`, `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal)
- **DB state**: `fixtures/app-test` runs `clearTestData` before each test. Proposals have no delete route: address the proposal by the id the seed returned and never assert global proposal counts. Mappings have no delete route and `clearTestData` does not drain them (see Cleanup).

## Shared Test Data

Use explicit titles prefixed `E2E Mapping` so assertions can name them.

| Ref              | How                                                                                   | Notes                                                  |
| ---------------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `sourceTaxonomy` | `createTaxonomy(page, { title: "E2E Mapping Source" })`                               | the proposal is made on it; its page lists the mapping |
| `sourceScheme`   | `createConceptScheme(page, sourceTaxonomy.id, { title: "E2E Mapping Source Layer" })` |                                                        |
| `sourceClass`    | `createClass(page, sourceScheme.id, { title: "E2E Mapping Persona" })`                | the rule's `source_class`                              |
| `targetTaxonomy` | `createTaxonomy(page, { title: "E2E Mapping Target" })`                               | the mapping's `target_taxonomy_id`                     |
| `targetScheme`   | `createConceptScheme(page, targetTaxonomy.id, { title: "E2E Mapping Target Layer" })` |                                                        |
| `targetClass`    | `createClass(page, targetScheme.id, { title: "E2E Mapping Person" })`                 | the rule's `target_class`                              |
| `proposal`       | `apiRequest(page, "/api/proposals", { method: "POST", body })`                        | 201, both operations `pending`                         |

No predicate or attribute is needed: an element rule without `when` or `set` names only the two classes.

Proposal body (ids come from the factories, never typed in):

```
{
  taxonomy_id: sourceTaxonomy.id,
  title: "E2E mapping rule proposal",
  source: "user",
  operations: [
    { seq: 1, op: "create", kind: "mapping", ref: "e2e_map",
      fields: { identifier: "e2e_mapping", title: "E2E Persona as Person",
                target_taxonomy_id: targetTaxonomy.id } },
    { seq: 2, op: "create", kind: "mapping_rule",
      fields: { mapping_id: "$e2e_map", kind: "element",
                params: { source_class: sourceClass.id, target_class: targetClass.id } } }
  ]
}
```

Shapes confirmed against `local-server/adapters/web/schemas/proposals.py` (`ProposedOperationRequest`: `ref` names a create; later operations point at it as `"$<ref>"`), `local-server/domain/mapping/rules.py` (element params: `source_class`, `target_class`, optional `when`/`set`/`match`) and `local-server/tests/integration/versioning/test_mapping_proposals.py` (`mapping_draft`, `rule_draft` with `mapping_id: "$c4"`).

After seeding, read the proposal back: `mappingOp = operations.find(o => o.kind === "mapping")`, `ruleOp = operations.find(o => o.kind === "mapping_rule")`. Use their operation ids in every `review-row-*` / `operation-rule-*` selector. After the apply, read the proposal again: `mappingOp.result_entity_id` is the mapping id and `ruleOp.result_entity_id` is the rule id.

## Test Cases

### Test Case 1: A mapping rule proposal is reviewed, accepted, and read on the mapping page

One `test(...)` with `test.step` blocks, since the steps share the proposal and the applied state (same pattern as `proposal-review-page.spec.ts`).

- **Preconditions**: the seed above; the proposal is `open`. Navigate to `/app/proposals/${proposal.id}`.

#### Step A: The list row reads as source chip -> target chip

1. Wait for `proposal-page` to be visible.
2. Both operations are pending, so under the default "Needs decision" filter both rows show. Locate `review-row-${ruleOp.id}`. Do not assert which group it sits in.
3. Scope to the row: `operation-diff-${ruleOp.id}` (`data-op` `create`) contains `operation-rule-after-${ruleOp.id}`.
4. Within that scope assert:
   - `operation-rule-after-${ruleOp.id}-source-chip` has text `E2E Mapping Persona` and `data-entity-id` equal to `sourceClass.id`.
   - `operation-rule-after-${ruleOp.id}-target-chip` has text `E2E Mapping Person` and `data-entity-id` equal to `targetClass.id`.
   - The arrow is the element with role `img` and accessible name `becomes`.
   - `operation-rule-before-${ruleOp.id}` has count 0 (a create has no "before"), and no `-broken` chip exists (count 0).
5. Assert `review-row-${mappingOp.id}` is visible (the mapping create is its own row).

- **Expected Result**: the row reads `Persona -> Person` as two id-tag chips carrying the seeded class ids.

#### Step B: The inspector shows the chips

1. Click `review-row-${ruleOp.id}`. Wait for `aria-selected="true"` on it and for the URL to carry `selected=${ruleOp.id}`.
2. Scope to `review-inspector`, then `review-the-change`.
3. Assert `review-mapping-rule-where` (inside `review-the-change`) contains `element rule` (use `toContainText`; see Open Questions item 2).
4. Assert the chip pair inside `review-the-change`: `operation-rule-after-${ruleOp.id}-source-chip` has text `E2E Mapping Persona`, `...-target-chip` has text `E2E Mapping Person`. The row and the inspector both render `operation-rule-after-${ruleOp.id}`, so always scope to `review-the-change` here and to `review-row-${ruleOp.id}` in Step A, or Playwright strict mode fails.
5. Assert `review-inspector-status` has text `awaiting` and `review-correct` is enabled.

- **Expected Result**: THE CHANGE shows where the rule goes and the rule as the same chips. The raw `params`, `kind` and `mapping_id` rows are omitted from the change rows; do not assert on them by text.

#### Step C: Accept the mapping, then the rule

1. Click `review-row-${mappingOp.id}`, wait for `aria-selected="true"`, click `review-correct`. Accept the mapping first: the rule's `$e2e_map` points at the entity the mapping create makes. Poll `GET /api/proposals/${proposal.id}` (`expect.poll`) until the mapping operation has `status` `applied` and a non-null `result_entity_id`.
2. Click `review-row-${ruleOp.id}`, wait for `aria-selected="true"`, click `review-correct`.
3. Wait for `proposal-tally` to have text `All 2 decided` and `proposal-decided-counts` to have text `2 applied · 0 rejected`. Click the `All` radio in `proposal-operation-filter` (`getByRole("radio", { name: "All" })`, as the existing spec does) before looking at a decided row.
4. Verify through the API: both operations `applied`; `GET /api/mappings/${mappingOp.result_entity_id}` returns one rule with `id` equal to `ruleOp.result_entity_id`, `kind` `element`, and `params.source_class` / `params.target_class` equal to the seeded class ids.

- **Expected Result**: both operations apply in order, and the stored rule's params hold the resolved ids.

#### Step D: The Mappings panel on the source taxonomy leads to the mapping page

1. Navigate to `/app/schema/taxonomies/${sourceTaxonomy.id}`. Wait for `taxonomy-page`.
2. Assert `taxonomy-mappings-panel` is visible (it renders nothing until the taxonomy has a mapping).
3. Click `taxonomy-mapping-link-${mappingId}`.
4. Wait for the URL to match `/app/schema/mappings/${mappingId}` and `mapping-page` to be visible.
5. Assert `mapping-read-only` is visible and the rule row's only buttons are the two that start a proposal (#1874): count 2 for `button` inside `mapping-rule-${ruleId}`, `mapping-rule-actions-${ruleId}-change` has text `Propose a change` and `mapping-rule-actions-${ruleId}-delete` has text `Propose delete`.
6. Assert `mapping-rules-element` is visible and contains `mapping-rule-${ruleId}`. Its fixed title text may be asserted with `toContainText("Element rules")`.
7. Inside `mapping-rule-line-${ruleId}`: `...-source-chip` has text `E2E Mapping Persona` and `data-entity-id` `sourceClass.id`; `...-target-chip` has text `E2E Mapping Person` and `data-entity-id` `targetClass.id`; no `-broken` chip (count 0).
8. Assert `mapping-problems` (count 0), `mapping-rule-problem-${ruleId}` (count 0) and `mapping-no-rules` (count 0).

- **Expected Result**: the rule shows under Element rules with the same chips as the review page, no problems flagged.

#### Step E: The class pages list the rule under "Used by mapping rules"

1. Navigate to `/app/schema/classes/${sourceClass.id}`. Wait for `class-page`.
2. Assert `mapping-used-by` is visible (it renders only once the lookup finds a use).
3. Inside it, `mapping-uses` contains `mapping-use-${ruleId}-${entityId}`, which holds a link to the mapping and a side chip reading `source`.
4. Click the mapping link inside `mapping-use-${ruleId}-${entityId}` and wait for `mapping-page`.
5. Repeat 1 to 3 for `/app/schema/classes/${targetClass.id}`: `mapping-use-${ruleId}-${entityId}` is present with a side chip reading `target`.

- **Expected Result**: both classes name the rule as a use and the link goes to the mapping page.

- **Selectors Used**: `proposal-page`, `proposal-operation-filter`, `proposal-tally`, `proposal-decided-counts`, `review-row-*`, `operation-diff-*`, `operation-rule-after-*` (children `-source-chip`, `-target-chip`), `operation-rule-before-*` (absence only), `review-inspector`, `review-inspector-status`, `review-the-change`, `review-mapping-rule-where`, `review-correct`, `taxonomy-page`, `taxonomy-mappings-panel`, `taxonomy-mapping-link-*`, `mapping-page`, `mapping-read-only`, `mapping-rules-*`, `mapping-rule-*`, `mapping-rule-line-*` (children `-source-chip`, `-target-chip`, `-broken`), `mapping-rule-problem-*`, `mapping-problems`, `mapping-no-rules`, `class-page`, `mapping-used-by`, `mapping-uses`, `mapping-use-*`
- **Invariants Verified**: a mapping changes only through a proposal (the mapping page has no edit control, only buttons that start a proposal); operations apply in `seq` order and a `$ref` resolves to the entity the earlier operation made; a rule names only entities that exist (no broken chip, no problems); the same rule reads the same on the review page and on the stored mapping page.

### Test Case 2 (optional, not recommended): a rule whose class is gone shows a broken chip

A class named by an applied rule cannot be deleted through the public API (in-use refusal, #1753), so a rule cannot be orphaned cleanly. Skip it; the rose chip and problem list are covered by Vitest (`ux/src/components/proposals/__tests__/ProposalMappingRules.test.tsx`, `ux/src/routes/app/schema/__tests__/-mappings.test.tsx`).

## Coverage Analysis

### CRUD Coverage

- **Create**: mapping and mapping rule, through the proposal and its apply (Test Case 1 Step C).
- **Read**: proposal row and inspector (A, B), mapping page (D), taxonomy Mappings panel (D), class used-by panel (E).
- **Update**: out of scope. Update renders "Now" / "Becomes" (`operation-rule-before-*` beside `operation-rule-after-*`) from the same component; Vitest covers it.
- **Delete**: out of scope (struck-through chips; Vitest). Test data is removed by revert in `afterEach`.

### Edge Cases

- Concurrency (version mismatch): not covered; rule operations carry no version the page edits.
- Cascade deletes: mappings cascade from their taxonomies at the database level; the cleanup does not rely on it.
- Orphaned relationships: no rule can be orphaned through the public API (Test Case 2).
- Reference-integrity violations: the `$e2e_map` reference makes the order matter; the test accepts the mapping before the rule.

### Cleanup (afterEach)

`clearTestData` does not drain mappings, and a class named by a rule cannot be deleted while the rule exists, so it alone can leave classes and taxonomies behind. In `afterEach`:

1. If the proposal exists, call `undoProposal(page, proposal.id)` (e2e/fixtures/api-client.ts) to remove the mapping and rule (withdrawing it while anything is still pending). Guard on the proposal variable being set.
2. Then `await clearTestData(page)`.

`fixtures/app-test` also runs `clearTestData` before the next test, so a crash mid-test is recovered then.

### Anti-Pattern Validations

- ✓ No fixed timeouts without conditions: every wait is on a selector, an `aria-selected` / `data-op` attribute, a URL, tally text, or an `expect.poll` on the API.
- ✓ No hardcoded UUIDs (factory ids and `result_entity_id` only).
- ✓ No invented selectors (see Selector Check).
- ✓ No vacuous assertions: each reads text, an attribute, a count or an API field, and zero-count checks sit beside positive ones.
- ✓ No text-based selectors for mutable content: chips and rows are found by `data-testid`; chip text is asserted only on titles the test seeded. The filter radio is found by role and its fixed label, as in the existing spec.

### Selector Check (against `ux/selector-registry.yaml`)

All exist: `proposal-page`, `proposal-operation-filter`, `proposal-tally`, `proposal-decided-counts`, `review-row-*`, `operation-diff-*`, `operation-rule-before-*`, `operation-rule-after-*`, `review-inspector`, `review-inspector-status`, `review-the-change`, `review-mapping-rule-where`, `review-correct`, `taxonomy-page`, `taxonomy-mappings-panel`, `taxonomy-mapping-link-*`, `mapping-page`, `mapping-read-only`, `mapping-rules-*`, `mapping-rule-*`, `mapping-rule-line-*`, `mapping-problems`, `mapping-no-rules`, `class-page`, `mapping-used-by`, `mapping-uses`, `mapping-use-*`.

The `-source-chip`, `-target-chip` and `-broken` ids are suffixes built in `RuleLine.tsx` (the row's data-testid plus `-source-chip`, and so on) and are covered by the `operation-rule-after-*` and `mapping-rule-line-*` wildcards. `mapping-rule-problem-*` is covered by `mapping-rule-*` (its registry description includes the problem chip and list).

## Open Questions

No selector the steps need is missing. To confirm while generating:

1. **Rendered but unregistered (not used here)**: `operation-rule-{operationId}` (wrapper in `OperationRule.tsx`) and `operation-mapping-{operationId}` (settings block in `OperationMappingSettings`). The plan uses the registered `-after-` ids instead. Testing the mapping create's inspector block ("Reads its taxonomy as" chip) needs `operation-mapping-*` registered first.
2. **`review-mapping-rule-where` before the mapping is stored**: `OperationRuleWhere` calls `useMapping(mappingId)`; while `mapping_id` is still the `$e2e_map` ref the lookup finds nothing, so the text is probably just `element rule`. Step B asserts that only; tighten after the first run.
3. **Decided-state text on a mapping or rule operation**: for a non-extraction proposal the verdict chip and DECIDED block wording is not pinned down, so Step C polls the API for `applied` and checks the tally. Read the chip text on the first run, then assert it.
4. **`ux/e2e/documentation/app-context.md` is absent** in this worktree (only a legacy copy at `legacy/legacy_ux/e2e/documentation/app-context.md`). Invariants and flow alignment here come from `proposal-review-page.md`, the backend tests and the code. Recreate app-context.md (doc-maintainer) with this flow added.
5. **`ux/e2e/reports/*.json` does not exist**, so `selector_coverage.gaps` was not used.

## Factory Usage

From `ux/e2e/fixtures/factories.ts` (re-exported by `test-helpers.ts`): `createTaxonomy` (twice), `createConceptScheme` (twice), `createClass` (twice), `clearTestData` (`afterEach`). `apiRequest` from `fixtures/api-client.ts` for `POST /api/proposals`, the GET verifications, the apply poll and the revert. No new factory; the proposal seed is a local helper inside the spec, like `seedReviewProposal` in `proposal-review-page.spec.ts`.
