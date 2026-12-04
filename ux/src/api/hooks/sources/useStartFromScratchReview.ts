import { useMutation, useQueryClient } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/api/config";
import { sourcesService } from "@/api/services/sources";

/**
 * Start a from-scratch review of a source: no pipeline proposes anything, the
 * reviewer adds every element from its text. The server resumes the open one
 * of the same source and dataset instead of starting another.
 */
export function useStartFromScratchReview() {
  const queryClient = useQueryClient();
  return useMutation({
    meta: { skipGlobalErrorToast: true },
    mutationFn: ({ sourceId, dataset }: { sourceId: string; dataset: string }) =>
      sourcesService.startFromScratchReview(sourceId, { dataset }),
    // A new proposal shows in the review queue.
    onSuccess: () => queryClient.invalidateQueries({ queryKey: QUERY_KEYS.changeProposalsRoot }),
  });
}
