import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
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
      // design-mode/ is gitignored — alias to false so Vite doesn't fail
      [path.resolve(__dirname, "./src/lib/design-mode/mock-data")]: path.resolve(
        __dirname,
        "./src/test/__mocks__/empty-module.ts"
      ),
    },
  },
});
