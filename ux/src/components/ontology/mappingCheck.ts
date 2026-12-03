/**
 * What Delete (or an attribute's Remove, #1949) says while it can't yet tell
 * whether mapping rules name the entity (#1870): the lookup is still loading,
 * or it failed. It waits rather than changing the entity directly, which could
 * orphan rules not yet seen.
 */
export function mappingCheckPending(
  what: string,
  error: Error | null | undefined,
  action: "Delete" | "Remove" = "Delete",
): string {
  const done = action === "Delete" ? "deleted" : "removed";
  return error
    ? `Couldn't check which mapping rules name this ${what} (${error.message}), so it can't be ${done} yet. Try again.`
    : `Still checking which mapping rules name this ${what}. Try ${action} again in a moment.`;
}
