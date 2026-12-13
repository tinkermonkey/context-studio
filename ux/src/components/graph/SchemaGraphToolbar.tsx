import { useMemo } from "react";
import { FilterDropdown, SegmentedControl } from "@tinkermonkey/heimdall-ui";
import type { GraphView } from "@/api/hooks/graph";
import { layoutFits, type GraphLayoutMode } from "./graphLayers";
import { taxonomiesWithClasses, taxonomySchemes } from "./schemaGraph";

interface SchemaGraphToolbarProps {
  view: GraphView;
  taxonomyId: string;
  onTaxonomyChange: (taxonomyId: string) => void;
  /** Schemes shown; null means every scheme of the taxonomy. */
  schemeIds: string[] | null;
  onSchemesChange: (schemeIds: string[] | null) => void;
  layout: GraphLayoutMode;
  onLayoutChange: (layout: GraphLayoutMode) => void;
  visibleNodeCount: number;
  visibleEdgeCount: number;
}

const LAYOUT_OPTIONS: { value: GraphLayoutMode; label: string }[] = [
  { value: "layered", label: "Layered" },
  { value: "organic", label: "Organic" },
  { value: "clustered", label: "Clustered" },
  { value: "orthogonal", label: "Orthogonal" },
];

/**
 * Filter bar for the schema graph: the taxonomy (one at a time), its concept
 * schemes (all by default), the layout and the visible counts.
 */
export function SchemaGraphToolbar({
  view,
  taxonomyId,
  onTaxonomyChange,
  schemeIds,
  onSchemesChange,
  layout,
  onLayoutChange,
  visibleNodeCount,
  visibleEdgeCount,
}: SchemaGraphToolbarProps) {
  const taxonomyTitle = view.taxonomies.find((t) => t.id === taxonomyId)?.title ?? "None";
  const schemes = useMemo(() => taxonomySchemes(view, taxonomyId), [view, taxonomyId]);
  const selectedSchemes = schemeIds ?? schemes.map((s) => s.id);
  // A taxonomy with no classes has nothing to draw, so it is not offered.
  const taxonomies = useMemo(() => taxonomiesWithClasses(view), [view]);

  const schemesSummary =
    schemeIds === null || schemeIds.length === schemes.length
      ? "All"
      : schemeIds.length === 1
        ? (schemes.find((s) => s.id === schemeIds[0])?.title ?? "1 selected")
        : `${schemeIds.length} selected`;

  return (
    <div
      className="graph-layer-toolbar"
      data-testid="schema-graph-toolbar"
      role="toolbar"
      aria-label="Schema graph filters"
    >
      <FilterDropdown
        mode="radio"
        searchable
        searchAriaLabel="Search taxonomies"
        searchPlaceholder="Search taxonomies"
        emptyMessage="No taxonomies match."
        value={[taxonomyId]}
        onChange={(values) => values[0] && onTaxonomyChange(values[0])}
      >
        <FilterDropdown.Trigger
          label="TAXONOMY"
          summary={taxonomyTitle}
          data-testid="schema-graph-taxonomy-filter"
        />
        <FilterDropdown.Panel
          className="graph-layer-toolbar__panel"
          data-testid="schema-graph-taxonomy-filter-panel"
        >
          <FilterDropdown.Section>
            {taxonomies.map((taxonomy) => (
              <FilterDropdown.Radio
                key={taxonomy.id}
                value={taxonomy.id}
                label={taxonomy.title}
                description={taxonomy.identifier ?? undefined}
              />
            ))}
          </FilterDropdown.Section>
        </FilterDropdown.Panel>
      </FilterDropdown>

      <FilterDropdown
        searchable
        searchAriaLabel="Search schemes"
        searchPlaceholder="Search schemes"
        emptyMessage="No schemes match."
        value={selectedSchemes}
        // Every scheme selected is the same as none chosen: follow the taxonomy's schemes.
        onChange={(ids) => onSchemesChange(ids.length === schemes.length ? null : ids)}
      >
        <FilterDropdown.Trigger
          label="SCHEMES"
          summary={schemesSummary}
          data-testid="schema-graph-scheme-filter"
        />
        <FilterDropdown.Panel
          className="graph-layer-toolbar__panel"
          data-testid="schema-graph-scheme-filter-panel"
        >
          <FilterDropdown.Section>
            {schemes.map((scheme) => (
              <FilterDropdown.Checkbox
                key={scheme.id}
                value={scheme.id}
                label={scheme.title}
                description={scheme.identifier ?? undefined}
              />
            ))}
          </FilterDropdown.Section>
        </FilterDropdown.Panel>
      </FilterDropdown>

      <SegmentedControl
        value={layout}
        onChange={(value) => onLayoutChange(value as GraphLayoutMode)}
        options={LAYOUT_OPTIONS.map((option) => ({
          ...option,
          disabled: option.value !== layout && !layoutFits(option.value, visibleNodeCount),
        }))}
        aria-label="Layout"
        data-testid="schema-graph-layout-toggle"
      />

      <span
        className="graph-layer-toolbar__counts"
        data-testid="schema-graph-visible-counts"
        role="status"
      >
        {visibleNodeCount} classes · {visibleEdgeCount} edges
      </span>
    </div>
  );
}
