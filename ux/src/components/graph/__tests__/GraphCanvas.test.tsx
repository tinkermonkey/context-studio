import { describe, it, expect, vi, beforeEach } from "vitest";
import { render as renderRaw, screen } from "@testing-library/react";
import { render } from "@/test/test-utils";
import type { EdgeGeometry, GraphNodeData, GraphEdgeData } from "@tinkermonkey/heimdall-ui";
import { createGraphView } from "@/api/services/__tests__/fixtures/graph.fixtures";
import { GraphCanvasComponent, truncateLabel } from "../GraphCanvas";

interface CapturedProps {
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
  layout: string;
  layering?: { layerBy: string; layers?: { id: string; label?: string; color?: string }[] };
  layeredGraphOptions?: { selectedId?: string | null };
  selectedNodeId?: string;
  fitView?: boolean;
  onNodeSelect?: (nodeId: string) => void;
  renderNode: (
    node: GraphNodeData,
    selected: boolean,
    hierarchy: undefined,
    props: { nodeId: string; onSelect?: (nodeId: string) => void },
  ) => React.ReactNode;
  renderEdge?: (edge: GraphEdgeData, geometry: EdgeGeometry) => React.ReactNode;
}

const { captured } = vi.hoisted(() => ({ captured: { props: null as unknown } }));

// Replace the canvas (it needs layout measurement) with a stub that renders
// every node through the component's renderNode (with the props argument the
// real canvas passes), keeping the real GraphNode.
vi.mock("@tinkermonkey/heimdall-ui", async () => {
  const actual = await vi.importActual<typeof import("@tinkermonkey/heimdall-ui")>(
    "@tinkermonkey/heimdall-ui",
  );
  return {
    ...actual,
    GraphCanvas: (props: CapturedProps) => {
      captured.props = props;
      return (
        <div className="heimdall-graph-canvas-stub">
          {props.nodes.map((node) => (
            <div key={node.id}>
              {props.renderNode(node, node.id === props.selectedNodeId, undefined, {
                nodeId: node.id,
                onSelect: props.onNodeSelect,
              })}
            </div>
          ))}
        </div>
      );
    },
  };
});

const lastProps = () => captured.props as CapturedProps;

describe("GraphCanvasComponent", () => {
  const view = createGraphView();
  const businessAndApi = view.nodes.filter(
    (n) => n.concept_scheme_id === "layer-business" || n.concept_scheme_id === "layer-api",
  );
  const businessAndApiIds = new Set(businessAndApi.map((n) => n.id));
  const edges = view.edges.filter(
    (e) => businessAndApiIds.has(e.source) && businessAndApiIds.has(e.target),
  );

  beforeEach(() => {
    captured.props = null;
  });

  const renderCanvas = (overrides: Partial<Parameters<typeof GraphCanvasComponent>[0]> = {}) =>
    render(
      <GraphCanvasComponent
        nodes={businessAndApi}
        edges={edges}
        layers={view.layers}
        layout="layered"
        onNodeSelect={vi.fn()}
        {...overrides}
      />,
    );

  it("renders the canvas region with data-testid and ARIA label", () => {
    renderCanvas();
    const canvas = screen.getByTestId("graph-canvas");
    expect(canvas).toHaveAttribute("role", "region");
    expect(canvas).toHaveAttribute("aria-label", "Graph visualization canvas");
    expect(canvas).toHaveClass("graph-canvas", "graph-canvas-shell");
    expect(canvas).toHaveAttribute("data-layout", "layered");
  });

  it("hands layered mode to Heimdall's layer-lanes layout, one lane per visible layer in legend colors", () => {
    renderCanvas({ selectedNodeId: "svc" });
    const props = lastProps();
    expect(props.layout).toBe("layer-lanes");
    expect(props.fitView).toBe(true);
    // No pinned coordinates and no header pseudo-nodes: the layout draws the lanes.
    expect(props.nodes).toHaveLength(businessAndApi.length);
    expect(props.nodes.some((n) => n.x !== undefined)).toBe(false);
    expect(new Map(props.nodes.map((n) => [n.id, n.attributes?.layer])).get("svc")).toBe(
      "layer-business",
    );
    expect(props.layering?.layerBy).toBe("layer");
    expect(props.layering?.layers).toEqual([
      { id: "layer-business", label: "Business Layer", color: "rgb(var(--graph-layer-1))" },
      { id: "layer-api", label: "API Layer", color: "rgb(var(--graph-layer-2))" },
      // Heimdall drops a listed layer that no node uses; this one colors nodes with no layer.
      { id: "", label: "No layer", color: "rgb(var(--canvas-fg-3))" },
    ]);
    expect(props.layeredGraphOptions?.selectedId).toBe("svc");
  });

  it("categorizes links as cross-layer or within-layer and labels them with their predicate in layered mode", () => {
    renderCanvas();
    const byId = new Map(lastProps().edges.map((e) => [e.id, e]));
    expect(byId.get("e-svc-op")?.attributes?.category).toBe("cross-layer");
    expect(byId.get("checkout:instance_of:svc")?.attributes?.category).toBe("within-layer");
    expect(byId.get("checkout:instance_of:svc")?.label).toBe("instance of");
    // The lanes layout draws its own links and labels; no custom edge renderer.
    expect(lastProps().renderEdge).toBeUndefined();
  });

  it.each([
    ["organic", "organic"],
    ["clustered", "force-clustered"],
    ["orthogonal", "orthogonal"],
  ] as const)(
    "hands %s mode to Heimdall's %s engine without pinned coordinates or lane settings",
    (layout, engine) => {
      renderCanvas({ layout });
      const props = lastProps();
      expect(props.layout).toBe(engine);
      expect(props.fitView).toBe(true);
      expect(props.nodes.some((n) => n.x !== undefined)).toBe(false);
      expect(props.layering).toBeUndefined();
      expect(screen.getByTestId("graph-canvas")).toHaveAttribute("data-layout", layout);
    },
  );

  it("keeps edges and renderNode stable when the selection changes, so the layout does not re-run", () => {
    const { rerender } = renderCanvas({ layout: "organic", selectedNodeId: "svc" });
    const first = lastProps();
    rerender(
      <GraphCanvasComponent
        nodes={businessAndApi}
        edges={edges}
        layers={view.layers}
        layout="organic"
        selectedNodeId="checkout"
        onNodeSelect={vi.fn()}
      />,
    );
    const second = lastProps();
    expect(second.edges).toBe(first.edges);
    expect(second.renderNode).toBe(first.renderNode);
  });

  it("keeps the lane inputs stable when the selection changes, so the lanes are not laid out again", () => {
    const { rerender } = renderCanvas({ selectedNodeId: "svc" });
    const first = lastProps();
    rerender(
      <GraphCanvasComponent
        nodes={businessAndApi}
        edges={edges}
        layers={view.layers}
        layout="layered"
        selectedNodeId="checkout"
        onNodeSelect={vi.fn()}
      />,
    );
    const second = lastProps();
    expect(second.nodes).toBe(first.nodes);
    expect(second.edges).toBe(first.edges);
    expect(second.layering).toBe(first.layering);
    expect(second.layeredGraphOptions?.selectedId).toBe("checkout");
  });

  it("colors nodes by layer index and badges classes vs individuals", () => {
    renderCanvas();
    const byId = new Map(lastProps().nodes.map((n) => [n.id, n]));
    // layer-business is index 1, layer-api index 2 in view.layers
    expect(byId.get("svc")?.domainColor).toBe("layer-1");
    expect(byId.get("op")?.domainColor).toBe("layer-2");
    expect(byId.get("svc")?.kind).toBe("C");
    expect(byId.get("checkout")?.kind).toBe("I");
  });

  it("renders individuals and classes with distinct CSS classes and button roles", () => {
    renderCanvas({ focusNodeId: "svc" });
    const individual = screen.getByRole("button", { name: "Checkout (individual)" });
    expect(individual).toHaveClass("graph-node", "graph-node--individual");
    expect(individual).toHaveAttribute("data-domain", "layer-1");
    const focused = screen.getByRole("button", { name: "Business Service (class)" });
    expect(focused).toHaveClass("graph-node--class", "graph-node--focus");
    expect(focused).toHaveAttribute("aria-pressed", "false");
  });

  it("marks the selected node as pressed", () => {
    renderCanvas({ selectedNodeId: "checkout" });
    expect(screen.getByRole("button", { name: "Checkout (individual)" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("draws cross-layer edges hot and same-layer edges default", () => {
    renderCanvas({ layout: "organic" });
    const variants = new Map(lastProps().edges.map((e) => [e.id, e.variant]));
    expect(variants.get("e-svc-op")).toBe("hot");
    expect(variants.get("e-checkout-post")).toBe("hot");
    expect(variants.get("checkout:instance_of:svc")).toBe("default");
  });

  it("labels only edges incident to the selected node or hovered, truncating long predicates", () => {
    renderCanvas({ layout: "organic", selectedNodeId: "svc" });
    const props = lastProps();
    // Labels stay out of the layout input; renderEdge draws them.
    expect(props.edges.every((e) => e.label === undefined)).toBe(true);
    const edgeById = new Map(props.edges.map((e) => [e.id, e]));
    const labelOf = (id: string, hovered = false) => {
      const { container, unmount } = renderRaw(
        <svg>
          {props.renderEdge!(edgeById.get(id)!, {
            path: "M0 0 L10 10",
            mid: { x: 5, y: 5 },
            labelPos: { x: 5, y: 5 },
            angle: 0,
            selected: false,
            hovered,
          })}
        </svg>,
      );
      const text = container.querySelector("text")?.textContent;
      unmount();
      return text;
    };
    expect(labelOf("e-svc-op")).toBe(truncateLabel("business.service realized-by api.operation"));
    expect(labelOf("e-svc-op")?.endsWith("…")).toBe(true);
    expect(labelOf("checkout:instance_of:svc")).toBe("instance of");
    expect(labelOf("e-checkout-post")).toBeUndefined();
    expect(labelOf("e-checkout-post", true)).toBeDefined();
  });

  it("renders a legend with the visible layers and the cross-layer edge count", () => {
    renderCanvas();
    const legend = screen.getByTestId("graph-layer-legend");
    expect(legend).toHaveAttribute("role", "group");
    expect(legend).toHaveClass("graph-legend-bar");
    const layers = screen.getAllByTestId("graph-legend-layer");
    expect(layers.map((l) => l.textContent)).toEqual(["Business Layer2", "API Layer2"]);
    expect(screen.getByTestId("graph-legend-cross-layer-count")).toHaveTextContent("2");
  });

  it("shows an empty status instead of the canvas when no nodes match", () => {
    const { container } = renderCanvas({ nodes: [], edges: [], emptyText: "Nothing here" });
    const empty = screen.getByTestId("graph-canvas-empty");
    expect(empty).toHaveAttribute("role", "status");
    expect(empty).toHaveClass("graph-canvas__empty");
    expect(empty).toHaveTextContent("Nothing here");
    expect(container.querySelector(".heimdall-graph-canvas-stub")).not.toBeInTheDocument();
    expect(captured.props).toBeNull();
  });
});

describe("GraphCanvasComponent in the schema graph", () => {
  const view = createGraphView();
  const classes = view.nodes.filter((n) => n.node_type === "class" && n.taxonomy_id === "tax-dr");
  const subclass = {
    id: "outcome:subclass_of:goal",
    source: "outcome",
    target: "goal",
    edge_type: "subclass_of" as const,
    predicate_id: null,
    predicate: "subclass of",
  };
  const edges = [...view.edges.filter((e) => e.edge_type === "schema"), subclass];

  beforeEach(() => {
    captured.props = null;
  });

  const renderSchema = (layout: "layered" | "organic" = "layered") =>
    render(
      <GraphCanvasComponent
        graphKind="schema"
        nodes={classes}
        edges={edges}
        layers={view.layers}
        layout={layout}
        onNodeSelect={vi.fn()}
      />,
    );

  it("sets links apart by edge type, not layer: subclass-of dashed, none hot", () => {
    renderSchema("organic");
    const byId = new Map(lastProps().edges.map((e) => [e.id, e]));
    // A cross-layer property is not hot: amber is kept for the selection's reach.
    expect(byId.get("e-svc-op")?.variant).toBe("default");
    expect(byId.get("e-goal-outcome")?.variant).toBe("default");
    expect(byId.get(subclass.id)?.variant).toBe("default");
    expect(byId.get(subclass.id)?.strokeDash).toEqual([4, 3]);
    expect(byId.get("e-svc-op")?.strokeDash).toBeUndefined();
  });

  it("categorizes lane links as property or subclass, in that order", () => {
    renderSchema();
    const props = lastProps() as CapturedProps & {
      layering?: { categoryOrder?: string[] };
      layeredGraphOptions?: { linkStyles?: Record<string, { dash: string }> };
    };
    const byId = new Map(props.edges.map((e) => [e.id, e]));
    expect(byId.get("e-svc-op")?.attributes?.category).toBe("property");
    expect(byId.get(subclass.id)?.attributes?.category).toBe("subclass");
    expect(props.layering?.categoryOrder).toEqual(["property", "subclass"]);
    expect(props.layeredGraphOptions?.linkStyles?.subclass.dash).toBe("4 3");
  });

  it("shows property and subclass counts in the legend, not the data graph's link and kind keys", () => {
    renderSchema();
    expect(screen.getByTestId("graph-legend-property-count")).toHaveTextContent("2");
    expect(screen.getByTestId("graph-legend-subclass-count")).toHaveTextContent("1");
    expect(screen.queryByTestId("graph-legend-cross-layer-count")).not.toBeInTheDocument();
    expect(screen.getByTestId("graph-layer-legend")).not.toHaveTextContent("Individual");
  });
});

describe("truncateLabel", () => {
  it("keeps short labels and drops empty ones", () => {
    expect(truncateLabel("causes")).toBe("causes");
    expect(truncateLabel(null)).toBeUndefined();
    expect(truncateLabel("")).toBeUndefined();
  });
});
