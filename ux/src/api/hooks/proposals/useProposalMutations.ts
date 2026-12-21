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
  type RuleFixesRequest,
  type SchemaChangeRequest,
  type ReviewWhyRequest,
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
    QUERY_KEYS.litmusRoot,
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
 * The seqs `count` added operations take: each the highest free seq below
 * `before` (so it applies ahead of that operation, as a rule fix must), else
 * the next after the proposal's last, in the order given.
 */
export function seqsFor(taken: number[], count: number, before?: number): number[] {
  const used = new Set(taken);
  const seqs: number[] = [];
  for (let index = 0; index < count; index++) {
    let seq: number | undefined;
    if (before !== undefined) {
      for (let candidate = before - 1; candidate >= 0; candidate--) {
        if (!used.has(candidate)) {
          seq = candidate;
          break;
        }
      }
    }
    seq ??= Math.max(0, ...used) + 1;
    used.add(seq);
    seqs.push(seq);
  }
  // In the order given: the first added applies first
  return before === undefined ? seqs : [...seqs].sort((a, b) => a - b);
}

/**
 * Change an open proposal: add operations (each takes a seq from `seqsFor`:
 * ahead of seq `before` when one is given, else after the proposal's last; a
 * seq they carry is kept: a suggested mapping-rule fix's, ahead of the change
 * it unblocks, #1865), or replace operations by their seq. The caller
 * shows a refusal (422 an invalid operation, 409 not open) next to its form,
 * so the global toast is skipped.
 */
export function useAmendChangeProposal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      operations = [],
      before,
      replace = [],
    }: {
      id: string;
      /** Each takes a seq from `seqsFor`, unless it carries one (a suggested fix's). */
      operations?: Array<Omit<ProposedOperationRequest, "seq"> & { seq?: number }>;
      before?: number;
      replace?: ProposedOperationRequest[];
    }) => {
      let add: ProposedOperationRequest[];
      const seqless = operations.filter((o) => o.seq == null);
      if (seqless.length > 0) {
        const proposal = await proposalsService.getProposal(id);
        const seqs = seqsFor(
          [...proposal.operations.map((o) => o.seq), ...operations.flatMap((o) => o.seq ?? [])],
          seqless.length,
          before,
        );
        let next = 0;
        add = operations.map((operation) => ({ ...operation, seq: operation.seq ?? seqs[next++] }));
      } else {
        add = operations as ProposedOperationRequest[];
      }
      return proposalsService.amendProposal(id, {
        ...(add.length > 0 && { add }),
        ...(replace.length > 0 && { replace }),
      });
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
 * Start (or add to) a proposal on the taxonomy that owns mapping rules blocking a change on
 * another (#1866). Refreshes the proposals, so the blocked change reads the proposal that must
 * land first.
 */
export function useProposeRuleFixes() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: RuleFixesRequest) => proposalsService.proposeRuleFixes(data),
    meta: { skipGlobalErrorToast: true },
    onSuccess: () => invalidateOntology(queryClient),
  });
}

/**
 * Apply operations. `data.edits` maps an operation id to the fields a reviewer corrected it to
 * (property updates and deletes, where an edited delete applies as an update; an individual
 * create's `title` and `class_ids`; an individual create's or update's `data_properties`, the
 * whole set, which replaces the proposed one (#2228); a relationship create's
 * `property_definition_id`, `source_id` and `target_id`). Each applied operation's `applied_fields` reports what was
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
      // A rejected delete no longer puts mapping rules at risk (#1868)
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.mappingsRoot });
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

/**
 * Propose a reviewer's why as a new proposal of litmus examples or a draft test
 * (#1995). The caller shows a refusal next to its form, so the global toast is skipped.
 */
export function useProposeReviewWhy() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: ReviewWhyRequest }) =>
      proposalsService.proposeReviewWhy(id, data),
    meta: { skipGlobalErrorToast: true },
    onSuccess: (proposal) => {
      queryClient.setQueryData(QUERY_KEYS.changeProposal(proposal.id), proposal);
      void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.changeProposalsRoot });
    },
  });
}

/**
 * Revert a proposal by proposing its reversal (#1667, #2078). It makes a proposal and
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
      // A reversal may delete what a mapping rule names (#1868)
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.mappingsRoot });
    },
    onError: (error, id) => {
      if (error instanceof ApiError && error.status === 409) {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.changeProposal(id) });
      }
    },
  });
}

/**
 * Flag that the schema needs to change for a decided operation (#2131). The
 * decision stands; its record now links the reviewer claim, listed on the
 * Claims page.
 */
export function useFlagSchemaChange() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      id,
      operationId,
      data,
    }: {
      id: string;
      operationId: string;
      data: SchemaChangeRequest;
    }) => proposalsService.flagSchemaChange(id, operationId, data),
    onSuccess: (_decision, { id }) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.changeProposalDecisions(id) });
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.claimsRoot });
    },
  });
}
