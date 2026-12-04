import { useQuery } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/api/config";
import { proposalsService } from "@/api/services/proposals";

/** The review value of each extraction pipeline and version: the last `days` days, or all time (null). */
export function useReviewValue(days: number | null) {
  return useQuery({
    queryKey: QUERY_KEYS.reviewValue(days),
    queryFn: () => proposalsService.getReviewValue(days),
  });
}
