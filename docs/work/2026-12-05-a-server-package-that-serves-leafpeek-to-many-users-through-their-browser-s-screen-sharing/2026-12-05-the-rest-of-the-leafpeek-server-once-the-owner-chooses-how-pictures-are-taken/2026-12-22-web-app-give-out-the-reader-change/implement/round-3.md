# Round 3: the tests on Windows, and the merge of steps 1 to 3

Steps 4 to 6 of the plan, the reader's files, are still not begun. This round changed tests alone; the app's own code is as in round 2, with `main` (ca14bc0e) merged in.

## What was done

The owner allowed Node 24.24.0 and TypeScript 7.1.2 on their Windows PC on 23 December, so the app's tests ran there for the first time. The app started and answered. What failed had its cause in the tests:

- **36c00a32, fac18804, f4d63d64, 0d02fe38:** addresses that Windows refuses slowly are asked at once; a script is named by a file address; a test's Postgres is stopped with `pg_ctl`; programs end with their test over a
  connection of their own; tests about SIGTERM are skipped on Windows, which has no such signal.
- **55f95447:** a wait for the end of a connection failed when Windows reset it, as it does for a program ended by force. In `end-with-test.test.ts` and `look.test.ts`.

## Tests

| Where | What | Result |
|---|---|---|
| Mac, 55f95447 | `npm test` | 221 passed |
| Mac, 55f95447 | `npm run test:full` | 1, 355 and 35 passed (build, database, browser) |
| Mac, 0d02fe38 | the root's `npm test` | 591 and 6 passed |
| Mac, 0d02fe38 | Python, and its timing tests | 12,201 and 141 passed |
| Windows, 55f95447 | `npm test` | 221 passed |
| Windows, 55f95447 | the project `database` | 350 passed, 5 skipped, each about SIGTERM |

Not run: the browser tests on Windows, since Playwright's Chromium is not there and nothing more may be downloaded; `npm run test:container`.

## Good to know

- A test run killed by force leaves the small settings folder of `startDev`.
- `next start` run directly by a test (`runNext`) is not tied to the test's process, so a killed run may leave it running.
