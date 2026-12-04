import { useQuery } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/api/config";
import { ontologyService } from "@/api/services/ontology";

/** The kinds of entity provenance is kept for, with a sources endpoint each. */
export type ProvenanceKind = "individual" | "relationship" | "class";

const SOURCES = {
  individual: {
    key: QUERY_KEYS.individualSources,
    list: (id: string) => ontologyService.listIndividualSources(id),
  },
  relationship: {
    key: QUERY_KEYS.relationshipSources,
    list: (id: string) => ontologyService.listRelationshipSources(id),
  },
  class: {
    key: QUERY_KEYS.classSources,
    list: (id: string) => ontologyService.listClassSources(id),
  },
} as const;

/**
 * The source passages behind an individual, relationship or class (its
 * provenance), one per passage of each applied operation. Proposal applies and
 * reverts refresh it, as it sits under the entity's query root.
 */
export function useEntitySources(kind: ProvenanceKind, id: string | undefined) {
  const { key, list } = SOURCES[kind];
  return useQuery({
    queryKey: key(id ?? ""),
    queryFn: () => list(id!),
    enabled: !!id,
  });
}
