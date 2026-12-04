import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/api/config";
import { useAskAdvocates, usePanel, useProposalOpinions } from "@/api/hooks/advocates";
import { usePipelineRun } from "@/api/hooks/pipeline/usePipelineRuns";
import { hasRunStatus } from "@/api/hooks/pipeline/runStatus";

/**
 * A proposal's advocate review: the opinions given so far, the taxonomy's panel,
 * and a run that asks the panel. While the run is going the opinions are re-read,
 * so each advocate's answer shows as it arrives. Advice only: nothing here
 * reads or changes a decision.
 */
export function useAdvocateReview(proposalId: string, taxonomyId: string | undefined) {
  const queryClient = useQueryClient();
  const [runId, setRunId] = useState<string>();
  const run = usePipelineRun(runId ?? "");
  const asking =
    !!runId && !run.isError && (!run.data || hasRunStatus(run.data.status, "pending", "running"));
  const opinions = useProposalOpinions(proposalId, asking);
  const panel = usePanel(taxonomyId);
  const ask = useAskAdvocates(proposalId);

  // The run's last answers land between two polls: read them once more as it ends.
  const ended = !!run.data && !asking;
  useEffect(() => {
    if (ended) {
      void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.proposalOpinions(proposalId) });
    }
  }, [ended, runId, proposalId, queryClient]);

  const failure =
    ask.error?.message ??
    (runId && run.isError
      ? `The run could not be read: ${run.error?.message ?? "unknown error"}`
      : undefined) ??
    (run.data && hasRunStatus(run.data.status, "failed", "cancelled")
      ? (run.data.failure_reason ?? `The run ${run.data.status}.`)
      : undefined);

  return {
    opinions: opinions.data,
    panel: panel.data?.advocates,
    panelLoaded: !panel.isLoading,
    asking: asking || ask.isPending,
    run: run.data,
    failure,
    ask: () => {
      setRunId(undefined);
      ask.mutate(undefined, { onSuccess: (started) => setRunId(started.id) });
    },
  };
}

export type AdvocateReview = ReturnType<typeof useAdvocateReview>;
