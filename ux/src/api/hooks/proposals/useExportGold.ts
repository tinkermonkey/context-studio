import { useMutation } from "@tanstack/react-query";
import { ApiError } from "@/api/client/interceptors";
import { proposalsService } from "@/api/services/proposals";
import { useToasts } from "@/components/ui/Toast";
import { downloadText } from "@/lib/download";

export const EXPORT_GOLD_FAILED = "Gold export failed";

/**
 * Export a taxonomy's gold (the standing decisions on its proposals) and
 * download it as `gold-<taxonomy id>.jsonl`. The hook shows its own titled
 * error toast, so the global one is skipped.
 */
export function useExportGold() {
  const { toast } = useToasts();
  return useMutation({
    mutationFn: (taxonomyId: string) =>
      proposalsService.exportGold(taxonomyId).then((jsonl) => ({ taxonomyId, jsonl })),
    onSuccess: ({ taxonomyId, jsonl }) =>
      downloadText(`gold-${taxonomyId}.jsonl`, jsonl, "application/x-ndjson"),
    onError: (err) =>
      toast("error", EXPORT_GOLD_FAILED, err instanceof ApiError ? err.detail : err.message),
    meta: { skipGlobalErrorToast: true },
  });
}
