import { useState } from "react";
import {
  Button,
  Chip,
  FilterBar,
  Icon,
  PageHeader,
  Panel,
  SegmentedControl,
  Table,
  VersionPill,
  type Column,
} from "@tinkermonkey/heimdall-ui";
import { ApiError } from "@/api/client/interceptors";
import { SMALL_SET_LIMIT } from "@/api/config";
import { useAdvocates, useRetireAdvocate, useSeatsByAdvocate } from "@/api/hooks/advocates";
import { useTaxonomies } from "@/api/hooks/ontology/useTaxonomies";
import type { Advocate } from "@/api/services/advocates";
import { SchemaPageLayout } from "@/components/schema/SchemaPageLayout";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { useToasts } from "@/components/ui/Toast";
import { AdvocateFormModal } from "./AdvocateFormModal";
import { AdvocateInspector } from "./AdvocateInspector";
import { RetireAdvocateDialog } from "./RetireAdvocateDialog";
import { advocatesCopy } from "./copy";
import { hitRatePercent } from "./hitRate";

const copy = advocatesCopy;
type Show = "active" | "all";

interface AdvocatesPageProps {
  /** The advocate open in the inspector (the `selected` URL parameter). */
  selectedId?: string;
  onSelectedIdChange: (id: string | undefined) => void;
}

/**
 * Review → Advocates: the workspace's advocates, the panels they sit on, and
 * an inspector to read, edit or retire one. Panels are picked on each
 * taxonomy's page.
 */
export function AdvocatesPage({ selectedId, onSelectedIdChange }: AdvocatesPageProps) {
  const { toast } = useToasts();
  const [show, setShow] = useState<Show>("active");
  const [search, setSearch] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Advocate>();
  const [retiring, setRetiring] = useState<Advocate | null>(null);
  const { data: advocates, isLoading, error, refetch } = useAdvocates(show === "all");
  const retireAdvocate = useRetireAdvocate();
  const { data: taxonomiesResponse } = useTaxonomies({ limit: SMALL_SET_LIMIT });
  const taxonomies = taxonomiesResponse?.items ?? [];
  const taxonomyTitle = new Map(taxonomies.map((t) => [t.id, t.title]));
  const { seats } = useSeatsByAdvocate(taxonomies.map((t) => t.id));
  const panelsOf = (advocate: Advocate) =>
    (seats.get(advocate.id) ?? []).map((id) => taxonomyTitle.get(id) ?? id);

  const allRows = advocates ?? [];
  const q = search.trim().toLowerCase();
  const rows = q
    ? allRows.filter(
        (a) => a.name.toLowerCase().includes(q) || a.constituent.toLowerCase().includes(q),
      )
    : allRows;

  const openCreate = () => {
    setEditing(undefined);
    setFormOpen(true);
  };
  const openEdit = (advocate: Advocate) => {
    setEditing(advocate);
    setFormOpen(true);
  };

  const handleRetire = (advocate: Advocate) => {
    setRetiring(null);
    retireAdvocate.mutate(advocate.id, {
      onSuccess: () => {
        if (show === "active" && selectedId === advocate.id) onSelectedIdChange(undefined);
        toast("success", copy.retire.successToast(advocate.name));
      },
      onError: (err) =>
        toast("error", err instanceof ApiError && err.detail ? err.detail : copy.retire.failed),
    });
  };

  const columns: Column<Advocate>[] = [
    {
      key: "name",
      label: copy.table.name,
      width: "260px",
      render: (_, row) => (
        <span className="advocate-name-cell" data-testid={`advocate-row-${row.id}`}>
          <span className="advocate-name-cell__name">{row.name}</span>
          {row.retired && <Chip variant="neutral">{copy.table.retired}</Chip>}
        </span>
      ),
    },
    {
      key: "constituent",
      label: copy.table.constituent,
      render: (value) => <span className="entity-muted-cell">{value as string}</span>,
    },
    {
      key: "id",
      label: copy.table.panels,
      width: "220px",
      render: (_, row) => {
        const panels = panelsOf(row);
        return panels.length === 0 ? (
          <span className="entity-muted-cell">{copy.table.noPanels}</span>
        ) : (
          <span className="chip-row">
            {panels.map((title) => (
              <Chip key={title} variant="neutral">
                {title}
              </Chip>
            ))}
          </span>
        );
      },
    },
    {
      key: "hit_rate",
      label: copy.table.hitRate,
      width: "110px",
      render: (_, row) => (
        <span
          className="entity-muted-cell"
          data-testid={`advocate-hit-rate-cell-${row.id}`}
          title={copy.hitRate.explanation}
        >
          {hitRatePercent(row.hit_rate)}
          {row.hit_rate.judged > 0 && ` · ${row.hit_rate.judged}`}
        </span>
      ),
    },
    {
      key: "version",
      label: copy.table.version,
      width: "64px",
      render: (value) => <VersionPill>{`v${value as number}`}</VersionPill>,
    },
  ];

  const selected = rows.find((a) => a.id === selectedId);

  return (
    <div className="stack" data-testid="advocates-page">
      <PageHeader
        eyebrow={copy.page.eyebrow}
        title={copy.page.title}
        idChip="/advocates"
        subtitle={copy.page.subtitle}
        actions={
          <Button variant="primary" onClick={openCreate} data-testid="advocate-add-button">
            <Icon name="plus" size={13} /> {copy.page.addButton}
          </Button>
        }
      />

      {error ? (
        <ErrorBanner error={error} onRetry={() => refetch()} message={copy.page.loadError} />
      ) : (
        <>
          <FilterBar
            onSearchChange={setSearch}
            searchPlaceholder={copy.page.searchPlaceholder}
            showingCount={rows.length}
            totalCount={allRows.length}
            data-testid="advocates-filter-bar"
          >
            <SegmentedControl
              value={show}
              onChange={(value) => setShow(value as Show)}
              options={[
                { value: "active", label: copy.page.showActive },
                { value: "all", label: copy.page.showAll },
              ]}
              aria-label={copy.page.showLabel}
              data-testid="advocates-show-control"
            />
          </FilterBar>
          <SchemaPageLayout
            data={rows}
            selectedId={selectedId}
            renderInspectorContent={(advocate) => (
              <AdvocateInspector
                key={advocate.id}
                advocate={advocate}
                panels={panelsOf(advocate)}
                onEdit={() => openEdit(advocate)}
                onRetire={() => setRetiring(advocate)}
                onClose={() => onSelectedIdChange(undefined)}
              />
            )}
          >
            <Panel noPadding>
              <div data-testid="advocates-table" aria-busy={isLoading}>
                {isLoading ? (
                  <div className="skeleton entity-page__skeleton" />
                ) : (
                  <Table
                    columns={columns}
                    data={rows}
                    rowKey="id"
                    selectedRows={selected ? [selected.id] : []}
                    onRowClick={(row) =>
                      onSelectedIdChange(row.id === selectedId ? undefined : row.id)
                    }
                    emptyState={
                      allRows.length === 0 ? (
                        <EmptyState
                          title={copy.empty.title}
                          description={copy.empty.description}
                          action={{ label: copy.empty.action, onClick: openCreate }}
                          variant="compact"
                        />
                      ) : (
                        <EmptyState
                          title={copy.filteredEmpty.title}
                          description={copy.filteredEmpty.description}
                          variant="compact"
                        />
                      )
                    }
                  />
                )}
              </div>
            </Panel>
          </SchemaPageLayout>
        </>
      )}

      <AdvocateFormModal
        isOpen={formOpen}
        onClose={() => setFormOpen(false)}
        advocate={editing}
        onSaved={(advocate, changed) => {
          setFormOpen(false);
          if (!editing) {
            onSelectedIdChange(advocate.id);
            toast("success", copy.form.createdToast(advocate.name));
          } else {
            toast(
              "success",
              changed
                ? copy.form.savedToast(advocate.name, advocate.version)
                : copy.form.unchangedToast,
            );
          }
        }}
      />
      <RetireAdvocateDialog
        advocate={retiring}
        onClose={() => setRetiring(null)}
        onConfirm={handleRetire}
      />
    </div>
  );
}
