import type { Page } from "@playwright/test";
import { test, expect } from "../../fixtures/app-test";
import {
  createTaxonomy,
  createConceptScheme,
  createClass,
  createIndividual,
  createPropertyDefinition,
  clearTestData,
  type ConceptScheme,
} from "../../fixtures/factories";

/**
 * Schema graph view (/app/graph/schema, #1319): one taxonomy's classes, one
 * lane per concept scheme, with property-definition (domain to range) and
 * subclass-of edges. Covers the default view, the taxonomy and scheme
 * dropdowns, the inspector with "Properties with no range class", and
 * navigation between the data graph and the schema graph.
 *
 * Plan: ux/e2e/documentation/specs/schema-graph-view.md
 *
 * Nodes are located by role + aria-label inside the canvas (role locators skip
 * Heimdall's aria-hidden measurement copy). Lanes are Heimdall's
 * `.graph-lane[data-layer-id]` groups, titled "<SCHEME> <count>". Sidebar items
 * carry no data-testid, so they are located by role and name.
 */

interface Seed {
  app: ConceptScheme;
  biz: ConceptScheme;
  products: ConceptScheme;
}

const EMPTY_INSPECTOR = "Select a class to see its properties and relationships";
const NO_OPEN_PROPERTIES = "None: every property is drawn as an edge.";

async function seedSchema(page: Page): Promise<Seed> {
  // Enterprise Model: the default taxonomy (two schemes with classes).
  const ent = await createTaxonomy(page, { title: "Enterprise Model" });
  const app = await createConceptScheme(page, ent.id, { title: "Application" });
  const biz = await createConceptScheme(page, ent.id, { title: "Business" });

  const appComponent = await createClass(page, app.id, { title: "Application Component" });
  const bizService = await createClass(page, biz.id, { title: "Business Service" });
  const bizProcess = await createClass(page, biz.id, { title: "Business Process" });
  await createClass(page, biz.id, {
    title: "Customer Service",
    parent_class_id: bizService.id,
  });

  await createPropertyDefinition(page, {
    identifier: "realizes",
    title: "Realizes",
    domain_class_id: appComponent.id,
    range_class_id: bizService.id,
  });
  await createPropertyDefinition(page, {
    identifier: "triggers",
    title: "Triggers",
    domain_class_id: bizProcess.id,
    range_class_id: bizService.id,
  });
  // No range: listed under "Properties with no range class", never an edge.
  await createPropertyDefinition(page, {
    identifier: "owner-name",
    title: "Owner name",
    domain_class_id: appComponent.id,
  });
  // Individuals never appear on the schema graph.
  await createIndividual(page, { title: "CRM System", class_ids: [appComponent.id] });

  // Product Catalog: a second taxonomy with classes (one scheme).
  const cat = await createTaxonomy(page, { title: "Product Catalog" });
  const products = await createConceptScheme(page, cat.id, { title: "Products" });
  const product = await createClass(page, products.id, { title: "Product" });
  const category = await createClass(page, products.id, { title: "Category" });
  await createPropertyDefinition(page, {
    identifier: "belongs-to",
    title: "Belongs to",
    domain_class_id: product.id,
    range_class_id: category.id,
  });

  // Draft Model: the most schemes, but no classes, so neither default nor offered.
  const draft = await createTaxonomy(page, { title: "Draft Model" });
  for (const title of ["Draft One", "Draft Two", "Draft Three"]) {
    await createConceptScheme(page, draft.id, { title });
  }

  return { app, biz, products };
}

function canvasNode(page: Page, name: string) {
  return page.getByTestId("graph-canvas").getByRole("button", { name, exact: true });
}

/** The lane of a scheme in the layered layout; its text is the upper-cased title then the class count. */
function layerLane(page: Page, schemeId: string) {
  return page.getByTestId("graph-canvas").locator(`.graph-lane[data-layer-id="${schemeId}"]`);
}

function sidebarItem(page: Page, name: string) {
  return page
    .getByRole("navigation", { name: "Sidebar navigation" })
    .getByRole("button", { name, exact: true });
}

test.describe("Schema Graph View", () => {
  let seed: Seed;

  test.beforeEach(async ({ page }) => {
    seed = await seedSchema(page);
    await page.goto("/app/graph/schema");
    await page.waitForLoadState("networkidle");
    await expect(page.getByTestId("schema-graph-page")).toBeVisible();
    await expect(page.getByTestId("graph-canvas")).toBeVisible();
    await expect(page.getByTestId("schema-graph-visible-counts")).toHaveText("4 classes · 3 edges");
  });

  test.afterEach(async ({ page }) => {
    await clearTestData(page);
  });

  test("opens on the taxonomy with the most schemes, in layered lanes, with counts", async ({
    page,
  }) => {
    const canvas = page.getByTestId("graph-canvas");
    const layoutToggle = page.getByTestId("schema-graph-layout-toggle");

    await expect(page.getByTestId("schema-graph-toolbar")).toBeVisible();

    // Draft Model has more schemes but no classes, so Enterprise Model is the default.
    await expect(page.getByTestId("schema-graph-taxonomy-filter")).toContainText(
      "Enterprise Model",
    );
    await expect(page.getByTestId("schema-graph-taxonomy-filter")).not.toContainText("Draft Model");
    await expect(page.getByTestId("schema-graph-scheme-filter")).toContainText("All");

    await expect(layoutToggle.getByRole("radio", { name: "Layered" })).toHaveAttribute(
      "aria-checked",
      "true",
    );
    await expect(canvas).toHaveAttribute("data-layout", "layered");
    await expect(page.getByTestId("schema-graph-visible-counts")).toHaveText("4 classes · 3 edges");

    // Only the default taxonomy's classes are nodes.
    await expect(canvasNode(page, "Application Component (class)")).toBeVisible();
    await expect(canvasNode(page, "Business Service (class)")).toBeVisible();
    await expect(canvasNode(page, "Business Process (class)")).toBeVisible();
    await expect(canvasNode(page, "Customer Service (class)")).toBeVisible();
    await expect(canvasNode(page, "CRM System (individual)")).toHaveCount(0);
    await expect(canvasNode(page, "Product (class)")).toHaveCount(0);
    await expect(canvasNode(page, "Category (class)")).toHaveCount(0);

    // One lane per scheme.
    const appLane = layerLane(page, seed.app.id);
    const bizLane = layerLane(page, seed.biz.id);
    await expect(appLane).toBeVisible();
    await expect(appLane).toHaveText(/^\s*application\s*1\s*$/i);
    await expect(bizLane).toBeVisible();
    await expect(bizLane).toHaveText(/^\s*business\s*3\s*$/i);

    // Schema legend: property and subclass counts, no cross-layer count.
    await expect(page.getByTestId("graph-layer-legend")).toBeVisible();
    await expect(page.getByTestId("graph-legend-layer")).toHaveCount(2);
    await expect(page.getByTestId("graph-legend-property-count")).toHaveText("2");
    await expect(page.getByTestId("graph-legend-subclass-count")).toHaveText("1");
    await expect(page.getByTestId("graph-legend-cross-layer-count")).toHaveCount(0);

    // Nothing selected yet.
    await expect(page.getByTestId("schema-graph-shell")).toBeVisible();
    await expect(page.getByTestId("node-inspector")).toContainText(EMPTY_INSPECTOR);
    await expect(page.getByTestId("class-open-properties")).toHaveCount(0);
  });

  test("switching taxonomy through the searchable dropdown resets schemes and selection", async ({
    page,
  }) => {
    const trigger = page.getByTestId("schema-graph-taxonomy-filter");
    const panel = page.getByTestId("schema-graph-taxonomy-filter-panel");
    const search = panel.getByRole("textbox", { name: "Search taxonomies" });
    const entOption = panel.getByRole("radio", { name: /^Enterprise Model/ });
    const catOption = panel.getByRole("radio", { name: /^Product Catalog/ });
    const bizServiceNode = canvasNode(page, "Business Service (class)");

    // 1: select a class, so the switch has a selection to clear.
    await bizServiceNode.click();
    await expect(bizServiceNode).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByTestId("node-inspector")).toContainText("Business Service");

    // 2-3: open the panel; only taxonomies with classes are offered.
    await trigger.click();
    await expect(trigger).toHaveAttribute("aria-expanded", "true");
    await expect(panel).toBeVisible();
    await expect(entOption).toBeVisible();
    await expect(entOption).toHaveAttribute("aria-checked", "true");
    await expect(catOption).toBeVisible();
    await expect(catOption).toHaveAttribute("aria-checked", "false");
    await expect(panel.getByRole("radio", { name: /^Draft Model/ })).toHaveCount(0);
    await expect(panel.getByRole("radio")).toHaveCount(2);

    // 4: search narrows the options.
    await search.fill("catalog");
    await expect(catOption).toBeVisible();
    await expect(entOption).toHaveCount(0);

    // 5: a radio pick switches taxonomy and closes the panel.
    await catOption.click();
    await expect(panel).toBeHidden();
    await expect(trigger).toContainText("Product Catalog");
    await expect(page.getByTestId("schema-graph-scheme-filter")).toContainText("All");
    await expect(page.getByTestId("schema-graph-visible-counts")).toHaveText("2 classes · 1 edges");
    await expect(canvasNode(page, "Product (class)")).toBeVisible();
    await expect(canvasNode(page, "Category (class)")).toBeVisible();
    await expect(bizServiceNode).toHaveCount(0);

    const productsLane = layerLane(page, seed.products.id);
    await expect(productsLane).toBeVisible();
    await expect(productsLane).toHaveText(/^\s*products\s*2\s*$/i);
    await expect(page.getByTestId("graph-legend-layer")).toHaveCount(1);
    await expect(page.getByTestId("graph-legend-property-count")).toHaveText("1");
    await expect(page.getByTestId("graph-legend-subclass-count")).toHaveText("0");
    await expect(page.getByTestId("node-inspector")).toContainText(EMPTY_INSPECTOR);

    // Re-open: the search query reset on close and both taxonomies are listed again.
    await trigger.click();
    await expect(panel).toBeVisible();
    await expect(search).toHaveValue("");
    await expect(entOption).toBeVisible();
    await expect(entOption).toHaveAttribute("aria-checked", "false");
    await expect(catOption).toBeVisible();
    await expect(catOption).toHaveAttribute("aria-checked", "true");
  });

  test("narrowing schemes hides their classes and edges; inspector navigation restores them", async ({
    page,
  }) => {
    const trigger = page.getByTestId("schema-graph-scheme-filter");
    const panel = page.getByTestId("schema-graph-scheme-filter-panel");
    const search = panel.getByRole("textbox", { name: "Search schemes" });
    const appOption = panel.getByRole("option", { name: /^Application/ });
    const bizOption = panel.getByRole("option", { name: /^Business/ });
    const counts = page.getByTestId("schema-graph-visible-counts");
    const inspector = page.getByTestId("node-inspector");
    const openProperties = page.getByTestId("class-open-properties");
    const appComponentNode = canvasNode(page, "Application Component (class)");
    const bizServiceNode = canvasNode(page, "Business Service (class)");

    // 1: select Application Component.
    await appComponentNode.click();
    await expect(appComponentNode).toHaveAttribute("aria-pressed", "true");
    await expect(openProperties).toBeVisible();

    // 2: open the scheme panel; every scheme is selected.
    await trigger.click();
    await expect(panel).toBeVisible();
    await expect(appOption).toHaveAttribute("aria-selected", "true");
    await expect(bizOption).toHaveAttribute("aria-selected", "true");

    // 3: search narrows the options; clearing it brings them back.
    await search.fill("app");
    await expect(appOption).toBeVisible();
    await expect(bizOption).toHaveCount(0);
    await search.fill("");
    await expect(appOption).toBeVisible();
    await expect(bizOption).toBeVisible();

    // 4: hide Application (the checkbox panel stays open), then close with Escape.
    await appOption.click();
    await expect(appOption).toHaveAttribute("aria-selected", "false");
    await expect(panel).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(panel).toBeHidden();

    await expect(trigger).toContainText("Business");
    await expect(counts).toHaveText("3 classes · 2 edges");
    await expect(appComponentNode).toHaveCount(0);
    await expect(layerLane(page, seed.app.id)).toHaveCount(0);
    await expect(layerLane(page, seed.biz.id)).toBeVisible();
    await expect(page.getByTestId("graph-legend-layer")).toHaveCount(1);
    await expect(page.getByTestId("graph-legend-property-count")).toHaveText("1");
    await expect(page.getByTestId("graph-legend-subclass-count")).toHaveText("1");
    // The hidden class is no longer shown as selected.
    await expect(inspector).toContainText(EMPTY_INSPECTOR);
    await expect(openProperties).toHaveCount(0);

    // Re-showing the scheme shows the class selected again (intended: the page
    // hides a filtered-out selection rather than dropping it).
    await trigger.click();
    await expect(panel).toBeVisible();
    await appOption.click();
    await expect(appOption).toHaveAttribute("aria-selected", "true");
    await page.keyboard.press("Escape");
    await expect(panel).toBeHidden();
    await expect(counts).toHaveText("4 classes · 3 edges");
    await expect(appComponentNode).toHaveAttribute("aria-pressed", "true");
    await expect(inspector).toContainText("Application Component");
    await expect(openProperties).toBeVisible();

    // Hide Application again for the navigation step.
    await trigger.click();
    await expect(panel).toBeVisible();
    await appOption.click();
    await expect(appOption).toHaveAttribute("aria-selected", "false");
    await page.keyboard.press("Escape");
    await expect(panel).toBeHidden();
    await expect(counts).toHaveText("3 classes · 2 edges");
    await expect(appComponentNode).toHaveCount(0);

    // 5: navigating from the inspector to a filtered-out class adds its scheme back.
    await bizServiceNode.click();
    await expect(bizServiceNode).toHaveAttribute("aria-pressed", "true");
    await inspector.getByRole("button", { name: /^Navigate to Application Component/ }).click();

    await expect(trigger).toContainText("All");
    await expect(counts).toHaveText("4 classes · 3 edges");
    await expect(appComponentNode).toBeVisible();
    await expect(appComponentNode).toHaveAttribute("aria-pressed", "true");
    await expect(bizServiceNode).toHaveAttribute("aria-pressed", "false");
    await expect(inspector).toContainText("Application Component");

    // 6: deselect every scheme.
    await trigger.click();
    await expect(panel).toBeVisible();
    await appOption.click();
    await expect(appOption).toHaveAttribute("aria-selected", "false");
    await bizOption.click();
    await expect(bizOption).toHaveAttribute("aria-selected", "false");
    await page.keyboard.press("Escape");
    await expect(panel).toBeHidden();

    await expect(trigger).toContainText("0 selected");
    await expect(page.getByTestId("graph-canvas-empty")).toBeVisible();
    await expect(page.getByTestId("graph-canvas-empty")).toContainText(
      "No classes in the chosen schemes",
    );
    await expect(page.getByTestId("graph-canvas").getByRole("button")).toHaveCount(0);
    await expect(page.getByTestId("graph-layer-legend")).toHaveCount(0);
    await expect(counts).toHaveText("0 classes · 0 edges");
  });

  test("selecting a class shows the inspector and its properties with no range class", async ({
    page,
  }) => {
    const inspector = page.getByTestId("node-inspector");
    const relationshipCount = page.getByTestId("node-inspector-relationship-count");
    const openProperties = page.getByTestId("class-open-properties");
    const appComponentNode = canvasNode(page, "Application Component (class)");
    const bizServiceNode = canvasNode(page, "Business Service (class)");
    const customerServiceNode = canvasNode(page, "Customer Service (class)");

    // 1: Application Component: one schema edge, one property with no range.
    await appComponentNode.click();
    await expect(appComponentNode).toHaveAttribute("aria-pressed", "true");
    await expect(inspector).toContainText("Application Component");
    await expect(inspector).toContainText("Class");
    await expect(inspector).toContainText("Application");
    await expect(inspector).toContainText("Enterprise Model");
    await expect(inspector).toContainText("Realizes");
    await expect(relationshipCount).toHaveText("1 relationship");
    await expect(
      inspector.getByRole("button", { name: /^Navigate to Business Service/ }),
    ).toBeVisible();
    await expect(page.getByTestId("node-inspector-open-page-link")).toBeVisible();
    await expect(page.getByTestId("node-inspector-focus-button")).toHaveCount(0);

    await expect(openProperties).toBeVisible();
    await expect(openProperties).toContainText("Properties with no range class");
    await expect(openProperties).toContainText("Owner name");
    await expect(openProperties).toContainText("owner-name");
    await expect(openProperties).not.toContainText("Realizes");

    // 2: Business Service: incoming property and subclass edges, no open properties.
    await bizServiceNode.click();
    await expect(appComponentNode).toHaveAttribute("aria-pressed", "false");
    await expect(bizServiceNode).toHaveAttribute("aria-pressed", "true");
    await expect(inspector).toContainText("Business Service");
    await expect(inspector).toContainText("Business");
    await expect(inspector).toContainText("Realizes");
    await expect(inspector).toContainText("Triggers");
    await expect(inspector).toContainText("subclass of");
    await expect(relationshipCount).toHaveText("3 relationships");
    await expect(
      inspector.getByRole("button", { name: /^Navigate to Application Component/ }),
    ).toBeVisible();
    await expect(
      inspector.getByRole("button", { name: /^Navigate to Business Process/ }),
    ).toBeVisible();
    await expect(
      inspector.getByRole("button", { name: /^Navigate to Customer Service/ }),
    ).toBeVisible();
    await expect(openProperties).toContainText(NO_OPEN_PROPERTIES);
    await expect(openProperties).not.toContainText("Owner name");

    // 3: navigate to Customer Service from the inspector.
    await inspector.getByRole("button", { name: /^Navigate to Customer Service/ }).click();
    await expect(customerServiceNode).toHaveAttribute("aria-pressed", "true");
    await expect(bizServiceNode).toHaveAttribute("aria-pressed", "false");
    await expect(inspector).toContainText("Customer Service");
    await expect(inspector).toContainText("subclass of");
    await expect(relationshipCount).toHaveText("1 relationship");
    await expect(openProperties).toContainText(NO_OPEN_PROPERTIES);
    await expect(page.getByTestId("schema-graph-visible-counts")).toHaveText("4 classes · 3 edges");
  });

  test("header links and the sidebar move between the data graph and the schema graph", async ({
    page,
  }) => {
    const dataGraphItem = sidebarItem(page, "Data graph");
    const schemaGraphItem = sidebarItem(page, "Schema graph");
    const dataGraphUrl = /\/app\/graph\/?(?:\?.*)?$/;
    const schemaGraphUrl = /\/app\/graph\/schema\/?(?:\?.*)?$/;

    await page.goto("/app/graph");
    await page.waitForLoadState("networkidle");
    await expect(page.getByTestId("graph-page")).toBeVisible();

    // 1: the data graph is the active sidebar item.
    await expect(dataGraphItem).toHaveAttribute("aria-current", "page");
    await expect(schemaGraphItem).not.toHaveAttribute("aria-current", "page");

    // 2: data graph header link to the schema graph.
    await page.getByTestId("graph-schema-link").click();
    await expect(page).toHaveURL(schemaGraphUrl);
    await expect(page.getByTestId("schema-graph-page")).toBeVisible();
    await expect(page.getByTestId("graph-page")).toHaveCount(0);
    await expect(page.getByTestId("schema-graph-visible-counts")).toHaveText("4 classes · 3 edges");
    await expect(schemaGraphItem).toHaveAttribute("aria-current", "page");
    await expect(dataGraphItem).not.toHaveAttribute("aria-current", "page");

    // 3: schema graph header link back to the data graph.
    await page.getByTestId("schema-graph-data-link").click();
    await expect(page).toHaveURL(dataGraphUrl);
    await expect(page.getByTestId("graph-page")).toBeVisible();
    await expect(page.getByTestId("schema-graph-page")).toHaveCount(0);
    await expect(dataGraphItem).toHaveAttribute("aria-current", "page");
    await expect(schemaGraphItem).not.toHaveAttribute("aria-current", "page");

    // 4: sidebar to the schema graph.
    await schemaGraphItem.click();
    await expect(page).toHaveURL(schemaGraphUrl);
    await expect(page.getByTestId("schema-graph-page")).toBeVisible();
    await expect(schemaGraphItem).toHaveAttribute("aria-current", "page");

    // 5: sidebar back to the data graph.
    await dataGraphItem.click();
    await expect(page).toHaveURL(dataGraphUrl);
    await expect(page.getByTestId("graph-page")).toBeVisible();
    await expect(dataGraphItem).toHaveAttribute("aria-current", "page");
  });
});
