import type { QueryClient } from "@tanstack/react-query";

/**
 * Refresh everything under an entity type's root key after one of its entities
 * was deleted, except that entity's own queries (`[root, id, ...]`). They can
 * only answer 404 now, and a drawer still showing the entity until the delete
 * settles would refetch them if they were invalidated.
 */
export function invalidateAfterDelete(
  queryClient: QueryClient,
  rootKey: readonly unknown[],
  deletedId: string,
) {
  queryClient.invalidateQueries({
    queryKey: rootKey,
    predicate: (query) => query.queryKey[rootKey.length] !== deletedId,
  });
}
