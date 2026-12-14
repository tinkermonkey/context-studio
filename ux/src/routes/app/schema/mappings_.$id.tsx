import { useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { Chip, Panel, StatGrid, StatTile, FormCallout } from "@tinkermonkey/heimdall-ui";
import { useMapping, useMappingCheck, useMappingRulesAtRisk } from "@/api/hooks/mappings";
import { EntityLink } from "@/components/entity/EntityLink";
import { EntityHistory } from "@/components/entity/EntityHistory";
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
import {
  MappingRules,
  ProposeActions,
  RulesAtRisk,
  SuggestedFixes,
  uniqueFixes,
  useScrollIntoView,
} from "@/components/mappings/MappingRules";
import {
  ProposeMappingChangeDrawer,
  type MappingChangeDraft,
} from "@/components/mappings/editor/ProposeMappingChangeDrawer";
import { usePageBreadcrumbs } from "@/hooks/usePageBreadcrumbs";
import { entityPath } from "@/lib/entityPaths";
import type { Mapping, MappingProblem, RuleAtRisk } from "@/api/services/mappings";

/** `?rule=<id>` names a rule to scroll to and highlight; `?rule=settings` the settings. */
export interface MappingSearchParams {
  rule?: string;
}

const SETTINGS = "settings";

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

function Settings({
  mapping,
  problems,
  risks,
  highlighted,
  onPropose,
}: {
  mapping: Mapping;
  problems: MappingProblem[];
  risks: RuleAtRisk[];
  highlighted: boolean;
  onPropose: (draft: MappingChangeDraft) => void;
}) {
  const ref = useScrollIntoView<HTMLDivElement>(highlighted);
  const merged = mapping.settings_references.filter((ref) =>
    ref.role.startsWith("settings.merge_by_name"),
  );
  const depth = mapping.settings.fold_depth;
  const empty = merged.length === 0 && depth === undefined;
  return (
    <div
      ref={ref}
      className={highlighted ? "mapping-settings-panel--highlighted" : undefined}
      data-highlighted={highlighted || undefined}
    >
      <Panel
        title="Settings"
        subtitle="Apply to the mapping as a whole"
        data-testid="mapping-settings"
      >
        <div className="stack-sm">
          {empty ? (
            <span className="entity-note">No settings.</span>
          ) : (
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
          )}
          <SuggestedFixes
            fixes={uniqueFixes(problems)}
            rule={undefined}
            onPropose={onPropose}
            testId="mapping-settings-fixes"
          />
          <RulesAtRisk
            risks={risks}
            rule={undefined}
            mapping={mapping}
            onPropose={onPropose}
            testId="mapping-settings-risks"
          />
          <ProposeActions
            rule={undefined}
            onPropose={onPropose}
            testId="mapping-settings-actions"
          />
        </div>
      </Panel>
    </div>
  );
}

/**
 * A mapping between two taxonomies: its rules by kind and what is wrong with
 * them. Rules change through proposals on the source taxonomy, which each rule
 * and the settings can start from here (#1874); a rule an open proposal's delete
 * would orphan is flagged with that proposal, and its fix offered there (#1868).
 */
export function MappingPage({ id, highlight }: { id: string; highlight?: string }) {
  const { data: mapping, error, refetch } = useMapping(id);
  const { data: check, isPending: checking } = useMappingCheck(id);
  const { data: risks } = useMappingRulesAtRisk(id);
  // The check's callouts and marks grow the page, so the deep-linked rule is
  // highlighted (and scrolled to) once the check is in.
  const linked = checking ? undefined : highlight;
  const [draft, setDraft] = useState<MappingChangeDraft | null>(null);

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
  const atRisk = risks ?? [];
  const rulesAtRisk = new Set(atRisk.map((r) => r.use.rule_id ?? "settings")).size;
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
          Rules change through a proposal on{" "}
          {mapping.source_taxonomy.title ?? "the source taxonomy"}: propose a change to a rule or
          the settings below, and review it there.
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
        {atRisk.length > 0 && (
          <FormCallout variant="warn" icon="alert" data-testid="mapping-at-risk">
            {rulesAtRisk === 1 ? "1 rule is" : `${rulesAtRisk} rules are`} at risk: an open proposal
            would delete what {rulesAtRisk === 1 ? "it names" : "they name"} (or a value a guard
            tests), and can&apos;t apply while a rule still names it. They are marked below, each
            with its proposal and its fix.
          </FormCallout>
        )}
        <Settings
          mapping={mapping}
          problems={settingsProblems}
          risks={atRisk.filter((r) => !r.use.rule_id)}
          highlighted={linked === SETTINGS}
          onPropose={setDraft}
        />
        {mapping.rules.length === 0 ? (
          <Panel title="Rules" data-testid="mapping-no-rules">
            <span className="entity-note">No rules yet.</span>
          </Panel>
        ) : (
          <MappingRules
            mapping={mapping}
            check={check}
            risks={atRisk}
            highlightedRuleId={linked}
            onPropose={setDraft}
          />
        )}
        <EntityHistory entityId={mapping.id} />
        <ProposeMappingChangeDrawer
          mapping={mapping}
          draft={draft}
          onClose={() => setDraft(null)}
        />
      </EntityBody>
    </EntityPageLayout>
  );
}

function MappingRoute() {
  const { id } = Route.useParams();
  const { rule } = Route.useSearch();
  return <MappingPage id={id} highlight={rule} />;
}

export const Route = createFileRoute("/app/schema/mappings_/$id")({
  validateSearch: (search: Record<string, unknown>): MappingSearchParams => ({
    rule: typeof search.rule === "string" && search.rule ? search.rule : undefined,
  }),
  component: MappingRoute,
});
