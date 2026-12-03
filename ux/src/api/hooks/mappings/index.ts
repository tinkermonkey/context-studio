import { useQuery } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/api/config";
import { mappingsService } from "@/api/services/mappings";

/** The mappings from or to a taxonomy; skipped without one. */
export function useMappings(taxonomyId: string | undefined) {
  return useQuery({
    queryKey: QUERY_KEYS.mappings(taxonomyId),
    queryFn: () => mappingsService.listMappings(taxonomyId),
    enabled: !!taxonomyId,
  });
}

/** A mapping with its rules; skipped without an id (a "$ref" is not one yet). */
export function useMapping(id: string | undefined) {
  return useQuery({
    queryKey: QUERY_KEYS.mapping(id ?? ""),
    queryFn: () => mappingsService.getMapping(id!),
    enabled: !!id && !id.startsWith("$"),
  });
}

/** What is wrong with a mapping that proposals didn't catch. */
export function useMappingCheck(id: string | undefined) {
  return useQuery({
    queryKey: QUERY_KEYS.mappingCheck(id ?? ""),
    queryFn: () => mappingsService.checkMapping(id!),
    enabled: !!id,
  });
}

/** What each side of a mapping offers a rule editor; skipped until `enabled`. */
export function useMappingChoices(id: string | undefined, enabled = true) {
  return useQuery({
    queryKey: QUERY_KEYS.mappingChoices(id ?? ""),
    queryFn: () => mappingsService.getChoices(id!),
    enabled: enabled && !!id,
  });
}

/** The rules (and settings) of a mapping that open proposals' deletes would orphan. */
export function useMappingRulesAtRisk(id: string | undefined) {
  return useQuery({
    queryKey: QUERY_KEYS.mappingRulesAtRisk(id ?? ""),
    queryFn: () => mappingsService.getRulesAtRisk(id!),
    enabled: !!id,
  });
}

/** The mapping rules that name any of these entities; skipped when there are none. */
export function useMappingUses(entityIds: Array<string | null | undefined>) {
  const ids = [...new Set(entityIds.filter((id): id is string => !!id))].sort();
  return useQuery({
    queryKey: QUERY_KEYS.mappingUses(ids),
    queryFn: () => mappingsService.listUses(ids),
    enabled: ids.length > 0,
  });
}
