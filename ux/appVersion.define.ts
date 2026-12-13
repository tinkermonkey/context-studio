import { readFileSync } from "node:fs";
import path from "node:path";

/**
 * The app's version is package.json's, defined at build time as
 * `__APP_VERSION__` (typed in src/vite-env.d.ts), so the header and the
 * telemetry resource cannot drift from it (#2127). Shared by the Vite and
 * Vitest configs.
 */
const { version } = JSON.parse(readFileSync(path.resolve(__dirname, "package.json"), "utf-8")) as {
  version: string;
};

export const appVersionDefine = { __APP_VERSION__: JSON.stringify(version) };
