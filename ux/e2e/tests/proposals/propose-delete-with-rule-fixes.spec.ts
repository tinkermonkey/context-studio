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
 * Proposing a delete with its rule fixes (#1870). Delete on a class that a
 * mapping rule names opens the Propose delete drawer instead of the
 * type-to-confirm dialog. The drawer dry-runs the proposal (the class delete
 * at seq 1) and lists each rule through BlockedChangeFixes in draft mode: a
 * chosen fix is held in the drawer, not written, and Undo fix takes it back.
 * Propose delete creates one proposal with the delete and each held fix at the
 * seq the server suggested.
 * Plan: e2e/documentation/specs/propose-delete-with-rule-fixes.md
 *
 * No LLM call is made. The mapping and its rule are seeded through the public
 * API and applied; every drawer action hits the real isolated backend.
 */

const API_BASE = "http://localhost:8888";

const UNFIXED_SUMMARY = "1 rule still to fix, here or in review.";
const FIXED_SUMMARY = "Every rule here is fixed: the proposal arrives unblocked.";
const HELD_FIX = "Fixed by a change this proposal will make first.";

interface MappingUse {
  mapping_id: string;
  rule_id?: string | null;
  role: string;
  owner_taxonomy_id: string;
  fixed_by_seq?: number | null;
}

interface ProposedOperation {
  id: string;
  seq: number;
  op: string;
  kind: string;
  status: string;
  target_id?: string | null;
  rationale?: string | null;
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

async function ruleIds(page: Page, mappingId: string): Promise<string[]> {
  const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
  return mapping.rules.map((r) => r.id);
}

/**
 * Open the class drawer for `cls` on the Classes page and choose Delete from
 * its row menu, once the drawer's mapping-uses lookup has loaded (it decides
 * which way Delete goes).
 */
async function openClassDelete(page: Page, cls: { id: string; title: string }) {
  const usesLoaded = page.waitForResponse(
    (r) => r.url().includes("/api/mappings/uses") && r.url().includes(cls.id) && r.ok(),
  );

  await page.goto("/app/schema/classes");
  await page.waitForLoadState("networkidle");
  await expect(page.getByTestId("classes-page")).toBeVisible();

  // The classes table shows the id prefix; match the row by it, never by a typed id.
  const row = page
    .getByTestId("selectable-table")
    .getByRole("row", { name: new RegExp(cls.id.slice(0, 8)) });
  await expect(row).toBeVisible();
  await row.getByText(cls.title, { exact: true }).click();

  const inspector = page.getByTestId("class-inspector");
  await expect(inspector).toBeVisible();
  await usesLoaded;

  await inspector
    .getByTestId("inline-inspector-row-menu")
    .getByRole("button", { name: "Entity actions" })
    .click();
  await page.getByRole("menuitem", { name: "Delete" }).click();
}

test.describe("Propose a delete with its rule fixes", () => {
  // Proposals have no delete route and clearTestData does not drain mappings;
  // the created proposal is reverted first, so the rule exists again, then the seed.
  let createdProposalId: string | null = null;
  let seedProposalId: string | null = null;

  test.afterEach(async ({ page }) => {
    if (createdProposalId) {
      const id = createdProposalId;
      createdProposalId = null;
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
   * A root class (no parent, so no retarget is suggested) named by one element
   * rule of an applied mapping, guarded through the API before any UI step.
   */
  async function seedMappedClass(page: Page) {
    const sourceTaxonomy = await createTaxonomy(page, { title: "E2E Propose Delete Source" });
    const sourceScheme = await createConceptScheme(page, sourceTaxonomy.id, {
      title: "E2E Propose Delete Layer",
    });
    const sourceClass = await createClass(page, sourceScheme.id, {
      title: "E2E Propose Delete Persona",
    });
    const targetTaxonomy = await createTaxonomy(page, { title: "E2E Propose Delete Target" });
    const targetScheme = await createConceptScheme(page, targetTaxonomy.id, {
      title: "E2E Propose Delete Target Layer",
    });
    const targetClass = await createClass(page, targetScheme.id, {
      title: "E2E Propose Delete Person",
    });

    const seed = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: sourceTaxonomy.id,
        title: "E2E propose delete seed",
        source: "user",
        operations: [
          {
            seq: 1,
            op: "create",
            kind: "mapping",
            ref: "e2e_map",
            fields: {
              identifier: "e2e_propose_delete_mapping",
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

    return { sourceTaxonomy, sourceClass, targetClass, mappingId, ruleId };
  }

  test("Delete opens the Propose delete drawer, listing the rule and its fixes, none chosen", async ({
    page,
  }) => {
    const { sourceClass, mappingId, ruleId } = await seedMappedClass(page);
    await openClassDelete(page, sourceClass);

    const drawer = page.getByTestId("propose-delete");
    const fixes = drawer.getByTestId("review-blocked-fixes");
    const use = fixes.getByTestId("review-blocked-fix-0");

    await expect(drawer).toBeVisible();
    await expect(drawer).toHaveAttribute("role", "dialog");
    await expect(drawer).toHaveAccessibleName("Propose deleting E2E Propose Delete Persona");
    await expect(page.getByTestId("type-confirm-dialog")).toHaveCount(0);

    await expect(drawer.getByTestId("propose-delete-form")).toBeVisible();
    const callout = drawer.getByTestId("propose-delete-callout");
    await expect(callout).toBeVisible();
    await expect(callout).toContainText("Mapping rules name this class");

    await expect(drawer.getByTestId("propose-delete-loading")).toHaveCount(0);
    await expect(drawer.getByTestId("propose-delete-preview-error")).toHaveCount(0);

    await expect(fixes).toBeVisible();
    await expect(use).toBeVisible();
    await expect(fixes.getByTestId("review-blocked-fix-1")).toHaveCount(0);
    await expect(use).toContainText(
      "element rule #1 of mapping e2e_propose_delete_mapping (source_class)",
    );

    const remove = use.getByTestId("review-blocked-fix-0-remove");
    await expect(remove).toBeEnabled();
    await expect(remove).toHaveText("Remove rule");
    const edit = use.getByTestId("review-blocked-fix-0-edit");
    await expect(edit).toBeEnabled();
    await expect(edit).toHaveText("Edit rule");
    // A root class: no parent, no successor, no same-named sibling to point at.
    await expect(use.getByTestId("review-blocked-fix-0-retarget-0")).toHaveCount(0);
    for (const state of ["fixed", "undo", "elsewhere", "closed", "none"]) {
      await expect(use.getByTestId(`review-blocked-fix-0-${state}`)).toHaveCount(0);
    }
    await expect(page.getByTestId("review-blocked-fixes-error")).toHaveCount(0);

    await expect(drawer.getByTestId("propose-delete-summary")).toHaveText(UNFIXED_SUMMARY);
    await expect(drawer.getByTestId("propose-delete-title")).toHaveValue(
      "Delete class E2E Propose Delete Persona",
    );
    const submit = drawer.getByTestId("propose-delete-submit");
    await expect(submit).toBeEnabled();
    await expect(submit).toHaveText("Propose delete");

    // The dry run wrote nothing.
    expect(await ruleIds(page, mappingId)).toContain(ruleId);
    expect(await classStatus(page, sourceClass.id)).toBe(200);

    await drawer.getByTestId("propose-delete-cancel").click();
    await expect(drawer).toHaveCount(0);
    await expect(page.getByTestId("class-inspector")).toBeVisible();
  });

  test("Remove rule holds the fix; Undo fix takes it back; Remove rule again", async ({ page }) => {
    const { sourceClass, mappingId, ruleId } = await seedMappedClass(page);
    await openClassDelete(page, sourceClass);

    const drawer = page.getByTestId("propose-delete");
    const use = drawer.getByTestId("review-blocked-fixes").getByTestId("review-blocked-fix-0");
    const remove = use.getByTestId("review-blocked-fix-0-remove");
    const edit = use.getByTestId("review-blocked-fix-0-edit");
    const fixed = use.getByTestId("review-blocked-fix-0-fixed");
    const undo = use.getByTestId("review-blocked-fix-0-undo");
    const summary = drawer.getByTestId("propose-delete-summary");
    await expect(remove).toBeEnabled();

    await test.step("A: Remove rule holds the fix in the drawer", async () => {
      await remove.click();

      await expect(fixed).toHaveText(HELD_FIX);
      await expect(undo).toBeEnabled();
      await expect(undo).toHaveText("Undo fix");
      await expect(remove).toHaveCount(0);
      await expect(edit).toHaveCount(0);
      await expect(summary).toHaveText(FIXED_SUMMARY);

      // Held, not written.
      expect(await ruleIds(page, mappingId)).toContain(ruleId);
      expect(await classStatus(page, sourceClass.id)).toBe(200);
    });

    await test.step("B: Undo fix takes it back", async () => {
      await undo.click();

      await expect(fixed).toHaveCount(0);
      await expect(undo).toHaveCount(0);
      await expect(remove).toBeEnabled();
      await expect(edit).toBeEnabled();
      await expect(summary).toHaveText(UNFIXED_SUMMARY);
    });

    await test.step("C: Remove rule again holds it again", async () => {
      await remove.click();

      await expect(fixed).toHaveText(HELD_FIX);
      await expect(undo).toBeVisible();
      await expect(summary).toHaveText(FIXED_SUMMARY);
      await expect(page.getByTestId("review-blocked-fixes-error")).toHaveCount(0);
      await expect(drawer.getByTestId("propose-delete-preview-error")).toHaveCount(0);
    });

    await test.step("D: Cancel writes nothing", async () => {
      await drawer.getByTestId("propose-delete-cancel").click();
      await expect(drawer).toHaveCount(0);
      expect(await ruleIds(page, mappingId)).toContain(ruleId);
    });
  });

  test("Propose delete creates one proposal with the delete and the fix; applying both deletes the class", async ({
    page,
  }) => {
    const { sourceTaxonomy, sourceClass, mappingId, ruleId } = await seedMappedClass(page);
    await openClassDelete(page, sourceClass);

    const drawer = page.getByTestId("propose-delete");
    const use = drawer.getByTestId("review-blocked-fixes").getByTestId("review-blocked-fix-0");
    await expect(use.getByTestId("review-blocked-fix-0-remove")).toBeEnabled();

    let proposalId = "";
    let fixOpId = "";
    let deleteOpId = "";

    await test.step("A: hold the fix and propose the delete", async () => {
      await use.getByTestId("review-blocked-fix-0-remove").click();
      await expect(drawer.getByTestId("propose-delete-summary")).toHaveText(FIXED_SUMMARY);

      await drawer.getByTestId("propose-delete-rationale").fill("E2E: personas are retired");
      await drawer.getByTestId("propose-delete-submit").click();

      const done = drawer.getByTestId("propose-delete-done");
      await expect(done).toBeVisible();
      await expect(done).toContainText("with 1 rule fix applied ahead of the delete");
      await expect(drawer.getByTestId("propose-delete-form")).toHaveCount(0);

      const link = done.getByTestId("propose-delete-proposal-link");
      await expect(link).toHaveText("Delete class E2E Propose Delete Persona");
      await expect(link).toHaveAttribute("href", /^\/app\/proposals\/[^/?]+$/);
      const href = (await link.getAttribute("href"))!;
      proposalId = href.split("/").pop()!;
      createdProposalId = proposalId;
    });

    await test.step("B: one proposal, the fix at seq 0 and the delete at seq 1", async () => {
      const proposal = await readProposal(page, proposalId);
      expect(proposal.taxonomy_id).toBe(sourceTaxonomy.id);
      expect(proposal.status).toBe("open");
      const ops = bySeq(proposal);
      expect(ops).toHaveLength(2);
      expect(ops.map((o) => o.status)).toEqual(["pending", "pending"]);
      expect(ops[0]).toMatchObject({
        seq: 0,
        op: "delete",
        kind: "mapping_rule",
        target_id: ruleId,
      });
      expect(ops[1]).toMatchObject({
        seq: 1,
        op: "delete",
        kind: "class",
        target_id: sourceClass.id,
        rationale: "E2E: personas are retired",
      });
      expect(ops[1].mapping_in_use?.uses[0].fixed_by_seq).toBe(0);
      fixOpId = ops[0].id;
      deleteOpId = ops[1].id;

      // Proposed, not applied: the stored rule and class are untouched.
      expect(await ruleIds(page, mappingId)).toContain(ruleId);
      expect(await classStatus(page, sourceClass.id)).toBe(200);
    });

    await test.step("C: review shows the delete's rule fixed by #0", async () => {
      await drawer.getByTestId("propose-delete-proposal-link").click();
      await expect(page).toHaveURL(new RegExp(`/app/proposals/${proposalId}`));
      await expect(page.getByTestId("proposal-page")).toBeVisible();

      const deleteRow = page.getByTestId(`review-row-${deleteOpId}`);
      await expect(deleteRow).toBeVisible();
      await expect(page.getByTestId(`review-row-${fixOpId}`)).toBeVisible();

      await deleteRow.click();
      await expect(deleteRow).toHaveAttribute("aria-selected", "true");

      const inspector = page.getByTestId("review-inspector");
      await expect(inspector.getByTestId("review-mapping-in-use-callout")).toContainText(
        "this proposal fixes each of them first",
      );
      const reviewUse = inspector.getByTestId("review-blocked-fix-0");
      await expect(reviewUse.getByTestId("review-blocked-fix-0-fixed")).toHaveText(
        "Fixed by operation #0, which applies first.",
      );
      await expect(reviewUse.getByTestId("review-blocked-fix-0-remove")).toHaveCount(0);
    });

    await test.step("D: apply both; the rule and the class are gone", async () => {
      await apiRequest(page, `/api/proposals/${proposalId}/apply`, {
        method: "POST",
        body: { operation_ids: [deleteOpId, fixOpId] },
      });

      await expect
        .poll(async () => bySeq(await readProposal(page, proposalId)).map((o) => o.status))
        .toEqual(["applied", "applied"]);

      const proposal = await readProposal(page, proposalId);
      expect(proposal.status).toBe("done");
      expect(proposal.operations.some((o) => o.status === "failed")).toBe(false);
      expect(bySeq(proposal).map((o) => [o.id, o.seq])).toEqual([
        [fixOpId, 0],
        [deleteOpId, 1],
      ]);

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules).toHaveLength(0);
      expect(await classStatus(page, sourceClass.id)).toBe(404);
    });
  });

  test("A class no rule names opens the type-to-confirm dialog, not the drawer", async ({
    page,
  }) => {
    const taxonomy = await createTaxonomy(page, { title: "E2E Propose Delete Free" });
    const scheme = await createConceptScheme(page, taxonomy.id, {
      title: "E2E Propose Delete Free Layer",
    });
    const freeClass = await createClass(page, scheme.id, { title: "E2E Propose Delete Loner" });

    const uses = await apiRequest<{ uses: MappingUse[] }>(
      page,
      `/api/mappings/uses?entity_id=${freeClass.id}`,
    );
    expect(uses.uses).toHaveLength(0);

    await openClassDelete(page, freeClass);

    const dialog = page.getByTestId("type-confirm-dialog");
    await expect(dialog).toBeVisible();
    await expect(dialog.getByTestId("type-confirm-input")).toBeVisible();
    // The dialog's buttons sit beside its body in the modal, not inside it
    await expect(page.getByTestId("type-confirm-button")).toBeVisible();
    await expect(page.getByTestId("propose-delete")).toHaveCount(0);

    await page.getByTestId("type-confirm-cancel").click();
    await expect(dialog).toHaveCount(0);
    expect(await classStatus(page, freeClass.id)).toBe(200);
  });
});
