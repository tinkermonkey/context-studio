import path from "path";
import { defineConfig } from "vitest/config";
import { appVersionDefine } from "./appVersion.define";

export default defineConfig({
  define: appVersionDefine,
  test: {
    environment: "jsdom",
    setupFiles: "./vitest.msw.setup.ts",
    globals: true,
    include: ["src/api/services/__tests__/**/*.test.ts"],
    coverage: {
      provider: "istanbul",
    },
    exclude: ["node_modules", "dist", "e2e/**"],
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "src"),
      "@/vitest.msw.setup": path.resolve(__dirname, "vitest.msw.setup.ts"),
    },
  },
});
