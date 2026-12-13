import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/api/config";
import { demoDatasetService } from "@/api/services/demoDataset";

export function useDemoDatasets() {
  return useQuery({
    queryKey: QUERY_KEYS.demoDatasets,
    queryFn: () => demoDatasetService.list(),
  });
}

export function useLoadDemoDataset() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => demoDatasetService.load(name),
    onSuccess: () => {
      // A load writes taxonomies, advocates and the change events that record them:
      // refresh every view of them, the Dashboard's tiles and activity included
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.taxonomies });
      queryClient.invalidateQueries({ queryKey: ["schemes"] });
      queryClient.invalidateQueries({ queryKey: ["classes"] });
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.properties });
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.individualsRoot });
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.advocatesRoot });
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.changesRoot });
      queryClient.invalidateQueries({ queryKey: ["stats-trends"] });
    },
  });
}
