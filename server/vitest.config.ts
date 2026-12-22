// The server's tests, by what they need (the spec's section 11). `plain` needs only Node, so the root's `npm test` runs it; `database`
// also needs Postgres 17 or newer, or Docker, and is run by `npm run test:server`.
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    projects: [
      { test: { name: "plain", include: ["test/plain/**/*.test.ts"] } },
      { test: { name: "database", include: ["test/database/**/*.test.ts"], globalSetup: "test/one-postgres.ts", testTimeout: 30_000, hookTimeout: 30_000 } },
    ],
  },
});
