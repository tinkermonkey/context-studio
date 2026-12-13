/**
 * Pure helpers for the schema graph: which taxonomy it opens on and which
 * classes and schema edges it draws.
 *
 * The schema graph shows one taxonomy at a time: its classes, one lane per
 * concept scheme, with property-definition (domain → range) and subclass-of
 * edges between them.
 */
import type { GraphView, GraphViewLayer } from "@/api/hooks/graph";
import type { GraphSlice } from "./graphLayers";

/** The concept schemes (layers) of a taxonomy, in view order. */
export function taxonomySchemes(view: GraphView, taxonomyId: string): GraphViewLayer[] {
  return view.layers.filter((layer) => layer.taxonomy_id === taxonomyId);
}

/** The taxonomies that have at least one class: the ones the schema graph can draw. */
export function taxonomiesWithClasses(view: GraphView): GraphView["taxonomies"] {
  const withClasses = new Set(view.nodes.map((n) => n.taxonomy_id).filter(Boolean));
  return view.taxonomies.filter((t) => withClasses.has(t.id));
}

/**
 * The taxonomy the schema graph opens on: the one with the most concept schemes
 * among those with classes (the layered model, when several are in view), else
 * the first taxonomy. Undefined when there are none.
 */
export function defaultTaxonomyId(view: GraphView): string | undefined {
  const candidates = taxonomiesWithClasses(view);
  let best: string | undefined;
  let bestCount = -1;
  for (const taxonomy of candidates.length > 0 ? candidates : view.taxonomies) {
    const count = taxonomySchemes(view, taxonomy.id).length;
    if (count > bestCount) {
      best = taxonomy.id;
      bestCount = count;
    }
  }
  return best;
}

/**
 * The classes of a taxonomy in the given schemes (every scheme when `schemeIds`
 * is null), and the edges among them.
 */
export function schemaSlice(
  view: GraphView,
  taxonomyId: string,
  schemeIds: string[] | null,
): GraphSlice {
  const schemes = schemeIds ? new Set(schemeIds) : null;
  const nodes = view.nodes.filter(
    (node) =>
      node.taxonomy_id === taxonomyId &&
      (schemes === null || schemes.has(node.concept_scheme_id ?? "")),
  );
  const ids = new Set(nodes.map((n) => n.id));
  return { nodes, edges: view.edges.filter((e) => ids.has(e.source) && ids.has(e.target)) };
}
