import Markdown from "react-markdown";
import { Button, Chip, Icon, InspectorPanel, KVGrid } from "@tinkermonkey/heimdall-ui";
import type { Advocate } from "@/api/services/advocates";
import { formatDate } from "@/components/entity/EntityPageParts";
import { markdownComponents } from "@/components/entity/IntentPanel";
import { advocatesCopy } from "./copy";
import { hitRateBreakdown, hitRatePercent, type HitRate } from "./hitRate";

const copy = advocatesCopy.inspector;

function HitRateValue({ hitRate, testId }: { hitRate: HitRate; testId: string }) {
  return (
    <span data-testid={testId}>
      <strong>{hitRatePercent(hitRate)}</strong>
      {" · "}
      {advocatesCopy.hitRate.judgedCount(hitRate.judged)}
      {hitRate.judged > 0 && ` (${hitRateBreakdown(hitRate)})`}
    </span>
  );
}

interface AdvocateInspectorProps {
  advocate: Advocate;
  /** Titles of the taxonomies whose panels seat it. */
  panels: string[];
  onEdit: () => void;
  onRetire: () => void;
  onClose: () => void;
}

/**
 * One advocate: who it speaks for, its perspective, its stated bar for oppose when it has one,
 * its configuration and the panels it sits on.
 */
export function AdvocateInspector({
  advocate,
  panels,
  onEdit,
  onRetire,
  onClose,
}: AdvocateInspectorProps) {
  return (
    <InspectorPanel
      eyebrow={advocate.retired ? copy.retiredEyebrow : copy.eyebrow}
      title={advocate.name}
      id={advocate.id}
      version={advocate.version}
      data-testid="advocate-inspector"
      actions={
        <>
          {!advocate.retired && (
            <>
              <Button
                variant="ghost"
                size="sm"
                icon
                onClick={onEdit}
                aria-label={copy.edit}
                title={copy.edit}
                data-testid="advocate-edit-button"
              >
                <Icon name="edit" size={13} />
              </Button>
              <Button
                variant="ghost"
                size="sm"
                icon
                onClick={onRetire}
                aria-label={copy.retire}
                title={copy.retire}
                data-testid="advocate-retire-button"
              >
                <Icon name="trash" size={13} />
              </Button>
            </>
          )}
          <Button
            variant="ghost"
            size="sm"
            icon
            onClick={onClose}
            aria-label={copy.close}
            data-testid="advocate-inspector-close"
          >
            <Icon name="x" size={13} />
          </Button>
        </>
      }
    >
      {advocate.retired && (
        <InspectorPanel.Section title={copy.retiredTitle}>
          <p className="entity-note" data-testid="advocate-retired-note">
            {copy.retiredNote}
          </p>
        </InspectorPanel.Section>
      )}
      <InspectorPanel.Section title={copy.identity}>
        <KVGrid
          rows={[
            { key: "speaks for", value: advocate.constituent },
            {
              key: "configuration",
              value: advocate.configuration_ref ? (
                <span className="mono">{advocate.configuration_ref}</span>
              ) : (
                copy.configurationDefault
              ),
            },
            { key: "digest", value: <span className="mono">{advocate.digest.slice(0, 12)}</span> },
            { key: "modified", value: formatDate(advocate.updated_at) },
            ...(advocate.retired_at
              ? [{ key: "retired", value: formatDate(advocate.retired_at) }]
              : []),
          ]}
        />
      </InspectorPanel.Section>
      <InspectorPanel.Section title={copy.hitRate} count={advocate.hit_rate.judged}>
        {advocate.hit_rate.judged === 0 ? (
          <p className="entity-note" data-testid="advocate-hit-rates-empty">
            {advocatesCopy.hitRate.empty}
          </p>
        ) : (
          <div className="stack" data-testid="advocate-hit-rates">
            <p className="entity-note">{advocatesCopy.hitRate.explanation}</p>
            <KVGrid
              rows={[
                {
                  key: advocatesCopy.hitRate.allVersions,
                  value: (
                    <HitRateValue hitRate={advocate.hit_rate} testId="advocate-hit-rate-overall" />
                  ),
                },
                ...advocate.version_hit_rates.map((versionRate) => ({
                  key: advocatesCopy.hitRate.version(versionRate.version),
                  value: (
                    <HitRateValue
                      hitRate={versionRate}
                      testId={`advocate-hit-rate-version-${versionRate.version}`}
                    />
                  ),
                })),
              ]}
            />
          </div>
        )}
      </InspectorPanel.Section>
      <InspectorPanel.Section title={copy.panels} count={panels.length}>
        {panels.length === 0 ? (
          <p className="entity-note" data-testid="advocate-panels-empty">
            {copy.noPanels}
          </p>
        ) : (
          <div className="chip-row" data-testid="advocate-panels">
            {panels.map((title) => (
              <Chip key={title} variant="neutral">
                {title}
              </Chip>
            ))}
          </div>
        )}
      </InspectorPanel.Section>
      <InspectorPanel.Section title={copy.perspective}>
        <div
          className="intent-markdown"
          role="region"
          aria-label={copy.perspective}
          tabIndex={0}
          data-testid="advocate-perspective"
        >
          <Markdown components={markdownComponents}>{advocate.perspective}</Markdown>
        </div>
      </InspectorPanel.Section>
      {advocate.stated_bar && (
        <InspectorPanel.Section title={copy.statedBar}>
          <div
            className="intent-markdown"
            role="region"
            aria-label={copy.statedBar}
            tabIndex={0}
            data-testid="advocate-stated-bar"
          >
            <Markdown components={markdownComponents}>{advocate.stated_bar}</Markdown>
          </div>
        </InspectorPanel.Section>
      )}
    </InspectorPanel>
  );
}
