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
 * Proposing a mapping rule change from the mapping page (#1874). Each rule row
 * has "Propose a change" and "Propose delete", which open the
 * propose-mapping-change drawer; it adds a mapping_rule operation to an open
 * proposal on the source taxonomy, or starts one. A class's "Used by mapping
 * rules" link opens the mapping page on the rule, highlighted. Picking a
 * proposal that already changes the rule warns first and offers to edit that
 * operation instead (#1934). A rule an open proposal's delete would orphan is
 * flagged "At risk", links to that proposal, and its fix goes there (#1868).
 * Plan: e2e/documentation/specs/mapping-propose-change.md
 *
 * No LLM call is made. The mapping and its rule are seeded through the public
 * API and applied; every drawer submit hits the real isolated backend.
 */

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
}

interface ChangeProposal {
  id: string;
  taxonomy_id: string;
  title: string;
  status: string;
  operations: ProposedOperation[];
}

interface ProposalList {
  items: ChangeProposal[];
  total: number;
}

interface MappingRule {
  id: string;
  kind: string;
  identifier?: string | null;
  params: { source_class?: string; target_class?: string };
}

interface MappingDetail {
  id: string;
  rules: MappingRule[];
}

async function readProposal(page: Page, id: string) {
  return apiRequest<ChangeProposal>(page, `/api/proposals/${id}`);
}

async function openProposals(page: Page, taxonomyId: string) {
  return apiRequest<ProposalList>(page, `/api/proposals?taxonomy_id=${taxonomyId}&status=open`);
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

test.describe("Propose a mapping rule change", () => {
  // A mapping has no delete route and a class named by a rule cannot be
  // deleted, so the drawer's proposals and then the seed are reverted first.
  let sourceTaxonomyId: string | null = null;
  let seedProposalId: string | null = null;

  test.afterEach(async ({ page }) => {
    if (sourceTaxonomyId) {
      const taxonomyId = sourceTaxonomyId;
      sourceTaxonomyId = null;
      const open = await openProposals(page, taxonomyId);
      for (const proposal of open.items) {
        await apiRequest(page, `/api/proposals/${proposal.id}/revert`, { method: "POST" });
      }
    }
    if (seedProposalId) {
      const id = seedProposalId;
      seedProposalId = null;
      await apiRequest(page, `/api/proposals/${id}/revert`, { method: "POST" });
    }
    await clearTestData(page);
  });

  /** Two taxonomies, a mapping between them with one element rule, applied. */
  async function seedAppliedMapping(page: Page) {
    const sourceTaxonomy = await createTaxonomy(page, { title: "E2E Propose Source" });
    sourceTaxonomyId = sourceTaxonomy.id;
    const sourceScheme = await createConceptScheme(page, sourceTaxonomy.id, {
      title: "E2E Propose Source Layer",
    });
    const sourceClass = await createClass(page, sourceScheme.id, {
      title: "E2E Propose Persona",
    });
    const targetTaxonomy = await createTaxonomy(page, { title: "E2E Propose Target" });
    const targetScheme = await createConceptScheme(page, targetTaxonomy.id, {
      title: "E2E Propose Target Layer",
    });
    const targetClass = await createClass(page, targetScheme.id, { title: "E2E Propose Person" });
    const otherTarget = await createClass(page, targetScheme.id, { title: "E2E Propose Agent" });

    const seed = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: sourceTaxonomy.id,
        title: "E2E propose seed",
        source: "user",
        operations: [
          {
            seq: 1,
            op: "create",
            kind: "mapping",
            ref: "e2e_map",
            fields: {
              identifier: "e2e_propose_mapping",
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

    return {
      sourceTaxonomy,
      sourceClass,
      targetClass,
      otherTarget,
      seedProposalId: seed.id,
      mappingId,
      ruleId,
    };
  }

  test("a class's Used by link opens the mapping page on the rule, highlighted", async ({
    page,
  }) => {
    const { sourceTaxonomy, sourceClass, mappingId, ruleId } = await seedAppliedMapping(page);
    const ruleRow = page.getByTestId(`mapping-rule-${ruleId}`);

    await test.step("the Used by link names the rule and carries ?rule=", async () => {
      await page.goto(`/app/schema/classes/${sourceClass.id}`);
      await page.waitForLoadState("networkidle");
      await expect(page.getByTestId("class-page")).toBeVisible();
      await expect(page.getByTestId("mapping-used-by")).toBeVisible();

      const use = page
        .getByTestId("mapping-uses")
        .getByTestId(`mapping-use-${ruleId}-${sourceClass.id}`);
      await expect(use).toBeVisible();
      const link = use.getByTestId(`mapping-use-link-${ruleId}-${sourceClass.id}`);
      await expect(link).toHaveAttribute(
        "href",
        `/app/schema/mappings/${mappingId}?rule=${ruleId}`,
      );
      await expect(link).toHaveText("element rule #1");
      await link.click();
    });

    await test.step("the mapping page highlights only that rule", async () => {
      await expect(page).toHaveURL(
        new RegExp(`/app/schema/mappings/${mappingId}\\?(.*&)?rule=${ruleId}`),
      );
      await expect(page.getByTestId("mapping-page")).toBeVisible();
      await expect(ruleRow).toHaveAttribute("data-highlighted", "true");
      await expect(ruleRow).toHaveAttribute("aria-current", "location");
      await expect(ruleRow).toHaveClass(/mapping-rule--highlighted/);
      await expect(ruleRow).toBeInViewport();
      await expect(
        page.getByTestId("mapping-page").locator('[data-highlighted="true"]'),
      ).toHaveCount(1);
    });

    await test.step("without ?rule= nothing is highlighted", async () => {
      await page.goto(`/app/schema/mappings/${mappingId}`);
      await page.waitForLoadState("networkidle");
      await expect(page.getByTestId("mapping-page")).toBeVisible();
      await expect(ruleRow).toBeVisible();
      await expect(ruleRow).not.toHaveAttribute("data-highlighted");
      await expect(ruleRow).not.toHaveAttribute("aria-current");
    });

    await test.step("opening and cancelling the drawer proposes nothing", async () => {
      await page.getByTestId(`mapping-rule-actions-${ruleId}-change`).click();
      const drawer = page.getByTestId("propose-mapping-change");
      await expect(drawer).toBeVisible();
      await expect(drawer).toHaveAttribute("role", "dialog");
      await expect(drawer).toHaveAccessibleName(/^Propose a change to element rule #1/);
      await drawer.getByTestId("propose-mapping-change-cancel").click();
      await expect(drawer).toHaveCount(0);

      const open = await openProposals(page, sourceTaxonomy.id);
      expect(open.total).toBe(0);
    });
  });

  test("propose a change, then a settings change into the now-open proposal", async ({ page }) => {
    const { sourceTaxonomy, sourceClass, targetClass, otherTarget, mappingId, ruleId } =
      await seedAppliedMapping(page);

    await page.goto(`/app/schema/mappings/${mappingId}`);
    await page.waitForLoadState("networkidle");
    await expect(page.getByTestId("mapping-page")).toBeVisible();
    await expect(page.getByTestId(`mapping-rule-${ruleId}`)).toBeVisible();

    const drawer = page.getByTestId("propose-mapping-change");
    const editor = drawer.getByTestId("rule-editor");
    const submit = drawer.getByTestId("propose-mapping-change-submit");
    let changeProposalId = "";
    let changeOpId = "";

    await test.step("A: the drawer opens on the rule as it is", async () => {
      await page.getByTestId(`mapping-rule-actions-${ruleId}-change`).click();
      await expect(drawer).toBeVisible();
      await expect(drawer).toHaveAccessibleName(/^Propose a change to element rule #1/);

      const before = drawer.getByTestId("propose-mapping-change-before");
      await expect(before.getByTestId("propose-mapping-change-before-source-chip")).toHaveText(
        "E2E Propose Persona",
      );
      await expect(before.getByTestId("propose-mapping-change-before-target-chip")).toHaveText(
        "E2E Propose Person",
      );

      await expect(editor).toHaveAttribute("data-kind", "element");
      // The pickers are disabled until /choices loads.
      await expect(editor.getByTestId("rule-editor-target_class-remove")).toBeEnabled();
      const sourcePicked = editor
        .getByTestId("rule-editor-source_class")
        .getByTestId("rule-editor-source_class-picked");
      await expect(sourcePicked).toHaveAttribute("data-entity-id", sourceClass.id);
      await expect(sourcePicked).toHaveText("E2E Propose Persona");
      const targetPicked = editor.getByTestId("rule-editor-target_class-picked");
      await expect(targetPicked).toHaveAttribute("data-entity-id", targetClass.id);
      await expect(targetPicked).toHaveText("E2E Propose Person");

      await expect(drawer.getByTestId("propose-mapping-change-delete")).toHaveCount(0);
    });

    await test.step("B: pick another target class and start a new proposal", async () => {
      await editor.getByTestId("rule-editor-target_class-remove").click();
      await expect(editor.getByTestId("rule-editor-target_class-picked")).toHaveCount(0);
      const targetInput = editor.getByTestId("rule-editor-target_class-input");
      await expect(targetInput).toBeVisible();

      // A required field left empty: nothing is sent.
      await submit.click();
      const missing = drawer.getByTestId("propose-mapping-change-missing");
      await expect(missing).toBeVisible();
      await expect(missing).toContainText("Target class");
      expect((await openProposals(page, sourceTaxonomy.id)).total).toBe(0);

      // Click the option; Escape in a picker would close the whole drawer.
      await targetInput.getByRole("combobox").fill("Agent");
      const options = await pickerOptions(targetInput);
      await options.filter({ hasText: "E2E Propose Agent" }).click();
      await expect(missing).toHaveCount(0);

      await expect(editor.getByTestId("rule-editor-target_class-picked")).toHaveAttribute(
        "data-entity-id",
        otherTarget.id,
      );
      const after = drawer.getByTestId("propose-mapping-change-after");
      await expect(after.getByTestId("propose-mapping-change-after-target-chip")).toHaveText(
        "E2E Propose Agent",
      );
      await expect(after.getByTestId("propose-mapping-change-after-source-chip")).toHaveText(
        "E2E Propose Persona",
      );

      await drawer
        .getByTestId("propose-mapping-change-rationale")
        .fill("E2E: personas map to agents");

      // The seed proposal is done, so no open proposal is offered.
      await expect(drawer.getByTestId("propose-mapping-change-proposal")).toContainText(
        "Start a new proposal",
      );
      const title = drawer.getByTestId("propose-mapping-change-title");
      await expect(title).toBeVisible();
      await expect(title).toHaveValue("Fix mapping e2e_propose_mapping");
      await title.fill("E2E propose change");
      await expect(submit).toHaveText("Start the proposal");
      await submit.click();

      const done = drawer.getByTestId("propose-mapping-change-done");
      await expect(done).toBeVisible();
      await expect(drawer.getByTestId("propose-mapping-change-form")).toHaveCount(0);
      await expect(done).toContainText("operation #1");
      await expect(done).toContainText("Review it there to apply it");

      const link = done.getByTestId("propose-mapping-change-proposal-link");
      await expect(link).toHaveText("E2E propose change");
      const linkPattern = /^\/app\/proposals\/([^?]+)\?selected=(.+)$/;
      await expect(link).toHaveAttribute("href", linkPattern);
      const href = (await link.getAttribute("href"))!;
      const [, proposalId, opId] = href.match(linkPattern)!;
      changeProposalId = proposalId;
      changeOpId = decodeURIComponent(opId);

      const proposal = await readProposal(page, changeProposalId);
      expect(proposal).toMatchObject({
        taxonomy_id: sourceTaxonomy.id,
        status: "open",
        title: "E2E propose change",
      });
      expect(proposal.operations).toHaveLength(1);
      expect(proposal.operations[0]).toMatchObject({
        id: changeOpId,
        seq: 1,
        op: "update",
        kind: "mapping_rule",
        target_id: ruleId,
        status: "pending",
        rationale: "E2E: personas map to agents",
      });
      expect(proposal.operations[0].fields).toEqual({
        params: { source_class: sourceClass.id, target_class: otherTarget.id },
      });

      // A proposal, not an edit: the stored rule is unchanged.
      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules.find((r) => r.id === ruleId)?.params.target_class).toBe(targetClass.id);

      await drawer.getByTestId("propose-mapping-change-close").click();
      await expect(drawer).toHaveCount(0);
      await expect(page.getByTestId(`mapping-rule-line-${ruleId}-target-chip`)).toHaveText(
        "E2E Propose Person",
      );
    });

    // A proposal holds one operation per target, so the second change is to the
    // mapping's settings: the server refuses a second operation on the same rule.
    await test.step("C: a settings change adds to the open proposal", async () => {
      await page.getByTestId("mapping-settings-actions-change").click();
      await expect(drawer).toBeVisible();
      await expect(drawer).toHaveAccessibleName(/^Propose a change to the settings/);
      await expect(editor).toHaveAttribute("data-kind", "settings");
      await editor.getByTestId("rule-editor-fold_depth").fill("3");

      // A new proposal unless the person picks an open one: pick the one B started.
      const choice = drawer.getByTestId("propose-mapping-change-proposal");
      await expect(submit).toHaveText("Start the proposal");
      await choice.locator(".select__trigger").click();
      await page.getByRole("option", { name: /^Add to: E2E propose change/ }).click();
      await expect(choice).toContainText("E2E propose change");
      await expect(submit).toHaveText("Add to the proposal");
      await expect(drawer.getByTestId("propose-mapping-change-title")).toHaveCount(0);
      await submit.click();

      const done = drawer.getByTestId("propose-mapping-change-done");
      await expect(done).toBeVisible();
      await expect(done).toContainText("operation #2");
      const link = done.getByTestId("propose-mapping-change-proposal-link");
      await expect(link).toHaveAttribute(
        "href",
        new RegExp(`^/app/proposals/${changeProposalId}\\?selected=.+$`),
      );
      const href = (await link.getAttribute("href"))!;
      const settingsOpId = decodeURIComponent(href.split("?selected=")[1]);

      const proposal = await readProposal(page, changeProposalId);
      expect(proposal.operations).toHaveLength(2);
      const bySeq = [...proposal.operations].sort((a, b) => a.seq - b.seq);
      expect(bySeq[0]).toMatchObject({
        id: changeOpId,
        seq: 1,
        op: "update",
        kind: "mapping_rule",
        target_id: ruleId,
        status: "pending",
      });
      expect(bySeq[1]).toMatchObject({
        id: settingsOpId,
        seq: 2,
        op: "update",
        kind: "mapping",
        target_id: mappingId,
        fields: { settings: { fold_depth: 3 } },
        status: "pending",
      });
      expect((await openProposals(page, sourceTaxonomy.id)).total).toBe(1);

      const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
      expect(mapping.rules.map((r) => r.id)).toContain(ruleId);

      await link.click();
      await expect(page).toHaveURL(
        new RegExp(`/app/proposals/${changeProposalId}\\?(.*&)?selected=${settingsOpId}`),
      );
      await expect(page.getByTestId("proposal-page")).toBeVisible();
      await expect(page.getByTestId(`review-row-${settingsOpId}`)).toHaveAttribute(
        "aria-selected",
        "true",
      );
      await expect(page.getByTestId(`review-row-${changeOpId}`)).toBeVisible();
    });

    await test.step("D: a second change to the rule warns, then edits the first", async () => {
      await page.goto(`/app/schema/mappings/${mappingId}`);
      await page.waitForLoadState("networkidle");
      await page.getByTestId(`mapping-rule-actions-${ruleId}-change`).click();
      await expect(drawer).toBeVisible();
      await expect(editor.getByTestId("rule-editor-target_class-remove")).toBeEnabled();

      const choice = drawer.getByTestId("propose-mapping-change-proposal");
      await choice.locator(".select__trigger").click();
      await page.getByRole("option", { name: /^Add to: E2E propose change/ }).click();

      const warning = drawer.getByTestId("propose-mapping-change-existing");
      await expect(warning).toBeVisible();
      await expect(warning).toContainText("This proposal already changes this rule");
      await expect(warning.getByTestId("propose-mapping-change-existing-link")).toHaveText(
        "operation #1",
      );
      await expect(
        warning.getByTestId("propose-mapping-change-existing-line-target-chip"),
      ).toHaveText("E2E Propose Agent");
      await expect(submit).toBeDisabled();

      await warning.getByTestId("propose-mapping-change-edit-existing").click();
      await expect(warning).toHaveCount(0);
      await expect(drawer.getByTestId("propose-mapping-change-replacing")).toContainText(
        "Editing operation #1",
      );
      // The editor starts from what that operation proposes.
      await expect(editor.getByTestId("rule-editor-target_class-picked")).toHaveAttribute(
        "data-entity-id",
        otherTarget.id,
      );
      const rationale = drawer.getByTestId("propose-mapping-change-rationale");
      await expect(rationale).toHaveValue("E2E: personas map to agents");
      await rationale.fill("E2E: edited in place");
      await expect(submit).toHaveText("Replace operation #1");
      await submit.click();

      await expect(drawer.getByTestId("propose-mapping-change-done")).toContainText(
        "Edited operation #1",
      );
      const proposal = await readProposal(page, changeProposalId);
      expect(proposal.operations).toHaveLength(2);
      const edited = proposal.operations.find((o) => o.seq === 1)!;
      expect(edited).toMatchObject({
        id: changeOpId,
        kind: "mapping_rule",
        target_id: ruleId,
        status: "pending",
        rationale: "E2E: edited in place",
      });
      expect(edited.fields).toEqual({
        params: { source_class: sourceClass.id, target_class: otherTarget.id },
      });
    });
  });

  test("a rule an open proposal would orphan is flagged, with its fix there", async ({ page }) => {
    const { sourceTaxonomy, sourceClass, mappingId, ruleId } = await seedAppliedMapping(page);
    const drop = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: sourceTaxonomy.id,
        title: "E2E drop persona",
        source: "user",
        operations: [{ seq: 1, op: "delete", kind: "class", target_id: sourceClass.id }],
      },
    });
    const deleteOp = drop.operations[0];
    expect(deleteOp.status).toBe("pending");

    await page.goto(`/app/schema/mappings/${mappingId}`);
    await page.waitForLoadState("networkidle");
    await expect(page.getByTestId("mapping-page")).toBeVisible();
    const risk = page.getByTestId(`mapping-rule-risks-${ruleId}-${deleteOp.id}`);

    await test.step("the rule is flagged and links to the proposal", async () => {
      await expect(page.getByTestId("mapping-at-risk")).toContainText("1 rule is at risk");
      await expect(page.getByTestId(`mapping-rule-at-risk-${ruleId}`)).toHaveText("At risk");
      await expect(page.getByTestId(`mapping-rule-${ruleId}`)).toHaveAttribute(
        "data-at-risk",
        "true",
      );
      await expect(risk).toContainText(
        "Deletes class E2E Propose Persona in E2E drop persona (operation #1, pending)",
      );
      await expect(
        risk.getByTestId(`mapping-rule-risks-${ruleId}-${deleteOp.id}-link`),
      ).toHaveAttribute("href", `/app/proposals/${drop.id}?selected=${deleteOp.id}`);
    });

    await test.step("Propose delete there adds the fix to that proposal, ahead of its delete", async () => {
      await risk.getByTestId(`mapping-rule-risks-${ruleId}-${deleteOp.id}-delete`).click();
      const drawer = page.getByTestId("propose-mapping-change");
      await expect(drawer).toBeVisible();
      await expect(drawer).toHaveAccessibleName(/^Propose deleting element rule #1/);
      await expect(drawer.getByTestId("propose-mapping-change-proposal")).toContainText(
        "E2E drop persona",
      );
      const submit = drawer.getByTestId("propose-mapping-change-submit");
      await expect(submit).toHaveText("Add to the proposal");
      await submit.click();
      await expect(drawer.getByTestId("propose-mapping-change-done")).toContainText(
        "operation #0 of E2E drop persona",
      );

      const proposal = await readProposal(page, drop.id);
      const bySeq = [...proposal.operations].sort((a, b) => a.seq - b.seq);
      expect(bySeq.map((o) => [o.seq, o.op, o.kind, o.target_id])).toEqual([
        [0, "delete", "mapping_rule", ruleId],
        [1, "delete", "class", sourceClass.id],
      ]);

      await drawer.getByTestId("propose-mapping-change-close").click();
      // The proposal now fixes the rule ahead of its delete.
      await expect(risk).toContainText("Operation #0 there already fixes this rule.");
      await expect(
        risk.getByTestId(`mapping-rule-risks-${ruleId}-${deleteOp.id}-delete`),
      ).toHaveCount(0);
    });
  });
});
