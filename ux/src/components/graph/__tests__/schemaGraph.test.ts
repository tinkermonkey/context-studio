import { describe, it, expect } from "vitest";
import { createGraphView } from "@/api/services/__tests__/fixtures/graph.fixtures";
import {
  defaultTaxonomyId,
  schemaSlice,
  taxonomiesWithClasses,
  taxonomySchemes,
} from "../schemaGraph";

const view = createGraphView();

describe("schemaGraph", () => {
  it("lists a taxonomy's schemes in view order", () => {
    expect(taxonomySchemes(view, "tax-dr").map((s) => s.id)).toEqual([
      "layer-motivation",
      "layer-business",
      "layer-api",
    ]);
  });

  it("lists only the taxonomies that have classes", () => {
    const withEmpty = createGraphView({
      taxonomies: [...view.taxonomies, { id: "tax-empty", title: "Empty" }],
    });
    expect(taxonomiesWithClasses(withEmpty).map((t) => t.id)).toEqual(["tax-dr", "tax-side"]);
  });

  it("opens on the taxonomy with the most schemes", () => {
    expect(defaultTaxonomyId(view)).toBe("tax-dr");
  });

  it("prefers a taxonomy with classes over a larger one without", () => {
    const onlySideClasses = createGraphView({
      nodes: view.nodes.filter((n) => n.taxonomy_id === "tax-side"),
      edges: [],
    });
    expect(defaultTaxonomyId(onlySideClasses)).toBe("tax-side");
  });

  it("falls back to the largest taxonomy when none has classes, and to none when there are none", () => {
    expect(defaultTaxonomyId(createGraphView({ nodes: [], edges: [] }))).toBe("tax-dr");
    expect(
      defaultTaxonomyId(createGraphView({ taxonomies: [], layers: [], nodes: [], edges: [] })),
    ).toBeUndefined();
  });

  it("slices one taxonomy's nodes in every scheme, with the edges among them", () => {
    const slice = schemaSlice(view, "tax-dr", null);
    expect(slice.nodes.map((n) => n.id)).not.toContain("side-class");
    expect(slice.nodes.map((n) => n.id)).toContain("goal");
    for (const edge of slice.edges) {
      expect(slice.nodes.some((n) => n.id === edge.source)).toBe(true);
      expect(slice.nodes.some((n) => n.id === edge.target)).toBe(true);
    }
  });

  it("narrows the slice to the chosen schemes and drops edges that leave them", () => {
    const slice = schemaSlice(view, "tax-dr", ["layer-motivation"]);
    expect(slice.nodes.map((n) => n.id)).toEqual(["goal", "outcome"]);
    expect(slice.edges.map((e) => e.id)).toEqual(["e-goal-outcome"]);
    expect(schemaSlice(view, "tax-dr", []).nodes).toEqual([]);
  });
});
