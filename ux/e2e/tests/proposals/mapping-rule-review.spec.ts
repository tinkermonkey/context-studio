import { test, expect } from "../../fixtures/app-test";
import { apiRequest } from "../../fixtures/api-client";
import {
  clearTestData,
  createClass,
  createConceptScheme,
  createTaxonomy,
} from "../../fixtures/test-helpers";

/**
 * Reviewing a mapping rule operation (#1758). A proposal on the source taxonomy
 * creates a mapping and an element rule; the rule reads as source chip -> target
 * chip on the proposal page, and after the apply on the mapping page, the
 * taxonomy's Mappings panel and the classes' "Used by mapping rules" panel.
 * Plan: e2e/documentation/specs/mapping-rule-review.md
 *
 * No LLM call is made. The proposal is seeded through the public API and every
 * decision hits the real isolated backend.
 */

interface ProposedOperation {
  id: string;
  seq: number;
  kind: string;
  status: string;
  result_entity_id?: string | null;
}

interface ChangeProposal {
  id: string;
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

async function readProposal(page: import("@playwright/test").Page, id: string) {
  return apiRequest<ChangeProposal>(page, `/api/proposals/${id}`);
}

test.describe("Mapping rule review", () => {
  // A mapping has no delete route and a class named by a rule cannot be deleted,
  // so the proposal is reverted before the shared cleanup.
  let proposalId: string | null = null;

  test.afterEach(async ({ page }) => {
    if (proposalId) {
      const id = proposalId;
      proposalId = null;
      await apiRequest(page, `/api/proposals/${id}/revert`, { method: "POST" });
    }
    await clearTestData(page);
  });

  test("a mapping rule proposal is reviewed, accepted, and read on the mapping page", async ({
    page,
  }) => {
    const sourceTaxonomy = await createTaxonomy(page, { title: "E2E Mapping Source" });
    const sourceScheme = await createConceptScheme(page, sourceTaxonomy.id, {
      title: "E2E Mapping Source Layer",
    });
    const sourceClass = await createClass(page, sourceScheme.id, { title: "E2E Mapping Persona" });
    const targetTaxonomy = await createTaxonomy(page, { title: "E2E Mapping Target" });
    const targetScheme = await createConceptScheme(page, targetTaxonomy.id, {
      title: "E2E Mapping Target Layer",
    });
    const targetClass = await createClass(page, targetScheme.id, { title: "E2E Mapping Person" });

    const proposal = await apiRequest<ChangeProposal>(page, "/api/proposals", {
      method: "POST",
      body: {
        taxonomy_id: sourceTaxonomy.id,
        title: "E2E mapping rule proposal",
        source: "user",
        operations: [
          {
            seq: 1,
            op: "create",
            kind: "mapping",
            ref: "e2e_map",
            fields: {
              identifier: "e2e_mapping",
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
    proposalId = proposal.id;
    expect(proposal.operations.map((o) => o.status)).toEqual(["pending", "pending"]);
    const mappingOp = proposal.operations.find((o) => o.kind === "mapping")!;
    const ruleOp = proposal.operations.find((o) => o.kind === "mapping_rule")!;
    expect(mappingOp).toBeDefined();
    expect(ruleOp).toBeDefined();

    const row = (id: string) => page.getByTestId(`review-row-${id}`);
    const afterId = `operation-rule-after-${ruleOp.id}`;

    await test.step("A: the list row reads as source chip -> target chip", async () => {
      await page.goto(`/app/proposals/${proposal.id}`);
      await page.waitForLoadState("networkidle");
      await expect(page.getByTestId("proposal-page")).toBeVisible();
      await expect(row(ruleOp.id)).toBeVisible();

      const diff = row(ruleOp.id).getByTestId(`operation-diff-${ruleOp.id}`);
      await expect(diff).toHaveAttribute("data-op", "create");
      const after = diff.getByTestId(afterId);
      await expect(after).toBeVisible();
      const source = after.getByTestId(`${afterId}-source-chip`);
      await expect(source).toHaveText("E2E Mapping Persona");
      await expect(source).toHaveAttribute("data-entity-id", sourceClass.id);
      const target = after.getByTestId(`${afterId}-target-chip`);
      await expect(target).toHaveText("E2E Mapping Person");
      await expect(target).toHaveAttribute("data-entity-id", targetClass.id);
      await expect(after.getByRole("img", { name: "becomes" })).toBeVisible();
      await expect(diff.getByTestId(`operation-rule-before-${ruleOp.id}`)).toHaveCount(0);
      await expect(diff.getByTestId(`${afterId}-source-broken`)).toHaveCount(0);
      await expect(diff.getByTestId(`${afterId}-target-broken`)).toHaveCount(0);

      await expect(row(mappingOp.id)).toBeVisible();
    });

    await test.step("B: the inspector shows the chips", async () => {
      await row(ruleOp.id).click();
      await expect(row(ruleOp.id)).toHaveAttribute("aria-selected", "true");
      await expect(page).toHaveURL(new RegExp(`selected=${ruleOp.id}`));

      const change = page.getByTestId("review-inspector").getByTestId("review-the-change");
      await expect(change.getByTestId("review-mapping-rule-where")).toContainText("element rule");
      await expect(change.getByTestId(`${afterId}-source-chip`)).toHaveText("E2E Mapping Persona");
      await expect(change.getByTestId(`${afterId}-target-chip`)).toHaveText("E2E Mapping Person");
      await expect(page.getByTestId("review-inspector-status")).toHaveText("needs decision");
      await expect(page.getByTestId("review-correct")).toBeEnabled();
    });

    await test.step("C: accept the mapping, then the rule", async () => {
      await row(mappingOp.id).click();
      await expect(row(mappingOp.id)).toHaveAttribute("aria-selected", "true");
      await page.getByTestId("review-correct").click();
      await expect
        .poll(async () => {
          const op = (await readProposal(page, proposal.id)).operations.find(
            (o) => o.id === mappingOp.id,
          );
          return op?.status === "applied" && !!op.result_entity_id;
        })
        .toBe(true);

      await expect(row(ruleOp.id)).toBeVisible();
      await row(ruleOp.id).click();
      await expect(row(ruleOp.id)).toHaveAttribute("aria-selected", "true");
      await page.getByTestId("review-correct").click();

      await expect(page.getByTestId("proposal-tally")).toHaveText("All 2 decided");
      await expect(page.getByTestId("proposal-decided-counts")).toHaveText(
        "2 applied · 0 rejected",
      );
      await page
        .getByTestId("proposal-operation-filter")
        .getByRole("radio", { name: /^All/ })
        .click();

      const decided = await readProposal(page, proposal.id);
      expect(decided.operations.map((o) => o.status)).toEqual(["applied", "applied"]);
    });

    const decided = await readProposal(page, proposal.id);
    const mappingId = decided.operations.find((o) => o.id === mappingOp.id)!.result_entity_id!;
    const ruleId = decided.operations.find((o) => o.id === ruleOp.id)!.result_entity_id!;
    expect(mappingId).toEqual(expect.any(String));
    expect(ruleId).toEqual(expect.any(String));

    const mapping = await apiRequest<MappingDetail>(page, `/api/mappings/${mappingId}`);
    expect(mapping.rules).toHaveLength(1);
    expect(mapping.rules[0]).toMatchObject({
      id: ruleId,
      kind: "element",
      params: { source_class: sourceClass.id, target_class: targetClass.id },
    });

    await test.step("D: the Mappings panel leads to the read-only mapping page", async () => {
      await page.goto(`/app/schema/taxonomies/${sourceTaxonomy.id}`);
      await page.waitForLoadState("networkidle");
      await expect(page.getByTestId("taxonomy-page")).toBeVisible();
      await expect(page.getByTestId("taxonomy-mappings-panel")).toBeVisible();
      await page.getByTestId(`taxonomy-mapping-link-${mappingId}`).click();

      await expect(page).toHaveURL(new RegExp(`/app/schema/mappings/${mappingId}`));
      await expect(page.getByTestId("mapping-page")).toBeVisible();
      await expect(page.getByTestId("mapping-read-only")).toBeVisible();

      const rules = page.getByTestId("mapping-rules-element");
      await expect(rules).toBeVisible();
      await expect(rules).toContainText("Element rules");
      const ruleRow = rules.getByTestId(`mapping-rule-${ruleId}`);
      await expect(ruleRow).toBeVisible();
      // The rule changes only through a proposal: its only buttons start one (#1874).
      await expect(ruleRow.getByRole("button")).toHaveCount(2);
      await expect(ruleRow.getByTestId(`mapping-rule-actions-${ruleId}-change`)).toHaveText(
        "Propose a change",
      );
      await expect(ruleRow.getByTestId(`mapping-rule-actions-${ruleId}-delete`)).toHaveText(
        "Propose delete",
      );

      const line = page.getByTestId(`mapping-rule-line-${ruleId}`);
      const source = line.getByTestId(`mapping-rule-line-${ruleId}-source-chip`);
      await expect(source).toHaveText("E2E Mapping Persona");
      await expect(source).toHaveAttribute("data-entity-id", sourceClass.id);
      const target = line.getByTestId(`mapping-rule-line-${ruleId}-target-chip`);
      await expect(target).toHaveText("E2E Mapping Person");
      await expect(target).toHaveAttribute("data-entity-id", targetClass.id);
      await expect(line.getByTestId(`mapping-rule-line-${ruleId}-source-broken`)).toHaveCount(0);
      await expect(line.getByTestId(`mapping-rule-line-${ruleId}-target-broken`)).toHaveCount(0);

      await expect(page.getByTestId("mapping-problems")).toHaveCount(0);
      await expect(page.getByTestId(`mapping-rule-problem-${ruleId}`)).toHaveCount(0);
      await expect(page.getByTestId("mapping-no-rules")).toHaveCount(0);
    });

    await test.step("E: both classes list the rule under Used by mapping rules", async () => {
      for (const [cls, side] of [
        [sourceClass, "source"],
        [targetClass, "target"],
      ] as const) {
        await page.goto(`/app/schema/classes/${cls.id}`);
        await page.waitForLoadState("networkidle");
        await expect(page.getByTestId("class-page")).toBeVisible();
        const usedBy = page.getByTestId("mapping-used-by");
        await expect(usedBy).toBeVisible();
        const use = usedBy
          .getByTestId("mapping-uses")
          .getByTestId(`mapping-use-${ruleId}-${cls.id}`);
        await expect(use).toBeVisible();
        await expect(use).toContainText(side);
        if (side === "source") {
          await use.getByRole("link").first().click();
          await expect(page.getByTestId("mapping-page")).toBeVisible();
          await expect(page).toHaveURL(new RegExp(`/app/schema/mappings/${mappingId}`));
        }
      }
    });
  });
});
