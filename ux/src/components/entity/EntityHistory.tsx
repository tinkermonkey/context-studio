import { Panel, VersionTimeline, type VersionEntry } from "@tinkermonkey/heimdall-ui";
import { useEntityChanges } from "@/api/hooks/versioning";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { formatCount } from "@/components/entity/EntityPageParts";
import type { components } from "@/api/types";

type ChangeEvent = components["schemas"]["VersioningChangeEventResponse"];

/** The status a change event's state records, when it has one. */
function statusOf(state: ChangeEvent["new_state"] | null | undefined): string | undefined {
  const status = state?.status;
  return typeof status === "string" ? status : undefined;
}

/**
 * A change event as a timeline entry: its operation in the version pill, why it
 * was made as the headline, and a status change as the transition. The events
 * come newest first, so the first is the head.
 */
export function historyEntries(events: ChangeEvent[]): VersionEntry[] {
  return events.map((event, index) => {
    const from = statusOf(event.previous_state);
    const to = statusOf(event.new_state);
    return {
      id: event.id,
      label: event.operation,
      headline: event.change_reason ?? undefined,
      timestamp: event.timestamp,
      head: index === 0,
      transition: from && to && from !== to ? { from, to } : undefined,
    };
  });
}

interface EntityHistoryProps {
  entityId: string;
}

/** An entity's recorded changes, newest first, on its page. */
export function EntityHistory({ entityId }: EntityHistoryProps) {
  const { data, isLoading, error, refetch } = useEntityChanges(entityId);
  const events = data?.events ?? [];

  return (
    <Panel
      title={`History · ${formatCount(data?.total)}`}
      subtitle={
        data && data.total > events.length
          ? `The latest ${events.length} of ${data.total} recorded changes, newest first`
          : "Every recorded change, newest first"
      }
      data-testid="entity-history-panel"
    >
      {error ? (
        <ErrorBanner error={error} onRetry={refetch} message="Could not load this history" />
      ) : isLoading ? (
        <span className="entity-note" data-testid="entity-history-loading" aria-busy="true">
          Loading…
        </span>
      ) : (
        <VersionTimeline
          entries={historyEntries(events)}
          emptyState="No changes recorded yet"
          aria-label="Change history"
          data-testid="entity-history"
        />
      )}
    </Panel>
  );
}
