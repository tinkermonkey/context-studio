import type { Plugin } from "vite";

/** The file at the top of the build that says which API origin the build calls (#2220). */
export const API_ORIGIN_MARKER = "api-origin.json";

/** What src/api/client/axios.ts calls when VITE_API_BASE_URL is not set at all. Keep the two equal. */
export const DEFAULT_API_BASE_URL = "http://localhost:8100";

/**
 * Records the API base URL the build bakes into the API client, as
 * `{"apiBaseUrl": "..."}`. An empty value (`npm run build:desktop`) means the
 * page's own origin. The desktop entry reads it at start and warns about a
 * build made for another origin, which would fail every page with a Network Error.
 */
export function apiOriginMarker(configuredBaseUrl: string | undefined): Plugin {
  return {
    name: "api-origin-marker",
    apply: "build",
    generateBundle() {
      this.emitFile({
        type: "asset",
        fileName: API_ORIGIN_MARKER,
        source: `${JSON.stringify({ apiBaseUrl: configuredBaseUrl ?? DEFAULT_API_BASE_URL })}\n`,
      });
    },
  };
}
