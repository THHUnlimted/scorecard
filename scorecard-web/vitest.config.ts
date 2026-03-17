import { defineConfig, type Plugin } from "vitest/config";
import react from "@vitejs/plugin-react";
import path from "path";

/** Stub out the gitignored design-mode/mock-data module for tests */
function stubDesignMode(): Plugin {
  const stub = path.resolve(__dirname, "./src/test/__mocks__/empty-module.ts");
  return {
    name: "stub-design-mode",
    enforce: "pre",
    resolveId(source) {
      if (source.includes("design-mode/mock-data")) {
        return stub;
      }
    },
  };
}

export default defineConfig({
  plugins: [stubDesignMode(), react()],
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.tsx"],
    globals: true,
    env: {
      NEXT_PUBLIC_API_BASE_URL: "http://localhost:8000",
    },
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
});
