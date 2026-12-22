# Plan: server part 2, the server's skeleton

The spec beside this one decides what is built; its criteria are named here as C1 to C37. Every step begins with its tests, seen failing for the
reason given, and ends with the named commands passing and a commit. The root's `npm test` passes after every step.

Tests wait on messages, events, a program's line or its end, never on a fixed pause. Time limits are only there to fail.

## Apart from the library

Decided by the owner on 2026-12-22, after steps 1 to 11 were built: the code is the official LeafPeek web app, in `official-web-app/`, and no part of the library.
The rules are in the spec's section of the same name.

- **Steps 1 to 11, and round A under "Documentation Sync", stand as they were built.** They say `server/`, `@leafpeek/server` and `npm run test:server`. Read
  `official-web-app/`, `@leafpeek/official-web-app` and `npm run test:full`, which runs in that folder.
- **The move came after step 11** (implement, round 5). It brought `web/next-check` and the root's packages back as they were on `main`, and put right what the
  review of round A found.
- **"Which tests need what", steps 12 to 15, round B's documents and the verification are corrected below.**

## Before building

- The owner answers the spec's "Choices for the owner". The work can be built before that, but it is not merged until the owner agrees to the table of
  packages and images (C37). All npm packages come in one commit (step 1), so that the review is one commit.
- Check the versions again on the day of step 1: Better Auth fixes only its newest version. A newer one changes the spec's table in the same commit.
- Trial scripts are in `/private/tmp/claude-501/s/859389100882/scratchpad/server-part-2/trial2/` while that folder lasts: `auth.ts` (the library's settings,
  with the right cookie names), `schema.sql` (with the 90-day trigger), `auth2.ts` and `t2.ts` (telling refusals apart), `hang.ts` (a database that goes
  silent), `front.mjs` and `pw.mjs` (Chrome over `https`). They are a help, not code to copy as it is.

**A check by hand with the real Discord, before step 6** (C36). It needs no code of ours, only a Discord account and about five minutes. The question: does
a player who has never allowed the application get Discord's page when `prompt=none` is sent?

1. In Discord's developer portal, make an application, and add the redirect `http://localhost:3000/api/auth/callback/discord`.
2. Open this address, with the application's id in it:
   `https://discord.com/oauth2/authorize?response_type=code&client_id=<id>&scope=identify&state=check&redirect_uri=http%3A%2F%2Flocalhost%3A3000%2Fapi%2Fauth%2Fcallback%2Fdiscord&prompt=none`
3. Write down what Discord shows. Expected: its page, asking only for who you are.
4. Press Cancel. The browser goes to an address on `localhost` that does not open. Write down the word after `error=` in it.
5. Open the address of step 2 again and allow it. Then open it once more. Expected: Discord's page does not come again.

The browser's address then holds a `code`; it is not written down or sent to anybody.

**Made by the owner on 2026-12-22.** Step 3: Discord showed its page, asking only for the username, avatar and banner. Step 4: `access_denied`, with
`error_description`, `state` and `iss` beside it. So `prompt=none` and the word for Cancel stand. Step 5: Discord asked again, probably because the code of the
first time was never exchanged. That is not proven, so the QA plan's first scenario signs in twice.

## Which tests need what

| Folder | Command | Needs | How it stays out of the way |
|---|---|---|---|
| `test/plain/` | `npm test` | Node | no database, browser, build or network; the whole folder is meant to take under 5 seconds |
| `test/database/` | `npm run test:full` | Postgres 17+ or Docker | one Postgres for the run, one database for each file, files side by side |
| `test/browser/` | `npm run test:full` | also Playwright's own Chromium and `openssl` | runs after the database tests; a few tests, since each starts a browser |
| `test/container/` | `npm run test:container` | Docker | only for round B and later changes to the image |

The folders and commands are those of `official-web-app/`. Its `package.json` has `test` (Vitest's project `plain`, then `typecheck`), `test:full` (build, then
Vitest's projects `database` and `browser`), `library` (builds the library and installs a fresh copy of it) and, from round B on, `test:container`. The
root's `package.json` has none of them.

## Two rounds

It is too large for one careful review. Each round is merged on its own:

- **Round A, steps 1 to 11:** both programs, without a container. C1 to C29.
- **Round B, steps 12 to 15:** the image, Compose, the proxy, updates. C30 to C35. In round A's code it changes only what `container/` needs.

If round A is still too large, cut it after step 7: sign-in works, and the session program comes next. The QA plan (C36) waits for round B.

## Steps

### Round A

1. **The packages** (C37). No test of its own; one commit.
   - Files: root `package.json` (the workspace `server`, after `web/next-check`), `package-lock.json`, `server/package.json`,
     `leafpeek/host/web/app/built-from.json` (by `npm run build:app`).
   - **`server/package.json` has no scripts yet**, and `web/next-check` stays until step 2. The root's `npm test` calls only the scripts a workspace has
     (`--if-present`), and Vitest and `tsc` both fail in a folder with no tests and no `tsconfig.json`.
   - First `tests/test_web_library.py`: `WORKSPACES` ends in `server`, and `IGNORED` names `server/.next/x` and `server/next-env.d.ts`. Fails: the
     workspace is not there. `.gitignore` changes with it.
   - Proof: `npm test` and `npm run check:next`, the test above, `tests/test_built_app.py`, `npm ci`, and the new packages are the spec's 41 and no
     other. Only `built-from.json` changes in the
     built app; if a built file changes too, find out why before going on.

2. **Next.js builds the library** (C1, C2). *Plain, and the build.*
   - Tests: `tests/test_web_library.py` gains "no tracked file outside `docs/work/` names `next-check`" (fails: `docs/design.md` does);
     `server/test/plain/imports.test.ts` reads the sources for C2 (fails: no sources, and the test refuses an empty list).
   - Files: `server/tsconfig.json`, `next.config.mjs` (the workspace's root as `web/next-check` had it, the headers with `no-store`, `poweredByHeader: false`,
     `images.unoptimized`), `vitest.config.ts`, `app/layout.tsx`, `app/sign-in/page.tsx` with the library's `LookProvider` and `Parts`; the two places in
     `docs/design.md`.
   - In the same commit: `server/package.json` gets `build`, `test` and `typecheck`, the root's `check:next` builds the server, and `web/next-check/` goes, with its
     entries in the root's `package.json`, the lock file, `.gitignore` and `tests/test_web_library.py`. `npm run build:app` runs again, since the lock file changed.
     The scripts `test:server` come with step 4, which has the first test for them.
   - Proof: `npm run check:next`, and `npm test` run once with a `PATH` that holds only Node, npm and Git.

3. **Settings and the log** (the rules of C25, part of C28). *Plain.*
   - Tests: `server/test/plain/settings.test.ts`, a table of settings and the sentence each gives: every rule of the spec's section 3, the three refused forms
     of an address, two problems at once, a `BETTER_AUTH_` variable, and that no secret is in the output. `log.test.ts`: an error with a `detail`, a
     `cause` and a message holding a marker writes none of them.
   - Fails: there is no such module. Then `server/shared/settings.ts` (`readSettings(environment)`, which takes the variables as an argument) and
     `shared/log.ts` (`log(what, facts)`, only named facts from a fixed list).

4. **A Postgres for the tests, and the migrations** (C26 for the migration step, the 90 days of C13, part of C25 to C28). *Database.*
   - Helper: `server/test/postgres.ts` starts one Postgres from `initdb` and `postgres`, or in Docker, on a free port and in a temporary folder, with
     the log settings of the spec's section 7. With neither way it fails with the sentence that says what to install.
   - Tests: `server/test/database/migrate.test.ts`: two steps at once; two new files of which the second fails, with nothing left of the first (see it fail with one
     transaction for each file); the checks that refuse a token, an address and a
     browser's name; `expires_at` and `created_at` set by hand past 90 days; deleting an account's row.
   - Fails: there is nothing to run. Then `server/database/migrations/0001-accounts.sql`, `database/migrate.ts`, and `shared/database.ts` (the pool, whose
     limit is given both as `query_timeout` and as `statement_timeout`: 5 seconds for Next.js, 1 for the session program, none for the migration step; a
     handler for its errors; and `checkNumber()`).

5. **Next.js starts, or says why not** (the rest of C25 and C26 for Next.js, `/health` of C16). *Database.*
   - Tests: `next start` with each broken setting, and on a database one behind and one ahead, ends with code 2 and never answers; `/health` answers 200, then
     503 when Postgres stops. Fails: Next.js stays up and answers 500.
   - Files: `server/instrumentation.ts`, which ends the process itself (`process.exit(2)`), `app/health/route.ts`.

6. **Signing in** (C4 to C8, C9, C11, C14's second half, C29). *Database.*
   - Helper: `server/test/discord.mjs` replaces `fetch` for `https://discord.com/` only, and is loaded with `NODE_OPTIONS=--import`. It gives each answer
     of C8, and none at all. For the late answer it holds the answer until the test asks for it on a local port.
   - Tests: `server/test/database/sign-in.test.ts` drives `next start` with plain requests and `LEAFPEEK_ADDRESS=https://play.example`. **C4 comes first**: with
     the names set the obvious way it fails with `__Secure-__Host-…`; see that failure before adding the three settings. Here C4 covers the routes of steps 5 and 6;
     step 7 adds its own to the same list of routes, and C4 is whole then.
   - **The late answer of C8**: the test waits for the page's sentence, lets the answer go, waits for the log's line "too late", and counts the session rows. See it
     fail with a limit that only stops waiting: one row is made. Then the hook before a new session decides, as the spec's section 5 says.
   - Files: `server/shared/sign-in.ts`, the only file that names the library, made on first use, with `startSignIn` and `finishSignIn` (Discord's word taken
     from the log function through `AsyncLocalStorage`, Node's way to keep a value for one request; the 15-second limit); `shared/origin.ts`; `shared/problems.ts`
     (the codes and sentences); `app/sign-in/start/route.ts`, `app/api/auth/callback/discord/route.ts`, `app/page.tsx`.
   - **The riskiest step.** Its tests are written whole before its code. Read the spec's section 4 line by line against the code at the end.

7. **Renewing, signing out, and a database that is away** (the rest of C4, C10, C12, C13, C14, C15, C16, C27 for sign-in, part of C28). *Database.*
   - Helper: `server/test/silent.ts`, a stand-in between a program and Postgres that stops passing bytes when told.
   - Tests: `sign-out.test.ts` and `database-away.test.ts`. C15 fails at first with the library's own sign-out, which removes the cookie and answers 200: see that.
     C16 runs once with Postgres stopped and once with it silent. Its locked table comes last: see the eight questions stay in Postgres without `statement_timeout`.
   - **Daily use** (C13): see `/session/renew` send no cookie after `GET /` first, then give `disableRefresh: true` to every read but that one.
   - Files: `currentSession`, `renewSession`, `signOut` and `signOutEverywhere` in `shared/sign-in.ts` (rows deleted by our own question first); the routes
     `app/sign-out/route.ts`, `app/sign-out/everywhere/route.ts`, `app/session/renew/route.ts`; the sentences in `app/page.tsx` and `app/sign-in/page.tsx`.

8. **The session program opens and refuses** (C17, C24, C25 and C26 for this program). *Database.*
   - Tests run `node server/session/main.ts` as a program, with `ws` as the client so that any `Origin` can be sent. Fails: nothing listens.
   - Files: `server/session/main.ts` (settings, number, then the port) and `session/sockets.ts` (the path, the `Origin` and the session, 1008, 1001). What
     rests on the look comes with step 9: the first good look before the port, the check that a good look was not long ago, and `/health`.

9. **The look** (C18 to C23, C27 for WebSockets). *Database.*
   - Tests: `look.test.ts`. First the good cases: signed out, everywhere, expired, renewed, deleting, and C20, where the session check and the look's question are
     arguments, so the test can hold the answer of each. C20's WebSocket that opens during a look fails first, with 4401, if the look closes every session that
     is not in the answer. C20's late check fails first by opening. Then **C21** (Postgres silent, by `silent.ts`) and **C22** (the table renamed),
     each measuring from the deletion of the
     row to the close, and C21's one missed answer, for which `silent.ts` swallows one answer and passes the rest. Then C23, with a client whose
     socket the test pauses.
   - Fails: the WebSockets stay open. Write the look without its time limit first and see C21 still fail; then add the limit and the 4-second rule.
   - Files: `server/session/look.ts`, `session/sockets.ts`. The intervals are the spec's; no setting changes them.

10. **The page's own WebSocket, the browser, and development** (C3, the browser's part of C4). *Browser.*
    - Helper: `server/test/browser/front.ts`, the `https` stand-in for Caddy, with a certificate that `openssl` makes for the run; `/ws` goes to the session
      program.
    - The tests are Vitest's project `browser`, so that they share the database tests' helpers; there is no `playwright.config.ts`. The browser is Playwright's
      own Chromium without a window. Its host rules lead `play.example`, a neighbouring host and `discord.com` to the stand-in, and all else nowhere, so
      the redirect to Discord, its page and the way back are real ones.
    - Tests: `pages.test.ts` (C3; Cancel; the Back button; renewing; a neighbouring host; and, with the session program stopped, a page whose session ended goes to
      `/sign-in` and another connects again), `dev.test.ts`, and `plain/stay-connected.test.ts` for the times between tries. Fails: the second tab stays. Then
      `server/app/Live.tsx`, `server/app/stay-connected.ts` and `server/scripts/dev.ts`.

11. **An attacker's reading, and the logs** (C28 whole). *Database, and by hand.*
    - C28's test goes through every route and both programs. See it fail once, by letting the log function write the library's second argument.
    - By hand, with what was tried written in the implement round: every route with every method; each header the server reads, forged; cookies doubled, cut and
      swapped between two accounts; two sign-ins at once in one browser; a sign-in at the moment `deleting_since` is set. What is found becomes a test first.
    - **A made-up `Next-Action` header** (the security review's finding 4) made Next.js print 75 characters of a stranger's choice and about 1.8 KB of its own
      stack at each request. So did a `multipart/form-data` form at any page, which dropping the header at the proxy would not have stopped, and `TRACE`.
      `server/app/only-ours.ts` now keeps such requests from Next.js.

### Round B

12. **What the container runs** (C34 without Docker). *Database.*
    - Tests: `start.test.ts`: either program ending ends the other; a stop reaches both; the code is the first one's. `health.test.ts`: 0 only when both are well.
    - Fails: there are no such files. Then `official-web-app/container/start.ts` and `container/health.ts`.

13. **The image and Compose** (C30, C31, C33, C34). *Container.*
    - `official-web-app/test/container/` runs `docker compose` under a project name of its own, with an extra file that publishes other ports, and removes its
      containers, networks and volumes at the end, also after a failure. It reaches the server with `curl --connect-to`, so the address and the `Origin` stay
      `https://localhost`. For C33 the extra file puts a small program that answers with the headers it got in the server's place.
    - Fails: there is no Compose file. Then `official-web-app/Dockerfile` (built from the repository's root, with only `official-web-app/`, `web/` and the root's npm files let in; the
      library is built first, and then the app's packages are installed, both as the spec's section 9 says), `Dockerfile.dockerignore`, `compose.yaml`, `Caddyfile`, `.env.example`
      and, in `official-web-app/README.md`, the first half of the spec's section 10. `.env.example` is there already for `npm run dev`; it gains the domain
      and the database's password. The README keeps its first lines and the way without Docker.
    - **The log stays clean through the proxy too** (step 11): a test sends a made-up `Next-Action` header through it and finds nothing of it in
      `docker compose logs server`. The server refuses such requests itself, so the Caddyfile needs no rule.
    - Compose sets `init: true`, `restart: unless-stopped`, health checks, `depends_on` with `service_healthy` (the server on the database only; see the spec's section 9), and Postgres's volume at `/var/lib/postgresql` (its
      place since version 18).
    - C31's test takes the two commands out of `official-web-app/README.md` and runs them, so the text cannot drift from what works.

14. **Another user in the container** (C32). *Container.*
    - The test runs its program with `docker compose exec --user nobody server env -i node …`. `exec` hands the container's own variables to what it starts, so
      without `env -i` the test would hold the password and prove nothing. The test checks first that its environment is empty.
    - It passes at once if step 13 is right. To see it can fail, run it once as `leafpeek-app`, which can read the environment, and say so in the round.

15. **Taking a new version, and noticing one** (C35). *Container.*
    - The test makes a clone of the repository in a temporary folder, with a home folder of its own, and adds the versions C35 needs there as commits with tags: one
      more migration, and two of which the second fails. It takes both blocks out of `official-web-app/README.md`, changes only their first line, and runs them with `bash`.
    - It signs in with the made-up Discord, and asks for the page with the same cookie after each step. The five cases of C35, in its order.
    - Fails: `official-web-app/README.md` has no such blocks. Then they are written as the spec's section 10 has them, with the ways to hear of a release.
    - It removes its containers, networks and volumes at the end, also after a failure, and touches no others: its Compose project has a name of its own.
    - `.github/dependabot.yml`, in a commit of its own, to which the owner agreed on 2026-12-22: npm at `/official-web-app` for `better-auth`, `next`, `pg` and `ws` in one group, `docker` and
      `docker-compose` at `/official-web-app`, and the library's npm packages at `/` as an entry of their own, weekly, no new major version for `node` and `postgres`. No test can show that it works; see Verification.

## Documentation Sync

One block at the end of each round. Every entry was looked at; those not listed do not fire.

- `docs/design.md` [Design-Decision], round A: section 12.5 (the server's two programs; Postgres as the channel, asked every 2 seconds; Better Auth behind one file),
  section 15 (`server/` in the layout), and a dated line in the review history. Its two mentions of `web/next-check` go in step 2. **Round B: `official-web-app/docs/design.md`
  instead**: the image, the networks, and how new versions are noticed. Nothing of round B goes into the library's documents.
- `CONTRIBUTING.md` [Development-Workflow], round A: "Node, for web work" (running the server; the three test commands and what each needs). **Round B:
  `official-web-app/docs/development.md` instead**: the container's tests, and what to do with a pull request of Dependabot.
- `AGENTS.md` [Agent-Rules], round A: after a change under `server/`, run `npm run test:server` as well as `npm test` (it passes before each merge
  that touches `server/` or its packages); only `server/shared/sign-in.ts` may import the
  sign-in library; migration files are never edited once merged. Round B: `npm run test:container`, in
  `official-web-app/`, after a change to the container's files.
- `README.md`: does not fire. The server cannot do anything for a player yet; part 10 makes it the recommended way.
- `docs/release-notes/upcoming/`: does not fire, for the same reason. Part 4's note tells of sign-in and sharing together.
- `docs/displays.md`, `docs/compatibility.md`, `docs/plugins.md`: do not fire (no message, no way pictures arrive, no plugin interface changes).
- Records, round A: the capability `server/sign-in` and the terms `leafpeek-server` and `account`, as `capabilities.yaml` declares, with the
  `tcw:capabilities-create`
  and `tcw:taxonomy-create` skills. `tcw validate` reports 0 errors.

## Verification

- **By the owner:** the check by hand with the real Discord, before step 6 ("Before building"); the table of packages and images (C37); the QA plan's
  scenarios, after
  round B (C36).
- **By the owner, in the repository's settings:** Dependabot alerts on. A week after `.github/dependabot.yml` is on `main`, the repository's
  "Dependabot" page shows a
  run without an error for each of its four entries.
- **By the person who builds round B:** C30 to C35 on a computer with Docker, with the result in the implement round, since `npm test` does not run them.
- **Not checked by anyone yet:** a real domain and certificate (part 10), and which address Caddy sees on a Linux server for a player on IPv6 (part 5's plan).
- **After each round:** in `official-web-app/`, `npm run library`, `npm test` and `npm run test:full`. At the root, `npm test`, `npm run check:next`,
  `.venv/bin/pytest tests/test_web_library.py tests/test_built_app.py tests/test_official_web_app_apart.py`,
  `leafpeek check-rules leafpeek/` and `tcw validate`.

## Size

About 1,000 lines of code and configuration and 1,500 of tests, which is a guess from the trials. Round A is about three quarters of it.
