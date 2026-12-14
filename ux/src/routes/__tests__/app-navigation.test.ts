import { describe, it, expect } from "vitest";
import {
  NAV_ACTIONS,
  SIDEBAR_PATH_MAP,
  getActiveItemId,
  getBreadcrumbLabels,
  isSharedEntityPage,
} from "../-app-navigation";

describe("app navigation — Navigator mode", () => {
  it.each([
    ["/app/schema/taxonomies/t1", "schema", "schema-taxonomies"],
    ["/app/schema/classes/c1", "schema", "schema-classes"],
    ["/app/schema/classes/c1", "data", "data"],
    ["/app/schema/schemes/s1", "data", "data"],
    // List pages and individual pages keep their own area.
    ["/app/schema/classes", "data", "schema-classes"],
    ["/app/data/individuals/i1", "schema", "data-individuals"],
  ] as const)("highlights %s in %s mode as %s", (path, mode, id) => {
    expect(getActiveItemId(path, mode)).toBe(id);
  });

  it("treats only taxonomy, scheme and class pages as shared by both modes", () => {
    expect(isSharedEntityPage("/app/schema/classes/c1")).toBe(true);
    expect(isSharedEntityPage("/app/schema/classes")).toBe(false);
    expect(isSharedEntityPage("/app/schema/properties/p1")).toBe(false);
    expect(isSharedEntityPage("/app/data/individuals/i1")).toBe(false);
  });
});

describe("app navigation — pipelines", () => {
  it("maps pipelines sidebar items to their routes", () => {
    expect(SIDEBAR_PATH_MAP["pipelines"]).toBe("/app/pipelines");
    expect(SIDEBAR_PATH_MAP["pipelines-types"]).toBe("/app/pipelines");
    expect(SIDEBAR_PATH_MAP["pipelines-runs"]).toBe("/app/pipelines/runs");
  });

  it("registers command-palette actions for pipeline types and runs", () => {
    const byId = Object.fromEntries(NAV_ACTIONS.map((a) => [a.id, a]));
    expect(byId["nav-pipelines"]).toMatchObject({
      label: "Pipeline Types",
      to: "/app/pipelines",
    });
    expect(byId["nav-pipeline-runs"]).toMatchObject({
      label: "Pipeline Runs",
      to: "/app/pipelines/runs",
    });
  });

  it.each([
    ["/app/pipelines", "pipelines-types"],
    ["/app/pipelines/types/individual_extraction/run", "pipelines-types"],
    ["/app/pipelines/runs", "pipelines-runs"],
    ["/app/pipelines/batches/abc-123", "pipelines-runs"],
  ])("highlights the right sidebar item for %s", (path, id) => {
    expect(getActiveItemId(path)).toBe(id);
  });

  it.each([
    ["/app/pipelines", ["Pipelines", "Pipeline Types"]],
    ["/app/pipelines/runs", ["Pipelines", "Runs"]],
    [
      "/app/pipelines/types/individual_extraction/run",
      ["Pipelines", "Pipeline Types", "individual_extraction", "Run"],
    ],
    ["/app/pipelines/batches/abc-123", ["Pipelines", "Runs", "Batch abc-123"]],
  ])("labels breadcrumbs for %s", (path, labels) => {
    expect(getBreadcrumbLabels(path)).toEqual(labels);
  });

  it("wires the review value route into sidebar, palette and breadcrumbs", () => {
    expect(SIDEBAR_PATH_MAP["pipelines-review-value"]).toBe("/app/pipelines/review-value");
    expect(getActiveItemId("/app/pipelines/review-value")).toBe("pipelines-review-value");
    expect(getBreadcrumbLabels("/app/pipelines/review-value")).toEqual([
      "Pipelines",
      "Review value",
    ]);
    const action = NAV_ACTIONS.find((a) => a.id === "nav-review-value");
    expect(action).toMatchObject({ label: "Review value", to: "/app/pipelines/review-value" });
  });

  it("wires the benchmark gold route into sidebar, palette and breadcrumbs", () => {
    expect(SIDEBAR_PATH_MAP["pipelines-gold"]).toBe("/app/pipelines/gold");
    expect(getActiveItemId("/app/pipelines/gold")).toBe("pipelines-gold");
    expect(getBreadcrumbLabels("/app/pipelines/gold")).toEqual(["Pipelines", "Benchmark gold"]);
    const action = NAV_ACTIONS.find((a) => a.id === "nav-benchmark-gold");
    expect(action).toMatchObject({ label: "Benchmark gold", to: "/app/pipelines/gold" });
  });

  it("has no Extraction review route (retired: extractions are reviewed as proposals)", () => {
    expect(SIDEBAR_PATH_MAP["pipelines-review"]).toBeUndefined();
    expect(NAV_ACTIONS.find((a) => (a.id as string) === "nav-extraction-review")).toBeUndefined();
    expect(getActiveItemId("/app/pipelines/review")).not.toBe("pipelines-review");
  });

  it("labels the data and schema graph breadcrumbs", () => {
    expect(getActiveItemId("/app/graph")).toBe("graph-data");
    expect(getActiveItemId("/app/graph/schema")).toBe("graph-schema");
    expect(getBreadcrumbLabels("/app/graph")).toEqual(["Graph", "Data graph"]);
    expect(getBreadcrumbLabels("/app/graph/schema")).toEqual(["Graph", "Schema graph"]);
  });

  it("decodes encoded type segments and tolerates malformed ones", () => {
    expect(getBreadcrumbLabels("/app/pipelines/types/my%20type/run")).toEqual([
      "Pipelines",
      "Pipeline Types",
      "my type",
      "Run",
    ]);
    expect(getBreadcrumbLabels("/app/pipelines/types/%E0%A4%A/run")).toEqual([
      "Pipelines",
      "Pipeline Types",
      "%E0%A4%A",
      "Run",
    ]);
  });

  it.each([
    ["/app/schema/taxonomies/t1", ["Schema", "Taxonomy"], "schema-taxonomies"],
    ["/app/schema/schemes/s1", ["Schema", "Concept scheme"], "schema-schemes"],
    ["/app/schema/classes/c1", ["Schema", "Class"], "schema-classes"],
    ["/app/data/individuals/i1", ["Data", "Individual"], "data-individuals"],
  ])("labels entity page %s until it supplies its own crumbs", (path, labels, sidebarId) => {
    expect(getBreadcrumbLabels(path)).toEqual(labels);
    expect(getActiveItemId(path)).toBe(sidebarId);
  });

  it("keeps existing labels and falls back to the pathname", () => {
    expect(getBreadcrumbLabels("/app")).toEqual(["Dashboard"]);
    expect(getBreadcrumbLabels("/app/unknown")).toEqual(["/app/unknown"]);
    expect(getActiveItemId("/app")).toBe("dashboard");
  });
});

describe("app navigation — proposals", () => {
  it("maps the Proposals sidebar item and palette action to the review queue", () => {
    expect(SIDEBAR_PATH_MAP["proposals"]).toBe("/app/proposals");
    const action = NAV_ACTIONS.find((a) => a.id === "nav-proposals");
    expect(action).toMatchObject({ label: "Proposals", to: "/app/proposals" });
  });

  it.each(["/app/proposals", "/app/proposals/abc-123"])("highlights Proposals for %s", (path) => {
    expect(getActiveItemId(path)).toBe("proposals");
  });

  it("labels the list and a proposal's page", () => {
    expect(getBreadcrumbLabels("/app/proposals")).toEqual(["Proposals"]);
    expect(getBreadcrumbLabels("/app/proposals/abc-123")).toEqual(["Proposals", "Proposal"]);
  });
});

describe("app navigation — claims", () => {
  it("maps the claims page to its sidebar item, breadcrumb and palette action", () => {
    expect(SIDEBAR_PATH_MAP["claims"]).toBe("/app/claims");
    expect(getActiveItemId("/app/claims")).toBe("claims");
    expect(getBreadcrumbLabels("/app/claims")).toEqual(["Claims"]);
    expect(NAV_ACTIONS.find((a) => a.id === "nav-claims")).toMatchObject({ to: "/app/claims" });
  });
});

describe("app navigation — datasets", () => {
  it("labels the Datasets page and selects Data › Datasets in the sidebar", () => {
    expect(getBreadcrumbLabels("/app/data/datasets")).toEqual(["Data", "Datasets"]);
    expect(getActiveItemId("/app/data/datasets")).toBe("data-datasets");
    expect(SIDEBAR_PATH_MAP["data-datasets"]).toBe("/app/data/datasets");
  });

  it("registers a command-palette action for the Datasets page", () => {
    const action = NAV_ACTIONS.find((a) => a.id === "nav-datasets");
    expect(action).toMatchObject({
      label: "Datasets",
      description: "Data → Datasets",
      to: "/app/data/datasets",
    });
  });
});

describe("app navigation — sources", () => {
  it("maps Data › Sources to its route, breadcrumb and palette action", () => {
    expect(SIDEBAR_PATH_MAP["data-sources"]).toBe("/app/data/sources");
    expect(getBreadcrumbLabels("/app/data/sources")).toEqual(["Data", "Sources"]);
    expect(NAV_ACTIONS.find((a) => a.id === "nav-sources")).toMatchObject({
      label: "Sources",
      to: "/app/data/sources",
    });
  });

  it.each(["/app/data/sources", "/app/data/sources/src-1/extract"])(
    "highlights Data › Sources for %s",
    (path) => {
      expect(getActiveItemId(path)).toBe("data-sources");
    },
  );

  it("labels a source's extract page", () => {
    expect(getBreadcrumbLabels("/app/data/sources/src-1/extract")).toEqual([
      "Data",
      "Sources",
      "Extract",
    ]);
  });
});
