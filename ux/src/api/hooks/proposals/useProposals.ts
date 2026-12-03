import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/api/config";
import {
  proposalsService,
  type ChangeProposalCreateRequest,
  type ChangeProposalListParams,
} from "@/api/services/proposals";

/** `refetchInterval` (ms) polls, for counts that should notice proposals made over MCP. */
export function useChangeProposals(
  params?: ChangeProposalListParams,
  options?: { refetchInterval?: number; enabled?: boolean },
) {
  return useQuery({
    queryKey: QUERY_KEYS.changeProposals(params),
    queryFn: () => proposalsService.listProposals(params),
    enabled: options?.enabled ?? true,
    refetchInterval: options?.refetchInterval,
  });
}

/** Every proposal matching `params`, all pages (e.g. the benchmark's gold checks). */
export function useAllChangeProposals(params: Omit<ChangeProposalListParams, "limit" | "offset">) {
  return useQuery({
    queryKey: QUERY_KEYS.changeProposals({ ...params, all: true }),
    queryFn: () => proposalsService.listAllProposals(params),
  });
}

/**
 * The proposal's standing decisions (its gold), with who decided each and
 * when. `enabled` is false for a reverted proposal (a revert supersedes what
 * it applied) and while nothing is decided.
 */
export function useProposalDecisions(taxonomyId: string, proposalId: string, enabled: boolean) {
  return useQuery({
    queryKey: QUERY_KEYS.changeProposalDecisions(proposalId),
    queryFn: () => proposalsService.listProposalGold(taxonomyId, proposalId),
    enabled: !!taxonomyId && !!proposalId && enabled,
    retry: false,
  });
}

/**
 * The later edits an in-place revert of the proposal would overwrite. Fetched
 * only while the revert dialog is open, and again each time: the answer is
 * whatever was edited up to now.
 */
export function useRevertPreview(proposalId: string, enabled: boolean) {
  return useQuery({
    queryKey: QUERY_KEYS.changeProposalRevertPreview(proposalId),
    queryFn: () => proposalsService.getRevertPreview(proposalId),
    enabled: !!proposalId && enabled,
    gcTime: 0,
    retry: false,
  });
}

export function useChangeProposal(id: string) {
  return useQuery({
    queryKey: QUERY_KEYS.changeProposal(id),
    queryFn: () => proposalsService.getProposal(id),
    enabled: !!id,
  });
}

/**
 * A proposal as it would be stored, nothing stored (a dry run): what blocks
 * each operation, the mapping rules it would break and their suggested fixes
 * (#1870). Kept while a changed request is read again, so the view doesn't
 * blank between them.
 */
export function usePreviewChangeProposal(request: ChangeProposalCreateRequest | null) {
  return useQuery({
    queryKey: QUERY_KEYS.changeProposalPreview(request ?? {}),
    queryFn: () => proposalsService.previewProposal(request as ChangeProposalCreateRequest),
    enabled: !!request,
    placeholderData: keepPreviousData,
    retry: false,
  });
}
