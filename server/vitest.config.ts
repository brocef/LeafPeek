// The server's tests, by what they need (the spec's section 11). `plain` needs only Node, so the root's `npm test` runs it; `database`
// also needs Postgres 17 or newer, or Docker, and `browser` needs openssl and Playwright's own Chromium too. `npm run test:server` runs
// both, one after the other: a browser beside eight other programs would be slow.
import { defineConfig } from "vitest/config";

const withPostgres = { globalSetup: "test/one-postgres.ts", testTimeout: 30_000, hookTimeout: 30_000 };

export default defineConfig({
  test: {
    projects: [
      { test: { name: "plain", include: ["test/plain/**/*.test.ts"] } },
      { test: { name: "database", include: ["test/database/**/*.test.ts"], ...withPostgres } },
      { test: { name: "browser", include: ["test/browser/**/*.test.ts"], ...withPostgres } },
    ],
  },
});
