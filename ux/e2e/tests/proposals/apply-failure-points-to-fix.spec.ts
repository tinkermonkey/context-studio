import type { Page } from "@playwright/test";
import { test, expect } from "../../fixtures/app-test";
import { apiRequest } from "../../fixtures/api-client";
import {
  clearTestData,
  createClass,
  createConceptScheme,
  createTaxonomy,
} from "../../fixtures/test-helpers";

/**
 * An apply failure points to the fix (#1869). Applying a class delete that a
 * mapping rule names fails with mapping_in_use (#1753). The failure, in the
 * apply results row and in the inspector's review-failed, reads its state from
 * the proposal as it is now: blocked (the rule's fixes, no Retry), fixed (Retry
 * with its fixes) or clear (Retry). A rule of another taxonomy links to the
 * taxonomy that owns it.
 * Plan: e2e/documentation/specs/apply-failure-points-to-fix.md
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
  owner_taxonomy_title?: string | null;
  fixed_by_seq?: number | null;
  suggested_fixes?: SuggestedFix[];
}

interface ProposedOperation {
  id: string;
  seq: number;
  op: string;
  kind: string;
  status: string;
  reason?: string | null;
  target_id?: string | null;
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

async function classStatus(page: Page, classId: string): Promise<number> {
  const response = await page.request.get(`${API_BASE}/api/classes/${classId}`);
  return response.status();
}

test.describe("An apply failure points to the fix", () => {
  // Proposals have no delete route and clearTestData does not drain mappings;
  // each proposal that applied something is reverted, newest first, then the seed.
  let blockedProposalId: string | null = null;
  let ruleProposalId: string | null = null;
  let seedProposalId: string | null = null;

  /** Revert a proposal that applied something; one that applied nothing has nothing to undo. */
  async function revertIfApplied(page: Page, id: string) {
    const proposal = await readProposal(page, id);
    if (proposal.operations.some((o) => o.status === "applied")) {
      await apiRequest(page, `/api/proposals/${id}/revert`, { method: "POST" });
    }
  }

  test.afterEach(async ({ page }) => {
    if (blockedProposalId) {
      const id = blockedProposalId;
      blockedProposalId = null;
      await revertIfApplied(page, id);
    }
    if (ruleProposalId) {
      const id = ruleProposalId;
      ruleProposalId = null;
      await revertIfApplied(page, id);
    }
    if (seedProposalId) {
      const id = seedProposalId;
      seedProposalId = null;
      await apiRequest(page, `/api/proposals/${id}/revert`, { method: "POST" });
    }
    await clearTestData(page);
  });

  /**
   * A mapping on the source taxonomy with one element rule (Persona as Person),
   * applied, and an open proposal deleting the class the rule names on `on`'s
   * side at deleteSeq, guarded through the API before any UI step.
   */
  async function seedBlockedDelete(
    page: Page,
    { deleteSeq, on }: { deleteSeq: number; on: "source" | "target" },
  ) {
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

    const deletedClass = on === "source" ? sourceClass : targetClass;
    const blocked = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: on === "source" ? sourceTaxonomy.id : targetTaxonomy.id,
        title: "E2E drop persona",
        source: "user",
        operations: [{ seq: deleteSeq, op: "delete", kind: "class", target_id: deletedClass.id }],
      },
    });
    blockedProposalId = blocked.id;

    // The block, through the API, before any UI step.
    const read = await readProposal(page, blocked.id);
    expect(read.status).toBe("open");
    expect(read.operations).toHaveLength(1);
    const deleteOp = read.operations[0];
    expect(deleteOp).toMatchObject({
      seq: deleteSeq,
      op: "delete",
      kind: "class",
      target_id: deletedClass.id,
      status: "pending",
    });
    const uses = deleteOp.mapping_in_use?.uses ?? [];
    expect(uses).toHaveLength(1);
    // The rule belongs to the mapping seeded on the source taxonomy, whichever side is deleted.
    expect(uses[0]).toMatchObject({
      rule_id: ruleId,
      role: on === "source" ? "source_class" : "target_class",
      owner_taxonomy_id: sourceTaxonomy.id,
    });
    expect(uses[0].fixed_by_seq ?? null).toBeNull();
    if (on === "source") {
      // The delete is at seq 0: Remove rule takes the next free seq, 1.
      const removals = (uses[0].suggested_fixes ?? []).filter(
        (f) => f.kind === "delete_rule" && f.in_this_proposal,
      );
      expect(removals).toHaveLength(1);
      expect(removals[0].operation.seq).toBe(1);
    }

    return {
      sourceTaxonomy,
      sourceClass,
      targetClass,
      mappingId,
      ruleId,
      blockedProposalId: blocked.id,
      deleteOpId: deleteOp.id,
    };
  }

  /** Open the proposal, select the delete, Accept it alone; it fails with mapping_in_use. */
  async function applyDeleteAlone(page: Page, proposalId: string, deleteOpId: string) {
    await page.goto(`/app/proposals/${proposalId}`);
    await page.waitForLoadState("networkidle");
    await expect(page.getByTestId("proposal-page")).toBeVisible();
    const deleteRow = page.getByTestId(`review-row-${deleteOpId}`);
    await deleteRow.click();
    await expect(deleteRow).toHaveAttribute("aria-selected", "true");

    const accept = page.getByTestId("review-inspector").getByTestId("review-correct");
    await expect(accept).toHaveText("Accept");
    await accept.click();

    await expect
      .poll(async () => {
        const proposal = await readProposal(page, proposalId);
        return proposal.operations.find((o) => o.id === deleteOpId)?.status;
      })
      .toBe("failed");
    const proposal = await readProposal(page, proposalId);
    const deleteOp = proposal.operations.find((o) => o.id === deleteOpId)!;
    expect(deleteOp.reason).toMatch(/^mapping_in_use/);
    await expect(page.getByTestId("proposal-apply-results")).toBeVisible();
  }

  test("Applying the delete alone fails as blocked, with the rule's fixes and no Retry", async ({
    page,
  }) => {
    const seeded = await seedBlockedDelete(page, { deleteSeq: 0, on: "source" });
    const { sourceClass, mappingId, ruleId, deleteOpId } = seeded;
    await applyDeleteAlone(page, seeded.blockedProposalId, deleteOpId);

    await test.step("A: the apply results row shows the rule and its fixes, no Retry", async () => {
      const result = page.getByTestId(`apply-result-${deleteOpId}`);
      const failure = result.getByTestId("mapping-apply-failure");
      await expect(failure).toBeVisible();
      await expect(failure).toHaveAttribute("data-state", "blocked");
      await expect(failure.getByTestId("mapping-apply-failure-text")).toContainText(
        "Fix each rule below, then retry.",
      );
      await expect(failure.getByTestId("review-blocked-fix-0")).toBeVisible();
      await expect(failure.getByTestId("review-blocked-fix-1")).toHaveCount(0);
      const remove = failure.getByTestId("review-blocked-fix-0-remove");
      await expect(remove).toBeEnabled();
      await expect(remove).toHaveText("Remove rule");
      await expect(failure.getByTestId("mapping-apply-failure-retry")).toHaveCount(0);

      // The generic retry is hidden for a mapping failure.
      await expect(page.getByTestId(`apply-retry-${deleteOpId}`)).toHaveCount(0);
    });

    await test.step("B: the inspector shows the same failure in place of the callout", async () => {
      const inspector = page.getByTestId("review-inspector");
      const failed = inspector.getByTestId("review-failed");
      await expect(failed).toBeVisible();
      const failure = failed.getByTestId("mapping-apply-failure");
      await expect(failure).toHaveAttribute("data-state", "blocked");
      await expect(failure.getByTestId("review-blocked-fix-0-remove")).toBeEnabled();
      await expect(failure.getByTestId("mapping-apply-failure-retry")).toHaveCount(0);
      await expect(inspector.getByTestId("review-mapping-in-use-callout")).toHaveCount(0);
    });

    await test.step("C: nothing changed", async () => {
      expect(await classStatus(page, sourceClass.id)).toBe(200);
      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules.map((r) => r.id)).toContain(ruleId);
    });
  });

  test("Remove rule from the failure, then Retry with its fixes applies both", async ({ page }) => {
    const seeded = await seedBlockedDelete(page, { deleteSeq: 0, on: "source" });
    const { sourceClass, mappingId, ruleId, deleteOpId } = seeded;
    const proposalId = seeded.blockedProposalId;
    await applyDeleteAlone(page, proposalId, deleteOpId);

    const result = page.getByTestId(`apply-result-${deleteOpId}`);
    const failure = result.getByTestId("mapping-apply-failure");
    const inspectorFailure = page
      .getByTestId("review-inspector")
      .getByTestId("review-failed")
      .getByTestId("mapping-apply-failure");
    let fixOpId = "";

    await test.step("A: Remove rule adds the fix at seq 1; the failure reads as fixed", async () => {
      await expect(failure).toHaveAttribute("data-state", "blocked");
      await failure.getByTestId("review-blocked-fix-0-remove").click();

      await expect(failure).toHaveAttribute("data-state", "fixed");
      await expect(failure.getByTestId("mapping-apply-failure-text")).toContainText(
        "Seq 1 of this proposal fixes them; retrying applies it first.",
      );
      await expect(failure.getByTestId("review-blocked-fix-0")).toHaveCount(0);
      await expect(failure.getByTestId("mapping-apply-failure-retry")).toHaveText(
        "Retry with its fixes",
      );
      await expect(inspectorFailure).toHaveAttribute("data-state", "fixed");

      const proposal = await readProposal(page, proposalId);
      const ops = bySeq(proposal);
      expect(ops).toHaveLength(2);
      expect(ops[0]).toMatchObject({ id: deleteOpId, seq: 0, status: "failed" });
      expect(ops[1]).toMatchObject({
        seq: 1,
        status: "pending",
        op: "delete",
        kind: "mapping_rule",
        target_id: ruleId,
      });
      fixOpId = ops[1].id;
      expect(ops[0].mapping_in_use?.uses[0].fixed_by_seq).toBe(1);

      await expect(page.getByTestId(`review-row-${fixOpId}`)).toBeVisible();
    });

    await test.step("B: Retry with its fixes applies both; no seq moves", async () => {
      await failure.getByTestId("mapping-apply-failure-retry").click();

      await expect
        .poll(async () => bySeq(await readProposal(page, proposalId)).map((o) => o.status))
        .toEqual(["applied", "applied"]);
      const proposal = await readProposal(page, proposalId);
      expect(proposal.status).toBe("done");
      expect(proposal.operations.some((o) => o.status === "failed")).toBe(false);
      expect(bySeq(proposal).map((o) => [o.id, o.seq])).toEqual([
        [deleteOpId, 0],
        [fixOpId, 1],
      ]);

      await expect(result).toBeVisible();
      await expect(result.getByTestId("mapping-apply-failure")).toHaveCount(0);

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules).toHaveLength(0);
      expect(await classStatus(page, sourceClass.id)).toBe(404);
    });
  });

  test("A rule fixed outside the proposal clears the failure; Retry applies it", async ({
    page,
  }) => {
    const seeded = await seedBlockedDelete(page, { deleteSeq: 0, on: "source" });
    const { sourceTaxonomy, sourceClass, mappingId, ruleId, deleteOpId } = seeded;
    const proposalId = seeded.blockedProposalId;
    await applyDeleteAlone(page, proposalId, deleteOpId);

    await test.step("A: another proposal removes the rule", async () => {
      const elsewhere = await apiRequest<ChangeProposal>(page, "/api/proposals", {
        method: "POST",
        body: {
          taxonomy_id: sourceTaxonomy.id,
          title: "E2E remove rule elsewhere",
          source: "user",
          operations: [{ seq: 1, op: "delete", kind: "mapping_rule", target_id: ruleId }],
        },
      });
      ruleProposalId = elsewhere.id;
      await apiRequest(page, `/api/proposals/${elsewhere.id}/apply`, {
        method: "POST",
        body: { operation_ids: [elsewhere.operations[0].id] },
      });
      const read = await readProposal(page, elsewhere.id);
      expect(read.operations.map((o) => o.status)).toEqual(["applied"]);
      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules).toHaveLength(0);
    });

    const inspector = page.getByTestId("review-inspector");
    const failed = inspector.getByTestId("review-failed");
    const failure = failed.getByTestId("mapping-apply-failure");

    await test.step("B: after a reload the failure reads as clear, with Retry", async () => {
      await page.reload();
      await page.waitForLoadState("networkidle");
      await expect(page.getByTestId("proposal-page")).toBeVisible();
      const deleteRow = page.getByTestId(`review-row-${deleteOpId}`);
      await deleteRow.click();
      await expect(deleteRow).toHaveAttribute("aria-selected", "true");

      await expect(failure).toHaveAttribute("data-state", "clear");
      await expect(failure.getByTestId("mapping-apply-failure-text")).toContainText(
        "Nothing names it any more.",
      );
      await expect(failure.getByTestId("review-blocked-fixes")).toHaveCount(0);
      await expect(failure.getByTestId("mapping-apply-failure-retry")).toHaveText("Retry");
    });

    await test.step("C: Retry applies the delete", async () => {
      await failure.getByTestId("mapping-apply-failure-retry").click();

      await expect
        .poll(async () => {
          const proposal = await readProposal(page, proposalId);
          return proposal.operations.find((o) => o.id === deleteOpId)?.status;
        })
        .toBe("applied");
      expect((await readProposal(page, proposalId)).status).toBe("done");
      expect(await classStatus(page, sourceClass.id)).toBe(404);
      await expect(inspector).toBeVisible();
      await expect(inspector.getByTestId("review-failed")).toHaveCount(0);
    });
  });

  test("A rule of another taxonomy links to the taxonomy that owns it", async ({ page }) => {
    const seeded = await seedBlockedDelete(page, { deleteSeq: 0, on: "target" });
    const { sourceTaxonomy, targetClass, mappingId, ruleId, deleteOpId } = seeded;
    const proposalId = seeded.blockedProposalId;
    await applyDeleteAlone(page, proposalId, deleteOpId);

    const inspectorFailure = page
      .getByTestId("review-inspector")
      .getByTestId("review-failed")
      .getByTestId("mapping-apply-failure");

    await test.step("A: both failures are blocked, with the rule elsewhere and no fix here", async () => {
      const resultFailure = page
        .getByTestId(`apply-result-${deleteOpId}`)
        .getByTestId("mapping-apply-failure");
      for (const failure of [resultFailure, inspectorFailure]) {
        await expect(failure).toHaveAttribute("data-state", "blocked");
        await expect(failure.getByTestId("review-blocked-fix-0-elsewhere")).toBeVisible();
        await expect(failure.getByTestId("review-blocked-fix-0-remove")).toHaveCount(0);
        await expect(failure.getByTestId("review-blocked-fix-0-edit")).toHaveCount(0);
        await expect(failure.getByTestId("mapping-apply-failure-retry")).toHaveCount(0);
      }
      await expect(page.getByTestId(`apply-retry-${deleteOpId}`)).toHaveCount(0);
    });

    await test.step("B: the links name the owning taxonomy and the rule", async () => {
      const owner = inspectorFailure.getByTestId("review-blocked-fix-0-owner-taxonomy");
      await expect(owner).toHaveAttribute("href", `/app/schema/taxonomies/${sourceTaxonomy.id}`);
      await expect(owner).toHaveText("E2E Blocked Source");

      const rule = inspectorFailure.getByTestId("review-blocked-fix-0-mapping");
      await expect(rule).toHaveAttribute(
        "href",
        `/app/schema/mappings/${mappingId}?rule=${ruleId}`,
      );
      await expect(rule).toHaveText("Open the rule");
    });

    await test.step("C: nothing was amended or changed", async () => {
      const proposal = await readProposal(page, proposalId);
      expect(proposal.operations).toHaveLength(1);
      expect(proposal.operations[0]).toMatchObject({ id: deleteOpId, status: "failed" });
      expect(await classStatus(page, targetClass.id)).toBe(200);
      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules).toHaveLength(1);
      expect(mapping.rules[0]).toMatchObject({
        id: ruleId,
        params: { source_class: seeded.sourceClass.id, target_class: targetClass.id },
      });
    });

    await test.step("D: the owner link opens the taxonomy that owns the rule", async () => {
      await inspectorFailure.getByTestId("review-blocked-fix-0-owner-taxonomy").click();
      await expect(page).toHaveURL(new RegExp(`/app/schema/taxonomies/${sourceTaxonomy.id}$`));
    });
  });
});
