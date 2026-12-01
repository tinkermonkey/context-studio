import { createFileRoute } from "@tanstack/react-router";
import { Chip, Panel, StatGrid, StatTile, FormCallout } from "@tinkermonkey/heimdall-ui";
import { useMapping, useMappingCheck } from "@/api/hooks/mappings";
import { EntityLink } from "@/components/entity/EntityLink";
import { EntityNavigator } from "@/components/entity/EntityNavigator";
import {
  EntityBody,
  EntityHeader,
  EntityPageError,
  EntityPageLayout,
  IdentityCard,
  formatCount,
  formatDate,
} from "@/components/entity/EntityPageParts";
import { MappingRules } from "@/components/mappings/MappingRules";
import { usePageBreadcrumbs } from "@/hooks/usePageBreadcrumbs";
import { entityPath } from "@/lib/entityPaths";
import type { Mapping } from "@/api/services/mappings";

function TaxonomyLink({ side }: { side: Mapping["source_taxonomy"] }) {
  const label = side.title ?? side.identifier ?? side.id;
  return side.identifier === null ? (
    <span title="No longer exists">{label}</span>
  ) : (
    <EntityLink kind="taxonomy" id={side.id}>
      {label}
    </EntityLink>
  );
}

function Settings({ mapping }: { mapping: Mapping }) {
  const merged = mapping.settings_references.filter((ref) =>
    ref.role.startsWith("settings.merge_by_name"),
  );
  const depth = mapping.settings.fold_depth;
  if (merged.length === 0 && depth === undefined) return null;
  return (
    <Panel
      title="Settings"
      subtitle="Apply to the mapping as a whole"
      data-testid="mapping-settings"
    >
      <dl className="mapping-settings">
        {merged.length > 0 && (
          <div>
            <dt>Merged by name</dt>
            <dd>
              {merged.map((ref) => (
                <Chip
                  key={ref.entity_id}
                  form={ref.found ? "id-tag" : "default"}
                  variant={ref.found ? undefined : "rose"}
                >
                  {ref.title || ref.identifier || ref.entity_id}
                </Chip>
              ))}
            </dd>
          </div>
        )}
        {depth !== undefined && (
          <div>
            <dt>Fold depth</dt>
            <dd>{String(depth)}</dd>
          </div>
        )}
      </dl>
    </Panel>
  );
}

/** A mapping between two taxonomies, read-only: its rules by kind and what is wrong with them. */
export function MappingPage({ id }: { id: string }) {
  const { data: mapping, error, refetch } = useMapping(id);
  const { data: check } = useMappingCheck(id);

  usePageBreadcrumbs(
    entityPath("mapping", id),
    mapping
      ? [
          { label: "Schema", to: "/app/schema/taxonomies" },
          {
            label: mapping.source_taxonomy.title ?? "Taxonomy",
            to: entityPath("taxonomy", mapping.source_taxonomy.id),
          },
          { label: mapping.title },
        ]
      : null,
  );

  const navigator = (
    <EntityNavigator
      selectedId={mapping?.source_taxonomy.id}
      expandIds={mapping ? [mapping.source_taxonomy.id] : []}
    />
  );

  if (error) {
    return (
      <EntityPageLayout navigator={navigator} data-testid="mapping-page">
        <EntityPageError kind="Mapping" error={error} onRetry={() => refetch()} />
      </EntityPageLayout>
    );
  }
  if (!mapping) {
    return (
      <EntityPageLayout navigator={navigator} data-testid="mapping-page">
        <div className="skeleton entity-page__skeleton" aria-busy="true" />
      </EntityPageLayout>
    );
  }

  const problems = check?.problems ?? [];
  const settingsProblems = problems.filter((p) => !p.rule_id);
  return (
    <EntityPageLayout navigator={navigator} data-testid="mapping-page">
      <EntityHeader
        eyebrow={<span className="entity-eyebrow">Schema · Mapping</span>}
        title={mapping.title}
        identifier={mapping.identifier}
        description={mapping.description}
        actions={null}
      />
      <StatGrid columns={3} data-testid="entity-stats">
        <StatTile label="RULES" value={formatCount(mapping.rule_count)} color="cyan" />
        <StatTile
          label="PROBLEMS"
          value={check ? formatCount(problems.length) : "—"}
          color={problems.length > 0 ? "rose" : "emerald"}
        />
        <StatTile label="TARGET" value={mapping.target_taxonomy.identifier ?? "—"} color="violet" />
      </StatGrid>
      <EntityBody
        identity={
          <IdentityCard
            rows={[
              { key: "id", value: <span className="mono">{mapping.id}</span> },
              { key: "identifier", value: <span className="mono">{mapping.identifier}</span> },
              { key: "source", value: <TaxonomyLink side={mapping.source_taxonomy} /> },
              { key: "target", value: <TaxonomyLink side={mapping.target_taxonomy} /> },
              { key: "created", value: formatDate(mapping.created_at) },
              { key: "modified", value: formatDate(mapping.last_modified) },
            ]}
          />
        }
      >
        <FormCallout variant="info" icon="info" data-testid="mapping-read-only">
          Read only. Rules change through a proposal on{" "}
          {mapping.source_taxonomy.title ?? "the source taxonomy"}.
        </FormCallout>
        {problems.length > 0 && (
          <FormCallout variant="warn" icon="alert" data-testid="mapping-problems">
            {problems.length === 1 ? "1 problem" : `${problems.length} problems`} found by the
            check; the rules involved are marked below.
            {settingsProblems.length > 0 && (
              <ul className="mapping-problems" aria-label="Problems with the settings">
                {settingsProblems.map((problem, index) => (
                  <li key={index}>{problem.message}</li>
                ))}
              </ul>
            )}
          </FormCallout>
        )}
        <Settings mapping={mapping} />
        {mapping.rules.length === 0 ? (
          <Panel title="Rules" data-testid="mapping-no-rules">
            <span className="entity-note">No rules yet.</span>
          </Panel>
        ) : (
          <MappingRules mapping={mapping} check={check} />
        )}
      </EntityBody>
    </EntityPageLayout>
  );
}

function MappingRoute() {
  const { id } = Route.useParams();
  return <MappingPage id={id} />;
}

export const Route = createFileRoute("/app/schema/mappings_/$id")({
  component: MappingRoute,
});
