import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/api/config";
import {
  advocatesService,
  type AdvocateCreate,
  type AdvocateUpdate,
} from "@/api/services/advocates";

/** The workspace's advocates by name; retired ones too when `includeRetired`. */
export function useAdvocates(includeRetired = false) {
  return useQuery({
    queryKey: QUERY_KEYS.advocates(includeRetired),
    queryFn: () => advocatesService.listAdvocates(includeRetired),
  });
}

/** The advocates on a taxonomy's panel; skipped without a taxonomy. */
export function usePanel(taxonomyId: string | undefined) {
  return useQuery({
    queryKey: QUERY_KEYS.panel(taxonomyId ?? ""),
    queryFn: () => advocatesService.getPanel(taxonomyId!),
    enabled: !!taxonomyId,
  });
}

function useInvalidateAdvocates() {
  const queryClient = useQueryClient();
  // Panels and lists both live under the advocates root.
  return () => queryClient.invalidateQueries({ queryKey: QUERY_KEYS.advocatesRoot });
}

export function useCreateAdvocate() {
  const invalidate = useInvalidateAdvocates();
  return useMutation({
    meta: { skipGlobalErrorToast: true },
    mutationFn: (data: AdvocateCreate) => advocatesService.createAdvocate(data),
    onSuccess: invalidate,
  });
}

export function useUpdateAdvocate() {
  const invalidate = useInvalidateAdvocates();
  return useMutation({
    meta: { skipGlobalErrorToast: true },
    mutationFn: ({ id, data }: { id: string; data: AdvocateUpdate }) =>
      advocatesService.updateAdvocate(id, data),
    onSuccess: invalidate,
  });
}

/** Retire an advocate; it leaves every panel, so panels are refetched too. */
export function useRetireAdvocate() {
  const invalidate = useInvalidateAdvocates();
  return useMutation({
    meta: { skipGlobalErrorToast: true },
    mutationFn: (id: string) => advocatesService.retireAdvocate(id),
    onSuccess: invalidate,
  });
}

export function useSetPanel(taxonomyId: string) {
  const invalidate = useInvalidateAdvocates();
  return useMutation({
    meta: { skipGlobalErrorToast: true },
    mutationFn: (advocateIds: string[]) => advocatesService.setPanel(taxonomyId, advocateIds),
    onSuccess: invalidate,
  });
}

/**
 * The panels of these taxonomies, one query each (a workspace has few
 * taxonomies): for each advocate, the ids of the taxonomies that seat it.
 */
export function useSeatsByAdvocate(taxonomyIds: string[]) {
  return useQueries({
    queries: taxonomyIds.map((taxonomyId) => ({
      queryKey: QUERY_KEYS.panel(taxonomyId),
      queryFn: () => advocatesService.getPanel(taxonomyId),
    })),
    combine: (results) => {
      const seats = new Map<string, string[]>();
      for (const result of results) {
        if (!result.data) continue;
        for (const advocate of result.data.advocates) {
          seats.set(advocate.id, [...(seats.get(advocate.id) ?? []), result.data.taxonomy_id]);
        }
      }
      return { seats, isLoading: results.some((r) => r.isLoading) };
    },
  });
}
