/**
 * What Delete says while it can't yet tell whether mapping rules name the
 * entity (#1870): the lookup is still loading, or it failed. Delete waits
 * rather than deleting directly, which could orphan rules not yet seen.
 */
export function mappingCheckPending(what: string, error: Error | null | undefined): string {
  return error
    ? `Couldn't check which mapping rules name this ${what} (${error.message}), so it can't be deleted yet. Try again.`
    : `Still checking which mapping rules name this ${what}. Try Delete again in a moment.`;
}
