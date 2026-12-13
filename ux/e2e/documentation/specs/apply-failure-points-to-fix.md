# Test Plan: An Apply Failure Points to the Fix (issue #1869)

## Overview

Applying a class delete that a mapping rule names fails with reason `mapping_in_use: ...` (#1753). Since #1869 that failure is not a dead end. `MappingApplyFailure.tsx` shows it, in the apply results row `apply-result-<opId>` and in the inspector's `review-failed`, as `mapping-apply-failure` with `data-state` read from the proposal as it is now (`mappingFailureOf` in `decisionModel.ts`):

- **blocked**: a rule still names the class. The rules are listed with their fixes (`BlockedChangeFixes`: `review-blocked-fix-<n>`, `-remove`, ...). There is no Retry: `mapping-apply-failure-retry` is absent, and so is the generic `apply-retry-<opId>`.
- **fixed**: every rule is fixed by a later operation of this proposal. `mapping-apply-failure-retry` reads "Retry with its fixes" and applies the fixes and the delete together (the server runs a fix with a later seq first).
- **clear**: nothing names the class any more (the rule was fixed outside the proposal). `mapping-apply-failure-retry` reads "Retry".

A rule of another taxonomy cannot be fixed here: its row shows `review-blocked-fix-0-owner-taxonomy` (a link to the taxonomy that owns it) and `review-blocked-fix-0-mapping`.

No LLM call is made. Setup reuses `seedBlockedDelete` from `review-blocked-rule-fixes.md` / `ux/e2e/tests/proposals/review-blocked-rule-fixes.spec.ts`: taxonomies, schemes and classes from the factories, a mapping with one element rule seeded and applied through `POST /api/proposals` + `/apply`, and the blocked proposal created through `POST /api/proposals`. Copy the helpers (`readProposal`, `bySeq`, `classStatus`, the response interfaces) into the new spec; Test Case 4 needs a variant whose blocked proposal is on the target taxonomy.

## Scope

- **Entities involved**: Taxonomy (source, target), ConceptScheme, Class, Mapping, MappingRule (`element`), ChangeProposal / ProposedOperation (`status`, `reason`, `mapping_in_use.uses[].fixed_by_seq`, `owner_taxonomy_id`, `owner_taxonomy_title`, `mapping_id`, `rule_id`, `suggested_fixes`)
- **Pages involved**: `/app/proposals/$proposalId`
- **External dependencies** (isolated backend :8888):
  - Seed: factories (`createTaxonomy`, `createConceptScheme`, `createClass`), `POST /api/proposals`, `POST /api/proposals/{id}/apply`
  - Page: `GET /api/proposals/{id}`, `POST /api/proposals/{id}/apply` (Accept, Retry), `POST /api/proposals/{id}/amend` (Remove rule)
  - Verify: `GET /api/proposals/{id}`, `GET /api/mappings/{id}`, `page.request.get` of `/api/classes/{id}` (404 once deleted)
- **DB state**: `fixtures/app-test` runs `clearTestData` before each test; mappings and proposals need the reverts in Cleanup.

## Shared Test Data

`seedBlockedDelete(page, { deleteSeq: 0, on: "source" | "target" })`, the helper of `review-blocked-rule-fixes.spec.ts` with one option added:

- `on: "source"` (Test Cases 1-3): the blocked proposal is on `sourceTaxonomy` and deletes `sourceClass` (`role` `source_class`, `owner_taxonomy_id` = the proposal's taxonomy). `deleteSeq` 0, so the Remove rule fix takes **seq 1**, after the delete.
- `on: "target"` (Test Case 4): the blocked proposal is on `targetTaxonomy` and deletes `targetClass` (`role` `target_class`; the rule belongs to the mapping seeded on `sourceTaxonomy`, so `owner_taxonomy_id` = `sourceTaxonomy.id`).

API guard before any UI step: the one operation (`deleteOpId`) is `pending` and `mapping_in_use.uses` has length 1 with `rule_id` `ruleId` and the expected `owner_taxonomy_id`; for `on: "source"`, a `delete_rule` suggested fix with `in_this_proposal` true and `operation.seq` 1.

Shared step **Apply the delete alone** (Test Cases 1, 2, 3, 4): go to `/app/proposals/${blockedProposalId}`, wait for `proposal-page`, click `review-row-${deleteOpId}` (assert `aria-selected="true"`), click `review-correct` inside `review-inspector` (text `Accept`). Then `expect.poll` on `GET /api/proposals/${blockedProposalId}` until the operation's `status` is `failed`, and assert its `reason` starts with `mapping_in_use`. `proposal-apply-results` is visible.

Scoping: in the blocked state `review-blocked-fixes` renders twice on the page (in the apply results row and in the inspector). Every `review-blocked-fix-*` and `mapping-apply-failure*` lookup is scoped to `apply-result-${deleteOpId}` or to `review-inspector` > `review-failed`; never page-wide.

## Test Cases

### Test Case 1: Applying the delete alone fails as blocked, with the rule's fixes and no Retry

- **Preconditions**: `seedBlockedDelete(page, { deleteSeq: 0, on: "source" })`; shared step Apply the delete alone.
- **Steps / Expected Result**:
  1. In `apply-result-${deleteOpId}`: `mapping-apply-failure` is visible with `data-state="blocked"`; `mapping-apply-failure-text` contains `Fix each rule below, then retry.`; `review-blocked-fix-0` is visible, `review-blocked-fix-1` has count 0; `review-blocked-fix-0-remove` is enabled with text `Remove rule`; `mapping-apply-failure-retry` has count 0.
  2. `apply-retry-${deleteOpId}` has count 0 (page-wide; the generic retry is hidden for a mapping failure).
  3. In `review-inspector`: `review-failed` is visible and holds `mapping-apply-failure` with `data-state="blocked"`, `review-blocked-fix-0-remove` enabled, and `mapping-apply-failure-retry` count 0. `review-mapping-in-use-callout` has count 0 (the failure replaces it).
  4. API: the class still exists (`/api/classes/${sourceClass.id}` 200) and `GET /api/mappings/${mappingId}` still lists `ruleId`.
- **Selectors Used**: `proposal-page`, `review-row-*`, `review-inspector`, `review-correct`, `proposal-apply-results`, `apply-result-*`, `apply-retry-*`, `review-failed`, `mapping-apply-failure`, `mapping-apply-failure-text`, `mapping-apply-failure-retry`, `review-blocked-fix-*`, `review-mapping-in-use-callout`
- **Invariants Verified**: a change a mapping rule names fails alone (`mapping_in_use`) and changes nothing; a blocked failure offers the rule's fixes, never a bare retry.

### Test Case 2: Remove rule from the failure, then Retry with its fixes applies both

- **Preconditions**: as Test Case 1, after its step 1 state (blocked in `apply-result-${deleteOpId}`).
- **Steps / Expected Result**:
  1. In `apply-result-${deleteOpId}`, click `review-blocked-fix-0-remove`.
  2. `mapping-apply-failure` in `apply-result-${deleteOpId}` reaches `data-state="fixed"`; its `mapping-apply-failure-text` contains `Seq 1 of this proposal fixes them; retrying applies it first.`; `review-blocked-fix-0` has count 0 inside it; `mapping-apply-failure-retry` has text `Retry with its fixes`. The inspector's `review-failed` > `mapping-apply-failure` also has `data-state="fixed"`.
  3. API: the proposal has two operations; seq 1 (`fixOpId`) is `pending`, `op` `delete`, `kind` `mapping_rule`, `target_id` `ruleId`; the delete's `mapping_in_use.uses[0].fixed_by_seq` is 1. `review-row-${fixOpId}` is visible.
  4. Click `mapping-apply-failure-retry` in `apply-result-${deleteOpId}`.
  5. `expect.poll` on the proposal until both operations are `applied`; then no operation is `failed`, `status` is `done`, seqs are still `[0, 1]` for `[deleteOpId, fixOpId]`.
  6. `apply-result-${deleteOpId}` no longer contains `mapping-apply-failure` (count 0). `GET /api/mappings/${mappingId}` has `rules` length 0; `/api/classes/${sourceClass.id}` is 404.
- **Selectors Used**: `apply-result-*`, `review-blocked-fix-*`, `mapping-apply-failure`, `mapping-apply-failure-text`, `mapping-apply-failure-retry`, `review-inspector`, `review-failed`, `review-row-*`
- **Invariants Verified**: a fix is added to the same proposal at the seq the server gives; a failure reads its state from the proposal now; applied together, the blocked change runs after its fix even at a later seq, and no seq moves.

### Test Case 3: A rule fixed outside the proposal clears the failure; Retry applies it

- **Preconditions**: as Test Case 1, after the shared apply (failed, blocked).
- **Steps / Expected Result**:
  1. Through the API, fix the rule outside this proposal: `POST /api/proposals` on `sourceTaxonomy.id` (`source: "user"`, title `E2E remove rule elsewhere`) with one operation `{ seq: 1, op: "delete", kind: "mapping_rule", target_id: ruleId }`, then `POST /api/proposals/{id}/apply` with its operation id; record `ruleProposalId` for cleanup. Read it back: the operation is `applied`; `GET /api/mappings/${mappingId}` has `rules` length 0.
  2. `page.reload()`; wait for `proposal-page`; click `review-row-${deleteOpId}` (`aria-selected="true"`). (The apply results panel is not shown after a reload; this case uses the inspector.)
  3. In `review-inspector` > `review-failed`: `mapping-apply-failure` has `data-state="clear"`; `mapping-apply-failure-text` contains `Nothing names it any more`; `review-blocked-fixes` has count 0; `mapping-apply-failure-retry` has text `Retry`.
  4. Click `mapping-apply-failure-retry`. `expect.poll` until the delete is `applied`; the proposal `status` is `done`; `/api/classes/${sourceClass.id}` is 404. `review-failed` has count 0 in the inspector.
- **Selectors Used**: `proposal-page`, `review-row-*`, `review-inspector`, `review-failed`, `mapping-apply-failure`, `mapping-apply-failure-text`, `mapping-apply-failure-retry`, `review-blocked-fixes`
- **Invariants Verified**: a failed operation's mapping uses are recomputed on read; once nothing names the entity the failure offers a plain Retry and the apply succeeds.

### Test Case 4: A rule of another taxonomy links to the taxonomy that owns it

- **Preconditions**: `seedBlockedDelete(page, { deleteSeq: 0, on: "target" })`; shared step Apply the delete alone.
- **Steps / Expected Result**:
  1. In `apply-result-${deleteOpId}` and in `review-inspector` > `review-failed`: `mapping-apply-failure` has `data-state="blocked"`; `review-blocked-fix-0-elsewhere` is visible; `review-blocked-fix-0-remove` and `review-blocked-fix-0-edit` have count 0; `mapping-apply-failure-retry` has count 0. `apply-retry-${deleteOpId}` has count 0.
  2. `review-blocked-fix-0-owner-taxonomy` (inspector) has `href` `/app/schema/taxonomies/${sourceTaxonomy.id}` and text `E2E Blocked Source` (seeded title).
  3. `review-blocked-fix-0-mapping` (inspector) has `href` `/app/schema/mappings/${mappingId}?rule=${ruleId}` and text `Open the rule`.
  4. Click `review-blocked-fix-0-owner-taxonomy` in the inspector; `expect(page).toHaveURL` ends with `/app/schema/taxonomies/${sourceTaxonomy.id}`.
  5. API: the delete is still `failed`, `targetClass` still exists, the rule is unchanged, and the proposal has one operation (nothing was amended).
- **Selectors Used**: `apply-result-*`, `apply-retry-*`, `review-inspector`, `review-failed`, `mapping-apply-failure`, `mapping-apply-failure-retry`, `review-blocked-fix-*` (`-0-elsewhere`, `-0-owner-taxonomy`, `-0-mapping`, `-0-remove`, `-0-edit`)
- **Invariants Verified**: a proposal on one taxonomy never changes another taxonomy's rules; the failure names where the fix belongs.

## Coverage Analysis

### CRUD Coverage

- **Class**: Delete (applied in TC2 and TC3; refused in TC1 and TC4). Read via `GET /api/classes/{id}`.
- **MappingRule**: Delete through the amend (TC2) and through a second proposal (TC3); Read via `GET /api/mappings/{id}`.
- **ChangeProposal / ProposedOperation**: Create (API), Update (amend, TC2), apply and retry (UI), Read (API and page).
- **Taxonomy / Scheme / Mapping**: Create in setup only; Read through links (TC4).

### Edge Cases

- Fix at a later seq than the blocked delete (TC2): the server runs it first.
- State recomputed after an outside change, across a reload (TC3).
- Reference integrity across taxonomies: a rule owned elsewhere is not fixable here (TC4).
- Concurrency (version mismatch) and cascade deletes: out of scope for this issue.

### Cleanup (afterEach)

Describe-scoped ids, each reset to `null` before its call, reverted in this order, then `clearTestData(page)`:

1. `blockedProposalId`: `undoProposal` (e2e/fixtures/api-client.ts: withdraws an open proposal, reverts a decided one by applying its reversal) when one of its operations is `applied` (TC2, TC3: restores the class, and the rule when TC2 deleted it). In TC1 and TC4 it applied nothing, so there is nothing to revert and it is skipped.
2. `ruleProposalId` (TC3): revert, restoring the rule (same rule: only when it applied something).
3. `seedProposalId`: revert, removing the mapping and its rule.

### Anti-Pattern Validations

- ✓ No fixed timeouts without conditions: waits are on testids, `data-state`, `aria-selected`, URL and `expect.poll` on the API.
- ✓ No hardcoded UUIDs: ids come from factories, `result_entity_id` and `GET /api/proposals/{id}`.
- ✓ No invented selectors: all are registered (`review-blocked-fix-*` names fixed, elsewhere with owner-taxonomy and mapping links, remove, edit).
- ✓ No vacuous assertions: each zero-count check sits beside a positive one in the same container.
- ✓ No text-based selectors for mutable content: elements are found by testid; text is asserted only for fixed app strings and seeded titles.

## Open Questions

No selector is missing. For the generator:

1. **Revert of an open proposal with a failed operation** (TC1, TC4 cleanup): the existing spec assumes revert rejects open operations; confirm a `failed` one is handled too on the first run, and report rather than swallow a 409.
2. **`ux/e2e/documentation/app-context.md` does not exist** in this repo (only `legacy/legacy_ux/...`); invariants here are taken from the #1753/#1865/#1869 behaviour and the sibling spec, as `review-blocked-rule-fixes.md` does.

## Factory Usage

From `../../fixtures/test-helpers`: `createTaxonomy`, `createConceptScheme`, `createClass`, `clearTestData`. `apiRequest` from `../../fixtures/api-client` for proposals and mappings; `page.request.get` for the class 404 check. No new factories.
