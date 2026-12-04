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
 * Start the fix on the owning taxonomy (#1866). A class delete on one taxonomy
 * blocked by a mapping rule of another (the mapping's source) offers the rule's
 * fixes as Start a proposal on <owner>: the fix goes to the owner's open
 * proposal, else a new one naming the blocked proposal. The blocked proposal
 * then reads the rule as fixed elsewhere (waiting on that proposal), and once
 * the owner's fix lands the delete applies.
 * Plan: e2e/documentation/specs/start-fix-on-owning-taxonomy.md
 *
 * No LLM call is made. The mapping and its rule are seeded through the public
 * API and applied; the blocked proposal is created through the API; every
 * action on the page hits the real isolated backend.
 */

const API_BASE = "http://localhost:8888";
const OWNER_TITLE = "Fix mapping rules for 'E2E drop persona'";

interface SuggestedFix {
  kind: string;
  taxonomy_id?: string | null;
  basis?: string | null;
  replacement_id?: string | null;
  in_this_proposal: boolean;
  operation: { seq?: number; [key: string]: unknown };
}

interface FixElsewhere {
  proposal_id: string;
  proposal_title: string;
  proposal_status: string;
  seq: number;
  operation_status: string;
}

interface MappingUse {
  mapping_id: string;
  rule_id?: string | null;
  role: string;
  owner_taxonomy_id: string;
  owner_taxonomy_title?: string | null;
  fixed_by_seq?: number | null;
  fixed_elsewhere?: FixElsewhere | null;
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
  rationale?: string | null;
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

/** The blocked delete's one mapping use, as the proposal reads now. */
async function readUse(page: Page, proposalId: string): Promise<MappingUse | undefined> {
  const proposal = await readProposal(page, proposalId);
  return proposal.operations[0]?.mapping_in_use?.uses[0];
}

test.describe("Start the fix on the owning taxonomy", () => {
  // Proposals have no delete route and clearTestData does not drain mappings;
  // each proposal that applied something is reverted, newest first, then the seed.
  let blockedProposalId: string | null = null;
  let ownerProposalId: string | null = null;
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
    if (ownerProposalId) {
      const id = ownerProposalId;
      ownerProposalId = null;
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
   * applied, and an open proposal on the target taxonomy deleting Person at
   * seq 0, guarded through the API before any UI step: the rule belongs to the
   * source taxonomy, nothing fixes it, and its one removal goes there.
   */
  async function seedBlockedDelete(page: Page) {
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

    const blocked = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: targetTaxonomy.id,
        title: "E2E drop persona",
        source: "user",
        operations: [{ seq: 0, op: "delete", kind: "class", target_id: targetClass.id }],
      },
    });
    blockedProposalId = blocked.id;

    // The block, through the API, before any UI step.
    const read = await readProposal(page, blocked.id);
    expect(read.status).toBe("open");
    expect(read.operations).toHaveLength(1);
    const deleteOp = read.operations[0];
    expect(deleteOp).toMatchObject({
      seq: 0,
      op: "delete",
      kind: "class",
      target_id: targetClass.id,
      status: "pending",
    });
    const uses = deleteOp.mapping_in_use?.uses ?? [];
    expect(uses).toHaveLength(1);
    expect(uses[0]).toMatchObject({
      rule_id: ruleId,
      role: "target_class",
      owner_taxonomy_id: sourceTaxonomy.id,
      owner_taxonomy_title: "E2E Blocked Source",
    });
    expect(uses[0].fixed_by_seq ?? null).toBeNull();
    expect(uses[0].fixed_elsewhere ?? null).toBeNull();
    const removals = (uses[0].suggested_fixes ?? []).filter((f) => f.kind === "delete_rule");
    expect(removals).toHaveLength(1);
    expect(removals[0]).toMatchObject({
      in_this_proposal: false,
      taxonomy_id: sourceTaxonomy.id,
      operation: { op: "delete", kind: "mapping_rule", target_id: ruleId },
    });

    return {
      sourceTaxonomy,
      parentClass,
      sourceClass,
      targetClass,
      mappingId,
      ruleId,
      blockedProposalId: blocked.id,
      deleteOpId: deleteOp.id,
    };
  }

  /** Open the proposal and select the delete. */
  async function openDelete(page: Page, proposalId: string, deleteOpId: string) {
    await page.goto(`/app/proposals/${proposalId}`);
    await page.waitForLoadState("networkidle");
    await expect(page.getByTestId("proposal-page")).toBeVisible();
    await selectDelete(page, deleteOpId);
  }

  async function selectDelete(page: Page, deleteOpId: string) {
    const deleteRow = page.getByTestId(`review-row-${deleteOpId}`);
    await deleteRow.click();
    await expect(deleteRow).toHaveAttribute("aria-selected", "true");
  }

  /** Open the proposal, select the delete, Accept it alone; it fails with mapping_in_use. */
  async function applyDeleteAlone(page: Page, proposalId: string, deleteOpId: string) {
    await openDelete(page, proposalId, deleteOpId);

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

  test("From a pending blocked delete, start the fix on the owner; once it lands the delete applies", async ({
    page,
  }) => {
    const seeded = await seedBlockedDelete(page);
    const { sourceTaxonomy, targetClass, mappingId, ruleId, deleteOpId } = seeded;
    const proposalId = seeded.blockedProposalId;
    const inspector = page.getByTestId("review-inspector");
    let ownerId = "";

    await test.step("A: the rule offers Start a proposal on the owner", async () => {
      await openDelete(page, proposalId, deleteOpId);

      await expect(inspector.getByTestId("review-mapping-in-use-callout")).toBeVisible();
      await expect(inspector.getByTestId("review-blocked-fixes")).toBeVisible();
      await expect(inspector.getByTestId("review-blocked-fix-0")).toBeVisible();
      await expect(inspector.getByTestId("review-blocked-fix-1")).toHaveCount(0);
      await expect(inspector.getByTestId("review-blocked-fix-0-elsewhere")).toBeVisible();
      await expect(inspector.getByTestId("review-blocked-fix-0-owner-taxonomy")).toHaveText(
        "E2E Blocked Source",
      );

      const start = inspector.getByTestId("review-blocked-fix-0-start");
      await expect(start).toBeVisible();
      await expect(start).toHaveAttribute("role", "group");
      await expect(start).toHaveAttribute("aria-label", "Start a proposal on E2E Blocked Source");
      const startRemove = start.getByTestId("review-blocked-fix-0-start-remove");
      await expect(startRemove).toBeEnabled();
      await expect(startRemove).toHaveText("Remove rule");

      await expect(inspector.getByTestId("review-blocked-fix-0-remove")).toHaveCount(0);
      await expect(inspector.getByTestId("review-blocked-fix-0-edit")).toHaveCount(0);
      await expect(inspector.getByTestId("review-blocked-fix-0-waiting")).toHaveCount(0);
      await expect(inspector.getByTestId("review-blocked-fixes-started")).toHaveCount(0);
    });

    await test.step("B: starting it creates a proposal on the owner", async () => {
      await inspector.getByTestId("review-blocked-fix-0-start-remove").click();

      const started = inspector.getByTestId("review-blocked-fixes-started");
      await expect(started).toBeVisible();
      await expect(started).toContainText("Started proposal");
      await expect(started).toContainText(OWNER_TITLE);
      await expect(inspector.getByTestId("review-blocked-fixes-start-error")).toHaveCount(0);

      await expect
        .poll(async () => typeof (await readUse(page, proposalId))?.fixed_elsewhere?.proposal_id)
        .toBe("string");
      ownerId = (await readUse(page, proposalId))!.fixed_elsewhere!.proposal_id;
      ownerProposalId = ownerId;

      const link = started.getByTestId("review-blocked-fixes-started-proposal");
      await expect(link).toHaveAttribute("href", `/app/proposals/${ownerId}`);
      await expect(link).toHaveText(OWNER_TITLE);
    });

    await test.step("C: the API records the owner proposal and the link", async () => {
      const owner = await readProposal(page, ownerId);
      expect(owner).toMatchObject({
        taxonomy_id: sourceTaxonomy.id,
        status: "open",
        title: OWNER_TITLE,
      });
      expect(owner.rationale).toContain("E2E drop persona");
      expect(owner.rationale).toContain(proposalId);
      expect(owner.operations).toHaveLength(1);
      expect(owner.operations[0]).toMatchObject({
        seq: 0,
        status: "pending",
        op: "delete",
        kind: "mapping_rule",
        target_id: ruleId,
      });

      const blocked = await readProposal(page, proposalId);
      expect(blocked.operations).toHaveLength(1);
      expect(blocked.operations[0]).toMatchObject({ id: deleteOpId, status: "pending" });
      const use = blocked.operations[0].mapping_in_use!.uses[0];
      expect(use.fixed_elsewhere).toMatchObject({
        proposal_id: ownerId,
        proposal_title: OWNER_TITLE,
        proposal_status: "open",
        seq: 0,
        operation_status: "pending",
      });
      expect(use.suggested_fixes).toEqual([]);

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules.map((r) => r.id)).toContain(ruleId);
    });

    await test.step("D: the rule shows what must land first, without a reload", async () => {
      const waiting = inspector.getByTestId("review-blocked-fix-0-waiting");
      await expect(waiting).toBeVisible();
      await expect(waiting).toHaveAttribute("data-state", "pending");
      await expect(waiting).toContainText("Must land first:");
      await expect(waiting).toContainText(
        "on E2E Blocked Source (open; its fix, operation #0, is pending)",
      );
      const waitingLink = waiting.getByTestId("review-blocked-fix-0-waiting-proposal");
      await expect(waitingLink).toHaveAttribute("href", `/app/proposals/${ownerId}`);
      await expect(waitingLink).toHaveText(OWNER_TITLE);

      await expect(inspector.getByTestId("review-blocked-fix-0-start")).toHaveCount(0);
      await expect(inspector.getByTestId("review-blocked-fix-0-elsewhere")).toBeVisible();
      await expect(inspector.getByTestId("review-mapping-in-use-callout")).toContainText(
        "A proposal there fixes them: applying this fails until it lands.",
      );
    });

    await test.step("E: the owner proposal lands (API)", async () => {
      const owner = await readProposal(page, ownerId);
      await apiRequest(page, `/api/proposals/${ownerId}/apply`, {
        method: "POST",
        body: { operation_ids: [owner.operations[0].id] },
      });
      const landed = await readProposal(page, ownerId);
      expect(landed.operations.map((o) => o.status)).toEqual(["applied"]);
      expect(landed.status).toBe("done");

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules).toHaveLength(0);

      const blocked = await readProposal(page, proposalId);
      expect(blocked.operations[0].status).toBe("pending");
      expect(blocked.operations[0].mapping_in_use ?? null).toBeNull();
    });

    await test.step("F: after a reload the delete is no longer blocked and applies", async () => {
      await page.reload();
      await page.waitForLoadState("networkidle");
      await expect(page.getByTestId("proposal-page")).toBeVisible();
      await selectDelete(page, deleteOpId);

      const accept = inspector.getByTestId("review-correct");
      await expect(accept).toBeVisible();
      await expect(accept).toHaveText("Accept");
      await expect(inspector.getByTestId("review-mapping-in-use-callout")).toHaveCount(0);
      await expect(inspector.getByTestId("review-blocked-fixes")).toHaveCount(0);
      await accept.click();

      await expect
        .poll(async () => {
          const proposal = await readProposal(page, proposalId);
          return proposal.operations.find((o) => o.id === deleteOpId)?.status;
        })
        .toBe("applied");
      const proposal = await readProposal(page, proposalId);
      expect(proposal.status).toBe("done");
      expect(proposal.operations.some((o) => o.status === "failed")).toBe(false);
      expect(await classStatus(page, targetClass.id)).toBe(404);
    });
  });

  test("From a failed apply, the fix is added to the owner's open proposal; once it lands Retry applies the delete", async ({
    page,
  }) => {
    const seeded = await seedBlockedDelete(page);
    const { sourceTaxonomy, parentClass, targetClass, mappingId, ruleId, deleteOpId } = seeded;
    const proposalId = seeded.blockedProposalId;

    // An open proposal already on the owner, whose operation does not fix the rule.
    const ownerWork = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: sourceTaxonomy.id,
        title: "E2E owner open work",
        source: "user",
        operations: [
          {
            seq: 0,
            op: "update",
            kind: "class",
            target_id: parentClass.id,
            fields: { title: "E2E Blocked Analyst Renamed" },
          },
        ],
      },
    });
    ownerProposalId = ownerWork.id;
    const ownerId = ownerWork.id;
    const ownerRead = await readProposal(page, ownerId);
    expect(ownerRead.status).toBe("open");
    expect(ownerRead.operations).toHaveLength(1);
    expect(ownerRead.operations[0].status).toBe("pending");
    const ownerWorkOpId = ownerRead.operations[0].id;
    const useBefore = (await readUse(page, proposalId))!;
    expect(useBefore.fixed_elsewhere ?? null).toBeNull();
    expect((useBefore.suggested_fixes ?? []).some((f) => f.kind === "delete_rule")).toBe(true);

    await applyDeleteAlone(page, proposalId, deleteOpId);

    const resultFailure = page
      .getByTestId(`apply-result-${deleteOpId}`)
      .getByTestId("mapping-apply-failure");
    const inspectorFailed = page.getByTestId("review-inspector").getByTestId("review-failed");
    const inspectorFailure = inspectorFailed.getByTestId("mapping-apply-failure");
    let ownerFixOpId = "";

    await test.step("A: both failures offer Start a proposal on the owner, and no Retry", async () => {
      for (const failure of [resultFailure, inspectorFailure]) {
        await expect(failure).toHaveAttribute("data-state", "blocked");
        await expect(failure.getByTestId("mapping-apply-failure-text")).toContainText(
          "Start the fix there below; once it lands, this offers Retry.",
        );
        await expect(failure.getByTestId("review-blocked-fix-0-elsewhere")).toBeVisible();
        const start = failure.getByTestId("review-blocked-fix-0-start");
        await expect(start).toBeVisible();
        await expect(start).toHaveAttribute("aria-label", "Start a proposal on E2E Blocked Source");
        // The owner's one open proposal is named: the fix joins it
        await expect(start.getByTestId("review-blocked-fix-0-start-into")).toContainText(
          "Add one of these fixes to E2E owner open work, the open proposal on E2E Blocked Source:",
        );
        await expect(start.getByTestId("review-blocked-fix-0-start-choose")).toHaveCount(0);
        await expect(start.getByTestId("review-blocked-fix-0-start-remove")).toBeEnabled();
        await expect(failure.getByTestId("review-blocked-fix-0-remove")).toHaveCount(0);
        await expect(failure.getByTestId("mapping-apply-failure-retry")).toHaveCount(0);
      }
      await expect(page.getByTestId(`apply-retry-${deleteOpId}`)).toHaveCount(0);
    });

    await test.step("B: started from the inspector, the fix is added to the open proposal", async () => {
      await inspectorFailed.getByTestId("review-blocked-fix-0-start-remove").click();

      const started = inspectorFailed.getByTestId("review-blocked-fixes-started");
      await expect(started).toBeVisible();
      await expect(started).toContainText("Added the fix to proposal");
      await expect(started).toContainText("E2E owner open work");
      await expect(started.getByTestId("review-blocked-fixes-started-proposal")).toHaveAttribute(
        "href",
        `/app/proposals/${ownerId}`,
      );

      const owner = await readProposal(page, ownerId);
      expect(owner.status).toBe("open");
      const ops = bySeq(owner);
      expect(ops).toHaveLength(2);
      expect(ops[0]).toMatchObject({ id: ownerWorkOpId, status: "pending" });
      expect(ops[1]).toMatchObject({
        seq: 1,
        status: "pending",
        op: "delete",
        kind: "mapping_rule",
        target_id: ruleId,
      });
      ownerFixOpId = ops[1].id;

      const blocked = await readProposal(page, proposalId);
      expect(blocked.operations).toHaveLength(1);
      expect(blocked.operations[0]).toMatchObject({ id: deleteOpId, status: "failed" });
      // No second proposal on the owner: the one that fixes the rule is the open one.
      expect(blocked.operations[0].mapping_in_use!.uses[0].fixed_elsewhere).toMatchObject({
        proposal_id: ownerId,
        proposal_title: "E2E owner open work",
        proposal_status: "open",
        seq: 1,
        operation_status: "pending",
      });
    });

    await test.step("C: the failure waits on the owner's proposal", async () => {
      for (const failure of [resultFailure, inspectorFailure]) {
        await expect(failure).toHaveAttribute("data-state", "blocked");
        const waiting = failure.getByTestId("review-blocked-fix-0-waiting");
        await expect(waiting).toBeVisible();
        await expect(waiting).toHaveAttribute("data-state", "pending");
        await expect(waiting).toContainText("E2E owner open work");
        await expect(waiting).toContainText("operation #1");
        await expect(waiting.getByTestId("review-blocked-fix-0-waiting-proposal")).toHaveAttribute(
          "href",
          `/app/proposals/${ownerId}`,
        );
        await expect(failure.getByTestId("review-blocked-fix-0-start")).toHaveCount(0);
        await expect(failure.getByTestId("mapping-apply-failure-retry")).toHaveCount(0);
      }
    });

    await test.step("D: only the owner's fix lands (API)", async () => {
      await apiRequest(page, `/api/proposals/${ownerId}/apply`, {
        method: "POST",
        body: { operation_ids: [ownerFixOpId] },
      });
      const owner = await readProposal(page, ownerId);
      expect(owner.operations.find((o) => o.id === ownerFixOpId)?.status).toBe("applied");
      expect(owner.operations.find((o) => o.id === ownerWorkOpId)?.status).toBe("pending");
      expect(owner.status).toBe("open");
      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules).toHaveLength(0);
    });

    await test.step("E: after a reload the failure is clear; Retry applies it", async () => {
      await page.reload();
      await page.waitForLoadState("networkidle");
      await expect(page.getByTestId("proposal-page")).toBeVisible();
      await selectDelete(page, deleteOpId);

      await expect(inspectorFailure).toHaveAttribute("data-state", "clear");
      await expect(inspectorFailure.getByTestId("mapping-apply-failure-text")).toContainText(
        "Nothing names it any more",
      );
      await expect(inspectorFailure.getByTestId("review-blocked-fixes")).toHaveCount(0);
      const retry = inspectorFailure.getByTestId("mapping-apply-failure-retry");
      await expect(retry).toHaveText("Retry");
      await retry.click();

      await expect
        .poll(async () => {
          const proposal = await readProposal(page, proposalId);
          return proposal.operations.find((o) => o.id === deleteOpId)?.status;
        })
        .toBe("applied");
      expect((await readProposal(page, proposalId)).status).toBe("done");
      expect(await classStatus(page, targetClass.id)).toBe(404);
      const inspector = page.getByTestId("review-inspector");
      await expect(inspector).toBeVisible();
      await expect(inspector.getByTestId("review-failed")).toHaveCount(0);
    });
  });
  test("With several open proposals on the owner, the reviewer picks the one the fix joins", async ({
    page,
  }) => {
    const seeded = await seedBlockedDelete(page);
    const { sourceTaxonomy, parentClass, ruleId, deleteOpId } = seeded;
    const proposalId = seeded.blockedProposalId;
    const inspector = page.getByTestId("review-inspector");

    // Two open proposals on the owner, neither fixing the rule
    const open: ChangeProposal[] = [];
    for (const title of ["E2E owner work A", "E2E owner work B"]) {
      open.push(
        await apiRequest<ChangeProposal>(page, "/api/proposals", {
          method: "POST",
          body: {
            taxonomy_id: sourceTaxonomy.id,
            title,
            source: "user",
            operations: [
              {
                seq: 0,
                op: "update",
                kind: "class",
                target_id: parentClass.id,
                fields: { title: `${title} rename` },
              },
            ],
          },
        }),
      );
    }
    const [first, second] = open;

    await test.step("A: the start group asks which open proposal the fix joins", async () => {
      await openDelete(page, proposalId, deleteOpId);
      const start = inspector.getByTestId("review-blocked-fix-0-start");
      const choose = start.getByTestId("review-blocked-fix-0-start-choose");
      await expect(choose).toContainText(
        "E2E Blocked Source has 2 open proposals. Choose the one the fix joins, then a fix:",
      );
      await expect(choose.getByRole("radio")).toHaveCount(3);
      await expect(
        start.getByTestId(`review-blocked-fix-0-start-choose-${first.id}`),
      ).not.toBeChecked();
      await expect(
        start.getByTestId(`review-blocked-fix-0-start-choose-${second.id}`),
      ).not.toBeChecked();
      await expect(start.getByTestId("review-blocked-fix-0-start-choose-new")).not.toBeChecked();
      // Nothing is picked for the reviewer
      await expect(start.getByTestId("review-blocked-fix-0-start-remove")).toBeDisabled();
    });

    await test.step("B: picking the second and Remove rule adds the fix to it", async () => {
      const start = inspector.getByTestId("review-blocked-fix-0-start");
      await start.getByRole("radio", { name: "E2E owner work B" }).check();
      await start.getByTestId("review-blocked-fix-0-start-remove").click();

      const started = inspector.getByTestId("review-blocked-fixes-started");
      await expect(started).toContainText("Added the fix to proposal");
      await expect(started.getByTestId("review-blocked-fixes-started-proposal")).toHaveAttribute(
        "href",
        `/app/proposals/${second.id}`,
      );

      const ops = bySeq(await readProposal(page, second.id));
      expect(ops).toHaveLength(2);
      expect(ops[1]).toMatchObject({
        seq: 1,
        op: "delete",
        kind: "mapping_rule",
        target_id: ruleId,
      });
      expect((await readProposal(page, first.id)).operations).toHaveLength(1);
      await expect
        .poll(async () => (await readUse(page, proposalId))?.fixed_elsewhere?.proposal_id)
        .toBe(second.id);
      await expect(inspector.getByTestId("review-blocked-fix-0-waiting-proposal")).toHaveText(
        "E2E owner work B",
      );
    });
  });
});
