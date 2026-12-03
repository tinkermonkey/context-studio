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
 * Proposing an attribute removal with its rule fixes (#1949). The class
 * drawer's view mode lists the class's attributes, each with Remove and a ×
 * per allowed value. When a mapping rule names the attribute, a removal opens
 * the Propose delete drawer on it (seq 1: an attribute update for a value, an
 * attribute delete for the attribute); otherwise a confirm dialog, then a
 * direct write.
 * Plan: e2e/documentation/specs/propose-attribute-removal-with-rule-fixes.md
 *
 * No LLM call is made. The attributes, the mapping and its guarded rule are
 * seeded through the public API; every drawer action hits the real isolated
 * backend.
 */

const API_BASE = "http://localhost:8888";

const UNFIXED_SUMMARY = "1 rule still to fix, here or in review.";
const FIXED_SUMMARY = "Every rule here is fixed: the proposal arrives unblocked.";
const NO_RULE_SUMMARY = "No mapping rule tests what it removes: the proposal arrives unblocked.";
const HELD_FIX = "Fixed by a change this proposal will make first.";
const STATUS_VALUES = ["open", "done", "archived"];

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
  fields?: Record<string, unknown> | null;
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
  params: Record<string, unknown>;
}

interface MappingDetail {
  id: string;
  rules: MappingRule[];
}

interface AttributeDefinition {
  id: string;
  identifier: string;
  allowed_values?: string[] | null;
}

async function readProposal(page: Page, id: string) {
  return apiRequest<ChangeProposal>(page, `/api/proposals/${id}`);
}

function bySeq(proposal: ChangeProposal): ProposedOperation[] {
  return [...proposal.operations].sort((a, b) => a.seq - b.seq);
}

async function ruleIds(page: Page, mappingId: string): Promise<string[]> {
  const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
  return mapping.rules.map((r) => r.id);
}

async function allowedValues(page: Page, attributeId: string) {
  const attribute = await apiRequest<AttributeDefinition>(
    page,
    `/api/attribute-definitions/${attributeId}`,
  );
  return attribute.allowed_values;
}

/**
 * Open the class drawer for `cls` on the Classes page and wait for its
 * mapping-uses lookup that names every attribute (the drawer asks first with
 * the class id alone; Remove decides on the second answer).
 */
async function openClassAttributes(
  page: Page,
  cls: { id: string; title: string },
  attributeIds: string[],
) {
  const usesLoaded = page.waitForResponse(
    (r) =>
      r.url().includes("/api/mappings/uses") &&
      attributeIds.every((id) => r.url().includes(id)) &&
      r.ok(),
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

  const attributes = inspector.getByTestId("class-attributes");
  await expect(attributes).toBeVisible();
  for (const id of attributeIds) {
    await expect(attributes.getByTestId(`attribute-row-${id}`)).toBeVisible();
  }
  return attributes;
}

test.describe("Propose an attribute removal with its rule fixes", () => {
  // Proposals have no delete route and clearTestData does not drain mappings;
  // the created proposal is reverted first, then the seed.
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
   * A class with two attributes, `e2e_status` (allowed open, done, archived)
   * and `e2e_note`, and one applied element rule guarded on
   * `e2e_status in [done]`, checked through the API before any UI step.
   */
  async function seedGuardedAttribute(page: Page) {
    const sourceTaxonomy = await createTaxonomy(page, { title: "E2E Attribute Removal Source" });
    const sourceScheme = await createConceptScheme(page, sourceTaxonomy.id, {
      title: "E2E Attribute Removal Layer",
    });
    const sourceClass = await createClass(page, sourceScheme.id, {
      title: "E2E Attribute Removal Ticket",
    });
    const statusAttr = await apiRequest<AttributeDefinition>(
      page,
      `/api/classes/${sourceClass.id}/attribute-definitions`,
      {
        method: "POST",
        body: {
          identifier: "e2e_status",
          title: "E2E Status",
          datatype: "string",
          is_required: false,
          allowed_values: STATUS_VALUES,
        },
      },
    );
    const noteAttr = await apiRequest<AttributeDefinition>(
      page,
      `/api/classes/${sourceClass.id}/attribute-definitions`,
      {
        method: "POST",
        body: {
          identifier: "e2e_note",
          title: "E2E Note",
          datatype: "string",
          is_required: false,
        },
      },
    );
    const targetTaxonomy = await createTaxonomy(page, { title: "E2E Attribute Removal Target" });
    const targetScheme = await createConceptScheme(page, targetTaxonomy.id, {
      title: "E2E Attribute Removal Target Layer",
    });
    const targetClass = await createClass(page, targetScheme.id, {
      title: "E2E Attribute Removal Issue",
    });

    const when = { attribute: statusAttr.id, in: ["done"] };
    const seed = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: sourceTaxonomy.id,
        title: "E2E attribute removal seed",
        source: "user",
        operations: [
          {
            seq: 1,
            op: "create",
            kind: "mapping",
            ref: "e2e_map",
            fields: {
              identifier: "e2e_attribute_removal_mapping",
              title: "E2E Ticket as Issue",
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
              params: { source_class: sourceClass.id, target_class: targetClass.id, when },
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
    expect(mapping.rules[0].id).toBe(ruleId);
    expect(mapping.rules[0].params.when).toEqual(when);

    const statusUses = await apiRequest<{ uses: MappingUse[] }>(
      page,
      `/api/mappings/uses?entity_id=${statusAttr.id}`,
    );
    expect(statusUses.uses).toHaveLength(1);
    expect(statusUses.uses[0].rule_id).toBe(ruleId);
    const noteUses = await apiRequest<{ uses: MappingUse[] }>(
      page,
      `/api/mappings/uses?entity_id=${noteAttr.id}`,
    );
    expect(noteUses.uses).toHaveLength(0);

    expect(await allowedValues(page, statusAttr.id)).toEqual(STATUS_VALUES);

    return { sourceTaxonomy, sourceClass, statusAttr, noteAttr, mappingId, ruleId };
  }

  test("Removing the value the guard tests proposes it with the rule fix; nothing is applied", async ({
    page,
  }) => {
    const { sourceTaxonomy, sourceClass, statusAttr, noteAttr, mappingId, ruleId } =
      await seedGuardedAttribute(page);
    const attributes = await openClassAttributes(page, sourceClass, [statusAttr.id, noteAttr.id]);
    await expect(attributes.getByTestId(`attribute-row-${statusAttr.id}`)).toContainText(
      "e2e_status",
    );

    const drawer = page.getByTestId("propose-delete");
    const fixes = drawer.getByTestId("review-blocked-fixes");
    const use = fixes.getByTestId("review-blocked-fix-0");

    await test.step("A: the × on done opens the drawer listing the rule", async () => {
      await expect(attributes.getByTestId(`attribute-value-${statusAttr.id}-1`)).toContainText(
        "done",
      );
      const removeDone = attributes.getByTestId(`attribute-value-remove-${statusAttr.id}-1`);
      await expect(removeDone).toHaveAttribute(
        "aria-label",
        "Remove allowed value done of e2e_status",
      );
      await removeDone.click();

      await expect(drawer).toBeVisible();
      await expect(drawer).toHaveAttribute("role", "dialog");
      await expect(drawer).toHaveAccessibleName("Propose removing done from e2e_status");
      await expect(page.getByRole("dialog", { name: "Remove allowed value" })).toHaveCount(0);

      await expect(drawer.getByTestId("propose-delete-callout")).toContainText(
        "removing its allowed value done directly could break the ones that test it",
      );
      await expect(drawer.getByTestId("propose-delete-loading")).toHaveCount(0);
      await expect(drawer.getByTestId("propose-delete-preview-error")).toHaveCount(0);

      await expect(fixes).toBeVisible();
      await expect(use).toBeVisible();
      await expect(fixes.getByTestId("review-blocked-fix-1")).toHaveCount(0);
      await expect(use).toContainText(
        "element rule #1 of mapping e2e_attribute_removal_mapping (when.attribute)",
      );

      const remove = use.getByTestId("review-blocked-fix-0-remove");
      await expect(remove).toBeEnabled();
      await expect(remove).toHaveText("Remove rule");
      const edit = use.getByTestId("review-blocked-fix-0-edit");
      await expect(edit).toBeEnabled();
      await expect(edit).toHaveText("Edit rule");
      await expect(use.getByTestId("review-blocked-fix-0-fixed")).toHaveCount(0);
      await expect(use.getByTestId("review-blocked-fix-0-undo")).toHaveCount(0);

      await expect(drawer.getByTestId("propose-delete-summary")).toHaveText(UNFIXED_SUMMARY);
      await expect(drawer.getByTestId("propose-delete-title")).toHaveValue(
        "Remove allowed value done of attribute e2e_status",
      );
      const submit = drawer.getByTestId("propose-delete-submit");
      await expect(submit).toBeEnabled();
      await expect(submit).toHaveText("Propose removal");
    });

    await test.step("B: hold Remove rule and propose the removal", async () => {
      await use.getByTestId("review-blocked-fix-0-remove").click();
      await expect(use.getByTestId("review-blocked-fix-0-fixed")).toHaveText(HELD_FIX);
      await expect(drawer.getByTestId("propose-delete-summary")).toHaveText(FIXED_SUMMARY);

      await drawer
        .getByTestId("propose-delete-rationale")
        .fill("E2E: done is folded into archived");
      await drawer.getByTestId("propose-delete-submit").click();

      const done = drawer.getByTestId("propose-delete-done");
      await expect(done).toBeVisible();
      await expect(done).toContainText("with 1 rule fix applied ahead of the removal");
      await expect(drawer.getByTestId("propose-delete-form")).toHaveCount(0);

      const link = done.getByTestId("propose-delete-proposal-link");
      await expect(link).toHaveText("Remove allowed value done of attribute e2e_status");
      await expect(link).toHaveAttribute("href", /^\/app\/proposals\/[^/?]+$/);
      const href = (await link.getAttribute("href"))!;
      createdProposalId = href.split("/").pop()!;
    });

    await test.step("C: one open proposal, the update at seq 1 and the fix ahead", async () => {
      const proposal = await readProposal(page, createdProposalId!);
      expect(proposal.taxonomy_id).toBe(sourceTaxonomy.id);
      expect(proposal.status).toBe("open");
      const ops = bySeq(proposal);
      expect(ops).toHaveLength(2);
      expect(ops.map((o) => o.status)).toEqual(["pending", "pending"]);

      const removalOp = ops.find((o) => o.seq === 1)!;
      expect(removalOp).toMatchObject({
        op: "update",
        kind: "attribute",
        target_id: statusAttr.id,
        rationale: "E2E: done is folded into archived",
      });
      expect(removalOp.fields?.allowed_values).toEqual(["open", "archived"]);
      const uses = removalOp.mapping_in_use?.uses ?? [];
      expect(uses).toHaveLength(1);
      expect(uses[0].rule_id).toBe(ruleId);
      expect(uses[0].fixed_by_seq).toEqual(expect.any(Number));

      const fixOp = ops.find((o) => o.id !== removalOp.id)!;
      expect(fixOp).toMatchObject({ op: "delete", kind: "mapping_rule", target_id: ruleId });
      expect(fixOp.seq).toBe(uses[0].fixed_by_seq);
      expect(fixOp.seq).toBe(0);
    });

    await test.step("D: nothing was applied", async () => {
      expect(await allowedValues(page, statusAttr.id)).toEqual(STATUS_VALUES);
      expect(await ruleIds(page, mappingId)).toContain(ruleId);
    });
  });

  test("Removing a value no guard tests opens the drawer with no rule to fix; Cancel writes nothing", async ({
    page,
  }) => {
    const { sourceClass, statusAttr, noteAttr, mappingId, ruleId } =
      await seedGuardedAttribute(page);

    const writes: string[] = [];
    page.on("request", (request) => {
      const url = new URL(request.url());
      const method = request.method();
      if (
        method === "POST" &&
        url.pathname === "/api/proposals" &&
        !url.searchParams.has("dry_run")
      ) {
        writes.push(`${method} ${request.url()}`);
      }
      if (
        (method === "PUT" || method === "DELETE") &&
        url.pathname.startsWith("/api/attribute-definitions/")
      ) {
        writes.push(`${method} ${request.url()}`);
      }
    });

    const attributes = await openClassAttributes(page, sourceClass, [statusAttr.id, noteAttr.id]);
    const archived = attributes.getByTestId(`attribute-value-${statusAttr.id}-2`);
    await expect(archived).toContainText("archived");
    await attributes.getByTestId(`attribute-value-remove-${statusAttr.id}-2`).click();

    const drawer = page.getByTestId("propose-delete");
    await expect(drawer).toBeVisible();
    await expect(drawer).toHaveAccessibleName("Propose removing archived from e2e_status");
    await expect(page.getByRole("dialog", { name: "Remove allowed value" })).toHaveCount(0);

    await expect(drawer.getByTestId("propose-delete-loading")).toHaveCount(0);
    await expect(drawer.getByTestId("propose-delete-preview-error")).toHaveCount(0);
    // Once the dry run lists no use, the callout says plainly that no rule breaks.
    await expect(drawer.getByTestId("propose-delete-callout")).toHaveText(
      "Mapping rules name this attribute, but none breaks if the removal goes ahead. It goes in as a proposal, to apply in review.",
    );

    await expect(drawer.getByTestId("propose-delete-summary")).toHaveText(NO_RULE_SUMMARY);
    await expect(drawer.getByTestId("review-blocked-fixes")).toHaveCount(0);

    await expect(drawer.getByTestId("propose-delete-title")).toHaveValue(
      "Remove allowed value archived of attribute e2e_status",
    );
    const submit = drawer.getByTestId("propose-delete-submit");
    await expect(submit).toBeEnabled();
    await expect(submit).toHaveText("Propose removal");

    await drawer.getByTestId("propose-delete-cancel").click();
    await expect(drawer).toHaveCount(0);
    await expect(attributes).toBeVisible();
    await expect(archived).toContainText("archived");

    expect(writes).toEqual([]);
    expect(await allowedValues(page, statusAttr.id)).toEqual(STATUS_VALUES);
    expect(await ruleIds(page, mappingId)).toContain(ruleId);
  });

  test("An attribute no rule names is removed directly after a confirm", async ({ page }) => {
    const { sourceClass, statusAttr, noteAttr, mappingId, ruleId } =
      await seedGuardedAttribute(page);
    const attributes = await openClassAttributes(page, sourceClass, [statusAttr.id, noteAttr.id]);

    const noteRow = attributes.getByTestId(`attribute-row-${noteAttr.id}`);
    await expect(noteRow).toContainText("e2e_note");
    await expect(attributes.getByTestId(`attribute-value-remove-${noteAttr.id}-0`)).toHaveCount(0);

    const deleted = page.waitForResponse(
      (r) =>
        r.request().method() === "DELETE" &&
        r.url().includes(`/api/attribute-definitions/${noteAttr.id}`),
    );
    const removeNote = attributes.getByTestId(`attribute-remove-${noteAttr.id}`);
    await expect(removeNote).toHaveAttribute("aria-label", "Remove attribute e2e_note");
    await removeNote.click();

    const dialog = page.getByRole("dialog", { name: "Remove attribute" });
    await expect(dialog).toBeVisible();
    await expect(dialog).toContainText("Remove the attribute e2e_note? This cannot be undone.");
    await expect(page.getByTestId("propose-delete")).toHaveCount(0);

    await dialog.getByRole("button", { name: "Remove", exact: true }).click();
    expect((await deleted).status()).toBe(204);

    await expect(dialog).toHaveCount(0);
    await expect(noteRow).toHaveCount(0);
    await expect(attributes.getByTestId(`attribute-row-${statusAttr.id}`)).toBeVisible();

    const noteResponse = await page.request.get(
      `${API_BASE}/api/attribute-definitions/${noteAttr.id}`,
    );
    expect(noteResponse.status()).toBe(404);
    expect(await allowedValues(page, statusAttr.id)).toEqual(STATUS_VALUES);
    expect(await ruleIds(page, mappingId)).toContain(ruleId);
  });
});
