# Spec: server part 2, the server's skeleton

This spec makes the parent's design exact for part 2. "The parent" is the parent item's spec (`../spec/spec.md` from this item's folder). Its
decisions and its criteria 8 to 15 stand. Where a point of it did not work, the smallest change was taken; **Assumptions** lists each one.

"Tried" means run on 2026-12-22 on the owner's Mac, in a scratch folder outside the repository, with made-up settings and a made-up Discord.
Web pages and registries were read on the same day; **Sources** gives the addresses. File lines are those of commit 1d2ed69d.

## Better Auth fits

Decision 3 asked this part to check Better Auth before building on it. It fits, with the limits of section 4.

| Question | Answer | How it is known |
|---|---|---|
| Version and state | 1.7.31, published 2026-12-18; 87 stable releases in 2026; about 1,000 contributors; not archived | registry [1], GitHub [2] |
| Licence | MIT | registry [1] |
| Support | "We only support the latest version" | its security policy [3] |
| Known advisories | 26 in the last 12 months name the package itself: 2 critical, 11 high. All are fixed by 1.7.16 or earlier; `npm audit` finds none in 1.7.31 | advisories [4], tried |
| Only `identify` from Discord | yes, with `disableDefaultScope` and `scope: ["identify"]` | source [5], tried |
| No e-mail address | It needs a value in `email`. Its own documents advise a made-up one ending in `.invalid` for this | documents [6], tried |
| Our own tables through `pg` | yes: every table and column can be renamed, and tables may be made by hand | documents [7], tried |
| Storing nothing more | yes: Discord's tokens, the address and the browser's name are replaced by nothing before the row is written | tried |
| Session check without Next.js | yes: `auth.api.getSession({ headers })` in plain Node, reading Postgres | tried |
| Next.js 16 | yes: named in its peer dependencies; built and run with 16.5.3 | registry [1], tried |

**What it costs.** Most of the advisories are about features this server does not use (passwords, magic links, plugins). That is why section 4 closes
everything but five functions. New versions still have to be taken often; see Risks.

**If the owner prefers another way.** Only `server/shared/sign-in.ts` imports the library, and the tables are ours. The choices are Auth.js (now
security and urgent fixes only, as the parent says) or our own exchange with Discord, a few hundred lines of security code that a person must review.
The recommendation is Better Auth.

## Capability changes

New: `server/sign-in`. As a player, I can sign in to a LeafPeek server with Discord, and sign out, on this browser or everywhere.

New terms: `leafpeek-server` and `account`. The term `operator` and the capability `server/self-host` come with part 10.

## Problem

- **There is no server.** The npm workspace holds the library, the local web app and a check (`package.json:5-9`).
- **Later parts need its base.** Parts 3 to 10 need accounts, a database, a program that holds WebSockets, and an image to run in.
- **Next.js is only checked, not used.** `web/next-check` is one page that proves Next.js builds the library. Nothing serves it.

## Goals

1. A player signs in with Discord, sees their name, and signs out. Every open page of that sign-in learns of it within 5 seconds.
2. An operator starts everything with one command and one filled-in file.
3. A missing or weak secret stops the start, with a sentence that says what to do.
4. The server keeps of a player: the Discord id, the name and the address of the picture. Nothing else.
5. Later parts add tables, messages and programs without changing how a player signs in.

## Non-goals

- Host processes, the launcher, the pool of users, Python and LeafPeek in the image (part 3).
- Sharing, messages on the WebSocket, and the library's pages (part 4).
- Limits per account and per address, and reading a client's address in the session program (part 5).
- The button that deletes an account, and folders on disk (part 8). Section 8 settles what part 2 prepares for it.
- `/privacy` and `docs/server.md` (part 10); the look of the pages (the server's pages item).
- Any change in Python code outside tests, or in `leafpeek/platform/`.

## Design

### 1. Folders

```
server/
  package.json  tsconfig.json  next.config.mjs  vitest.config.ts  playwright.config.ts
  instrumentation.ts       # Next.js runs it at its start: the checks of section 3
  app/                     # Next.js: the pages and routes of section 5
  session/                 # the session program: main.ts, sockets.ts
  shared/                  # settings.ts, database.ts, sign-in.ts, origin.ts, log.ts: used by both programs
  database/                # migrate.ts and migrations/0001-accounts.sql
  container/start.ts       # what the container runs
  Dockerfile  Dockerfile.dockerignore  compose.yaml  Caddyfile  .env.example
  test/
```

- The workspace is `@leafpeek/server`. It takes `@leafpeek/web` from the workspace, as `web/next-check` does.
- **The session program has no build step.** Node 24 runs TypeScript files itself; that is stable since 24.12 [8]. So `engines.node` of
  `server/package.json` is `>=24.12 <25`. Imports name the `.ts` ending, which Next.js also accepts (tried).
- `web/next-check/` is removed, and `npm run check:next` builds the server.

### 2. The programs and how they talk

| Program | Port in the container | What it does |
|---|---|---|
| Caddy | 80 and 443, the only ones published | the certificate; `/ws` to the session program, the rest to Next.js |
| Next.js (`next start`) | 3000 | pages, sign-in, sign-out, renewing a session |
| the session program | 3001 | the WebSocket at `/ws` |
| Postgres | 5432 | accounts and sessions |

**The channel from Next.js to the session program is Postgres** (the parent left this choice to part 2).

- The rows are the truth. A trigger on the sessions and accounts tables sends `NOTIFY leafpeek_sessions` with empty text whenever a session is
  deleted or changed, or an account is deleted or marked as deleting.
- The notice means only "look again". The session program then asks which of its open sessions are still good, and closes the others. A false
  notice can therefore sign nobody out.
- Postgres delivers a notice only once the change is committed [9]. Tried: two sockets closed 6 ms after a sign-out.
- Every way a session can end is covered, also a row deleted by hand, because the trigger is in the database.

This needs no port and no file that a host process could reach. A host process has no database password.

**If the listening connection is lost**, the session program connects again and looks at every open session. If it is not listening again within 4
seconds, it closes every WebSocket with code 1013, since it could no longer learn of a sign-out. New ones are refused with 503 meanwhile.

### 3. Settings and secrets

Settings are environment variables. In Compose they come from `server/.env`, which Git already ignores (`.gitignore`, "Local settings and secrets").

| Setting | What it is | The start stops unless |
|---|---|---|
| `LEAFPEEK_ADDRESS` | the server's public address; Compose makes it from `LEAFPEEK_DOMAIN` | it is an origin with no path, and `https`, or `http` on `localhost` |
| `LEAFPEEK_SECRET` | signs the cookies | it is 64 hexadecimal digits, at least 8 of them different |
| `LEAFPEEK_DATABASE` | the database's address; Compose makes it from `LEAFPEEK_DATABASE_PASSWORD` | its password passes the same rule and is not `LEAFPEEK_SECRET`; for a database on `localhost`, any password or none |
| `DISCORD_CLIENT_ID` | from the operator's Discord application | it is 17 to 20 digits |
| `DISCORD_CLIENT_SECRET` | the same | it is at least 20 characters with no space |
| `LEAFPEEK_SESSION_ADDRESS` | only for development: where the page finds the WebSocket | absent, or `ws://localhost:<port>/ws` |

- Both programs and the migration step call the same `readSettings()`. On a problem it writes one line for each setting, with its name and what to
  do (`openssl rand -hex 32`), never its value, and the program ends with code 2.
- `.env.example` leaves every secret empty, and Compose refuses an empty one before any container starts.
- **Better Auth reads variables of its own**, some of which win over our settings (`BETTER_AUTH_SECRETS`) or widen them
  (`BETTER_AUTH_TRUSTED_ORIGINS`). The start stops if any variable beginning with `BETTER_AUTH_` is set.
- Settings are read when a program starts, not when a module loads: `next build` loads every route and has no secrets (tried).
- **Next.js does not stop when its start hook throws**: it stays up and answers 500 (tried). So `instrumentation.ts` ends the process itself.

### 4. Sign-in, and what is closed off

**The player's way.** `/sign-in` has one button, a form that posts to `/sign-in/start`. The server answers with a redirect to Discord. Discord
returns the player to `/api/auth/callback/discord`, and the server sends them to `/`.

**Only five functions of the library can be reached**, each through a route of ours: start a sign-in, the callback, read a session, sign out, and
end all sessions. Its general route (`/api/auth/*`) is not mounted. Without this, `/api/auth/list-sessions` would hand every session's token to a
script on the page (tried on the library alone).

**The start's request to the library is written by the server**, never copied from the browser. The library takes extra Discord scopes, and a
return address, from whoever asks (source [5], tried: a request asking for `email` and `guilds` got them).

**Settings of the library that matter:**

- `accountLinking` off: a Discord account is found by its id, never by an e-mail address.
- Name and picture are refreshed at each sign-in. The made-up `email` is `<Discord id>@discord.invalid`; no page shows it.
- The cookie cache is off, so a session is always read from the database.
- The origin check and the limit on requests are set on by name. By default the library turns the origin check off when `NODE_ENV` is `test`.
- Telemetry is off by name (it is off by default [10]).
- Errors are thrown to our route (`onAPIError.throw`), for the reason in section 7.

**Against an attacker:**

| Attack | What stops it |
|---|---|
| Another site starts a sign-in or a sign-out | every `POST` needs an `Origin` equal to `LEAFPEEK_ADDRESS`, character for character; missing or `null` is refused with 403 |
| Signing a player in to the attacker's account | the callback's `state` must match a signed cookie of the same browser, and works once (tried: a replay and a missing cookie are both refused) |
| Sending the player to another site afterwards | the return address is always `/`; nothing in a request can change it |
| Text planted on the sign-in page through `?error=` | the page knows a fixed list of codes and shows its own sentence, "Sign-in did not work. Try again.", for any other |
| Planting a cookie from a neighbouring subdomain | the cookies are named `__Host-leafpeek-session` and `__Host-leafpeek-state`; browsers accept such names only from this host, over HTTPS |
| Reading the cookie from a script | `HttpOnly`; also `Secure`, `SameSite=Lax`, `Path=/` |
| A forged or stolen token | the cookie is signed with `LEAFPEEK_SECRET`; a token read from a copy of the database is useless without it |
| A forged `Host` or `X-Forwarded-Host` | the server builds addresses only from `LEAFPEEK_ADDRESS` (tried) |
| Showing the site inside another | `frame-ancestors 'none'` |

**Response headers**, on every page: `Content-Security-Policy: frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'
https://discord.com`, `Referrer-Policy: same-origin` and `X-Content-Type-Options: nosniff`. Two of these are easy to get wrong (both tried in
Chrome): without `https://discord.com` Chrome blocks the redirect after the form, and `no-referrer` makes the form's `Origin` read `null`, so sign-in
is refused. A rule for scripts comes with part 4, when pages first show data from plugins.

**Known gap.** Discord supports PKCE, a second proof that ties the code to the browser that asked, but the library's Discord provider does not send
it (source [5]). The signed `state` cookie and the client secret remain. An attacker would need to steal a code on its way back over HTTPS.

### 5. Pages and routes

| Address | What it does |
|---|---|
| `GET /sign-in` | the button, or a redirect to `/` when signed in |
| `POST /sign-in/start` | starts the sign-in; a redirect to `/` when already signed in |
| `GET /api/auth/callback/discord` | ends the sign-in |
| `GET /` | "Signed in as <name>", "Sign out" and "Sign out everywhere"; a redirect to `/sign-in` when not signed in |
| `POST /sign-out`, `POST /sign-out/everywhere` | end this session, or all of the account's; then `/sign-in` |
| `POST /session/renew` | renews the session and its cookie |

- **Sessions last 7 days**, the library's own value, and are renewed at most once a day when a page is opened. A page's own drawing cannot set a
  cookie, so a small script on `/` calls `/session/renew`.
- The same script opens the WebSocket. On code 4401 it goes to `/sign-in`, so a second tab is signed out too. On any other end it tries again, after
  1 second, then 2, and so on up to 30.
- The pages use the library's look and components, so the build proves what `web/next-check` proved.
- Next.js's image service is off (`images.unoptimized`). It answers 404 (tried). Several of Next.js's worst advisories this year were in it [11].

### 6. The WebSocket

The session program answers 404 to every ordinary request. An opening request is checked in this order, before any upgrade:

1. the path is `/ws`, else 404;
2. `Origin` equals `LEAFPEEK_ADDRESS`, else 403 (missing and `null` included);
3. the database can be asked and the program is listening, else 503;
4. the cookie belongs to a live session of an account that is not being deleted, else 401.

After the upgrade the session is looked at once more. A sign-out that happened between the check and the upgrade would otherwise be missed.

| Close code | When |
|---|---|
| 4401 | the session ended: signed out, expired, or the account is being deleted |
| 1008 | the client sent a message. Part 4 defines the first ones |
| 1001 | the server is stopping |
| 1013 | the database cannot be listened to (section 2) |

- **Expiry** has no notice, so the program keeps one timer for the earliest expiry among its open sessions and looks again then. A renewal sends a
  notice, and the timer moves.
- A message may be at most 1 KB until part 4 sets its own size.
- The check never renews a session, so an open WebSocket alone does not keep a player signed in.

### 7. What is logged

- **Logged**, to standard output, one line each: start and stop, the migrations applied, a failure with the error's name and code, and refused
  sign-ins and openings with their reason.
- **Never logged**: a cookie, a token, `state` or `code`, a secret, a Discord id or name, a client's address, a query string. An account appears by
  its random id only.

Two places leak by default, and both are closed (tried):

- **The library's router prints database errors whole.** Postgres puts the failing row in its error's `detail`, and that row holds the sign-in's
  `state`. With `onAPIError.throw`, our routes catch the error and log only its name and code. Pages read the session through one function that does
  the same, because Next.js too prints what a page throws.
- **The library's log lines** quote addresses that a client sent. Its `logger` is ours, and writes only the fixed first text.

Postgres is started with `log_error_verbosity=terse` and `log_min_error_statement=panic`, so its own log holds no rows and no statements. Caddy
writes no access log unless asked to.

### 8. The database

`pg`, and numbered SQL files. Part 2 has one, `0001-accounts.sql`:

| Table | Holds |
|---|---|
| `accounts` | `id` (random), `name`, `picture`, `email` (the made-up one), `deleting_since`, times |
| `discord_identities` | the Discord id and its account; one row for each Discord id |
| `sign_in_sessions` | the token, its account, when it expires |
| `sign_in_attempts` | the `state` of a sign-in under way, deleted when it is used |
| `migrations` | the number and time of each file applied |

- Columns the library writes but we do not want (Discord's tokens, scope, a password, an address, a browser's name) exist and carry a check that they
  are empty. If a later version of the library went round our hook, sign-in would fail rather than store them.
- Ids are UUIDs made by the database, which the library expects on Postgres (tried). They hold only lower-case letters, digits and dashes, so they
  are safe as folder names on every system.
- Sessions and Discord identities go when their account's row goes (`on delete cascade`).

**Migrations.** `migrate.ts` takes a session-level advisory lock, then applies each file not yet in `migrations`, each in a transaction with its own
row. Postgres frees the lock if the program dies [12]. Two started at once apply each file once (tried). Files are never edited once merged.

**Each program checks the number at its start.** If the database is behind or ahead, it says "The database is at 0, this program expects 1." and ends
with code 2.

**Old attempts.** The migration step deletes attempts and sessions that expired more than a day ago. The library deletes the attempts it meets.

**Deleting an account.** Part 8 builds the button, the folders and the order of the steps. Part 2 settles and tests what they rest on:

- Setting `deleting_since` closes the account's WebSockets within 5 seconds, refuses new ones, treats its sessions as signed out, and refuses a new
  sign-in with "This account is being deleted. Try again later."
- Deleting the `accounts` row removes every row about the player.
- The check is made at each use of a session, not only at sign-in, so a sign-in at the same moment as the mark gains nothing.

### 9. The container, Compose and the proxy

**The image** is built from `node:24.24.0-trixie-slim`, in two stages: the build, then `npm ci --omit=dev` and the built server. It sets
`NEXT_TELEMETRY_DISABLED=1` and `NODE_ENV=production`, holds no secret, and runs as a user of its own, `leafpeek-server`.

**`container/start.ts`** checks the settings, runs the migrations, then starts both programs. When either ends, or the container is asked to stop, it
stops the other and ends with the first one's code, and Compose starts the container again. Part 3 puts the launcher in front of it.

**Compose** starts three services: `proxy` (`caddy:2.11.9`), `server` and `database` (`postgres:18.7`).

- **Two networks.** `front` holds the proxy and the server; `back` holds the server and the database and has no way out. The proxy cannot reach the
  database (tried).
- **The proxy's address is fixed** at 172.31.250.2 on `front` (a network of 8 addresses). It held through a restart and a full stop and start
  (tried).
- **The proxy and the server must share only that one network.** When they shared two, the proxy's requests came from the other network's address,
  and the fixed one was never seen (tried). A comment in the file says so, and a criterion checks it.
- The volumes are the database, and Caddy's data, which holds the certificate's key.

**Headers.** Caddy ignores the `X-Forwarded-*` headers a client sends and writes its own [13] (tried). It passes `Forwarded` and `X-Real-IP` on
unchanged, so the Caddyfile removes both. The server believes `X-Forwarded-For` and nothing else, and in part 2 only the library's limit on sign-in
requests uses it (3 in 10 seconds for each address, kept in memory). Ports 3000 and 3001 are published nowhere.

**The address may be Docker's, not the player's.** On the Mac's Docker Desktop, Caddy saw every client as 172.31.250.1 (tried). The same is believed
of players who reach a Linux server over IPv6, since the network has only IPv4 (not tried). Then all of them share one limit. Part 5 counts by
address, so its plan must settle this first.

Caddy also sends `Strict-Transport-Security` for a year, except when the domain is `localhost`.

### 10. From nothing to signed in, for an operator

1. Have a computer with Docker, ports 80 and 443 open to the internet, and a domain that points to it.
2. In Discord's developer portal, make an application. Add the redirect `https://<domain>/api/auth/callback/discord`. Copy its id and secret.
3. Get the repository. Copy `server/.env.example` to `server/.env`.
4. Fill in the domain, the id and the secret, and two outputs of `openssl rand -hex 32`.
5. Run `docker compose -f server/compose.yaml up -d --build`.
6. Open `https://<domain>/` and sign in.

`.env.example` holds these steps as comments until part 10 writes `docs/server.md`. To try it on one computer, the domain is `localhost`: Caddy makes
its own certificate, and the browser warns once.

**For a developer**, `npm run dev -w @leafpeek/server` migrates a local Postgres and starts both programs on `http://localhost:3000` and 3001. Chrome
accepts the `Secure` cookies on `localhost` and sends them to both ports (tried).

## New packages for the owner's review

**Programs the server runs**

| Package | What it is for | Without it |
|---|---|---|
| `next` 16.5.3 (MIT, 199 MB unpacked) | Serves the pages. Already in the repository for the check; now it becomes part of a program people run | The parent chose it. Another framework, or pages by hand |
| `react`, `react-dom` 19.3.1 (MIT) | Draw the pages. Already used by the web app | The library needs them |
| `better-auth` 1.7.31 (MIT, 2 MB; about 20 small packages come with it) | Signing in with Discord, sessions, signed cookies | A few hundred lines of our own security code, reviewed by a person at each change |
| `pg` 8.23.1 (MIT, 0.1 MB; about 12 small packages) | Talks to Postgres. Better Auth uses it too | Nothing in Node speaks to Postgres |
| `ws` 8.23.4 (MIT, 0.2 MB; brings nothing) | The server's side of a WebSocket | Node has only the browser's side. Our own would be several hundred lines that read hostile input |

**Only for tests**

| Package | What it is for | Without it |
|---|---|---|
| `@playwright/test` 1.66.1 (Apache-2.0, 19 MB with its parts) | Tests in a real browser. It uses the Chrome already installed and downloads none | Cookies, redirects and two tabs would be checked by hand |
| `@types/pg` 8.23.1, `@types/ws` 8.18.2 (MIT) | Let the type check see `pg` and `ws` | Mistakes in their use show only when run |

**Images the container is made of**: `node:24.24.0-trixie-slim`, `caddy:2.11.9`, `postgres:18.7`. All are the official ones.

**Looked at and left out**: a migration tool (our own step is about 40 lines), a log package (one function), a package that runs TypeScript (Node
does), a package that checks settings (six rules), and Better Auth's own command-line tool.

**Things to know**

- Installed for production, all of it is 365 MB on the Mac, nearly all of it Next.js. No package runs a script when it is
  installed.
- Next.js brings `sharp`, a picture library in C. The server never calls it, because the image service is off.
- `ws` had six high advisories in 2026, the last two on 2026-12-18; 8.23.4 is the first version without them [14]. `pg` has none on record [15].
- Better Auth's versions are signed by its build on GitHub; those of `pg` and `ws` are not. Each of the three is published under one person's name.
- Versions are written exactly, without `^`, for `next`, `better-auth`, `pg` and `ws`.

## Next.js, and what removing the check loses

- The repository locks 16.5.2. The server takes 16.5.3 (2026-12-17), which has three small changes and no security fix [16].
- 16.5.2 fixed eight advisories on 2026-12-15 [11], so nothing older may be used. Version 16 is the current major version, which gets fixes until the
  next one is out, and security fixes until two years after its own first release [17].
- **What goes with `web/next-check`:** the one place where Next.js builds the library's whole app (`App`) before part 4. The library's own test
  still draws `App` with no browser (`web/library/test/server-render.test.tsx:57`). The rest (the parts, the look, both style sheets) is built by the
  server's own pages. The loss is small and lasts until part 4.

## Acceptance criteria

Each is a test unless it says otherwise. "The programs" are both programs run as in production, against a Postgres the tests start themselves.
Nothing waits for a fixed time. The parent's criterion is in brackets.

**The workspace**

1. [8] `npm test` at the root builds and tests `server/` with the other workspaces. `web/next-check` is gone, no file outside `docs/work/` names it, and
   `npm run check:next` builds the server. `tests/test_web_library.py` and `tests/test_built_app.py` pass.
2. Only `server/shared/sign-in.ts` imports `better-auth`, and nothing in `server/session/` imports `next` (a test reads the sources).

**Signing in**

3. [9] In Chrome (Playwright): the button leads to Discord's address; after the made-up Discord's answer the page shows the name; a second tab
   shows it too; "Sign out" in the first takes the second to `/sign-in` within 5 seconds without a reload. Chrome can reach no address but
   `localhost` during the test.
4. [12] The address the browser is sent to has `scope=identify` and nothing more, also when the request's body and query ask for `email` or carry
   another return address.
5. After a sign-in, a search of every column of every table finds the Discord id, the name and the picture's address, and finds none of: the access
   token, the refresh token, the browser's name, the client's address. Writing a value in any of those columns by hand is refused.
6. A second sign-in with a new Discord name changes the name and makes no second account.
7. The callback signs nobody in and leads to `/sign-in` when: the `state` is used twice; the state cookie is missing or is another browser's; `code`
   is missing; Discord answers with an error, or not with JSON.
8. `POST` to `/sign-in/start`, `/sign-out`, `/sign-out/everywhere` and `/session/renew` with another site's `Origin`, with `null` and with none is
   answered 403 and changes nothing. A `GET` of each is answered 405.
9. `/api/auth/list-sessions`, `/api/auth/get-session`, `/api/auth/sign-in/social`, `/api/auth/sign-up/email`, `/api/auth/update-user` and
   `/_next/image` are answered 404.
10. Both cookies have the names and marks of section 4. `/sign-in?error=<script>` shows only the fixed sentence. Every page has the three headers.

**The WebSocket**

11. [10] An opening request is refused without an upgrade, with the status of section 6: no cookie, a forged one, an expired session, a signed-out one,
    an account being deleted (401); another site's `Origin`, `null`, none, and the address with another port (403); another path (404). With a session
    and the right `Origin` it opens.
12. [11] Two WebSockets on one session and a third on another of the same account: signing out closes the first two with 4401 within 5 seconds and
    leaves the third open; signing out everywhere closes the third.
13. [11] With the program's clock moved past a session's expiry, its WebSocket is closed with 4401 within 5 seconds. One whose session was renewed
    before stays open.
14. A session that ends between the check and the upgrade (a test holds the request there) ends with a closed WebSocket.
15. When the test cuts the listening connection, a sign-out made during the cut closes the socket once the program listens again. When it cannot
    listen for 4 seconds, every socket is closed with 1013, a new one gets 503, and the program still runs and takes sockets once Postgres is back.
16. A client's message closes its socket with 1008, and other sockets stay open.

**Settings, the database and logs**

17. For each rule of section 3's table, each program and the migration step end with code 2, name the setting, do not print its value, and answer no
    request. The same for a variable beginning with `BETTER_AUTH_`.
18. [13] Two migration steps started at once on an empty database apply each file once. A file that fails leaves neither its changes nor its
    row. Each program, started on a database one number behind and one ahead, ends with code 2 and the sentence of section 8, and never answers.
19. Setting `deleting_since` does what section 8 says. Deleting the account's row leaves no row that holds its id or Discord id.
20. With a sign-in, a refused one, a sign-out and a database error at each route (a table renamed by the test), the output of both programs holds
    none of: the cookie's value, the token, `state`, `code`, a secret, the Discord id, the name. Neither does the log of the Postgres the tests
    started, with the settings of section 7.

**The container** (`npm run test:container -w @leafpeek/server`; needs Docker, so it is not part of `npm test`)

21. [14] With a filled `.env` and the domain `localhost`, `docker compose up` starts the three services; `https://localhost/` answers with the sign-in page;
    `/ws` with a wrong `Origin` is refused with 403 through the proxy; the image has `NEXT_TELEMETRY_DISABLED=1`; only ports 80 and 443 are
    published. With an empty secret, no container starts.
22. [15] In the server's container, a process of the user `nobody` with an empty environment cannot read the environment of any of the server's
    processes, cannot use Postgres without the password, and ends no session by any request to ports 3000 and 3001. The session stays signed in.
23. A request with its own `X-Forwarded-For`, `Forwarded` and `X-Real-IP` reaches the server with only Caddy's `X-Forwarded-For`, from the proxy's
    fixed address, also after `docker compose down` and `up`. The image's files and history hold none of the secrets in `.env`.
24. When either program is ended, the container ends and is started again. `docker compose stop` ends within 10 seconds, and open WebSockets get 1001.

**By a person**

25. The owner signs in with the real Discord (QA plan, scenario 1). No test can show that Discord's own page asks for nothing but the name and picture.

## Risks

- **Better Auth needs steady updates.** Only its latest version is supported, and it had 26 advisories in a year. Someone must look at
  `npm audit --omit=dev` before each release of the server, and at once when an advisory comes. What is closed off in section 4 lowers how many
  matter; it does not remove the duty. The same holds for Next.js and `ws`.
- **An update could store more, or open more.** Criteria 5, 9 and 20 are written to fail then, and versions are pinned.
- **Sign-in can be blocked for all** where every client appears with Docker's address: one person's many tries use up the shared limit. Players who
  are signed in are not touched. Part 5 settles it.
- **The session program looks up a session for each opening request**, before any limit exists. Many requests cost database work. Part 5 adds the limits;
  the server should not be public before it.
- **Changing `LEAFPEEK_SECRET` signs everyone out**, and is the right thing to do if it leaks. `.env.example` says so.
- **A database password that is changed only in `.env`** does not change it in an existing database, and the server cannot connect.
  `.env.example` says so.
- **Discord down** means nobody new can sign in. Sessions go on.

## Assumptions

Changes to the parent's design, each the smallest that works:

1. **No test sign-in provider exists** (criterion 9 of the parent names one). The tests load a stand-in for Discord's answers into the Next.js process
   from `server/test/`. So the real Discord settings are what is tested, and the shipped server has no switch that could be left on.
2. **The channel is Postgres**, one of the parent's two choices. The parent's criterion 15 is therefore checked as criterion 22: no password, no channel.
3. **Python, LeafPeek and the pool are not in the image yet.** Nothing in part 2 runs them. Part 3 adds them with the launcher.
4. **The proxy's address is fixed, but no setting names it yet.** Only part 5 reads it.
5. **`npm test` needs Postgres.** The tests start one of their own from the `initdb` and `postgres` programs found on the computer (17 or newer), or in
   Docker. With neither, they fail and say so; a skipped security test would look like a passed one. `npm test -w @leafpeek/web` needs neither.
6. **Sign out everywhere** has a button here, since the parent's criterion 11 needs it.
7. **The picture's address is stored** as the parent says, though no page of part 2 shows it.

## QA plan

To be posted as the item's `QA plan` comment.

For the project owner. Scenario 1 needs a Discord account and an application made in Discord's developer portal with the redirect
`https://localhost/api/auth/callback/discord`; Docker; and Chrome.

1. **Sign in** (new). Fill in `server/.env` with the domain `localhost`, start the server as section 10 says, open `https://localhost/` and accept the
   browser's warning. Press "Sign in with Discord". Expected: Discord's page does not ask for your e-mail
   address, your servers or anything else beyond who you are. Afterwards the page says "Signed in as" and your Discord name.
2. **Sign out** (new). Open the page in a second tab and press "Sign out" in the first. Expected: both tabs show the sign-in page within 5 seconds.
3. **Sign out everywhere** (new). Sign in from Chrome and from a private window. Press "Sign out everywhere" in one. Expected: both are signed out.
4. **A forgotten secret** (new). Empty `LEAFPEEK_SECRET` in `.env` and start again. Expected: it does not start, and says which setting is missing.
5. **Unchanged.** `leafpeek run` shows its page as before.

Not tested by hand: refused WebSockets, forged requests, expiry, logs and the database (automated); a real domain and certificate (part 10); sharing,
which does not exist yet; how the pages look (the server's pages item).

## Sources

Read on 2026-12-22.

1. https://registry.npmjs.org/better-auth
2. https://github.com/better-auth/better-auth
3. https://github.com/better-auth/better-auth/blob/main/SECURITY.md
4. https://github.com/better-auth/better-auth/security/advisories
5. The published package 1.7.31: `@better-auth/core/dist/social-providers/discord.mjs`, `better-auth/dist/api/routes/sign-in.mjs`
6. https://www.better-auth.com/docs/concepts/oauth ("Handling Providers Without Email")
7. https://www.better-auth.com/docs/concepts/database
8. https://nodejs.org/docs/latest-v24.x/api/typescript.html
9. https://www.postgresql.org/docs/17/sql-notify.html
10. https://www.better-auth.com/docs/reference/telemetry
11. https://github.com/vercel/next.js/security/advisories
12. https://www.postgresql.org/docs/17/explicit-locking.html
13. https://caddyserver.com/docs/caddyfile/directives/reverse_proxy ("Defaults")
14. https://github.com/websockets/ws/security/advisories
15. https://github.com/brianc/node-postgres/security/advisories
16. https://github.com/vercel/next.js/releases/tag/v16.5.3
17. https://nextjs.org/support-policy

Discord's scope, PKCE and redirects: https://docs.discord.com/developers/topics/oauth2. Postgres's image and its folder since version 18:
https://hub.docker.com/_/postgres.
