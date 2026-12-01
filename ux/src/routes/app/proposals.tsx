import { createFileRoute, useNavigate } from "@tanstack/react-router";
import {
  ProposalsListPage,
  type ProposalStatusFilter,
} from "@/components/proposals/ProposalsListPage";

interface ProposalsSearch {
  status?: ProposalStatusFilter;
  taxonomy?: string;
  q?: string;
}

const STATUSES: ProposalStatusFilter[] = [
  "open",
  "done",
  "unlanded",
  "reverted",
  "reversed",
  "all",
];

function ProposalsRoute() {
  const navigate = useNavigate();
  const { status, taxonomy, q } = Route.useSearch();
  return (
    <ProposalsListPage
      status={status ?? "open"}
      taxonomyId={taxonomy}
      query={q}
      onFiltersChange={(filters) =>
        navigate({
          to: "/app/proposals",
          search: {
            status: filters.status === "open" ? undefined : filters.status,
            taxonomy: filters.taxonomyId,
            q: filters.query,
          },
          replace: true,
        })
      }
    />
  );
}

export const Route = createFileRoute("/app/proposals")({
  component: ProposalsRoute,
  validateSearch: (search: Record<string, unknown>): ProposalsSearch => ({
    status: STATUSES.includes(search.status as ProposalStatusFilter)
      ? (search.status as ProposalStatusFilter)
      : undefined,
    taxonomy: typeof search.taxonomy === "string" ? search.taxonomy : undefined,
    q: typeof search.q === "string" && search.q.trim() ? search.q.trim() : undefined,
  }),
});
