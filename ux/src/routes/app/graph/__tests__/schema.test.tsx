import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClientProvider } from "@tanstack/react-query";
import { queryClient } from "@/api/utils/queryClient";
import * as graphHooks from "@/api/hooks/graph";
import * as ontologyHooks from "@/api/hooks/ontology";
import type { GraphView, GraphViewEdge, GraphViewNode } from "@/api/hooks/graph";
import { createGraphView } from "@/api/services/__tests__/fixtures/graph.fixtures";
import { SchemaGraphPage } from "../schema";

vi.mock("@/api/hooks/graph");
vi.mock("@/api/hooks/ontology", () => ({ useProperties: vi.fn() }));
vi.mock("@tinkermonkey/heimdall-ui", async () => vi.importActual("@tinkermonkey/heimdall-ui"));
vi.mock("@/components/ui/Toast", () => ({ useToasts: () => ({ toast: vi.fn() }) }));

// The real canvas needs layout measurement; render nodes as plain buttons instead.
vi.mock("@/components/graph/GraphCanvas", () => ({
  GraphCanvasComponent: ({
    nodes,
    edges,
    layout,
    graphKind,
    onNodeSelect,
  }: {
    nodes: GraphViewNode[];
    edges: GraphViewEdge[];
    layout: string;
    graphKind?: string;
    onNodeSelect: (id: string) => void;
  }) => (
    <div
      data-testid="graph-canvas"
      data-layout={layout}
      data-graph-kind={graphKind}
      data-edge-count={edges.length}
    >
      {nodes.map((n) => (
        <button key={n.id} type="button" onClick={() => onNodeSelect(n.id)}>
          node:{n.label}
        </button>
      ))}
    </div>
  ),
}));

/** The schema view of the fixture: classes only, schema edges only. */
function schemaView(): GraphView {
  const view = createGraphView();
  return {
    ...view,
    nodes: view.nodes.filter((n) => n.node_type === "class"),
    edges: view.edges.filter((e) => e.edge_type === "schema"),
  };
}

function mockView(state: Record<string, unknown>) {
  vi.mocked(graphHooks.useSchemaGraphView).mockReturnValue({
    data: undefined,
    isPending: false,
    error: null,
    refetch: vi.fn(),
    ...state,
  } as unknown as ReturnType<typeof graphHooks.useSchemaGraphView>);
}

function renderPage() {
  return render(
    <QueryClientProvider client={queryClient}>
      <SchemaGraphPage />
    </QueryClientProvider>,
  );
}

const canvasNodeLabels = () =>
  within(screen.getByTestId("graph-canvas"))
    .queryAllByRole("button")
    .map((b) => b.textContent?.replace("node:", ""));

describe("Schema graph page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(ontologyHooks.useProperties).mockReturnValue({
      data: { items: [], total: 0 },
      isPending: false,
      error: null,
    } as unknown as ReturnType<typeof ontologyHooks.useProperties>);
  });

  it("titles the page and links to the data graph", () => {
    mockView({ data: schemaView() });
    renderPage();
    expect(screen.getByTestId("schema-graph-page")).toHaveClass("graph-page");
    expect(screen.getByTestId("page-header-title")).toHaveTextContent("Schema graph");
    expect(screen.getByTestId("schema-graph-data-link")).toHaveAttribute("href", "/app/graph");
  });

  it("opens on the largest taxonomy's classes in every scheme, in the layered layout", () => {
    mockView({ data: schemaView() });
    renderPage();
    const canvas = screen.getByTestId("graph-canvas");
    expect(canvas).toHaveAttribute("data-graph-kind", "schema");
    expect(canvas).toHaveAttribute("data-layout", "layered");
    expect(canvasNodeLabels()).toEqual(["Goal", "Outcome", "Business Service", "Operation"]);
    expect(canvas).toHaveAttribute("data-edge-count", "2");
    expect(screen.getByTestId("schema-graph-visible-counts")).toHaveTextContent(
      "4 classes · 2 edges",
    );
  });

  it("switches to another taxonomy's classes", async () => {
    const user = userEvent.setup();
    mockView({ data: schemaView() });
    renderPage();
    await user.click(screen.getByTestId("schema-graph-taxonomy-filter"));
    await user.click(screen.getByRole("radio", { name: /Side Taxonomy/ }));
    expect(canvasNodeLabels()).toEqual(["Side Class"]);
  });

  it("narrows to the chosen schemes", async () => {
    const user = userEvent.setup();
    mockView({ data: schemaView() });
    renderPage();
    await user.click(screen.getByTestId("schema-graph-scheme-filter"));
    await user.click(screen.getByRole("option", { name: /Motivation Layer/ }));
    expect(canvasNodeLabels()).toEqual(["Business Service", "Operation"]);
  });

  it("shows the selected class in the inspector, with its open properties and no focus mode", async () => {
    const user = userEvent.setup();
    mockView({ data: schemaView() });
    renderPage();
    expect(
      screen.getByText("Select a class to see its properties and relationships"),
    ).toBeVisible();
    await user.click(screen.getByRole("button", { name: "node:Business Service" }));
    const inspector = screen.getByTestId("node-inspector");
    expect(within(inspector).getByText("A service offered")).toBeInTheDocument();
    expect(screen.queryByTestId("node-inspector-focus-button")).not.toBeInTheDocument();
    expect(screen.getByTestId("class-open-properties")).toBeInTheDocument();
    expect(ontologyHooks.useProperties).toHaveBeenCalledWith(undefined, {
      domain_class_id: "svc",
      limit: 500,
    });
  });

  it("brings a related class outside the chosen schemes into view when it is clicked in the inspector", async () => {
    const user = userEvent.setup();
    mockView({ data: schemaView() });
    renderPage();
    await user.click(screen.getByTestId("schema-graph-scheme-filter"));
    await user.click(screen.getByRole("option", { name: /Motivation Layer/ }));
    await user.click(screen.getByRole("option", { name: /API Layer/ }));
    await user.keyboard("{Escape}");
    expect(canvasNodeLabels()).toEqual(["Business Service"]);

    await user.click(screen.getByRole("button", { name: "node:Business Service" }));
    await user.click(
      within(screen.getByTestId("node-inspector")).getByRole("button", { name: /Operation/ }),
    );
    expect(canvasNodeLabels()).toEqual(["Business Service", "Operation"]);
  });

  it("switches taxonomy when a related class in another taxonomy is clicked in the inspector", async () => {
    const user = userEvent.setup();
    const view = schemaView();
    mockView({
      data: {
        ...view,
        edges: [
          ...view.edges,
          {
            id: "e-svc-side",
            source: "svc",
            target: "side-class",
            edge_type: "schema",
            predicate_id: "p3",
            predicate: "uses",
          },
        ],
      },
    });
    renderPage();
    await user.click(screen.getByRole("button", { name: "node:Business Service" }));
    await user.click(
      within(screen.getByTestId("node-inspector")).getByRole("button", { name: /Side Class/ }),
    );
    expect(canvasNodeLabels()).toEqual(["Side Class"]);
    expect(screen.getByTestId("schema-graph-taxonomy-filter")).toHaveTextContent("Side Taxonomy");
    expect(within(screen.getByTestId("node-inspector")).getByText("Side Class")).toBeVisible();
  });

  it("clears the selection and the scheme filter when the taxonomy changes", async () => {
    const user = userEvent.setup();
    mockView({ data: schemaView() });
    renderPage();
    await user.click(screen.getByTestId("schema-graph-scheme-filter"));
    await user.click(screen.getByRole("option", { name: /Motivation Layer/ }));
    await user.keyboard("{Escape}");
    await user.click(screen.getByRole("button", { name: "node:Business Service" }));

    await user.click(screen.getByTestId("schema-graph-taxonomy-filter"));
    await user.click(screen.getByRole("radio", { name: /Side Taxonomy/ }));
    await user.click(screen.getByTestId("schema-graph-taxonomy-filter"));
    await user.click(screen.getByRole("radio", { name: /Documentation Robotics/ }));

    expect(canvasNodeLabels()).toEqual(["Goal", "Outcome", "Business Service", "Operation"]);
    expect(screen.getByTestId("schema-graph-scheme-filter")).toHaveTextContent("All");
    expect(
      screen.getByText("Select a class to see its properties and relationships"),
    ).toBeVisible();
  });

  it("drops the selection when the selected class's scheme is filtered out", async () => {
    const user = userEvent.setup();
    mockView({ data: schemaView() });
    renderPage();
    await user.click(screen.getByRole("button", { name: "node:Business Service" }));
    expect(screen.getByTestId("class-open-properties")).toBeInTheDocument();

    await user.click(screen.getByTestId("schema-graph-scheme-filter"));
    await user.click(screen.getByRole("option", { name: /Business Layer/ }));

    expect(canvasNodeLabels()).toEqual(["Goal", "Outcome", "Operation"]);
    expect(
      screen.getByText("Select a class to see its properties and relationships"),
    ).toBeVisible();
    expect(screen.queryByTestId("class-open-properties")).not.toBeInTheDocument();
  });

  it("does not offer a taxonomy that has no classes", async () => {
    const user = userEvent.setup();
    const view = schemaView();
    mockView({
      data: {
        ...view,
        taxonomies: [...view.taxonomies, { id: "tax-empty", title: "Empty Taxonomy" }],
      },
    });
    renderPage();
    await user.click(screen.getByTestId("schema-graph-taxonomy-filter"));
    expect(screen.getByRole("radio", { name: /Side Taxonomy/ })).toBeInTheDocument();
    expect(screen.queryByRole("radio", { name: /Empty Taxonomy/ })).not.toBeInTheDocument();
  });

  it("renders the skeleton shell while loading", () => {
    mockView({ isPending: true });
    renderPage();
    expect(screen.getByTestId("schema-graph-shell")).toBeInTheDocument();
    expect(screen.queryByTestId("schema-graph-toolbar")).not.toBeInTheDocument();
  });

  it("renders the empty state when there are no classes", () => {
    mockView({ data: { ...schemaView(), nodes: [], edges: [] } });
    renderPage();
    expect(screen.getByTestId("empty-state")).toBeInTheDocument();
    expect(screen.getByText("No schema yet")).toBeInTheDocument();
    expect(screen.queryByTestId("graph-canvas")).not.toBeInTheDocument();
  });

  it("renders the error banner when the view fails to load", () => {
    mockView({ error: new Error("boom") });
    renderPage();
    expect(screen.getByText("Failed to load the schema graph")).toBeInTheDocument();
  });
});
