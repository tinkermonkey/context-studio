# Test Plan: Start the Fix on the Owning Taxonomy (issue #1866)

## Overview

A class delete proposed on one taxonomy can be blocked by a mapping rule that belongs to a mapping owned by another taxonomy (the mapping's source). That proposal can't change the rule (#1869). Since #1866 the rule's row in `BlockedChangeFixes` (`review-blocked-fix-<i>`) does more than link to the owner: while no open proposal on the owning taxonomy fixes the rule, it shows a group `review-blocked-fix-<i>-start` (`role="group"`, `aria-label="Start a proposal on <owner title>"`) with the rule's suggested fixes as buttons (`-start-remove`, `-start-retarget-N`, ...). A click sends the fix's operation to `POST /api/proposals/rule-fixes`, which adds it to the owning taxonomy's newest open proposal or starts a new one (title `Fix mapping rules for '<blocked title>'`, rationale naming the blocked proposal). The callout `review-blocked-fixes-started` reads `Started proposal <title>` (new) or `Added the fix to proposal <title>` (existing), with the link `review-blocked-fixes-started-proposal`. The blocked proposal is re-read: each mapping use now carries `fixed_elsewhere`, computed on every read, and the row shows `review-blocked-fix-<i>-waiting` (`data-state` = the fix operation's status) with the link `-waiting-proposal`, and no start group. Once the owner proposal's fix is applied, nothing names the class: the delete is no longer blocked and applies.

Two scenarios: (1) start from the review inspector of a **pending** blocked delete, where a new proposal is created; (2) start from a **failed** apply (`MappingApplyFailure`), where the owning taxonomy already has an open proposal and the fix is added to it. No LLM call is made. Setup reuses `seedBlockedDelete(page, { deleteSeq: 0, on: "target" })` from `ux/e2e/tests/proposals/apply-failure-points-to-fix.spec.ts` (and its plan `apply-failure-points-to-fix.md`): the mapping and its element rule are seeded on `sourceTaxonomy` ("E2E Blocked Source") and applied through the API, and the blocked proposal ("E2E drop persona") deletes `targetClass` on `targetTaxonomy`. Copy the helpers (`readProposal`, `bySeq`, `classStatus`, `revertIfApplied`, `applyDeleteAlone`, the response interfaces) into the new spec; extend `MappingUse` with `fixed_elsewhere` and `SuggestedFix` with `taxonomy_id`, `ChangeProposal` with `rationale`; have `seedBlockedDelete` also return `parentClass` (Test Case 2 needs it).

## Scope

- **Entities involved**: Taxonomy (source = owner, target), ConceptScheme, Class, Mapping, MappingRule (`element`), ChangeProposal (`id`, `taxonomy_id`, `title`, `status`, `rationale`, `operations`), ProposedOperation (`id`, `seq`, `op`, `kind`, `target_id`, `status`, `reason`, `mapping_in_use.uses[]`), MappingUse (`rule_id`, `role`, `owner_taxonomy_id`, `owner_taxonomy_title`, `fixed_by_seq`, `fixed_elsewhere`, `suggested_fixes[]`), SuggestedFix (`kind`, `taxonomy_id`, `in_this_proposal`, `operation`), FixElsewhereResponse (`proposal_id`, `proposal_title`, `proposal_status`, `seq`, `operation_status`), RuleFixesResponse (`created`, `proposal`)
- **Pages involved**: `/app/proposals/$proposalId`
- **External dependencies** (isolated backend :8888):
  - Seed: factories (`createTaxonomy`, `createConceptScheme`, `createClass`), `POST /api/proposals`, `POST /api/proposals/{id}/apply`
  - Page: `GET /api/proposals/{id}`, `POST /api/proposals/rule-fixes` (the start buttons), `POST /api/proposals/{id}/apply` (Accept, Retry)
  - Verify / owner apply: `GET /api/proposals/{id}`, `POST /api/proposals/{id}/apply` (the owner proposal, through the API), `GET /api/mappings/{id}`, `page.request.get` of `/api/classes/{id}`
- **DB state**: `fixtures/app-test` runs `clearTestData` before each test; mappings and proposals need the reverts in Cleanup.

## Shared Test Data

`seedBlockedDelete(page, { deleteSeq: 0, on: "target" })` as in the sibling spec, plus these guards on the blocked delete (`deleteOpId`, `pending`), through the API before any UI step:

- `mapping_in_use.uses` has length 1: `rule_id` `ruleId`, `role` `target_class`, `owner_taxonomy_id` `sourceTaxonomy.id`, `owner_taxonomy_title` `E2E Blocked Source`, `fixed_by_seq` null, `fixed_elsewhere` null (or absent).
- `suggested_fixes` contains exactly one `delete_rule` fix, with `in_this_proposal` false, `taxonomy_id` `sourceTaxonomy.id`, and `operation` matching `{ op: "delete", kind: "mapping_rule", target_id: ruleId }`. (The target class has no parent and no same-named class, so no retarget is expected; the plan does not depend on that: it only clicks `-start-remove`.)

Scoping: in the failed state `review-blocked-fixes` renders twice (apply results row and inspector). Every `review-blocked-fix-*` / `review-blocked-fixes-*` / `mapping-apply-failure*` lookup is scoped to `review-inspector` (Test Case 1), or to `review-inspector` > `review-failed` / `apply-result-${deleteOpId}` (Test Case 2); never page-wide.

Owner title used below: `OWNER_TITLE = "Fix mapping rules for 'E2E drop persona'"` (the service's title for a new proposal: `Fix mapping rules for '<blocked title>'`).

## Test Cases

### Test Case 1: From a pending blocked delete, start the fix on the owning taxonomy; once it lands the delete applies

- **Preconditions**: `seedBlockedDelete(page, { deleteSeq: 0, on: "target" })` with the guards above. No open proposal exists on `sourceTaxonomy` (the seed proposal is `done`).
- **Steps / Expected Result**:
  1. **A: the rule offers Start a proposal on the owner.** Go to `/app/proposals/${blockedProposalId}`, wait for `proposal-page`, click `review-row-${deleteOpId}` (assert `aria-selected="true"`). In `review-inspector`:
     - `review-mapping-in-use-callout` is visible; `review-blocked-fixes` is visible; `review-blocked-fix-0` visible, `review-blocked-fix-1` count 0.
     - `review-blocked-fix-0-elsewhere` is visible; `review-blocked-fix-0-owner-taxonomy` has text `E2E Blocked Source`.
     - `review-blocked-fix-0-start` is visible, has `role="group"` and `aria-label="Start a proposal on E2E Blocked Source"`.
     - Inside it, `review-blocked-fix-0-start-remove` is enabled with text `Remove rule`.
     - `review-blocked-fix-0-remove`, `review-blocked-fix-0-edit` and `review-blocked-fix-0-waiting` have count 0; `review-blocked-fixes-started` count 0.
  2. **B: start it.** Click `review-blocked-fix-0-start-remove`.
     - `review-blocked-fixes-started` (in the inspector) is visible and contains `Started proposal` and `OWNER_TITLE`; `review-blocked-fixes-start-error` count 0.
     - `expect.poll` on `GET /api/proposals/${blockedProposalId}` until `operations[0].mapping_in_use.uses[0].fixed_elsewhere?.proposal_id` is a string; record it as `ownerProposalId` (for cleanup, before further assertions).
     - `review-blocked-fixes-started-proposal` has `href` `/app/proposals/${ownerProposalId}` and text `OWNER_TITLE`.
  3. **C: the API records the owner proposal and the link.**
     - `GET /api/proposals/${ownerProposalId}`: `taxonomy_id` `sourceTaxonomy.id`, `status` `open`, `title` `OWNER_TITLE`, `rationale` contains `E2E drop persona` and `blockedProposalId`; one operation, matching `{ seq: 0, status: "pending", op: "delete", kind: "mapping_rule", target_id: ruleId }`.
     - The blocked delete's `uses[0].fixed_elsewhere` matches `{ proposal_id: ownerProposalId, proposal_title: OWNER_TITLE, proposal_status: "open", seq: 0, operation_status: "pending" }`; `uses[0].suggested_fixes` is `[]`; the delete is still `pending`.
     - `GET /api/mappings/${mappingId}` still lists `ruleId` (nothing applied yet).
  4. **D: the rule shows what must land first.** In `review-inspector`:
     - `review-blocked-fix-0-waiting` is visible, `data-state="pending"`, contains `Must land first:` and `on E2E Blocked Source (open; its fix, operation #0, is pending)`.
     - `review-blocked-fix-0-waiting-proposal` has `href` `/app/proposals/${ownerProposalId}` and text `OWNER_TITLE`.
     - `review-blocked-fix-0-start` has count 0 (beside the positive `-waiting` check); `review-blocked-fix-0-elsewhere` is still visible.
     - `review-mapping-in-use-callout` contains `A proposal there fixes them: applying this fails until it lands.`
  5. **E: the owner proposal lands (API).** `POST /api/proposals/${ownerProposalId}/apply` with its one operation id. Read it back: the operation is `applied`, `status` `done`. `GET /api/mappings/${mappingId}` has `rules` length 0. `GET /api/proposals/${blockedProposalId}`: the delete is `pending` and `mapping_in_use` is null/absent.
  6. **F: after a reload the delete is no longer blocked and applies.** `page.reload()`, wait for `proposal-page`, click `review-row-${deleteOpId}` (`aria-selected="true"`). In `review-inspector`: `review-correct` is visible with text `Accept`; `review-mapping-in-use-callout` and `review-blocked-fixes` have count 0. Click `review-correct`. `expect.poll` on the blocked proposal until the delete's `status` is `applied`; then proposal `status` is `done`, no operation is `failed`, and `/api/classes/${targetClass.id}` is 404.
- **Selectors Used**: `proposal-page`, `review-row-*`, `review-inspector`, `review-correct`, `review-mapping-in-use-callout`, `review-blocked-fixes`, `review-blocked-fix-*` (`-0`, `-1`, `-0-elsewhere`, `-0-owner-taxonomy`, `-0-start`, `-0-start-remove`, `-0-remove`, `-0-edit`, `-0-waiting`, `-0-waiting-proposal`), `review-blocked-fixes-started`, `review-blocked-fixes-started-proposal`, `review-blocked-fixes-start-error`
- **Invariants Verified**: a proposal on one taxonomy never changes another taxonomy's rules (the fix goes to a proposal on the owner; the blocked proposal keeps one operation); with no open proposal on the owner a new one is created whose rationale names the blocked proposal; `fixed_elsewhere` is computed on read (it appears after the start and vanishes, with the whole use, after the owner applies); once nothing names the class, the delete applies.

### Test Case 2: From a failed apply, the fix is added to the owner's open proposal; once it lands Retry applies the delete

- **Preconditions**:
  - `seedBlockedDelete(page, { deleteSeq: 0, on: "target" })` with the guards above.
  - An open proposal already on the owner: `POST /api/proposals` on `sourceTaxonomy.id` (`source: "user"`, title `E2E owner open work`) with one operation `{ seq: 0, op: "update", kind: "class", target_id: parentClass.id, fields: { title: "E2E Blocked Analyst Renamed" } }`; record `ownerProposalId` for cleanup and `ownerWorkOpId`. Guard: it is `open`, its operation `pending`; the blocked delete's `fixed_elsewhere` is still null (that operation does not fix the rule) and its `delete_rule` fix is still suggested.
  - Shared step **Apply the delete alone** (`applyDeleteAlone`): the delete is `failed` with `reason` starting `mapping_in_use`.
- **Steps / Expected Result**:
  1. **A: both failures offer Start a proposal on the owner, and no Retry.** For each of `apply-result-${deleteOpId}` > `mapping-apply-failure` and `review-inspector` > `review-failed` > `mapping-apply-failure`:
     - `data-state="blocked"`; `mapping-apply-failure-text` contains `Once a proposal there fixes them and lands, this offers Retry.`
     - `review-blocked-fix-0-elsewhere` visible; `review-blocked-fix-0-start` visible with `aria-label="Start a proposal on E2E Blocked Source"`; `review-blocked-fix-0-start-remove` enabled; `review-blocked-fix-0-remove` count 0; `mapping-apply-failure-retry` count 0.
     - Page-wide `apply-retry-${deleteOpId}` count 0.
  2. **B: start it from the inspector; it is added to the open proposal.** Click `review-blocked-fix-0-start-remove` inside `review-inspector` > `review-failed`.
     - In that same `review-failed`: `review-blocked-fixes-started` contains `Added the fix to proposal` and `E2E owner open work`; `review-blocked-fixes-started-proposal` has `href` `/app/proposals/${ownerProposalId}`.
     - API: `GET /api/proposals/${ownerProposalId}` is `open` with two operations by seq: `[0]` is `ownerWorkOpId` (still `pending`), `[1]` matches `{ seq: 1, status: "pending", op: "delete", kind: "mapping_rule", target_id: ruleId }`; record its id as `ownerFixOpId`. No other proposal on `sourceTaxonomy` was created (the blocked delete's `fixed_elsewhere.proposal_id` is `ownerProposalId`). The blocked proposal still has exactly one operation, `failed`.
     - The blocked delete's `uses[0].fixed_elsewhere` matches `{ proposal_id: ownerProposalId, proposal_title: "E2E owner open work", proposal_status: "open", seq: 1, operation_status: "pending" }`.
  3. **C: the failure waits on it.** In both containers from step A: `mapping-apply-failure` still has `data-state="blocked"`; `review-blocked-fix-0-waiting` is visible with `data-state="pending"` and contains `E2E owner open work` and `operation #1`; `review-blocked-fix-0-waiting-proposal` has `href` `/app/proposals/${ownerProposalId}`; `review-blocked-fix-0-start` count 0; `mapping-apply-failure-retry` count 0.
  4. **D: only the owner's fix lands (API).** `POST /api/proposals/${ownerProposalId}/apply` with `operation_ids: [ownerFixOpId]`. Read back: `ownerFixOpId` is `applied`, `ownerWorkOpId` still `pending`, the proposal still `open`. `GET /api/mappings/${mappingId}` has `rules` length 0.
  5. **E: after a reload the failure is clear; Retry applies it.** `page.reload()`, wait for `proposal-page`, click `review-row-${deleteOpId}` (`aria-selected="true"`). In `review-inspector` > `review-failed` > `mapping-apply-failure`: `data-state="clear"`, `mapping-apply-failure-text` contains `Nothing names it any more`, `review-blocked-fixes` count 0, `mapping-apply-failure-retry` has text `Retry`. Click it. `expect.poll` until the delete is `applied`; blocked proposal `status` `done`; `/api/classes/${targetClass.id}` 404; `review-failed` count 0 in the inspector (with `review-inspector` visible).
- **Selectors Used**: `proposal-page`, `review-row-*`, `review-inspector`, `review-correct`, `proposal-apply-results`, `apply-result-*`, `apply-retry-*`, `review-failed`, `mapping-apply-failure`, `mapping-apply-failure-text`, `mapping-apply-failure-retry`, `review-blocked-fixes`, `review-blocked-fix-*` (`-0-elsewhere`, `-0-start`, `-0-start-remove`, `-0-remove`, `-0-waiting`, `-0-waiting-proposal`), `review-blocked-fixes-started`, `review-blocked-fixes-started-proposal`
- **Invariants Verified**: with an open proposal on the owner, a started fix is added to it at its next free seq (no second proposal); an operation there that doesn't fix the rule doesn't count as `fixed_elsewhere`; a failure on another taxonomy's rule offers no Retry until nothing names the entity; the failure state is read from the proposal as it is now (blocked while waiting, clear once the fix lands, even with the owner proposal still open).

## Coverage Analysis

### CRUD Coverage

- **ChangeProposal (owner taxonomy)**: Create through `POST /api/proposals/rule-fixes` from the UI (TC1), Update (fix added to an existing open proposal, TC2), Read (API and the waiting/started links), apply through the API (TC1 whole, TC2 one operation).
- **ChangeProposal (blocked)**: Create (API), apply from the UI (Accept TC1, Retry TC2), Read (`fixed_elsewhere`, `mapping_in_use`).
- **MappingRule**: Delete through the owner proposal (both); Read via `GET /api/mappings/{id}`.
- **Class**: Delete (applied in both, once unblocked); Update proposed but left pending (TC2 owner work); Read via `GET /api/classes/{id}`.
- **Taxonomy / Scheme / Mapping**: Create in setup only.

### Edge Cases

- New owner proposal vs. added to an open one (`created` true in TC1, false in TC2).
- An unrelated pending operation on the owner's open proposal does not count as a fix (TC2 guard) and stays pending after the fix lands (TC2 step D).
- `fixed_elsewhere` computed on read, across a reload (both).
- Reference integrity across taxonomies: the blocked proposal never gains an operation for the other taxonomy's rule (both).
- Not covered (kept to two scenarios): the Propose delete drawer's start (`ProposeDeleteDrawer`, `blocked_change` text), `-start-retarget-N`, `-waiting` with `data-state="failed"` (owner fix failed), and `review-blocked-fixes-start-error` (422, e.g. a blocked proposal on the same taxonomy; covered by the route test). Concurrency (version mismatch) and cascade deletes: out of scope.

### Cleanup (afterEach)

Describe-scoped ids, each reset to `null` before its call, reverted in this order, then `clearTestData(page)`:

1. `blockedProposalId`: `revertIfApplied` (both cases applied the delete; restores `targetClass`, which the rule revert then needs).
2. `ownerProposalId`: `revertIfApplied` (restores the rule; in TC2 the still-pending class update is left as is, as the sibling spec leaves open proposals).
3. `seedProposalId`: revert, removing the mapping and its rule.

If a test fails before the owner proposal applies, `revertIfApplied` skips it (nothing applied).

### Anti-Pattern Validations

- ✓ No fixed timeouts without conditions: waits are on testids, `data-state`, `aria-selected`, URL and `expect.poll` on the API.
- ✓ No hardcoded UUIDs: ids come from factories, `result_entity_id`, `fixed_elsewhere.proposal_id` and `GET /api/proposals/{id}`.
- ✓ No invented selectors: every selector is in `ux/selector-registry.yaml` (`review-blocked-fix-*` lists start, start-remove, waiting, waiting-proposal; `review-blocked-fixes-started`, `-started-proposal`, `-start-error` are registered by #1866).
- ✓ No vacuous assertions: each zero-count check sits beside a positive one in the same container.
- ✓ No text-based selectors for mutable content: elements are found by testid; text is asserted only for fixed app strings, seeded titles and the server-made owner title.

## Open Questions

No selector is missing. For the generator:

1. **Class update fields** (TC2 precondition): `{ title: ... }` is assumed to be an accepted `update` field for `kind: "class"`. If `POST /api/proposals` refuses it, use any other valid pending operation on `sourceTaxonomy` that does not touch the mapping or its rule; the case only needs an open proposal there.
2. **`ux/e2e/documentation/app-context.md` does not exist** in this repo; invariants are taken from #1866/#1869 behaviour, the route test `test_rule_fixes_start_a_proposal_on_the_owner_and_the_blocked_delete_names_it`, and the sibling spec.
3. **Re-read after the start**: `useProposeRuleFixes` invalidates through `invalidateOntology`; TC1 step D / TC2 step C assume this refetches the proposal page's query. If `-waiting` never appears without a reload, report it as a bug rather than adding a reload.

## Factory Usage

From `../../fixtures/test-helpers`: `createTaxonomy`, `createConceptScheme`, `createClass`, `clearTestData`. `apiRequest` from `../../fixtures/api-client` for proposals and mappings; `page.request.get` for the class 404 check. No new factories.
