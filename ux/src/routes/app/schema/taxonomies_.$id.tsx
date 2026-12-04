import { useMemo, useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import {
  Button,
  Icon,
  Panel,
  StatGrid,
  StatTile,
  Table,
  type Column,
} from "@tinkermonkey/heimdall-ui";
import { useTaxonomy, useUpdateTaxonomy } from "@/api/hooks/ontology/useTaxonomies";
import { useSchemes } from "@/api/hooks/ontology/useSchemes";
import { useSchemeCounts } from "@/api/hooks/ontology/useContentCounts";
import { useExportBundle } from "@/api/hooks/interchange";
import { useExportGold } from "@/api/hooks/proposals";
import { SMALL_SET_LIMIT } from "@/api/config";
import { useMappings } from "@/api/hooks/mappings";
import { TaxonomyPanelEditor } from "@/components/advocates/TaxonomyPanelEditor";
import type { MappingSummary } from "@/api/services/mappings";
import { EntityNavigator } from "@/components/entity/EntityNavigator";
import { EntityLink } from "@/components/entity/EntityLink";
import { IntentPanel } from "@/components/entity/IntentPanel";
import { DrSpecDriftDialog } from "@/components/ontology/DrSpecDriftDialog";
import { PendingProposalOperations } from "@/components/entity/PendingProposalOperations";
import {
  EntityActions,
  EntityBody,
  EntityEyebrow,
  EntityHeader,
  EntityPageError,
  EntityPageLayout,
  IdentityCard,
  formatCount,
  formatDate,
  TableEmpty,
} from "@/components/entity/EntityPageParts";
import { usePageBreadcrumbs } from "@/hooks/usePageBreadcrumbs";
import { useDatasetScope } from "@/hooks/useDatasetScope";
import { entityPath } from "@/lib/entityPaths";
import { taxonomiesCopy } from "./taxonomies/-copy";

interface SchemeRow {
  id: string;
  title: string;
  identifier: string;
  classes?: number;
  individuals?: number;
  relationshipTypes?: number;
}

const schemeColumns: Column<SchemeRow>[] = [
  {
    key: "title",
    label: "Scheme",
    width: "220px",
    render: (_, row) => (
      <EntityLink kind="scheme" id={row.id} data-testid={`taxonomy-scheme-link-${row.id}`}>
        {row.title}
      </EntityLink>
    ),
  },
  {
    key: "identifier",
    label: "Identifier",
    render: (value) => <span className="entity-muted-cell mono">{value as string}</span>,
  },
  {
    key: "classes",
    label: "Classes",
    width: "90px",
    render: (value) => <span className="entity-count-cell">{formatCount(value as number)}</span>,
  },
  {
    key: "individuals",
    label: "Individuals",
    width: "100px",
    render: (value) => <span className="entity-count-cell">{formatCount(value as number)}</span>,
  },
  {
    key: "relationshipTypes",
    label: "Relationship types",
    width: "150px",
    render: (value) => <span className="entity-count-cell">{formatCount(value as number)}</span>,
  },
];

const mappingColumns: Column<MappingSummary>[] = [
  {
    key: "title",
    label: "Mapping",
    width: "220px",
    render: (_, row) => (
      <EntityLink kind="mapping" id={row.id} data-testid={`taxonomy-mapping-link-${row.id}`}>
        {row.title}
      </EntityLink>
    ),
  },
  {
    key: "identifier",
    label: "Identifier",
    render: (value) => <span className="entity-muted-cell mono">{value as string}</span>,
  },
  {
    key: "source_taxonomy",
    label: "Reads",
    render: (_, row) => (
      <span>
        {row.source_taxonomy.title ?? row.source_taxonomy.id} as{" "}
        {row.target_taxonomy.title ?? row.target_taxonomy.id}
      </span>
    ),
  },
  {
    key: "rule_count",
    label: "Rules",
    width: "80px",
    render: (value) => <span className="entity-count-cell">{formatCount(value as number)}</span>,
  },
];

/** The mappings from or to this taxonomy; nothing when there are none. */
function MappingsPanel({ taxonomyId }: { taxonomyId: string }) {
  const navigate = useNavigate();
  const { data: mappings } = useMappings(taxonomyId);
  if (!mappings || mappings.length === 0) return null;
  return (
    <Panel
      title={`Mappings · ${formatCount(mappings.length)}`}
      subtitle="Open a mapping to see its rules. Rules change through proposals."
      noPadding
      data-testid="taxonomy-mappings-panel"
    >
      <Table
        rowKey="id"
        columns={mappingColumns}
        data={mappings}
        onRowClick={(row) => navigate({ to: entityPath("mapping", row.id) })}
      />
    </Panel>
  );
}

export function TaxonomyPage({ id }: { id: string }) {
  const navigate = useNavigate();
  const { data: taxonomy, error, refetch } = useTaxonomy(id);
  const { data: schemesResponse } = useSchemes(id, { limit: SMALL_SET_LIMIT, sort_by: "title" });
  // Individual counts cover the chosen dataset (the `dataset` URL parameter), or all data.
  const { selectedDataset, selectedDatasetId } = useDatasetScope(id);
  const { data: counts } = useSchemeCounts(id, selectedDatasetId);
  const updateTaxonomy = useUpdateTaxonomy();
  const exportBundle = useExportBundle();
  const exportGold = useExportGold();
  const [driftOpen, setDriftOpen] = useState(false);

  const schemes = useMemo(() => schemesResponse?.items ?? [], [schemesResponse]);
  const countsByScheme = useMemo(
    () => new Map((counts ?? []).map((c) => [c.scheme_id, c])),
    [counts],
  );
  const rows: SchemeRow[] = schemes.map((scheme) => {
    const c = countsByScheme.get(scheme.id);
    return {
      id: scheme.id,
      title: scheme.title,
      identifier: scheme.identifier,
      classes: c?.class_count,
      individuals: c?.individual_count,
      relationshipTypes: c?.property_definition_count,
    };
  });
  const sum = (pick: (c: NonNullable<typeof counts>[number]) => number) =>
    counts ? counts.reduce((total, c) => total + pick(c), 0) : undefined;

  usePageBreadcrumbs(
    entityPath("taxonomy", id),
    taxonomy
      ? [{ label: "Schema", to: "/app/schema/taxonomies" }, { label: taxonomy.title }]
      : null,
  );

  const navigator = <EntityNavigator selectedId={id} expandIds={[id]} />;

  if (error) {
    return (
      <EntityPageLayout navigator={navigator} data-testid="taxonomy-page">
        <EntityPageError kind="Taxonomy" error={error} onRetry={() => refetch()} />
      </EntityPageLayout>
    );
  }

  if (!taxonomy) {
    return (
      <EntityPageLayout navigator={navigator} data-testid="taxonomy-page">
        <div className="skeleton entity-page__skeleton" aria-busy="true" />
      </EntityPageLayout>
    );
  }

  return (
    <EntityPageLayout navigator={navigator} data-testid="taxonomy-page">
      <EntityHeader
        eyebrow={
          <EntityEyebrow
            parts={["Schema", "Taxonomy"]}
            status={taxonomy.status}
            version={taxonomy.version}
          />
        }
        title={taxonomy.title}
        identifier={taxonomy.identifier}
        actions={
          <>
            <Button
              variant="ghost"
              onClick={() => exportBundle.mutate(id)}
              disabled={exportBundle.isPending}
              aria-busy={exportBundle.isPending}
              title={taxonomiesCopy.exportBundle.hint(taxonomy.identifier)}
              data-testid="taxonomy-export-bundle"
            >
              <Icon name="download" size={13} /> {taxonomiesCopy.exportBundle.buttonLabel}
            </Button>
            <Button
              variant="ghost"
              onClick={() => exportGold.mutate(id)}
              disabled={exportGold.isPending}
              aria-busy={exportGold.isPending}
              title={taxonomiesCopy.exportGold.hint(id)}
              data-testid="taxonomy-export-gold"
            >
              <Icon name="download" size={13} /> {taxonomiesCopy.exportGold.buttonLabel}
            </Button>
            {taxonomy.identifier === DR_TAXONOMY_IDENTIFIER && (
              <Button
                variant="ghost"
                onClick={() => setDriftOpen(true)}
                title={taxonomiesCopy.drift.hint}
                data-testid="taxonomy-check-drift"
              >
                <Icon name="gitBranch" size={13} /> {taxonomiesCopy.drift.buttonLabel}
              </Button>
            )}
            <EntityActions
              entity={{ kind: "taxonomy", id, title: taxonomy.title }}
              graph={{ layers: schemes.map((s) => s.id) }}
              create={{
                label: "New concept scheme",
                onClick: () =>
                  navigate({ to: "/app/schema/schemes", search: { createForTaxonomy: id } }),
              }}
            />
          </>
        }
      />

      <StatGrid columns={4} data-testid="entity-stats">
        <StatTile
          label="CONCEPT SCHEMES"
          value={formatCount(schemesResponse?.total)}
          color="cyan"
        />
        <StatTile label="CLASSES" value={formatCount(sum((c) => c.class_count))} color="violet" />
        <StatTile
          label="RELATIONSHIP TYPES"
          value={formatCount(sum((c) => c.property_definition_count))}
          color="amber"
          meta="property definitions"
        />
        <StatTile
          label="INDIVIDUALS"
          value={formatCount(sum((c) => c.individual_count))}
          color="emerald"
          meta={selectedDataset?.title}
        />
      </StatGrid>

      <EntityBody
        identity={
          <IdentityCard
            rows={[
              { key: "id", value: <span className="mono">{taxonomy.id}</span> },
              { key: "identifier", value: <span className="mono">{taxonomy.identifier}</span> },
              { key: "status", value: taxonomy.status },
              { key: "version", value: String(taxonomy.version) },
              { key: "created", value: formatDate(taxonomy.created_at) },
              { key: "modified", value: formatDate(taxonomy.last_modified) },
              ...(taxonomy.mirrored
                ? [{ key: "mirrors", value: sourceRevisionLabel(taxonomy.source_revision) }]
                : []),
            ]}
          />
        }
      >
        <PendingProposalOperations kind="taxonomy" entityId={id} />
        <IntentPanel
          title="Summary"
          note="One paragraph on what this taxonomy is for. Chat and Claude Code see it in every conversation."
          value={taxonomy.description}
          emptyText="No summary yet."
          rows={4}
          onSave={(value) => updateTaxonomy.mutateAsync({ id, data: { description: value } })}
          data-testid="taxonomy-summary"
        />
        <IntentPanel
          title="Vision"
          note="What the taxonomy is for, what its classes and relationships model, and how a change is judged. Read before proposing changes."
          value={taxonomy.vision}
          emptyText="No vision statement yet."
          markdown
          rows={16}
          onSave={(value) => updateTaxonomy.mutateAsync({ id, data: { vision: value } })}
          data-testid="taxonomy-vision"
        />
        <Panel
          title={`Concept schemes · ${formatCount(schemesResponse?.total)}`}
          subtitle="Open a scheme to see its classes"
          noPadding
          data-testid="taxonomy-schemes-panel"
        >
          <Table
            rowKey="id"
            columns={schemeColumns}
            data={rows}
            onRowClick={(row) => navigate({ to: entityPath("scheme", row.id) })}
            emptyState={<TableEmpty loaded={!!schemesResponse}>No concept schemes yet.</TableEmpty>}
          />
        </Panel>
        <MappingsPanel taxonomyId={id} />
        <TaxonomyPanelEditor taxonomyId={id} />
      </EntityBody>
      <DrSpecDriftDialog open={driftOpen} onClose={() => setDriftOpen(false)} />
    </EntityPageLayout>
  );
}

/** The DR spec's taxonomy: the one the DR spec drift check compares. */
const DR_TAXONOMY_IDENTIFIER = "dr_spec";

function sourceRevisionLabel(
  revision:
    | { repo?: string | null; commit?: string | null; spec_version?: string | null }
    | null
    | undefined,
) {
  if (!revision) return <span data-testid="taxonomy-mirrors">its source</span>;
  const parts = [revision.spec_version, revision.commit?.slice(0, 8)].filter(Boolean).join(" · ");
  return (
    <span className="mono" title={revision.repo ?? undefined} data-testid="taxonomy-mirrors">
      {parts || revision.repo}
    </span>
  );
}

function TaxonomyRoute() {
  const { id } = Route.useParams();
  return <TaxonomyPage id={id} />;
}

export const Route = createFileRoute("/app/schema/taxonomies_/$id")({
  component: TaxonomyRoute,
});
