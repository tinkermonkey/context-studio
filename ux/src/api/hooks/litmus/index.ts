import { useMutation, useQueries, useQueryClient } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/api/config";
import { loadedData, uniqueIds } from "@/api/hooks/ontology/idChunks";
import { litmusService, type LitmusTestSummary } from "@/api/services/litmus";

/** A litmus test and the entity (of those asked about) it sits on. */
export interface LitmusTestOn {
  test: LitmusTestSummary;
  entityId: string;
}

/**
 * The litmus tests on each of these entities (a class; an individual and its
 * classes), a test listed once under the first entity it sits on. `data` is
 * undefined until every list has loaded.
 */
export function useLitmusTests(entityIds: Array<string | null | undefined>) {
  const ids = [...new Set(entityIds.filter((id): id is string => !!id))];
  return useQueries({
    queries: ids.map((id) => ({
      queryKey: QUERY_KEYS.litmusTestsOn(id),
      queryFn: () => litmusService.listTestsOn(id),
    })),
    combine: (results) => {
      if (results.some((r) => r.data === undefined)) {
        return { data: undefined, isError: results.some((r) => r.isError) };
      }
      const seen = new Set<string>();
      const data: LitmusTestOn[] = [];
      results.forEach((r, i) => {
        for (const test of r.data!) {
          if (seen.has(test.id)) continue;
          seen.add(test.id);
          data.push({ test, entityId: ids[i] });
        }
      });
      return { data, isError: false };
    },
  });
}

/** The litmus tests with these ids (those litmus operations name), as they load. */
export function useLitmusTestsByIds(ids: Array<string | null | undefined>) {
  return useQueries({
    queries: uniqueIds(ids).map((id) => ({
      queryKey: QUERY_KEYS.litmusTest(id),
      queryFn: () => litmusService.getTest(id),
    })),
    combine: loadedData,
  });
}

/** Measure a test against its examples; refreshes every litmus test list after. */
export function useMeasureLitmusTest() {
  const queryClient = useQueryClient();
  return useMutation({
    meta: { skipGlobalErrorToast: true },
    mutationFn: ({ testId, decisionModel }: { testId: string; decisionModel?: string }) =>
      litmusService.measureTest(testId, decisionModel),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: QUERY_KEYS.litmusRoot }),
  });
}
