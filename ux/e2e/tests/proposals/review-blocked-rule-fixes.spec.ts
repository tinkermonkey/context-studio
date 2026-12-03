import type { Locator, Page } from "@playwright/test";
import { test, expect } from "../../fixtures/app-test";
import { apiRequest } from "../../fixtures/api-client";
import {
  clearTestData,
  createClass,
  createConceptScheme,
  createTaxonomy,
} from "../../fixtures/test-helpers";

/**
 * Unblocking a delete from review (#1865). A proposal that deletes a class a
 * mapping rule names is blocked (mapping_in_use, #1753). Selecting it on the
 * review page lists the rule with the server's suggested fixes: Point at
 * <entity> (one per replacement candidate), Remove rule and Edit rule. Each
 * amends this proposal at the seq the server gives, and the rule then reads as
 * fixed. Applied together, the delete runs after its fix even when the fix's
 * seq is later.
 * Plan: e2e/documentation/specs/review-blocked-rule-fixes.md
 *
 * No LLM call is made. The mapping and its rule are seeded through the public
 * API and applied; the blocked proposal is created through the API; every
 * action on the page hits the real isolated backend.
 */

const API_BASE = "http://localhost:8888";

interface SuggestedFix {
  kind: string;
  basis?: string | null;
  replacement_id?: string | null;
  in_this_proposal: boolean;
  operation: { seq?: number; [key: string]: unknown };
}

interface MappingUse {
  mapping_id: string;
  rule_id?: string | null;
  role: string;
  owner_taxonomy_id: string;
  fixed_by_seq?: number | null;
  suggested_fixes?: SuggestedFix[];
}

interface ProposedOperation {
  id: string;
  seq: number;
  op: string;
  kind: string;
  status: string;
  target_id?: string | null;
  rationale?: string | null;
  fields?: Record<string, unknown>;
  result_entity_id?: string | null;
  mapping_in_use?: { uses: MappingUse[] } | null;
}

interface ChangeProposal {
  id: string;
  taxonomy_id: string;
  title: string;
  status: string;
  operations: ProposedOperation[];
}

interface MappingRule {
  id: string;
  kind: string;
  params: { source_class?: string; target_class?: string };
}

interface MappingDetail {
  id: string;
  rules: MappingRule[];
}

async function readProposal(page: Page, id: string) {
  return apiRequest<ChangeProposal>(page, `/api/proposals/${id}`);
}

function bySeq(proposal: ChangeProposal): ProposedOperation[] {
  return [...proposal.operations].sort((a, b) => a.seq - b.seq);
}

/**
 * An entity picker's options. Heimdall portals the picker's listbox to the
 * body, outside the picker; its combobox names the listbox by aria-controls.
 */
async function pickerOptions(picker: Locator): Promise<Locator> {
  const combobox = picker.getByRole("combobox");
  await expect(combobox).toHaveAttribute("aria-controls", /.+/);
  const listId = await combobox.getAttribute("aria-controls");
  return picker.page().locator(`[id="${listId}"]`).getByRole("option");
}

/** Select ▾ All ready, then Accept selected: both operations, in one apply. */
async function acceptAllReady(page: Page, expected: number) {
  await page.getByTestId("review-bulk-select").click();
  const ready = page.getByTestId("review-bulk-select-menu").getByTestId("review-bulk-select-ready");
  await expect(ready).toHaveText(`All ready · ${expected}`);
  await ready.click();
  await expect(page.getByTestId("proposal-selection-bar")).toBeVisible();
  await expect(page.getByTestId("proposal-selection-count")).toHaveText(`${expected} selected`);
  await page.getByTestId("proposal-selection-accept").click();
}

/** Poll the proposal until every operation is applied. */
async function waitForAllApplied(page: Page, proposalId: string) {
  await expect
    .poll(async () => (await readProposal(page, proposalId)).operations.map((o) => o.status))
    .toEqual(["applied", "applied"]);
}

async function classStatus(page: Page, classId: string): Promise<number> {
  const response = await page.request.get(`${API_BASE}/api/classes/${classId}`);
  return response.status();
}

test.describe("Unblock a delete from review", () => {
  // Proposals have no delete route and clearTestData does not drain mappings;
  // the blocked proposal is reverted first, so the rule exists again, then the seed.
  let blockedProposalId: string | null = null;
  let seedProposalId: string | null = null;

  test.afterEach(async ({ page }) => {
    if (blockedProposalId) {
      const id = blockedProposalId;
      blockedProposalId = null;
      await apiRequest(page, `/api/proposals/${id}/revert`, { method: "POST" });
    }
    if (seedProposalId) {
      const id = seedProposalId;
      seedProposalId = null;
      await apiRequest(page, `/api/proposals/${id}/revert`, { method: "POST" });
    }
    await clearTestData(page);
  });

  /**
   * A mapping with one element rule naming Persona (a child of Analyst),
   * applied, and an open proposal deleting Persona at deleteSeq, guarded
   * through the API before any UI step.
   */
  async function seedBlockedDelete(page: Page, deleteSeq: number) {
    const sourceTaxonomy = await createTaxonomy(page, { title: "E2E Blocked Source" });
    const sourceScheme = await createConceptScheme(page, sourceTaxonomy.id, {
      title: "E2E Blocked Source Layer",
    });
    const parentClass = await createClass(page, sourceScheme.id, {
      title: "E2E Blocked Analyst",
    });
    const sourceClass = await createClass(page, sourceScheme.id, {
      title: "E2E Blocked Persona",
      parent_class_id: parentClass.id,
    });
    const otherSource = await createClass(page, sourceScheme.id, {
      title: "E2E Blocked Auditor",
    });
    const targetTaxonomy = await createTaxonomy(page, { title: "E2E Blocked Target" });
    const targetScheme = await createConceptScheme(page, targetTaxonomy.id, {
      title: "E2E Blocked Target Layer",
    });
    const targetClass = await createClass(page, targetScheme.id, { title: "E2E Blocked Person" });

    const seed = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: sourceTaxonomy.id,
        title: "E2E blocked seed",
        source: "user",
        operations: [
          {
            seq: 1,
            op: "create",
            kind: "mapping",
            ref: "e2e_map",
            fields: {
              identifier: "e2e_blocked_mapping",
              title: "E2E Persona as Person",
              target_taxonomy_id: targetTaxonomy.id,
            },
          },
          {
            seq: 2,
            op: "create",
            kind: "mapping_rule",
            fields: {
              mapping_id: "$e2e_map",
              kind: "element",
              params: { source_class: sourceClass.id, target_class: targetClass.id },
            },
          },
        ],
      },
    });
    seedProposalId = seed.id;
    const mappingOp = seed.operations.find((o) => o.kind === "mapping")!;
    const ruleOp = seed.operations.find((o) => o.kind === "mapping_rule")!;
    expect(mappingOp).toBeDefined();
    expect(ruleOp).toBeDefined();

    await apiRequest(page, `/api/proposals/${seed.id}/apply`, {
      method: "POST",
      body: { operation_ids: [mappingOp.id, ruleOp.id] },
    });

    const applied = await readProposal(page, seed.id);
    expect(applied.operations.map((o) => o.status)).toEqual(["applied", "applied"]);
    expect(applied.status).toBe("done");
    const mappingId = applied.operations.find((o) => o.id === mappingOp.id)!.result_entity_id!;
    const ruleId = applied.operations.find((o) => o.id === ruleOp.id)!.result_entity_id!;
    expect(mappingId).toEqual(expect.any(String));
    expect(ruleId).toEqual(expect.any(String));

    const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
    expect(mapping.rules).toHaveLength(1);
    expect(mapping.rules[0]).toMatchObject({
      id: ruleId,
      kind: "element",
      params: { source_class: sourceClass.id, target_class: targetClass.id },
    });

    const blocked = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: sourceTaxonomy.id,
        title: "E2E drop persona",
        source: "user",
        operations: [{ seq: deleteSeq, op: "delete", kind: "class", target_id: sourceClass.id }],
      },
    });
    blockedProposalId = blocked.id;

    // The block, through the API, before any UI step. The fix takes the
    // highest free seq ahead of the delete, else the next free one.
    const fixSeq = deleteSeq === 0 ? 1 : deleteSeq - 1;
    const read = await readProposal(page, blocked.id);
    expect(read.status).toBe("open");
    expect(read.operations).toHaveLength(1);
    const deleteOp = read.operations[0];
    expect(deleteOp).toMatchObject({
      seq: deleteSeq,
      op: "delete",
      kind: "class",
      target_id: sourceClass.id,
      status: "pending",
    });
    const uses = deleteOp.mapping_in_use?.uses ?? [];
    expect(uses).toHaveLength(1);
    expect(uses[0]).toMatchObject({
      rule_id: ruleId,
      role: "source_class",
      owner_taxonomy_id: sourceTaxonomy.id,
    });
    expect(uses[0].fixed_by_seq ?? null).toBeNull();
    const fixes = uses[0].suggested_fixes ?? [];
    const removals = fixes.filter((f) => f.kind === "delete_rule" && f.in_this_proposal);
    expect(removals).toHaveLength(1);
    expect(removals[0].operation.seq).toBe(fixSeq);
    const retargets = fixes.filter((f) => f.kind === "retarget_rule" && f.in_this_proposal);
    // Persona's parent is the one candidate: no successor, no same-named sibling.
    expect(retargets).toHaveLength(1);
    expect(retargets[0]).toMatchObject({ basis: "parent", replacement_id: parentClass.id });
    expect(retargets[0].operation.seq).toBe(fixSeq);

    return {
      sourceTaxonomy,
      sourceClass,
      parentClass,
      otherSource,
      targetClass,
      mappingId,
      ruleId,
      blockedProposalId: blocked.id,
      deleteOpId: deleteOp.id,
      fixSeq,
      retargetCount: retargets.length,
    };
  }

  test("Remove rule, then apply the delete with its fix", async ({ page }) => {
    const seeded = await seedBlockedDelete(page, 0);
    const { sourceClass, mappingId, ruleId, deleteOpId, retargetCount } = seeded;
    const proposalId = seeded.blockedProposalId;
    expect(seeded.fixSeq).toBe(1);

    await page.goto(`/app/proposals/${proposalId}`);
    await page.waitForLoadState("networkidle");
    await expect(page.getByTestId("proposal-page")).toBeVisible();
    const deleteRow = page.getByTestId(`review-row-${deleteOpId}`);
    await expect(deleteRow).toBeVisible();

    const inspector = page.getByTestId("review-inspector");
    const callout = inspector.getByTestId("review-mapping-in-use-callout");
    const fixes = inspector.getByTestId("review-blocked-fixes");
    const use = fixes.getByTestId("review-blocked-fix-0");
    const fixesError = page.getByTestId("review-blocked-fixes-error");
    let fixOpId = "";

    await test.step("A: the delete reads as blocked, with its rule and fixes", async () => {
      await expect(deleteRow.getByTestId(`operation-mapping-in-use-${deleteOpId}`)).toHaveText(
        "1 mapping rule use it",
      );
      await deleteRow.click();
      await expect(deleteRow).toHaveAttribute("aria-selected", "true");

      await expect(callout).toBeVisible();
      await expect(callout).toContainText("applying it fails until they are fixed");

      await expect(fixes).toBeVisible();
      await expect(use).toBeVisible();
      await expect(fixes.getByTestId("review-blocked-fix-1")).toHaveCount(0);
      await expect(use).toContainText(
        "element rule #1 of mapping e2e_blocked_mapping (source_class)",
      );

      const remove = use.getByTestId("review-blocked-fix-0-remove");
      await expect(remove).toBeEnabled();
      await expect(remove).toHaveText("Remove rule");
      const edit = use.getByTestId("review-blocked-fix-0-edit");
      await expect(edit).toBeEnabled();
      await expect(edit).toHaveText("Edit rule");

      // One button per retarget candidate the server offers (Persona's parent).
      expect(retargetCount).toBe(1);
      await expect(use.getByTestId(`review-blocked-fix-0-retarget-${retargetCount}`)).toHaveCount(
        0,
      );
      await expect(use.getByTestId("review-blocked-fix-0-retarget-0")).toBeVisible();

      await expect(use.getByTestId("review-blocked-fix-0-fixed")).toHaveCount(0);
      await expect(use.getByTestId("review-blocked-fix-0-elsewhere")).toHaveCount(0);
      await expect(use.getByTestId("review-blocked-fix-0-closed")).toHaveCount(0);
      await expect(fixesError).toHaveCount(0);
    });

    await test.step("B: Remove rule adds the delete_rule fix at seq 1", async () => {
      await use.getByTestId("review-blocked-fix-0-remove").click();

      const fixed = use.getByTestId("review-blocked-fix-0-fixed");
      await expect(fixed).toHaveText("Fixed by operation #1, which applies first.");
      await expect(use.getByTestId("review-blocked-fix-0-remove")).toHaveCount(0);
      await expect(use.getByTestId("review-blocked-fix-0-edit")).toHaveCount(0);
      await expect(fixesError).toHaveCount(0);
      await expect(callout).toContainText("this proposal fixes each of them first");

      const proposal = await readProposal(page, proposalId);
      expect(proposal.status).toBe("open");
      const ops = bySeq(proposal);
      expect(ops).toHaveLength(2);
      expect(ops.map((o) => o.status)).toEqual(["pending", "pending"]);
      expect(ops[0]).toMatchObject({ id: deleteOpId, seq: 0, op: "delete", kind: "class" });
      expect(ops[1]).toMatchObject({
        seq: 1,
        op: "delete",
        kind: "mapping_rule",
        target_id: ruleId,
      });
      fixOpId = ops[1].id;
      expect(ops[0].mapping_in_use?.uses[0].fixed_by_seq).toBe(1);

      await expect(page.getByTestId(`review-row-${fixOpId}`)).toBeVisible();

      // An amend, not an edit: the stored rule is untouched.
      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules.map((r) => r.id)).toContain(ruleId);
    });

    await test.step("C: apply both; the delete runs after its fix", async () => {
      await acceptAllReady(page, 2);
      await waitForAllApplied(page, proposalId);

      const proposal = await readProposal(page, proposalId);
      expect(proposal.status).toBe("done");
      expect(proposal.operations.some((o) => o.status === "failed")).toBe(false);
      // No seq moved.
      const ops = bySeq(proposal);
      expect(ops.map((o) => [o.id, o.seq])).toEqual([
        [deleteOpId, 0],
        [fixOpId, 1],
      ]);

      await expect(page.getByTestId("proposal-tally")).toHaveText("All 2 decided");
      await expect(page.getByTestId("proposal-decided-counts")).toHaveText(
        "2 applied · 0 rejected",
      );

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules).toHaveLength(0);
      expect(await classStatus(page, sourceClass.id)).toBe(404);
    });
  });

  test("Edit rule opens the drawer on this proposal and adds the update at the fix seq", async ({
    page,
  }) => {
    const seeded = await seedBlockedDelete(page, 1);
    const { sourceClass, otherSource, targetClass, mappingId, ruleId, deleteOpId } = seeded;
    const proposalId = seeded.blockedProposalId;
    expect(seeded.fixSeq).toBe(0);

    await page.goto(`/app/proposals/${proposalId}`);
    await page.waitForLoadState("networkidle");
    await expect(page.getByTestId("proposal-page")).toBeVisible();
    const deleteRow = page.getByTestId(`review-row-${deleteOpId}`);
    await deleteRow.click();
    await expect(deleteRow).toHaveAttribute("aria-selected", "true");

    const inspector = page.getByTestId("review-inspector");
    const use = inspector.getByTestId("review-blocked-fix-0");
    const edit = use.getByTestId("review-blocked-fix-0-edit");
    await expect(edit).toBeEnabled();

    const drawer = page.getByTestId("propose-mapping-change");
    const editor = drawer.getByTestId("rule-editor");
    let editOpId = "";

    await test.step("A: the drawer opens in target mode, prefilled with the rule", async () => {
      await edit.click();
      await expect(drawer).toBeVisible();
      await expect(drawer).toHaveAttribute("role", "dialog");
      await expect(drawer).toHaveAccessibleName(/^Propose a change to element rule #1/);

      await expect(drawer.getByTestId("propose-mapping-change-target")).toHaveText(
        "Adds to this proposal as operation #0, ahead of the change it unblocks.",
      );
      await expect(drawer.getByTestId("propose-mapping-change-proposal")).toHaveCount(0);
      await expect(drawer.getByTestId("propose-mapping-change-title")).toHaveCount(0);
      await expect(drawer.getByTestId("propose-mapping-change-submit")).toHaveText(
        "Add to the proposal",
      );

      await expect(drawer.getByTestId("propose-mapping-change-before-source-chip")).toHaveText(
        "E2E Blocked Persona",
      );
      await expect(drawer.getByTestId("propose-mapping-change-before-target-chip")).toHaveText(
        "E2E Blocked Person",
      );

      await expect(editor).toHaveAttribute("data-kind", "element");
      // The pickers are disabled until /choices loads.
      await expect(editor.getByTestId("rule-editor-source_class-remove")).toBeEnabled();
      await expect(editor.getByTestId("rule-editor-source_class-picked")).toHaveAttribute(
        "data-entity-id",
        sourceClass.id,
      );
      await expect(editor.getByTestId("rule-editor-target_class-picked")).toHaveAttribute(
        "data-entity-id",
        targetClass.id,
      );
    });

    await test.step("B: point the rule at another source class and submit", async () => {
      await editor.getByTestId("rule-editor-source_class-remove").click();
      await expect(editor.getByTestId("rule-editor-source_class-picked")).toHaveCount(0);
      const sourceInput = editor.getByTestId("rule-editor-source_class-input");
      await expect(sourceInput).toBeVisible();

      // Click the option; Escape in a picker would close the whole drawer.
      await sourceInput.getByRole("combobox").fill("Auditor");
      const options = await pickerOptions(sourceInput);
      await options.filter({ hasText: "E2E Blocked Auditor" }).click();

      await expect(editor.getByTestId("rule-editor-source_class-picked")).toHaveAttribute(
        "data-entity-id",
        otherSource.id,
      );
      await expect(drawer.getByTestId("propose-mapping-change-after-source-chip")).toHaveText(
        "E2E Blocked Auditor",
      );
      await expect(drawer.getByTestId("propose-mapping-change-after-target-chip")).toHaveText(
        "E2E Blocked Person",
      );

      await drawer
        .getByTestId("propose-mapping-change-rationale")
        .fill("E2E: auditors replace personas");
      await drawer.getByTestId("propose-mapping-change-submit").click();

      // Target mode closes on success, with no done callout.
      await expect(drawer).toHaveCount(0);
    });

    await test.step("C: the rule reads as fixed; the update is at seq 0", async () => {
      await expect(use.getByTestId("review-blocked-fix-0-fixed")).toHaveText(
        "Fixed by operation #0, which applies first.",
      );
      await expect(use.getByTestId("review-blocked-fix-0-edit")).toHaveCount(0);
      await expect(inspector.getByTestId("review-mapping-in-use-callout")).toContainText(
        "this proposal fixes each of them first",
      );
      await expect(page.getByTestId("review-blocked-fixes-error")).toHaveCount(0);

      const proposal = await readProposal(page, proposalId);
      expect(proposal.status).toBe("open");
      const ops = bySeq(proposal);
      expect(ops).toHaveLength(2);
      expect(ops.map((o) => o.status)).toEqual(["pending", "pending"]);
      expect(ops[1]).toMatchObject({ id: deleteOpId, seq: 1, op: "delete", kind: "class" });
      expect(ops[0]).toMatchObject({
        seq: 0,
        op: "update",
        kind: "mapping_rule",
        target_id: ruleId,
        rationale: "E2E: auditors replace personas",
      });
      expect(ops[0].fields).toEqual({
        params: { source_class: otherSource.id, target_class: targetClass.id },
      });
      editOpId = ops[0].id;
      expect(ops[1].mapping_in_use?.uses[0].fixed_by_seq).toBe(0);

      await expect(page.getByTestId(`review-row-${editOpId}`)).toBeVisible();

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules.find((r) => r.id === ruleId)?.params.source_class).toBe(sourceClass.id);
    });

    await test.step("D: apply both; the rule now names the other class", async () => {
      await acceptAllReady(page, 2);
      await waitForAllApplied(page, proposalId);
      expect((await readProposal(page, proposalId)).status).toBe("done");

      await expect(page.getByTestId("proposal-tally")).toHaveText("All 2 decided");

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules).toHaveLength(1);
      expect(mapping.rules[0].id).toBe(ruleId);
      expect(mapping.rules[0].params).toEqual({
        source_class: otherSource.id,
        target_class: targetClass.id,
      });
      expect(await classStatus(page, sourceClass.id)).toBe(404);
    });
  });

  test("Point at the parent class retargets the rule at the fix seq", async ({ page }) => {
    const seeded = await seedBlockedDelete(page, 1);
    const { sourceClass, parentClass, targetClass, mappingId, ruleId, deleteOpId } = seeded;
    const proposalId = seeded.blockedProposalId;
    expect(seeded.fixSeq).toBe(0);

    await page.goto(`/app/proposals/${proposalId}`);
    await page.waitForLoadState("networkidle");
    await expect(page.getByTestId("proposal-page")).toBeVisible();
    const deleteRow = page.getByTestId(`review-row-${deleteOpId}`);
    await deleteRow.click();
    await expect(deleteRow).toHaveAttribute("aria-selected", "true");

    const inspector = page.getByTestId("review-inspector");
    const use = inspector.getByTestId("review-blocked-fix-0");
    const retarget = use.getByTestId("review-blocked-fix-0-retarget-0");
    let retargetOpId = "";

    await test.step("A: the parent is offered, with why, and nothing is picked", async () => {
      await expect(retarget).toBeEnabled();
      // The name comes from the mapping's choices once they load.
      await expect(retarget).toHaveText("Point at E2E Blocked Analyst");
      await expect(use.getByTestId("review-blocked-fix-0-retarget-0-why")).toHaveText(
        /^The parent class/,
      );
      await expect(use.getByTestId("review-blocked-fix-0-retarget-1")).toHaveCount(0);

      // Nothing is pre-selected: the use is not fixed and the proposal holds only the delete.
      await expect(use.getByTestId("review-blocked-fix-0-fixed")).toHaveCount(0);
      await expect(use.getByTestId("review-blocked-fix-0-remove")).toBeEnabled();
      await expect(use.getByTestId("review-blocked-fix-0-edit")).toBeEnabled();
      const proposal = await readProposal(page, proposalId);
      expect(proposal.operations).toHaveLength(1);
    });

    await test.step("B: clicking it adds the retarget at seq 0", async () => {
      await retarget.click();

      await expect(use.getByTestId("review-blocked-fix-0-fixed")).toHaveText(
        "Fixed by operation #0, which applies first.",
      );
      await expect(use.getByTestId("review-blocked-fix-0-retarget-0")).toHaveCount(0);
      await expect(page.getByTestId("review-blocked-fixes-error")).toHaveCount(0);
      await expect(inspector.getByTestId("review-mapping-in-use-callout")).toContainText(
        "this proposal fixes each of them first",
      );

      const proposal = await readProposal(page, proposalId);
      expect(proposal.status).toBe("open");
      const ops = bySeq(proposal);
      expect(ops).toHaveLength(2);
      expect(ops.map((o) => o.status)).toEqual(["pending", "pending"]);
      expect(ops[1]).toMatchObject({ id: deleteOpId, seq: 1, op: "delete", kind: "class" });
      expect(ops[0]).toMatchObject({
        seq: 0,
        op: "update",
        kind: "mapping_rule",
        target_id: ruleId,
        fields: { params: { source_class: parentClass.id } },
      });
      retargetOpId = ops[0].id;
      expect(ops[1].mapping_in_use?.uses[0].fixed_by_seq).toBe(0);

      await expect(page.getByTestId(`review-row-${retargetOpId}`)).toBeVisible();

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules.find((r) => r.id === ruleId)?.params.source_class).toBe(sourceClass.id);
    });

    await test.step("C: apply both; the rule names the parent, Persona is gone", async () => {
      await acceptAllReady(page, 2);
      await waitForAllApplied(page, proposalId);
      expect((await readProposal(page, proposalId)).status).toBe("done");

      await expect(page.getByTestId("proposal-tally")).toHaveText("All 2 decided");

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules).toHaveLength(1);
      expect(mapping.rules[0].id).toBe(ruleId);
      expect(mapping.rules[0].params).toEqual({
        source_class: parentClass.id,
        target_class: targetClass.id,
      });
      expect(await classStatus(page, sourceClass.id)).toBe(404);
    });
  });
});
