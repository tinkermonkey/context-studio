import path from "path";
import { defineConfig } from "vitest/config";
import { appVersionDefine } from "./appVersion.define";

export default defineConfig({
  define: appVersionDefine,
  test: {
    environment: "jsdom",
    setupFiles: "./vitest.setup.ts",
    globals: true,
    coverage: {
      provider: "istanbul",
    },
    exclude: ["node_modules", "dist", "e2e/**"],
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "src"),
    },
  },
});
