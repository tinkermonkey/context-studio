import { useCallback, useMemo } from "react";
import {
  GraphCanvas,
  GraphEdgeShape,
  GraphNode,
  type BuildLayeredIndexOptions,
  type GraphCanvasProps,
  type GraphNodeData,
  type GraphEdgeData,
} from "@tinkermonkey/heimdall-ui";
import type { GraphViewEdge, GraphViewLayer, GraphViewNode } from "@/api/hooks/graph";
import {
  HEIMDALL_LAYOUT,
  LAYER_PALETTE_SIZE,
  isCrossLayer,
  layerColorKey,
  layerIndexById,
  type GraphLayoutMode,
} from "./graphLayers";
import "@/design-system/graph.css";

interface GraphCanvasComponentProps {
  nodes: GraphViewNode[];
  edges: GraphViewEdge[];
  layers: GraphViewLayer[];
  layout: GraphLayoutMode;
  selectedNodeId?: string;
  focusNodeId?: string;
  onNodeSelect?: (nodeId: string) => void;
  emptyText?: string;
}

const KIND_BADGE: Record<GraphViewNode["node_type"], string> = {
  class: "C",
  individual: "I",
};

const CROSS_LAYER = "cross-layer";
const WITHIN_LAYER = "within-layer";

/**
 * The layer-lanes layout colors links by category. Cross-layer is the legend's amber;
 * within-layer is a mid grey that stays readable over the lane backgrounds.
 */
const LINK_STYLES = {
  [CROSS_LAYER]: { color: "rgb(var(--accent-primary))", dash: "" },
  [WITHIN_LAYER]: { color: "rgb(var(--canvas-fg-3))", dash: "" },
};

/** Edge labels sit on the canvas; long predicates (e.g. "layer.type verb layer.type") would bury the nodes. */
const MAX_EDGE_LABEL_LENGTH = 28;

export function truncateLabel(label: string | null | undefined): string | undefined {
  if (!label) return undefined;
  return label.length > MAX_EDGE_LABEL_LENGTH
    ? `${label.slice(0, MAX_EDGE_LABEL_LENGTH - 1)}…`
    : label;
}

/**
 * Layer-aware graph canvas. Nodes are colored by layer (concept scheme), carry
 * a C/I badge for class vs individual, and cross-layer edges are drawn "hot".
 * Layered mode is Heimdall's layer-lanes layout: it draws the lanes, the links and
 * their predicate labels itself. The other modes hand placement to a Heimdall
 * layout engine.
 *
 * Heimdall re-runs its layout whenever `edges` or `renderNode` change, so both
 * stay independent of the selection. In the other modes edge labels stay out of
 * the layout input too (engines would spread nodes apart to fit every label);
 * `renderEdge` draws them for the edges in focus.
 */
export const GraphCanvasComponent = ({
  nodes,
  edges,
  layers,
  layout,
  selectedNodeId,
  focusNodeId,
  onNodeSelect,
  emptyText = "No nodes match the current filters.",
}: GraphCanvasComponentProps) => {
  const lanes = layout === "layered";
  const indexById = useMemo(() => layerIndexById(layers), [layers]);
  const nodeById = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);
  const colorFor = useCallback(
    (layerId: string | null | undefined) =>
      layerColorKey(layerId ? (indexById.get(layerId) ?? -1) : -1),
    [indexById],
  );

  const heimdallNodes: GraphNodeData[] = useMemo(
    () =>
      nodes.map((node) => ({
        id: node.id,
        label: node.label,
        kind: KIND_BADGE[node.node_type],
        domainColor: colorFor(node.concept_scheme_id),
        // The layer-lanes layout reads each node's layer from here.
        attributes: { layer: node.concept_scheme_id ?? "" },
      })),
    [nodes, colorFor],
  );

  // The other engines would spread nodes apart to fit every edge label, so only the lanes
  // layout gets labels in its edge data; it draws them for the links in focus.
  const heimdallEdges: GraphEdgeData[] = useMemo(
    () =>
      edges.map((edge) => ({
        id: edge.id,
        sourceId: edge.source,
        targetId: edge.target,
        variant: isCrossLayer(edge, nodeById) ? "hot" : "default",
        ...(lanes
          ? {
              label: truncateLabel(edge.predicate),
              attributes: {
                category: isCrossLayer(edge, nodeById) ? CROSS_LAYER : WITHIN_LAYER,
              },
            }
          : {}),
      })),
    [edges, nodeById, lanes],
  );

  const labelByEdgeId = useMemo(
    () => new Map(edges.map((edge) => [edge.id, truncateLabel(edge.predicate)])),
    [edges],
  );

  /** Labels show for edges touching the selected node and for the hovered edge. */
  const renderEdge = useCallback<NonNullable<GraphCanvasProps["renderEdge"]>>(
    (edge, geometry) => {
      const showLabel =
        geometry.hovered ||
        (selectedNodeId !== undefined &&
          (edge.sourceId === selectedNodeId || edge.targetId === selectedNodeId));
      return (
        <GraphEdgeShape
          id={edge.id}
          d={geometry.path}
          mid={geometry.labelPos}
          label={showLabel ? labelByEdgeId.get(edge.id) : undefined}
          variant={edge.variant ?? "default"}
        />
      );
    },
    [selectedNodeId, labelByEdgeId],
  );

  const renderNode = useCallback<NonNullable<GraphCanvasProps["renderNode"]>>(
    (data, selected, _hierarchy, props) => {
      const node = nodeById.get(data.id);
      const classNames = [
        node ? `graph-node--${node.node_type}` : "",
        data.id === focusNodeId ? "graph-node--focus" : "",
      ]
        .filter(Boolean)
        .join(" ");
      return (
        <GraphNode
          id={data.id}
          label={data.label}
          kind={data.kind}
          domainColor={data.domainColor}
          selected={selected}
          onSelect={props?.onSelect}
          className={classNames}
          aria-label={node ? `${node.label} (${node.node_type})` : data.label}
        />
      );
    },
    [nodeById, focusNodeId],
  );

  // Heimdall fits the viewport only after its first layout; remount when the node set changes.
  const canvasKey = useMemo(() => `${layout}|${nodes.map((n) => n.id).join(",")}`, [layout, nodes]);

  const legendLayers = useMemo(() => {
    const counts = new Map<string, number>();
    for (const node of nodes) {
      if (node.concept_scheme_id) {
        counts.set(node.concept_scheme_id, (counts.get(node.concept_scheme_id) ?? 0) + 1);
      }
    }
    return layers
      .filter((layer) => counts.has(layer.id))
      .map((layer) => ({ layer, count: counts.get(layer.id) ?? 0 }));
  }, [nodes, layers]);

  // Lane order and colors follow the legend: layers in view order, each in its stable palette color.
  const layering = useMemo<BuildLayeredIndexOptions>(
    () => ({
      layerBy: "layer",
      missingValue: "layer",
      missingLayerLabel: "No layer",
      linkCategoryBy: "category",
      categoryOrder: [CROSS_LAYER, WITHIN_LAYER],
      layers: [
        ...legendLayers.map(({ layer }) => ({
          id: layer.id,
          label: layer.title,
          color: `rgb(var(--graph-layer-${(indexById.get(layer.id) ?? 0) % LAYER_PALETTE_SIZE}))`,
        })),
        // Nodes with no layer (focus mode can bring them in): a neutral lane, never a layer's color.
        { id: "", label: "No layer", color: "rgb(var(--canvas-fg-3))" },
      ],
    }),
    [legendLayers, indexById],
  );

  // The lanes layout keeps the selection itself; hand it ours.
  const layeredGraphOptions = useMemo(
    () => ({ selectedId: selectedNodeId ?? null, linkStyles: LINK_STYLES }),
    [selectedNodeId],
  );

  const crossLayerCount = heimdallEdges.filter((e) => e.variant === "hot").length;

  return (
    <div
      data-testid="graph-canvas"
      className="graph-canvas graph-canvas-shell"
      data-layout={layout}
      role="region"
      aria-label="Graph visualization canvas"
    >
      {nodes.length === 0 ? (
        <div className="graph-canvas__empty" data-testid="graph-canvas-empty" role="status">
          {emptyText}
        </div>
      ) : (
        <>
          <div
            className="graph-legend-bar"
            data-testid="graph-layer-legend"
            role="group"
            aria-label="Graph legend"
          >
            {legendLayers.map(({ layer, count }) => (
              <span
                className="graph-legend-bar__item"
                key={layer.id}
                data-testid="graph-legend-layer"
              >
                <span
                  className="graph-legend-bar__dot"
                  data-domain={colorFor(layer.id)}
                  aria-hidden="true"
                />
                {layer.title}
                <span className="graph-legend-bar__count">{count}</span>
              </span>
            ))}
            <span className="graph-legend-bar__divider" aria-hidden="true" />
            <span className="graph-legend-bar__item">
              <span
                className="graph-legend-bar__line graph-legend-bar__line--hot"
                aria-hidden="true"
              />
              Cross-layer
              <span
                className="graph-legend-bar__count"
                data-testid="graph-legend-cross-layer-count"
              >
                {crossLayerCount}
              </span>
            </span>
            <span className="graph-legend-bar__item">
              <span className="graph-legend-bar__line" aria-hidden="true" />
              Within layer
              <span className="graph-legend-bar__count">
                {heimdallEdges.length - crossLayerCount}
              </span>
            </span>
            <span className="graph-legend-bar__divider" aria-hidden="true" />
            <span className="graph-legend-bar__item">
              <span className="graph-legend-bar__pill" aria-hidden="true">
                C
              </span>
              Class
            </span>
            <span className="graph-legend-bar__item">
              <span
                className="graph-legend-bar__pill graph-legend-bar__pill--individual"
                aria-hidden="true"
              >
                I
              </span>
              Individual
            </span>
          </div>
          <GraphCanvas
            key={canvasKey}
            nodes={heimdallNodes}
            edges={heimdallEdges}
            layout={HEIMDALL_LAYOUT[layout]}
            selectedNodeId={selectedNodeId}
            onNodeSelect={onNodeSelect}
            renderNode={renderNode}
            renderEdge={lanes ? undefined : renderEdge}
            layering={lanes ? layering : undefined}
            layeredGraphOptions={lanes ? layeredGraphOptions : undefined}
            fitView
            className="graph-canvas__surface"
          />
        </>
      )}
    </div>
  );
};
