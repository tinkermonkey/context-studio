import { Navigate } from "@tanstack/react-router";
import { useChangeProposals } from "@/api/hooks/proposals";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ProposalLink } from "./ProposalLink";
import { shortProposalId } from "./ProposalShortId";
import "./proposals.css";

const FULL_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** Whether the route's id is a whole proposal id, not the start of one. */
export function isFullProposalId(id: string): boolean {
  return FULL_ID.test(id);
}

interface ProposalIdResolverProps {
  /** The start of a proposal id, as the route had it (usually the 8-character short id). */
  idStart: string;
  /** The page's search params, kept when it redirects to the one proposal. */
  search: { selected?: string; diff?: string };
}

/**
 * /app/proposals/<short id>: looks the id up through the list's `q` and opens
 * the proposal when exactly one id starts with it. With several, lists them;
 * with none, says so.
 */
export function ProposalIdResolver({ idStart, search }: ProposalIdResolverProps) {
  const start = idStart.toLowerCase();
  const { data, isLoading, error, refetch } = useChangeProposals({
    q: start,
    fields: "summary",
    limit: 50,
  });

  if (error) {
    return (
      <ErrorBanner error={error} onRetry={() => refetch()} message="Failed to look up proposal" />
    );
  }
  if (isLoading || !data) {
    return (
      <div className="stack-lg" data-testid="proposal-page">
        <div className="skeleton entity-page__skeleton" aria-busy="true" />
      </div>
    );
  }

  // q also matches words, so keep only the proposals whose id starts with the text.
  const matches = data.items.filter((p) => p.id.toLowerCase().startsWith(start));

  if (matches.length === 1) {
    return (
      <Navigate
        to="/app/proposals/$proposalId"
        params={{ proposalId: matches[0].id }}
        search={{
          ...(search.selected ? { selected: search.selected } : {}),
          ...(search.diff ? { diff: search.diff } : {}),
        }}
        replace
      />
    );
  }

  if (matches.length === 0) {
    return (
      <EmptyState
        title="Proposal not found"
        description={`No proposal has an id starting with ${idStart}.`}
      />
    );
  }

  return (
    <div className="stack-lg" data-testid="proposal-id-ambiguous">
      <EmptyState
        title={`${matches.length} proposals start with ${idStart}`}
        description="Open the one you mean, or use more of its id."
      />
      <ul className="proposal-id-matches">
        {matches.map((p) => (
          <li key={p.id}>
            <ProposalLink proposalId={p.id} data-testid={`proposal-id-match-${p.id}`}>
              <span className="proposal-id-matches__id">{shortProposalId(p.id)}</span> {p.title}
            </ProposalLink>
          </li>
        ))}
      </ul>
    </div>
  );
}
