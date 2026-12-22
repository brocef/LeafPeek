// The server's tests, by what they need (the spec's section 11). `plain` needs only Node, so the root's `npm test` runs it.
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    projects: [
      { test: { name: "plain", include: ["test/plain/**/*.test.ts"] } },
    ],
  },
});
