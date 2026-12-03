import { useState } from "react";
import { Link } from "@tanstack/react-router";
import { Button, Chip, Icon, Panel, Select } from "@tinkermonkey/heimdall-ui";
import { ApiError } from "@/api/client/interceptors";
import { useAdvocates, usePanel, useSetPanel } from "@/api/hooks/advocates";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { useToasts } from "@/components/ui/Toast";
import { advocatesCopy } from "./copy";

const copy = advocatesCopy.panel;

/**
 * A taxonomy's panel of advocates: the advocates asked about its proposals.
 * Read on the taxonomy's page and picked from the workspace's active advocates.
 */
export function TaxonomyPanelEditor({ taxonomyId }: { taxonomyId: string }) {
  const { toast } = useToasts();
  const { data: panel, isLoading, error: panelError, refetch: refetchPanel } = usePanel(taxonomyId);
  const { data: advocates, error: advocatesError, refetch: refetchAdvocates } = useAdvocates();
  const setPanel = useSetPanel(taxonomyId);
  const [editing, setEditing] = useState(false);
  const [picked, setPicked] = useState<string[]>([]);
  const seated = panel?.advocates ?? [];
  const available = advocates ?? [];

  const startEditing = () => {
    setPicked(seated.map((a) => a.id));
    setEditing(true);
  };

  const save = () => {
    setPanel.mutate(picked, {
      onSuccess: (saved) => {
        setEditing(false);
        toast("success", copy.savedToast(saved.advocates.length));
      },
      onError: (err) =>
        toast("error", err instanceof ApiError && err.detail ? err.detail : copy.failed),
    });
  };

  return (
    <Panel
      title={copy.title(panel ? String(seated.length) : "…")}
      subtitle={copy.subtitle}
      headerAction={
        editing ? (
          <div className="form-actions">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setEditing(false)}
              data-testid="taxonomy-panel-cancel"
            >
              {copy.cancel}
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={save}
              disabled={setPanel.isPending}
              aria-busy={setPanel.isPending}
              data-testid="taxonomy-panel-save"
            >
              {copy.save}
            </Button>
          </div>
        ) : (
          <Button
            variant="ghost"
            size="sm"
            onClick={startEditing}
            disabled={isLoading || !!panelError}
            data-testid="taxonomy-panel-edit"
          >
            <Icon name="edit" size={13} /> {copy.edit}
          </Button>
        )
      }
      data-testid="taxonomy-panel"
    >
      {panelError ? (
        <ErrorBanner
          error={panelError}
          message={copy.loadFailed}
          onRetry={() => refetchPanel()}
          compact
        />
      ) : editing ? (
        advocatesError ? (
          <ErrorBanner
            error={advocatesError}
            message={copy.advocatesFailed}
            onRetry={() => refetchAdvocates()}
            compact
          />
        ) : !advocates ? (
          <div
            className="skeleton taxonomy-panel__skeleton"
            aria-busy="true"
            data-testid="taxonomy-panel-loading"
          />
        ) : available.length === 0 ? (
          <p className="entity-note" data-testid="taxonomy-panel-no-advocates">
            {copy.noAdvocates}{" "}
            <Link to="/app/advocates" className="entity-link" data-testid="taxonomy-panel-manage">
              {copy.manage}
            </Link>
          </p>
        ) : (
          <Select
            multiple
            values={picked}
            onValuesChange={setPicked}
            placeholder={copy.pickerPlaceholder}
            ariaLabel={copy.pickerLabel}
            data-testid="taxonomy-panel-picker"
          >
            {available.map((advocate) => (
              <Select.CheckboxItem
                key={advocate.id}
                value={advocate.id}
                description={advocate.constituent}
              >
                {advocate.name}
              </Select.CheckboxItem>
            ))}
          </Select>
        )
      ) : seated.length === 0 ? (
        <p className="entity-note" data-testid="taxonomy-panel-empty">
          {isLoading ? "" : copy.empty}
        </p>
      ) : (
        <div
          className="chip-row"
          role="list"
          aria-label={copy.pickerLabel}
          data-testid="taxonomy-panel-advocates"
        >
          {seated.map((advocate) => (
            <Link
              key={advocate.id}
              to="/app/advocates"
              search={{ selected: advocate.id }}
              role="listitem"
              title={advocate.constituent}
              data-testid={`taxonomy-panel-advocate-${advocate.id}`}
            >
              <Chip variant="cyan">{advocate.name}</Chip>
            </Link>
          ))}
        </div>
      )}
    </Panel>
  );
}
