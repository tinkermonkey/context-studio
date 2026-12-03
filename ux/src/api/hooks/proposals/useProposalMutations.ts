import { useMutation, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { ApiError, isTimeout } from "@/api/client/interceptors";
import { QUERY_KEYS } from "@/api/config";
import {
  proposalsService,
  type AddIndividualRequest,
  type ChangeProposalApplyRequest,
  type ChangeProposalCreateRequest,
  type ChangeProposalRejectRequest,
  type ChangeProposalReopenRequest,
  type ProposedOperationRequest,
  type SplitIndividualRequest,
} from "@/api/services/proposals";

/** Create (auto-apply), apply and revert change the ontology: refresh all a proposal can touch. */
export function invalidateOntology(queryClient: QueryClient) {
  for (const queryKey of [
    QUERY_KEYS.changeProposalsRoot,
    QUERY_KEYS.taxonomies,
    QUERY_KEYS.schemesRoot,
    QUERY_KEYS.classesRoot,
    QUERY_KEYS.individualsRoot,
    QUERY_KEYS.relationshipsRoot,
    QUERY_KEYS.datasetsRoot,
    QUERY_KEYS.properties,
    QUERY_KEYS.predicates,
    QUERY_KEYS.mappingsRoot,
    QUERY_KEYS.graph,
    QUERY_KEYS.changesRoot,
  ]) {
    queryClient.invalidateQueries({ queryKey });
  }
}

/**
 * Start a proposal. `silent`: the caller shows a refusal next to its form, so
 * the global error toast is skipped.
 */
export function useCreateChangeProposal({ silent = false }: { silent?: boolean } = {}) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: ChangeProposalCreateRequest) => proposalsService.createProposal(data),
    meta: silent ? { skipGlobalErrorToast: true } : undefined,
    // The taxonomy's approval policy may apply operations as soon as they are proposed.
    onSuccess: () => invalidateOntology(queryClient),
  });
}

/**
 * Add operations to an open proposal: one that carries a seq takes it (a
 * suggested mapping-rule fix, ahead of the change it unblocks, #1865); the
 * others take the next seqs after the proposal's last, in the order given. The
 * caller shows a refusal (422 an invalid operation, 409 not open) next to its
 * form, so the global toast is skipped.
 */
export function useAmendChangeProposal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      operations,
    }: {
      id: string;
      /** Each takes the seq given (e.g. a suggested fix's, ahead of its change), else the next. */
      operations: Array<Omit<ProposedOperationRequest, "seq"> & { seq?: number }>;
    }) => {
      if (operations.every((o) => o.seq != null)) {
        return proposalsService.amendProposal(id, {
          add: operations as ProposedOperationRequest[],
        });
      }
      const proposal = await proposalsService.getProposal(id);
      // Next seqs come after the proposal's last and after any seq given here
      let next =
        Math.max(
          0,
          ...proposal.operations.map((o) => o.seq),
          ...operations.map((o) => o.seq ?? 0),
        ) + 1;
      const add = operations.map((operation) => ({
        ...operation,
        seq: operation.seq ?? next++,
      }));
      return proposalsService.amendProposal(id, { add });
    },
    meta: { skipGlobalErrorToast: true },
    onSuccess: (proposal) => {
      queryClient.setQueryData(QUERY_KEYS.changeProposal(proposal.id), proposal);
      // The taxonomy's approval policy may apply what was added.
      invalidateOntology(queryClient);
    },
  });
}

/**
 * Apply operations. `data.edits` maps an operation id to the fields a reviewer corrected it to
 * (property updates and deletes, where an edited delete applies as an update; an individual
 * create's `title` and `class_ids`; a relationship create's `property_definition_id`, `source_id`
 * and `target_id`). Each applied operation's `applied_fields` reports what was
 * applied. `data.review_ms` records the time the reviewer spent on each operation.
 */
export function useApplyChangeProposal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: ChangeProposalApplyRequest }) =>
      proposalsService.applyProposal(id, data),
    // The proposal page says what an apply did, failures and timeouts included.
    meta: { skipGlobalErrorToast: true },
    onSuccess: (proposal) => {
      // The response is the proposal afterwards: show it now, before the refetch lands.
      queryClient.setQueryData(QUERY_KEYS.changeProposal(proposal.id), proposal);
      invalidateOntology(queryClient);
    },
    // A timed-out apply may still be running, or have finished, on the server: show where it got.
    onError: (error) => {
      if (isTimeout(error)) invalidateOntology(queryClient);
    },
  });
}

/**
 * Reopen decided operations to decide them again. An applied one's entity is
 * undone (and the applied relationships that use it reopen with it), so the
 * ontology is refreshed too.
 */
export function useReopenProposalOperations() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: ChangeProposalReopenRequest }) =>
      proposalsService.reopenOperations(id, data),
    onSuccess: (proposal) => {
      queryClient.setQueryData(QUERY_KEYS.changeProposal(proposal.id), proposal);
      invalidateOntology(queryClient);
    },
  });
}

/** Reject operations; `data.reason_code`, `note` and `review_ms` are kept with each decision. */
export function useRejectChangeProposal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: ChangeProposalRejectRequest }) =>
      proposalsService.rejectProposal(id, data),
    onSuccess: (proposal) => {
      queryClient.setQueryData(QUERY_KEYS.changeProposal(proposal.id), proposal);
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.changeProposalsRoot });
    },
  });
}

/**
 * Add an individual the extraction missed (selected in the source) to a
 * proposal; it is applied in the same call. The caller shows a refusal
 * (422, 409) next to its form, so the global toast is skipped.
 */
export function useAddProposalIndividual() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: AddIndividualRequest }) =>
      proposalsService.addIndividual(id, data),
    meta: { skipGlobalErrorToast: true },
    onSuccess: (proposal) => {
      queryClient.setQueryData(QUERY_KEYS.changeProposal(proposal.id), proposal);
      invalidateOntology(queryClient);
    },
    // A timed-out addition may still be running, or have finished, on the server: show where it got.
    onError: (error) => {
      if (isTimeout(error)) invalidateOntology(queryClient);
    },
  });
}

/**
 * Split an element that names several things into one per part; the parts are
 * applied in the same call. The caller shows a refusal (422, 409) next to its
 * form, so the global toast is skipped.
 */
export function useSplitProposalIndividual() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: SplitIndividualRequest }) =>
      proposalsService.splitIndividual(id, data),
    meta: { skipGlobalErrorToast: true },
    onSuccess: (proposal) => {
      queryClient.setQueryData(QUERY_KEYS.changeProposal(proposal.id), proposal);
      invalidateOntology(queryClient);
    },
    onError: (error) => {
      if (isTimeout(error)) invalidateOntology(queryClient);
    },
  });
}

export function useRevertChangeProposal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => proposalsService.revertProposal(id),
    // The page explains a refused (409) revert itself.
    meta: { skipGlobalErrorToast: true },
    onSuccess: (result) => {
      queryClient.setQueryData(QUERY_KEYS.changeProposal(result.proposal.id), result.proposal);
      invalidateOntology(queryClient);
    },
  });
}

/**
 * Propose the reversal of a landed proposal (#1667). It makes a proposal and
 * links it to the original, so the proposals refresh; the ontology changes only
 * when the reversal is applied. The page explains a refused (409) one itself;
 * a refusal means the proposal changed elsewhere (a reversal opened, say), so it
 * is fetched again and the page shows why.
 */
export function useProposeReversal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => proposalsService.proposeReversal(id),
    meta: { skipGlobalErrorToast: true },
    onSuccess: (reversal) => {
      queryClient.setQueryData(QUERY_KEYS.changeProposal(reversal.id), reversal);
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.changeProposalsRoot });
    },
    onError: (error, id) => {
      if (error instanceof ApiError && error.status === 409) {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.changeProposal(id) });
      }
    },
  });
}

/** Fetch a DR reflection-plan proposal's decisions file, to download it. */
export function useExportProposalDecisions() {
  return useMutation({
    mutationFn: (id: string) => proposalsService.getDecisions(id),
  });
}
