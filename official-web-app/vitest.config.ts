// The app's tests, by what they need (docs/development.md). `plain` needs only Node, and `npm test` runs it; `database` also needs
// Postgres 17 or newer, or Docker, and `browser` needs openssl and Playwright's own Chromium too. `build` builds the app a second time.
// `npm run test:full` runs these three, one after the other: no other test may use a build that is being replaced, and a browser beside
// eight other programs would be slow. `container` needs only Docker, and builds the image; `npm run test:container` runs it, one file at a
// time, since the network's addresses are fixed.
import { defineConfig } from "vitest/config";

const withPostgres = { globalSetup: "test/one-postgres.ts", testTimeout: 30_000, hookTimeout: 30_000 };

export default defineConfig({
  test: {
    projects: [
      { test: { name: "plain", include: ["test/plain/**/*.test.ts"] } },
      { test: { name: "build", include: ["test/two-builds/**/*.test.ts"], testTimeout: 120_000 } },
      { test: { name: "database", include: ["test/database/**/*.test.ts"], ...withPostgres } },
      { test: { name: "browser", include: ["test/browser/**/*.test.ts"], ...withPostgres } },
      { test: { name: "container", include: ["test/container/**/*.test.ts"], testTimeout: 600_000, hookTimeout: 900_000 } },
    ],
  },
});
