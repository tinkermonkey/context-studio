import { useMemo, useState } from "react";
import { createFileRoute, Link } from "@tanstack/react-router";
import { Network } from "lucide-react";
import { PageHeader, SplitPane } from "@tinkermonkey/heimdall-ui";
import { useSchemaGraphView } from "@/api/hooks/graph";
import { ClassOpenProperties } from "@/components/graph/ClassOpenProperties";
import { GraphCanvasComponent } from "@/components/graph/GraphCanvas";
import { GraphNodeInspector } from "@/components/graph/GraphNodeInspector";
import { layoutFits, type GraphLayoutMode } from "@/components/graph/graphLayers";
import { SchemaGraphToolbar } from "@/components/graph/SchemaGraphToolbar";
import { defaultTaxonomyId, schemaSlice } from "@/components/graph/schemaGraph";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SCHEMA_COPY } from "./-copy";
import "@/design-system/graph.css";

export const Route = createFileRoute("/app/graph/schema")({
  component: SchemaGraphPage,
});

const SPLIT_PERCENT = 72;
const MIN_WIDTH_PX = 360;
const MAX_WIDTH_PX = 4000;

/**
 * The schema graph: one taxonomy's classes, one lane per concept scheme, with
 * property-definition (domain → range) and subclass-of edges. It opens on the
 * whole taxonomy with the most schemes, in the layered layout.
 */
export function SchemaGraphPage() {
  const schemaView = useSchemaGraphView();
  const view = schemaView.data;

  // null until the user picks one: the default taxonomy, then all of its schemes.
  const [chosenTaxonomyId, setChosenTaxonomyId] = useState<string | null>(null);
  const [schemeIds, setSchemeIds] = useState<string[] | null>(null);
  const [layout, setLayout] = useState<GraphLayoutMode>("layered");
  const [selectedNodeId, setSelectedNodeId] = useState<string | undefined>();

  const taxonomyId = chosenTaxonomyId ?? (view ? defaultTaxonomyId(view) : undefined);

  const slice = useMemo(
    () =>
      view && taxonomyId ? schemaSlice(view, taxonomyId, schemeIds) : { nodes: [], edges: [] },
    [view, taxonomyId, schemeIds],
  );
  const effectiveLayout = layoutFits(layout, slice.nodes.length) ? layout : "layered";
  // A class whose scheme was filtered out is no longer selected.
  const visibleSelectedId = slice.nodes.some((n) => n.id === selectedNodeId)
    ? selectedNodeId
    : undefined;

  const changeTaxonomy = (id: string) => {
    setChosenTaxonomyId(id);
    setSchemeIds(null);
    setSelectedNodeId(undefined);
  };

  /** A relationship in the inspector can point outside the view: bring its class into view. */
  const navigateTo = (nodeId: string) => {
    const node = view?.nodes.find((n) => n.id === nodeId);
    if (!node) return;
    if (node.taxonomy_id && node.taxonomy_id !== taxonomyId) {
      setChosenTaxonomyId(node.taxonomy_id);
      setSchemeIds(null);
    } else if (schemeIds && node.concept_scheme_id && !schemeIds.includes(node.concept_scheme_id)) {
      setSchemeIds([...schemeIds, node.concept_scheme_id]);
    }
    setSelectedNodeId(nodeId);
  };

  const hasClasses = Boolean(view && view.nodes.length > 0);

  return (
    <div data-testid="schema-graph-page" className="graph-page">
      <PageHeader
        eyebrow="Knowledge Graph"
        title={SCHEMA_COPY.PAGE_TITLE}
        idChip="/graph/schema"
        subtitle={SCHEMA_COPY.PAGE_DESCRIPTION}
        actions={
          <Link to="/app/graph" className="btn btn--ghost" data-testid="schema-graph-data-link">
            {SCHEMA_COPY.DATA_GRAPH_LINK}
          </Link>
        }
      />

      {schemaView.error && (
        <ErrorBanner
          error={schemaView.error as Error}
          onRetry={() => schemaView.refetch()}
          message={SCHEMA_COPY.ERROR_MESSAGE}
        />
      )}

      {schemaView.isPending && (
        <SplitPane
          direction="horizontal"
          data-testid="schema-graph-shell"
          initialSplitPercent={SPLIT_PERCENT}
          maxSize={MAX_WIDTH_PX}
          first={<div className="skeleton graph-page__skeleton" />}
          second={<div className="skeleton graph-page__skeleton" />}
        />
      )}

      {view && !hasClasses && (
        <EmptyState
          icon={<Network size={48} />}
          title={SCHEMA_COPY.EMPTY_STATE_TITLE}
          description={SCHEMA_COPY.EMPTY_STATE_DESCRIPTION}
        />
      )}

      {view && hasClasses && taxonomyId && (
        <>
          <SchemaGraphToolbar
            view={view}
            taxonomyId={taxonomyId}
            onTaxonomyChange={changeTaxonomy}
            schemeIds={schemeIds}
            onSchemesChange={setSchemeIds}
            layout={effectiveLayout}
            onLayoutChange={setLayout}
            visibleNodeCount={slice.nodes.length}
            visibleEdgeCount={slice.edges.length}
          />
          <SplitPane
            direction="horizontal"
            data-testid="schema-graph-shell"
            initialSplitPercent={SPLIT_PERCENT}
            minSize={MIN_WIDTH_PX}
            maxSize={MAX_WIDTH_PX}
            dividerLabel="Resize graph and inspector"
            first={
              <GraphCanvasComponent
                graphKind="schema"
                nodes={slice.nodes}
                edges={slice.edges}
                layers={view.layers}
                layout={effectiveLayout}
                selectedNodeId={visibleSelectedId}
                onNodeSelect={setSelectedNodeId}
                emptyText={SCHEMA_COPY.NO_MATCHING_CLASSES}
              />
            }
            second={
              <div
                role="complementary"
                aria-label="Inspector panel"
                className="flex h-full flex-col overflow-hidden"
              >
                <GraphNodeInspector
                  view={view}
                  nodeId={visibleSelectedId}
                  onNavigate={navigateTo}
                  emptyStateText={SCHEMA_COPY.NO_CLASS_SELECTED}
                />
                {visibleSelectedId && <ClassOpenProperties classId={visibleSelectedId} />}
              </div>
            }
          />
        </>
      )}
    </div>
  );
}
