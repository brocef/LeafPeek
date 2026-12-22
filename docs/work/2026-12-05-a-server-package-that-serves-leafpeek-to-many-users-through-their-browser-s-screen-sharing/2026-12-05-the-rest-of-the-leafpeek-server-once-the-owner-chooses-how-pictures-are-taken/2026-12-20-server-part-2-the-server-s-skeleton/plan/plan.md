# Plan: server part 2, the server's skeleton

The spec beside this one decides what is built; its criteria are named here as C1 to C25. Every step begins with its tests, seen failing for the
reason given, and ends with `npm test -w @leafpeek/server` passing and a commit. The root's `npm test` passes after every step from step 1 on.

Tests wait on messages, events, a program's line or its end, never on a fixed pause. Time limits are only there to fail.

## Before building

The owner reviews the spec's "New packages for the owner's review". The work can be built before that, but it is not merged until the owner agrees.
The change to `package.json` and `package-lock.json` is a commit of its own in step 1, with every package, so that the review is one commit.

Trial scripts from the research are in `/private/tmp/claude-501/s/859389100882/scratchpad/server-part-2/trial/` while that folder lasts:
`shared/auth.ts` (the library's settings), `test/fake-discord.mjs`, `session.ts`, `pw.mjs`; and `../compose/` (Compose and Caddy). They are a help, not
code to copy as it is.

## Where to cut

It is too large for one careful review. Build it in **two rounds**, each merged on its own:

- **Round A, steps 1 to 7:** both programs on `localhost`. C1 to C20.
- **Round B, steps 8 and 9:** the image, Compose, the proxy. C21 to C24. It changes nothing in round A's code but `container/start.ts`.

If round A is still too large, cut it after step 4: sign-in works, and the session program comes next. The QA plan waits for round B.

## Files

| File | Step |
|---|---|
| root `package.json`, `package-lock.json`, `.gitignore`, `leafpeek/host/web/app/built-from.json`, `tests/test_web_library.py` | 1 |
| `web/next-check/` (removed) | 1 |
| `server/package.json`, `tsconfig.json`, `next.config.mjs`, `vitest.config.ts`, `playwright.config.ts`, `app/layout.tsx`, `app/sign-in/page.tsx` | 1 |
| `server/shared/settings.ts`, `server/shared/log.ts` | 2 |
| `server/shared/database.ts`, `server/database/migrate.ts`, `server/database/migrations/0001-accounts.sql`, `server/instrumentation.ts` | 3 |
| `server/shared/sign-in.ts`, `server/shared/origin.ts`, the routes and pages of the spec's section 5 | 4 |
| `server/session/main.ts`, `server/session/sockets.ts` | 5 |
| `server/app/Live.tsx`, `server/scripts/dev.ts` | 6 |
| `server/container/start.ts`, `server/Dockerfile`, `Dockerfile.dockerignore`, `compose.yaml`, `Caddyfile`, `.env.example` | 8 |
| `server/test/` | every step |

## Steps

### Round A

1. **The workspace, and Next.js building the library** (C1, C2).
   - Tests: `tests/test_web_library.py` with `WORKSPACES` ending in `server`, `IGNORED` naming `server/.next/x` and `server/next-env.d.ts`, and a new test that no
     tracked file outside `docs/work/` names `next-check`. Fails: the folder is there.
   - First commit: the packages of the spec's list, at the spec's versions.
   - Then `server/` with a layout that imports `@leafpeek/web/look.css` and `styles.css`, and a sign-in page made from the library's `LookProvider` and
     `Parts`. `next.config.mjs` keeps what `web/next-check/next.config.mjs` says about the workspace's root, and adds the headers, `poweredByHeader: false`
     and `images.unoptimized`.
   - `web/next-check/` goes. The root's `test` builds the server before it runs the workspaces' tests; `check:next` builds `@leafpeek/server`.
   - Run `npm run build:app`: `package.json` and the lock file are inputs of the local app's build. Only `built-from.json` should change. If a built file
     changes too, find out why before going on.

2. **Settings and the log** (C17 without the programs, part of C20).
   - Tests, with a table of settings and the sentence each gives: every rule of the spec's section 3, two problems at once, a `BETTER_AUTH_` variable, and that
     no value given is in the output. For the log: an error with a `detail`, a `cause` and a message holding a marker writes none of them.
   - Fails: there is no such module. Then `readSettings(environment)`, which takes the variables as an argument, and `log(what, facts)`, which takes only
     named facts from a fixed list.

3. **The database** (C18, part of C17 and C19).
   - `server/test/postgres.ts` starts one Postgres for the run, from `initdb` and `postgres` or in Docker, on a free port and in a temporary folder, with
     the log settings of the spec's section 7. Each test file gets a database of its own. With neither way it fails with the sentence that says what to install.
   - Tests: two migration steps at once; a failing second file; a database one behind and one ahead, for Next.js (`next start`); the checks that refuse a
     token, an address and a browser's name; the notice after a delete, a renewal and a mark, and none after a rollback; deleting an account's row.
   - Fails: there is nothing to run. Then the SQL file, `migrate.ts`, `database.ts` (the pool, with a handler for its errors, and `checkNumber()`), and
     `instrumentation.ts`, which ends the process itself (`process.exit(2)`), since an error thrown there leaves Next.js running.

4. **Signing in and out** (C3 without the WebSocket, C4 to C10, part of C19 and C20).
   - `server/test/discord.mjs` replaces `fetch` for `https://discord.com/` only, and is loaded with `NODE_OPTIONS=--import` by the tests. It can answer well,
     with an error, and with text that is not JSON.
   - `server/test/sign-in.test.ts` drives `next start` with plain requests: C4 to C10, and the search of every column for C5.
   - `server/test/sign-in.browser.ts` (Playwright, installed Chrome, `--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost`): the test takes the answer of
     `/sign-in/start` and shows a page with a link back to the callback. Playwright does not catch a redirect to `https://discord.com`, so without this
     the browser would really go there.
   - Fails: there are no routes. Then `shared/sign-in.ts`, the only file that names the library, made on first use and exporting `startSignIn`, `finishSignIn`,
     `currentSession` (with renewal only for `/session/renew`), `signOut` and `signOutEverywhere`. Then the routes and pages.
   - **The riskiest step.** Its tests are written whole before its code. Read the spec's section 4 line by line against the code at the end.

5. **The session program** (C11 to C16, the rest of C17 to C20).
   - Tests run `node server/session/main.ts` as a program, with `ws` as the client so that any `Origin` can be sent. C13 and C14 use `sockets.ts` in the test's own
     process, which takes the clock and the session check as arguments; the rest use the real program.
   - C15: the test ends the program's listening connection with `pg_terminate_backend`; for the second half it stops its Postgres and starts it again.
   - Fails: nothing listens. Then `main.ts` (settings, number, listening, then the port, in that order) and `sockets.ts` (the four checks, the look after
     the upgrade, the timer for the earliest expiry, the close codes).

6. **The page's own WebSocket, and development** (the rest of C3).
   - Test: the second tab goes to `/sign-in` without a reload. A page whose session was ended while the session program was stopped goes there once the program
     is back.
   - Fails: the second tab stays. Then `app/Live.tsx` and `scripts/dev.ts`.

7. **An attacker's reading.** By hand, before round A is reviewed, with what was tried written in the implement round: every route with every method; each
   header the server reads, forged; cookies doubled, cut and swapped between two accounts; two sign-ins at once in one browser; a sign-in at the moment
   `deleting_since` is set. What is found becomes a test first.

### Round B

8. **The image and Compose** (C21, C23, C24).
   - `server/test/container/` runs `docker compose` under a project name of its own, with an extra file that publishes other ports, and removes its
     containers, networks and volumes at the end, also after a failure. It reaches the server with `curl --connect-to`, so the address and the `Origin` stay
     `https://localhost`.
   - C23 needs to see the headers that arrive: the test's extra Compose file puts a small program that answers with them in the server's place.
   - Fails: there is no Compose file. Then `container/start.ts`, tested first without Docker (either program ending ends the other; a stop reaches both),
     then the Dockerfile (built from the repository's root, with only `server/`, `web/library/` and the npm files let in), Compose, the Caddyfile and `.env.example`.
   - Compose sets `init: true`, health checks, `depends_on` with `service_healthy`, and Postgres's volume at `/var/lib/postgresql` (its place since version 18).

9. **Another user in the container** (C22).
   - The test runs its program with `docker compose exec --user nobody server env -i node …`. `exec` hands the container's own variables to what it starts, so
     without `env -i` the test would hold the password and prove nothing. The test checks first that its environment is empty.
   - It passes at once if step 8 is right. To see it can fail, run it once as `leafpeek-server`, which can read the environment, and say so in the round.

## Documentation Sync

One block at the end of each round. Every entry was looked at; those not listed do not fire.

- `docs/design.md` [Design-Decision], round A: section 12.5 (the server's two programs, Postgres as the channel, Better Auth behind one file; the paragraph on the
  workspace no longer names `web/next-check`), section 15 (`server/` in the layout). Round B: the image and the networks.
- `CONTRIBUTING.md` [Development-Workflow], round A: "Node, for web work" (running the server, what its tests need: Postgres and Chrome). Round B: the container's
  tests.
- `AGENTS.md` [Agent-Rules], round A: `npm test` now covers `server/` and needs Postgres; only `server/shared/sign-in.ts` may import the sign-in library;
  migration files are never edited once merged.
- `README.md`: does not fire. The server cannot do anything for a player yet; part 10 makes it the recommended way.
- `docs/release-notes/upcoming/`: does not fire, for the same reason. Part 4's note tells of sign-in and sharing together.
- `docs/displays.md`, `docs/compatibility.md`, `docs/plugins.md`: do not fire (no message, no way pictures arrive, no plugin interface changes).
- Records, round A: the capability `server/sign-in` and the terms `leafpeek-server` and `account`, as `capabilities.yaml` declares, with the `tcw:capabilities-create`
  and `tcw:taxonomy-create` skills. `tcw validate` reports 0 errors.

## Verification

- **By the owner:** the package list; the QA plan's scenarios, after round B (C25).
- **By the person who builds round B:** C21 to C24 on a computer with Docker, with the result in the implement round, since `npm test` does not run them.
- **Not checked by anyone yet:** a real domain and certificate (part 10), and which address Caddy sees on a Linux server for a player on IPv6 (part 5's plan).
- **After each round:** the root's `npm test`, `npm run check:next`, `.venv/bin/pytest tests/test_web_library.py tests/test_built_app.py`,
  `leafpeek check-rules leafpeek/` and `tcw validate`.

## Size

About 1,000 lines of code and configuration and 1,300 of tests, which is a guess from the trial. Round A is about three quarters of it.
