import { describe, it, expect, vi } from "vitest";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { render } from "@/test/test-utils";
import { createGraphView } from "@/api/services/__tests__/fixtures/graph.fixtures";
import { SchemaGraphToolbar } from "../SchemaGraphToolbar";
import { LAYOUT_MAX_NODES } from "../graphLayers";

// The real Heimdall FilterDropdown / SegmentedControl, so ARIA roles are the shipped ones.
vi.mock("@tinkermonkey/heimdall-ui", async () => vi.importActual("@tinkermonkey/heimdall-ui"));

const view = createGraphView();

function renderToolbar(overrides: Partial<Parameters<typeof SchemaGraphToolbar>[0]> = {}) {
  const props = {
    view,
    taxonomyId: "tax-dr",
    onTaxonomyChange: vi.fn(),
    schemeIds: null,
    onSchemesChange: vi.fn(),
    layout: "layered" as const,
    onLayoutChange: vi.fn(),
    visibleNodeCount: 4,
    visibleEdgeCount: 2,
    ...overrides,
  };
  render(<SchemaGraphToolbar {...props} />);
  return props;
}

describe("SchemaGraphToolbar", () => {
  it("renders a labelled toolbar with data-testid and visible counts", () => {
    renderToolbar();
    const toolbar = screen.getByTestId("schema-graph-toolbar");
    expect(toolbar).toHaveAttribute("role", "toolbar");
    expect(toolbar).toHaveAttribute("aria-label", "Schema graph filters");
    expect(toolbar).toHaveClass("graph-layer-toolbar");
    const counts = screen.getByTestId("schema-graph-visible-counts");
    expect(counts).toHaveAttribute("role", "status");
    expect(counts).toHaveTextContent("4 classes · 2 edges");
  });

  it("summarizes the taxonomy and, with no scheme chosen, every scheme", () => {
    renderToolbar();
    expect(screen.getByTestId("schema-graph-taxonomy-filter")).toHaveTextContent(
      "Documentation Robotics",
    );
    expect(screen.getByTestId("schema-graph-scheme-filter")).toHaveTextContent("All");
  });

  it("names one chosen scheme and counts several", () => {
    renderToolbar({ schemeIds: ["layer-api"] });
    expect(screen.getByTestId("schema-graph-scheme-filter")).toHaveTextContent("API Layer");
  });

  it("picks one taxonomy at a time from a searchable radio list", async () => {
    const user = userEvent.setup();
    const props = renderToolbar();
    await user.click(screen.getByTestId("schema-graph-taxonomy-filter"));
    const panel = screen.getByTestId("schema-graph-taxonomy-filter-panel");
    expect(panel).toHaveAttribute("role", "dialog");
    expect(within(panel).getByRole("radiogroup")).toBeInTheDocument();
    expect(within(panel).getByLabelText("Search taxonomies")).toBeInTheDocument();
    await user.click(within(panel).getByRole("radio", { name: /Side Taxonomy/ }));
    expect(props.onTaxonomyChange).toHaveBeenCalledWith("tax-side");
  });

  it("lists only the taxonomy's schemes, and unticking one chooses the rest", async () => {
    const user = userEvent.setup();
    const props = renderToolbar();
    await user.click(screen.getByTestId("schema-graph-scheme-filter"));
    const panel = screen.getByTestId("schema-graph-scheme-filter-panel");
    const options = within(panel).getAllByRole("option");
    expect(options.map((o) => o.textContent)).toEqual([
      expect.stringContaining("Motivation Layer"),
      expect.stringContaining("Business Layer"),
      expect.stringContaining("API Layer"),
    ]);
    options.forEach((o) => expect(o).toHaveAttribute("aria-selected", "true"));
    await user.click(within(panel).getByRole("option", { name: /Motivation Layer/ }));
    expect(props.onSchemesChange).toHaveBeenCalledWith(["layer-business", "layer-api"]);
  });

  it("goes back to every scheme when the last unchosen one is ticked again", async () => {
    const user = userEvent.setup();
    const props = renderToolbar({ schemeIds: ["layer-business", "layer-api"] });
    await user.click(screen.getByTestId("schema-graph-scheme-filter"));
    const panel = screen.getByTestId("schema-graph-scheme-filter-panel");
    await user.click(within(panel).getByRole("option", { name: /Motivation Layer/ }));
    expect(props.onSchemesChange).toHaveBeenCalledWith(null);
  });

  it("disables layouts too slow for the visible class count", () => {
    renderToolbar({ visibleNodeCount: (LAYOUT_MAX_NODES.orthogonal ?? 0) + 1 });
    const toggle = screen.getByTestId("schema-graph-layout-toggle");
    expect(within(toggle).getByRole("radio", { name: "Orthogonal" })).toBeDisabled();
    expect(within(toggle).getByRole("radio", { name: "Layered" })).toBeEnabled();
  });
});
