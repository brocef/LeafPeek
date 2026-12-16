import { defineConfig } from "vitest/config";

// Component tests run in jsdom, a browser-like environment; a test file marked `// @vitest-environment node` runs in Node's
// own, with no window and no document.
export default defineConfig({
  test: {
    environment: "jsdom",
    include: ["test/**/*.test.{ts,tsx}"],
    setupFiles: ["test/setup.ts"],
  },
});
