import type { UserConfig, UserConfigFnObject } from "vite";
import { describe, expect, it, vi } from "vitest";

// Loading the real Vite and its plugins under jsdom trips esbuild's TextEncoder
// check, and only the config object matters here.
vi.mock("vite", () => ({
  defineConfig: (config: unknown) => config,
  loadEnv: () => ({}),
}));
vi.mock("@tailwindcss/vite", () => ({ default: () => "tailwind" }));
vi.mock("@tanstack/router-plugin/vite", () => ({ tanstackRouter: () => "router" }));
vi.mock("@vitejs/plugin-react", () => ({ default: () => "react" }));

import { API_ORIGIN_MARKER, DEFAULT_API_BASE_URL, apiOriginMarker } from "./apiOriginMarker";
import viteConfig from "./vite.config";

const LAN_HOSTS = [true, "0.0.0.0", "::", "::0"];

function resolveConfig(mode: string): UserConfig {
  return (viteConfig as unknown as UserConfigFnObject)({
    command: "serve",
    mode,
    isSsrBuild: false,
    isPreview: false,
  });
}

describe("vite.config", () => {
  it.each(["development", "e2e", "production"])(
    "does not open the dev server or preview to the network (mode %s)",
    (mode) => {
      const config = resolveConfig(mode);

      for (const host of LAN_HOSTS) {
        expect(config.server?.host).not.toBe(host);
        expect(config.preview?.host).not.toBe(host);
      }
      // Unset means Vite's default, localhost; `vite preview` inherits server.host.
      expect(config.server?.host).toBeUndefined();
      expect(config.preview?.host).toBeUndefined();
    },
  );

  it("still proxies /api to the back end", () => {
    const proxy = resolveConfig("development").server?.proxy as Record<string, { target: string }>;

    expect(proxy["/api"].target).toBe("http://127.0.0.1:8000");
  });

  it("records the API origin a build calls in the build folder (#2220)", () => {
    const plugins = resolveConfig("production").plugins as { name?: string }[];

    expect(plugins.some((plugin) => plugin?.name === "api-origin-marker")).toBe(true);
  });
});

describe("apiOriginMarker", () => {
  // generateBundle is called with a rollup plugin context; only emitFile matters here
  function emitted(configuredBaseUrl: string | undefined) {
    const emitFile = vi.fn();
    const plugin = apiOriginMarker(configuredBaseUrl) as unknown as {
      generateBundle: (this: { emitFile: typeof emitFile }) => void;
    };
    plugin.generateBundle.call({ emitFile });
    const [file] = emitFile.mock.calls[0] as [{ fileName: string; source: string }];
    return { fileName: file.fileName, content: JSON.parse(file.source) };
  }

  it.each([
    ["http://localhost:8100", "http://localhost:8100"],
    ["", ""],
    [undefined, DEFAULT_API_BASE_URL],
  ])("writes the base URL %j as %j", (configured, recorded) => {
    const { fileName, content } = emitted(configured);

    expect(fileName).toBe(API_ORIGIN_MARKER);
    expect(content).toEqual({ apiBaseUrl: recorded });
  });
});
