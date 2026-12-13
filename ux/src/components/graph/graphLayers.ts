/**
 * Pure helpers for the layered graph view: layer filtering, focus
 * neighborhoods and layer colors.
 *
 * Layers are concept schemes. Every node (class or individual) belongs to at
 * most one layer via `concept_scheme_id`.
 */
import type { GraphView, GraphViewEdge, GraphViewNode, GraphViewLayer } from "@/api/hooks/graph";

/** Number of distinct layer colors defined in graph.css (`layer-0` … `layer-11`). */
export const LAYER_PALETTE_SIZE = 12;

/** Layers shown by default: enough to see cross-layer edges without a hairball. */
export const DEFAULT_LAYER_COUNT = 3;

export const MIN_FOCUS_DEPTH = 1;
export const MAX_FOCUS_DEPTH = 3;

/** Graph page deep-link params: entity pages open it focused on a node or on given layers. */
export interface GraphSearchParams {
  /** Node to select and focus (one hop) on load. */
  focus?: string;
  /** Layer (concept scheme) ids to show on load. */
  layers?: string[];
  /** Show the schema plus this dataset's data (the app-wide `dataset` parameter). */
  dataset?: string;
}

export type NodeKindFilter = "all" | "class" | "individual";
/**
 * Graph layouts: each is a Heimdall `GraphCanvas` layout. `layered` is Heimdall's
 * layer-lanes layout (one lane per layer).
 */
export type GraphLayoutMode = "organic" | "clustered" | "orthogonal" | "layered";

export const DEFAULT_LAYOUT: GraphLayoutMode = "organic";

/** Heimdall `GraphCanvas` layout for each mode. */
export const HEIMDALL_LAYOUT = {
  organic: "organic",
  clustered: "force-clustered",
  orthogonal: "orthogonal",
  layered: "layer-lanes",
} as const satisfies Record<GraphLayoutMode, string>;

/**
 * Heimdall's engines run on the main thread; above these node counts they
 * freeze the page for too long, so the layout is not offered. Layered has no
 * limit.
 */
export const LAYOUT_MAX_NODES: Partial<Record<GraphLayoutMode, number>> = {
  organic: 1000,
  clustered: 500,
  orthogonal: 80,
};

export function layoutFits(layout: GraphLayoutMode, nodeCount: number): boolean {
  return nodeCount <= (LAYOUT_MAX_NODES[layout] ?? Number.POSITIVE_INFINITY);
}

export interface GraphFilter {
  layerIds: string[];
  /** Optional class restriction; empty means every class in the selected layers. */
  classIds: string[];
  nodeKind: NodeKindFilter;
}

export interface GraphSlice {
  nodes: GraphViewNode[];
  edges: GraphViewEdge[];
}

/** Heimdall domain key for a layer, matching `[data-domain="layer-N"]` rules in graph.css. */
export function layerColorKey(layerIndex: number): string {
  if (layerIndex < 0) return "default";
  return `layer-${layerIndex % LAYER_PALETTE_SIZE}`;
}

/** Map of layer id → index in `view.layers`, used for colors and band order. */
export function layerIndexById(layers: GraphViewLayer[]): Map<string, number> {
  return new Map(layers.map((layer, index) => [layer.id, index]));
}

/**
 * Default layer selection, from the taxonomy with the most layers (the
 * layered model, when several taxonomies are in view): its first `count` layers that contain at least one node
 * of the default node kind, so empty layers (e.g. a spec layer the model does
 * not use) do not crowd out populated ones. Falls back to its first `count`
 * layers when none are populated.
 */
export function defaultLayerIds(view: GraphView, count = DEFAULT_LAYER_COUNT): string[] {
  const layersByTaxonomy = new Map<string, GraphViewLayer[]>();
  for (const layer of view.layers) {
    const group = layersByTaxonomy.get(layer.taxonomy_id) ?? [];
    group.push(layer);
    layersByTaxonomy.set(layer.taxonomy_id, group);
  }
  let largest: GraphViewLayer[] = [];
  for (const group of layersByTaxonomy.values()) {
    if (group.length > largest.length) largest = group;
  }
  const kind = defaultNodeKind(view);
  const populated = new Set(
    view.nodes
      .filter((n) => n.node_type === kind && n.concept_scheme_id)
      .map((n) => n.concept_scheme_id as string),
  );
  const withNodes = largest.filter((layer) => populated.has(layer.id));
  return (withNodes.length > 0 ? withNodes : largest).slice(0, count).map((layer) => layer.id);
}

/**
 * Default node kind: an instance graph is what users explore once one exists;
 * a schema-only ontology falls back to its classes.
 */
export function defaultNodeKind(view: GraphView): NodeKindFilter {
  return view.nodes.some((n) => n.node_type === "individual") ? "individual" : "class";
}

/** Keep only edges whose two endpoints are among `nodes`. */
function edgesWithin(nodes: GraphViewNode[], edges: GraphViewEdge[]): GraphViewEdge[] {
  const ids = new Set(nodes.map((n) => n.id));
  return edges.filter((e) => ids.has(e.source) && ids.has(e.target));
}

function matchesKind(node: GraphViewNode, kind: NodeKindFilter): boolean {
  return kind === "all" || node.node_type === kind;
}

/** Filter the graph view by layer, optional class restriction and node kind. */
export function filterGraphView(view: GraphView, filter: GraphFilter): GraphSlice {
  const layerIds = new Set(filter.layerIds);
  const classIds = new Set(filter.classIds);
  const nodes = view.nodes.filter((node) => {
    if (!node.concept_scheme_id || !layerIds.has(node.concept_scheme_id)) return false;
    if (!matchesKind(node, filter.nodeKind)) return false;
    if (classIds.size === 0) return true;
    if (node.node_type === "class") return classIds.has(node.id);
    return (node.class_ids ?? []).some((id) => classIds.has(id));
  });
  return { nodes, edges: edgesWithin(nodes, view.edges) };
}

/**
 * Nodes within `depth` hops of `focusId` (edges treated as undirected), plus
 * the edges among them. Ignores the layer filter so cross-layer neighbors
 * show up.
 *
 * Computed client-side on purpose rather than via GET /graph/nodes/{id}/subgraph:
 * the backend's in-memory graph has no schema (domain → range) edges, so its
 * neighborhoods would not match what this view draws.
 */
export function neighborhood(
  view: GraphView,
  focusId: string,
  depth: number,
  nodeKind: NodeKindFilter = "all",
): GraphSlice {
  const nodeById = new Map(view.nodes.map((n) => [n.id, n]));
  if (!nodeById.has(focusId)) return { nodes: [], edges: [] };

  const adjacency = new Map<string, string[]>();
  for (const edge of view.edges) {
    const source = nodeById.get(edge.source);
    const target = nodeById.get(edge.target);
    if (!source || !target) continue;
    if (!matchesKind(source, nodeKind) && source.id !== focusId) continue;
    if (!matchesKind(target, nodeKind) && target.id !== focusId) continue;
    for (const [from, to] of [
      [edge.source, edge.target],
      [edge.target, edge.source],
    ]) {
      const list = adjacency.get(from);
      if (list) list.push(to);
      else adjacency.set(from, [to]);
    }
  }

  const visited = new Set<string>([focusId]);
  let frontier = [focusId];
  for (let hop = 0; hop < depth && frontier.length > 0; hop++) {
    const next: string[] = [];
    for (const id of frontier) {
      for (const neighbor of adjacency.get(id) ?? []) {
        if (!visited.has(neighbor)) {
          visited.add(neighbor);
          next.push(neighbor);
        }
      }
    }
    frontier = next;
  }

  const nodes = view.nodes.filter((n) => visited.has(n.id));
  return { nodes, edges: edgesWithin(nodes, view.edges) };
}

/** True when an edge connects nodes in two different layers. */
export function isCrossLayer(edge: GraphViewEdge, nodeById: Map<string, GraphViewNode>): boolean {
  const source = nodeById.get(edge.source)?.concept_scheme_id;
  const target = nodeById.get(edge.target)?.concept_scheme_id;
  return Boolean(source && target && source !== target);
}
