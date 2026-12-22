// The app's tests, by what they need (docs/development.md). `plain` needs only Node, and `npm test` runs it; `database` also needs
// Postgres 17 or newer, or Docker, and `browser` needs openssl and Playwright's own Chromium too. `npm run test:full` runs both, one
// after the other: a browser beside eight other programs would be slow.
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
