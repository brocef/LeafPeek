# Spec: server part 2, the server's skeleton

This spec makes the parent's design exact for part 2. "The parent" is the parent item's spec (`../spec/spec.md` from this item's folder). Its
decisions and its criteria 8 to 15 stand; criterion 8 was changed on 2026-12-22 (Assumption 3). Where a point of it did not work, the smallest change
was taken; **Assumptions** lists each one.

"Tried" means run on 2026-12-22 on the owner's Mac, in a scratch folder outside the repository, with made-up settings and a made-up Discord.
Web pages and registries were read on the same day; **Sources** gives the addresses. File lines are those of commit 4080400a.

Sign-in uses Better Auth. Sign-in code of our own was considered, and the owner chose Better Auth on 2026-12-22.

## Capability changes

New: `official-web-app/sign-in`. As a player, I can sign in to the official LeafPeek web app with Discord, and sign out, on this browser or everywhere.

New terms: `official-web-app` and `account`. The term `operator` and the capability `official-web-app/self-host` come with part 10. In this spec an
**operator** is a person who hosts the app.

## Apart from the library

Decided by the owner on 2026-12-22, after round A was built; the words are in the parent's comments of that day. This spec was written before, so it says
"the server" for the app, or for the app where it runs. Names, folders and commands were corrected in place.

- **What it is called:** the official LeafPeek web app, in `official-web-app/`; its npm name is `@leafpeek/official-web-app`. It was "the LeafPeek server"
  in `server/`. No text calls it a demo.
- **It is LeafPeek's own live site,** which others may host or run on their own computer. It is no part of the library and nothing to build on, and its
  README says so first.
- **One direction only.** The app uses what the library offers everyone (`@leafpeek/web`, `leafpeek host-process`, the share page's code). Nothing in
  `leafpeek/`, `web/`, `examples/`, `guides/`, `tools/` or `tests/` uses or names the app's code (`tests/test_official_web_app_apart.py`).
- **Who works on the library meets none of it.** The app is no workspace of the root. It has its own `package.json`, lock file, commands, tests, settings
  and documents. The root's `npm ci`, `npm test`, `npm run check:next` and the Python tests need nothing of it. `web/next-check` stays.
- **It installs the library as a copy**, with `file:../web/library` and `install-links=true`, as from a registry. The library is built first:
  `npm run library` in the app's folder does both.
- **Its documents are in `official-web-app/`,** also those that parts of the parent would have put in `docs/server.md`.
- **It is made for few players.** What pays off only for many is left out.

## Problem

- **There is no server.** The npm workspace holds the library, the local web app and a check (`package.json:5-9`).
- **Later parts need its base.** Parts 3 to 10 need accounts, a database, a program that holds WebSockets, and an image to run in.
- **Next.js is only checked, not used.** `web/next-check` is one page that proves Next.js builds the library. Nothing serves it.

## Goals

1. A player signs in with Discord, sees their name, and signs out. Every open page of that sign-in learns of it within 5 seconds.
2. An operator starts everything with one command and one filled-in file.
3. A missing or weak setting stops the start, and the operator is told where to read the sentence that says what to do.
4. The server keeps of a player: the Discord id, the name and the address of the picture. Nothing else.
5. An operator can learn of a new version and take it with documented commands.
6. Later parts add tables, messages and programs without changing how a player signs in.

## Non-goals

- Host processes, the launcher, the pool of users, Python and LeafPeek in the image (part 3).
- Sharing, messages on the WebSocket, and the library's pages (part 4).
- Any limit on requests, and reading a client's address (part 5). Section 9 says why none is here.
- The button that deletes an account, and folders on disk (part 8). Section 8 settles what part 2 prepares for it.
- `/privacy` and the guide for operators in `official-web-app/docs/` (part 10); the look of the pages (the server's pages item).
- Any change in Python code outside tests, or in `leafpeek/platform/`.

## Design

### 1. Folders

```
official-web-app/
  package.json  package-lock.json  .npmrc  tsconfig.json  next.config.mjs  vitest.config.ts
  instrumentation.ts       # Next.js runs it at its start: the checks of section 3
  app/                     # Next.js: the pages and routes of section 5
  session/                 # the session program: main.ts, sockets.ts
  shared/                  # settings.ts, start.ts, database.ts, sign-in.ts, origin.ts, problems.ts, log.ts: used by both programs
  database/                # migrate.ts and migrations/0001-accounts.sql
  container/               # start.ts, what the container runs; health.ts, what its health check runs
  scripts/                 # build.mjs, `next build` with its telemetry off; dev.ts (section 11)
  Dockerfile  Dockerfile.dockerignore  compose.yaml  compose.app.yaml  Caddyfile  .env.example  .env.development  .env.production  settings/
  README.md                # section 10's steps, until part 10 writes a guide in docs/
  docs/                    # design.md and development.md
  test/                    # plain/, database/, browser/, container/ (section 11)
```

- The package is `@leafpeek/official-web-app`. It takes `@leafpeek/web` as a copy ("Apart from the library").
- **The session program has no build step.** Node 24 runs TypeScript files itself; that is stable since 24.12 [8]. So `engines.node` of
  `official-web-app/package.json` is `>=24.12 <25`. Imports name the `.ts` ending, which Next.js also accepts (tried).
- `web/next-check/` stays: it is the library's own check that Next.js builds a page with it.

### 2. The programs, and how a sign-out reaches an open page

| Program | Port in the container | What it does |
|---|---|---|
| Caddy | 80 and 443, the only ones published | the certificate; `/ws` to the session program, the rest to Next.js |
| Next.js (`next start`) | 3000 | pages, sign-in, sign-out, renewing a session |
| the session program | 3001 | the WebSocket at `/ws` |
| Postgres | 5432 | accounts and sessions |

**The channel from Next.js to the session program is Postgres**, one of the parent's two choices. Next.js changes the rows, and the session
program looks at them. There is no port or file that a host process could reach, and a host process has no database password.

**The look.** Every 2 seconds the session program asks Postgres one question: which of my open sessions are still good? A session is good when
its row exists, it has not expired by Postgres's clock, and its account is not being deleted. This also covers rows deleted by hand.

**Each WebSocket carries one time: when its session was last known to be good.** At first that is the moment its opening check began (section 6).
After each good look that asked about it, it is the moment that look began.

The exact rule:

1. A look begins 2 seconds after the last one began. It is asked even when no WebSocket is open.
2. A look that has no answer 1 second after it began has failed, and a late answer is ignored. The second includes making a connection. A look that
   ends in an error has failed too. After a failed look the next begins a quarter of a second later, on a new connection.
3. After a good look, a WebSocket is closed with 4401 when its session **was in the question** and is not in the answer. One that opened after the
   question was sent is left alone; the next look asks about it.
4. **When 4 seconds have passed since a WebSocket's session was last known to be good, it is closed with 1013.** When 4 seconds have passed since the
   last good look began, new ones are refused with 503 until a look is good again.
5. A closed WebSocket whose browser does not confirm within 0.9 seconds is cut. Nothing is read from it or sent to it after the close.

So a WebSocket lives at most 5 seconds after its session ended, whatever the database does: answers, refuses, or says nothing at all. Tried as a
simulation of 1.4 million sessions with random delays and silences: the close came at most 4.00 seconds after the end, and rule 5 adds 0.9. (Rule 5
said 1 second at first. The timers of the real program are a few thousandths late, so both together came to 5.003 seconds.)

**How many missed answers close everybody: two, not one.** One missed answer can be a single dropped connection, and there is time for a second try,
which has at least three quarters of a second. There is no time for a third: it would end after the 4 seconds, and the promise of 5 would be broken.

**Why not Postgres's notices** (`LISTEN`/`NOTIFY`), which this spec used before its review. A listening connection can hang without a sign,
so it would need a question every 2 seconds anyway. That question alone keeps the 5 seconds, with no trigger, no second way to fail and no
timer for expiry. It costs one small query every 2 seconds.

Tried, with a stand-in between the program and Postgres that stops passing bytes: the question fails after 1 second, the connection is dropped,
and the next one works once the bytes pass again.

### 3. Settings and secrets

Settings are environment variables. In Compose they come from `official-web-app/.env.production`, which Git tracks and which holds no secret, and from
`official-web-app/.env.production.local`, which Git ignores (the owner, 2026-12-22; `official-web-app/docs/design.md`, "Settings files").

| Setting | What it is | The start stops unless |
|---|---|---|
| `LEAFPEEK_ADDRESS` | the server's public address; Compose makes it from `LEAFPEEK_DOMAIN` | it is `https`, or `http` on `localhost`, and **equals its own origin** (below) |
| `LEAFPEEK_SECRET` | signs the cookies | it is 64 hexadecimal digits, at least 8 of them different |
| `LEAFPEEK_DATABASE` | the database's address; Compose makes it from `LEAFPEEK_DATABASE_PASSWORD` | its password passes the same rule and is not `LEAFPEEK_SECRET`; for a database on `localhost`, any password or none. Nothing follows the database's name: what stands after a `?` would win over the password's rule and over our limits on time (read in `pg`) |
| `DISCORD_CLIENT_ID` | from the operator's Discord application | it is 17 to 20 digits |
| `DISCORD_CLIENT_SECRET` | the same | it is at least 20 characters with no space |
| `LEAFPEEK_SESSION_ADDRESS` | only for development: where the page finds the WebSocket | absent, or `ws://localhost:<port>/ws` |

- **The address must equal its own origin**: `new URL(address).origin === address`. Browsers send the origin in small letters with no path and
  no usual port, and the server compares it character for character. `https://Play.Example`, `https://play.example/` and
  `https://play.example:443` are each refused with: "LEAFPEEK_ADDRESS must be written as https://play.example. In Docker it comes from
  LEAFPEEK_DOMAIN: use small letters and nothing but the domain." The sentence shows the corrected address, which is no secret.
- Both programs and the migration step call the same `readSettings()`. On a problem it writes one line for each setting, with its name and what to
  do (`openssl rand -hex 32`), never a secret's value, and the program ends with code 2.
- The pattern of the local file, `settings/env.production.local`, leaves every secret empty, and Compose refuses an empty one before any container starts.
- **Better Auth reads variables of its own**, some of which win over our settings (`BETTER_AUTH_SECRETS`) or widen them
  (`BETTER_AUTH_TRUSTED_ORIGINS`). The start stops if any variable beginning with `BETTER_AUTH_` is set.
- Settings are read when a program starts, not when a module loads: `next build` loads every route and has no secrets (tried).
- **Next.js does not stop when its start hook throws**: it stays up and answers 500 (tried). So `instrumentation.ts` ends the process itself.

### 4. Sign-in, and what is closed off

**The player's way.** `/sign-in` has one button, a form that posts to `/sign-in/start`. The server answers with a redirect to Discord. Discord
returns the player to `/api/auth/callback/discord`, and the server sends them to `/`.

**Only five functions can be reached**, each through a route of ours: start a sign-in, the callback, read a session, sign out, and
end all sessions. The library's general route (`/api/auth/*`) is not mounted. Without this, `/api/auth/list-sessions` would hand every session's
token to a script on the page (tried on the library alone).

**The start's request to the library is written by the server**, never copied from the browser. The library takes extra Discord scopes, and a
return address, from whoever asks (source [5], tried: a request asking for `email` and `guilds` got them).

**The cookies' names.** Browsers accept a cookie whose name begins with `__Host-` only from this host, over HTTPS, for the whole site. Better Auth
puts `__Secure-` in front of every name when the address is `https`, so a name set the obvious way becomes `__Secure-__Host-…`, which browsers do
not treat as a `__Host-` name (tried). Three settings under `advanced` give the right names:

| Setting | Why |
|---|---|
| `useSecureCookies: false` | despite its name, all it decides is whether `__Secure-` is put in front and what `Secure` is when nothing else says (source [5], `createCookieGetter`) |
| `defaultCookieAttributes: { secure: true }` | marks every cookie `Secure` |
| `cookiePrefix: "__Host-leafpeek"` | the front of every cookie's name, also of those a later version adds |

Tried with the address `https://play.example`: the cookies are `__Host-leafpeek.state` and `__Host-leafpeek.session_token`, each with
`Path=/; HttpOnly; Secure; SameSite=Lax` and no `Domain`. Headless Chrome kept the session's cookie over `https` and showed the player's name. The
library's documents describe the prefix and not this use of `useSecureCookies` [6], so criterion 4 checks the result at each update.

**Other settings of the library that matter:**

- `accountLinking` off: a Discord account is found by its id, never by an e-mail address.
- Name and picture are refreshed at each sign-in. The library needs a value in `email`; it is `<Discord id>@discord.invalid`, as its own documents
  advise [6], and no page shows it.
- The cookie cache is off, so a session is always read from the database.
- The origin check is set on by name. By default the library turns it off when `NODE_ENV` is `test`.
- **Its limit on requests is off by name**, and so is its reading of addresses (section 9).
- Telemetry is off by name (it is off by default [10]).
- Its own check of the tables is off (`validateSchema: false`). It runs at the first request and keeps a bad answer until the next start, so a table
  that is out of reach at that moment would stop every sign-in for good (seen in the test). Our migration number does this work.
- Errors are thrown to our route (`onAPIError.throw`), for the reason in section 7.

**Against an attacker:**

| Attack | What stops it |
|---|---|
| Another site starts a sign-in or a sign-out | every `POST` needs an `Origin` equal to `LEAFPEEK_ADDRESS`, character for character; missing or `null` is refused with 403 |
| Signing a player in to the attacker's account | the callback's `state` must match a signed cookie of the same browser, and works once (tried: a replay and a missing cookie are both refused). The library looks it up and deletes it in two steps, so eight at the same moment all passed; our function ends one attempt only once at a time |
| Sending the player to another site afterwards | the return address is always `/`; nothing in a request can change it |
| Text planted on the sign-in page through its address | the page knows the fixed list of codes in section 5 and shows its own sentence for any other |
| Planting a cookie from a neighbouring subdomain | the `__Host-` names, **and our own reading of the `Cookie` header**. The library strips the byte `A0` from a name and a browser does not, so a planted `<A0>__Host-leafpeek.session_token` signed a visitor in to the attacker's account (tried, Chromium 159). One function gives the library only the cookies whose name begins with `__Host-leafpeek.` after ordinary spaces, and none whose name comes twice. The session program reads its cookie through the same function |
| Reading the cookie from a script | `HttpOnly` |
| A forged or stolen token | the cookie is signed with `LEAFPEEK_SECRET`; a token read from a copy of the database is useless without it |
| Filling the log, partly with words of one's own, or holding connections for ever | Next.js wrote up to 1.9 KB for each request that names a "server action" (in the header `Next-Action` or in a `multipart/form-data` form), for `TRACE`, and for an address that is none; and it never answered nor ended a request for a WebSocket at an unknown address. `official-web-app/app/only-ours.ts` comes before Next.js: such requests get 404 and no line, and such connections are ended (tried) |
| A forged `Host` or `X-Forwarded-Host` | the server builds addresses only from `LEAFPEEK_ADDRESS` (tried) |
| Showing the site inside another | `frame-ancestors 'none'` |

**Response headers**, on every page: `Content-Security-Policy: frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'
https://discord.com`, `Referrer-Policy: same-origin`, `X-Content-Type-Options: nosniff` and `Cache-Control: no-store`. Two of these are easy to get
wrong (both tried in Chrome): without `https://discord.com` Chrome blocks the redirect after the form, and `no-referrer` makes the form's `Origin`
read `null`, so sign-in is refused. A rule for scripts comes with part 4, when pages first show data from plugins.

**Never cached.** Every page and every answer of a route says `Cache-Control: no-store`, set in `next.config.mjs` for all addresses but
`/_next/static/`. Next.js uses its own value for a page that does not exist, which also holds `no-store` (tried). The files under `/_next/static/`
hold nothing about a player, and their names change with their content.

**Known gap.** Discord supports PKCE, a second proof that ties the code to the browser that asked, but the library's Discord provider does not send
it (source [5]). The signed `state` cookie and the client secret remain. An attacker would need to steal a code on its way back over HTTPS.

### 5. Sessions, pages and routes

| Address | What it does |
|---|---|
| `GET /sign-in` | the button, or a redirect to `/` when signed in |
| `POST /sign-in/start` | starts the sign-in; a redirect to `/` when already signed in |
| `GET /api/auth/callback/discord` | ends the sign-in |
| `GET /` | "Signed in as <name>", "Sign out" and "Sign out everywhere"; a redirect to `/sign-in` when not signed in |
| `POST /sign-out`, `POST /sign-out/everywhere` | end this session, or all of the account's; then `/sign-in` |
| `POST /session/renew` | renews the session and its cookie, and answers 204; 401 when there is no session |
| `GET /health` | "ok" with 200, or 503 when the database does not answer; nothing else |

**How long a session lasts.**

- **7 days** from the last renewal. It is renewed at most once a day, when a page is opened. A page's own drawing cannot set a cookie, so a small
  script on `/` calls `/session/renew`.
- **Only `/session/renew` renews.** Every other read of a session passes the library's `disableRefresh: true`; all of them go through one function. Else
  drawing `/` renews the row, `/session/renew` finds nothing to do and sends no cookie, and the browser drops its cookie after 7 days in spite of daily
  use (tried, both ways).
- **90 days at the latest**, however often it is renewed. The library has no such setting. A trigger in Postgres, a rule run at each change of a
  row, holds `expires_at` to at most 90 days after `created_at`, keeps `created_at` as it was, and
  takes none in the future. No version of the library can go round it. It counts 2160 hours: `interval '90 days'` is an hour more or less where the clocks
  changed in between (seen in the test).
- Tried: a session renewed on day 88 got 2 days and not 7. When it ends, the look closes its WebSockets, and the page goes to `/sign-in`.

**Signing out.**

- **The library's sign-out hides a database error**: it answers 200 and removes the cookie, while the session stays in the database (tried). So our
  own function deletes the rows first, and only then lets the library remove the cookies. When the deletion fails, the cookie stays, and the page says
  so.
- **"Sign out everywhere" ends every session the account has at that moment.** It does not stop a sign-in that is under way in another browser: that
  one ends as a new session. Whoever finishes it is signed in to that Discord account and could begin again a second later, so refusing it would
  protect nothing. The page says beside the button: "This ends every sign-in of this account that is open now."
- After signing out, pressing "Sign in" returns with the same Discord account, with no question: `prompt=none` makes Discord skip its page for a
  player who has allowed the application before [18] (documented, not yet seen: see below). To use another account, a player changes it at Discord first.

**Discord's page: `prompt=none` stays**, which is what the library sends by itself.

- **What Discord documents** [18]: `prompt` "controls how the authorization flow handles existing authorizations". For a player who has allowed the
  application, `none` skips the page and `consent` asks again.
- **What it does not say**: what `none` does for a player who has never allowed it, and which word comes back when a player cancels.
- **What the real Discord did** (the owner, 2026-12-22, with a link and no server of ours): the first time it showed its page, which asked only for the
  username, avatar and banner. Cancel came back with `error=access_denied`, and with `error_description`, `state` and `iss`. So `none` stays, and so does
  the word for Cancel.
- **Not proven: that Discord skips its page the next time.** It asked again the second time, probably because nobody had exchanged the code of the first. The
  QA plan's first scenario checks it with the real server.
- `consent` is the only other documented value, and would ask every player at every sign-in. It is one line in `official-web-app/shared/sign-in.ts`, and criterion 5
  names the value.

**A sign-in that takes too long makes no session.** The library's requests to Discord have no time limit, so ours is 15 seconds for the whole
callback. One moment decides, in the hook before a new session:

- If the limit has passed, the page has already said that Discord is not answering. The hook refuses, and no session is made, however late Discord
  answers (tried).
- If it has not, the hook stops the limit's timer, and the sign-in goes on to its end. After that only Postgres is asked, and each question has its own
  limit.

**What a page shows when something fails.** Our callback route turns the library's code into one of ours and drops Discord's own text.

| What happened | The page says |
|---|---|
| The player pressed Cancel at Discord | "You did not finish at Discord, so you are not signed in." |
| The attempt is older than 5 minutes, was used before, or began in another browser | "This sign-in took too long or was used already. Press the button to begin again." |
| Discord refuses the code | "Discord did not accept this sign-in. Press the button to begin again." |
| Discord refuses the server's id or secret | "Sign-in is not set up correctly on this server. Please tell the person who runs it." |
| Discord cannot be reached, fails, answers with something else, or takes over 15 seconds | "Discord is not answering. Try again in a few minutes." |
| The account is being deleted | "This account is being deleted. Try again later." |
| The database is away | "The server cannot reach its database. Try again in a minute." |
| Signing out failed | "You are still signed in, because the server cannot reach its database. Try again in a minute." |
| Anything else | "Sign-in did not work. Try again." |

The 5 minutes are the life of the `state` cookie in the browser. The attempt's row is good for 10, which the library fixes.

The library gives the same code for a refused code and a refused secret. They differ only in what it hands to our log function: Discord's word
`invalid_client` or `invalid_grant` (tried; the real Discord answered a made-up application with status 400 and `invalid_client`). `finishSignIn`
takes that word for its own request only. If a later version stops handing it over, the player sees the last sentence and criterion 8 fails.

**While the database is away.**

- Every question to Postgres has a limit of 5 seconds, so no page hangs. The session program's questions have 1 second.
- **Postgres has the same limit** (`statement_timeout`). With only the program's own, Postgres goes on with a question that nobody waits for: 8 blocked
  questions were all still there after 8 time-outs, and none with both limits (tried). The migration step has neither, since a migration may be slow.
- **A connection whose question got no answer is given up.** The library gives it back to the pool as if it was well, and every later question on it
  would wait behind the first one, also when Postgres answers again on new connections (seen in the test).
- `/` and `/sign-in` are drawn with the sentence of the table and a "Try again" link, and with status 200: a Next.js page cannot choose 503.
  Neither shows a name, and nobody is sent to `/sign-in`, since the player may well be signed in.
- The `POST` routes send the player back to the page they came from, with the sentence. `/session/renew` and `/health` answer 503.
- A page that is already open stays as it is. Its WebSocket is closed with 1013, and it connects again when it can.

**The page's script** renews the session and opens the WebSocket. On code 4401 it goes to `/sign-in`, so a second tab is signed out too. On any other end it tries again,
after 1 second, then 2, and so on up to 30. A refused opening gives a page no reason, so before each new try it asks `/session/renew`, and goes to
`/sign-in` on 401.

The pages use the library's look and components. Next.js's image service is off
(`images.unoptimized`) and answers 404 (tried). Several of Next.js's worst advisories this year were in it [11].

### 6. The WebSocket

The session program answers `/health` from its last look (200, or 503 when the last good one began 4 seconds ago), and 404 to every other ordinary request. An opening request is checked in this order,
before any upgrade:

1. the path is `/ws`, else 404;
2. `Origin` equals `LEAFPEEK_ADDRESS`, else 403 (missing and `null` included);
3. the last good look began at most 4 seconds ago, else 503;
4. the cookie belongs to a live session of an account that is not being deleted, else 401; 503 when the database does not say **within 1 second**.

Just before the upgrade the program looks at the clock: when check 4 began more than 1 second ago, or check 3 no longer holds, the answer is 503. A
session that ends between the check and the upgrade is then found by section 2's rule, whose 4 seconds begin with check 4. (Repeating check 3 alone is
not enough: looks that never asked about this session can be good all the while. In the simulation such a WebSocket lived for over 8 seconds.)

| Close code | When |
|---|---|
| 4401 | the session ended: signed out, expired, or the account is being deleted |
| 1008 | the client sent a message. Part 4 defines the first ones |
| 1001 | the server is stopping |
| 1013 | its session was not confirmed for 4 seconds (section 2) |

- A message may be at most 1 KB until part 4 sets its own size. A longer one, or what is no message at all, is closed by `ws` with its own code (1009, 1002).
- A failed look is logged once, and once more when a look is good again: with four tries a second, a line for each would fill the log.
- When Postgres comes back only on new connections, an opening can meet an old one that stays silent. It gets 503 after its second, that connection is given
  up, and the page's next try works.
- The check never renews a session, so an open WebSocket alone does not keep a player signed in.

### 7. What is logged

- **Logged**, to standard output, one line each: start and stop, the migrations applied, a failure with the error's name and code, and refused
  sign-ins and openings with their reason.
- **Never logged**: a cookie, a token, `state` or `code`, a secret, a Discord id or name, a client's address, a query string. An account appears by
  its random id only.
- **A wrong Discord id or secret** gives the operator this line at each try: "Discord refused this server's id or secret (invalid_client). Copy
  DISCORD_CLIENT_ID and DISCORD_CLIENT_SECRET again from Discord's developer portal into official-web-app/.env.production.local, and start the server again."
- A wrong redirect address in the portal cannot be seen by the server, since Discord shows its own error page and nobody comes back. The local file
  says so.

Two places leak by default, and both are closed (tried):

- **The library's router prints database errors whole.** Postgres puts the failing row in its error's `detail`, and that row holds the sign-in's
  `state`. With `onAPIError.throw`, our routes catch the error and log only its name and code. Pages read the session through one function that does
  the same, because Next.js too prints what a page throws.
- **The library's log lines** quote addresses that a client sent. Its `logger` is ours, and writes only the first text, up to a colon or a line's end,
  and an error's name and code.

Postgres is started with `log_error_verbosity=terse` and `log_min_error_statement=panic`, so its own log holds no rows and no statements. Caddy
writes no access log unless asked to. It does log each request that fails, with the client's address and the whole query, `code` and `state` among it; the
Caddyfile takes that part out (tried with the server stopped).

### 8. The database

`pg`, and numbered SQL files. The library takes our own tables, under our own names [7]. Part 2 has one file, `0001-accounts.sql`:

| Table | Holds |
|---|---|
| `accounts` | `id` (random), `name`, `picture`, `email` (the made-up one), `deleting_since`, times |
| `discord_identities` | the Discord id and its account; one row for each Discord id |
| `sign_in_sessions` | the token, its account, when it was made and when it expires, with the 90-day trigger |
| `sign_in_attempts` | the `state` of a sign-in under way, deleted when it is used |
| `migrations` | the number and time of each file applied |

- Columns the library writes but we do not want (Discord's tokens, scope, a password, an address, a browser's name) exist and carry a check that they
  are empty. If a later version of the library went round our hook, sign-in would fail rather than store them. `email` has a
  check too: it must end in `@discord.invalid`.
- Ids are UUIDs made by the database, which the library expects on Postgres (tried). They hold only lower-case letters, digits and dashes, so they
  are safe as folder names on every system.
- Sessions and Discord identities go when their account's row goes (`on delete cascade`, tried).

**Migrations.** `migrate.ts` takes a session-level advisory lock, then applies every file not yet in `migrations`, with their rows, **in one transaction
for all of them**. So a failed update leaves the database exactly as the older version knows it, also when the first of two files worked (tried).
Postgres frees the lock if the program dies [12]. Two started at once apply each file once (tried). On a database that is ahead of its files the step changes nothing and ends
as the programs do (below). Files are never edited once merged.

**Each program checks the number at its start.** If the database is behind or ahead, it says "The database is at 0, this program expects 1." and ends
with code 2. When the database cannot be asked at the start, the program ends with code 1 and logs the error's name and code.

**Old attempts.** The migration step deletes attempts and sessions that expired more than a day ago. The library deletes the attempts it meets.

**Deleting an account.** Part 8 builds the button, the folders and the order of the steps. Part 2 settles and tests what they rest on:

- Setting `deleting_since` closes the account's WebSockets within 5 seconds, refuses new ones, treats its sessions as signed out, and refuses a new
  sign-in with its own sentence (tried: the hook before a new session refuses with a code, and the library hands that code on).
- Deleting the `accounts` row removes every row about the player.
- The check is made at each use of a session, not only at sign-in, so a sign-in at the same moment as the mark gains nothing.
- Going back to a backup brings back an account that was deleted after it. The parent asks part 10's documents to say so.

### 9. The container, Compose and the proxy

**The image** is built from `node:24.24.0-trixie-slim`, in two stages: the build, then the built server with the packages it runs on. It sets
`NEXT_TELEMETRY_DISABLED=1` and `NODE_ENV=production`, holds no secret, and runs as a user of its own, `leafpeek-app`.

**The library is built first**, in the build stage, with the root's own packages (`npm ci --ignore-scripts`, then `npm run build`). No file of that install goes
into the image but the library's copy among the app's packages.

**The app's packages are installed with `npm ci --ignore-scripts --omit=dev --omit=optional` in `official-web-app/`.** Without the second `--omit`,
Playwright would be in the image, because Next.js names it as an optional companion. That option also leaves out `sharp`, a picture library in C
that only the image service uses. Tried: 52 packages and 251 MB instead of 127 and 449, and `next start` served the pages.

**`container/start.ts`** checks the settings, runs the migrations, then starts both programs. When either ends, or the container is asked to stop, it
stops the other and ends with the first one's code, and Compose starts the container again. Asked to stop, it ends with 0. A program that has not stopped
after 7 seconds is ended by force, since Next.js took 18 with a sign-in that waited for Discord. Part 3 puts the launcher in front of it.

**The health check** runs `container/health.ts`, which asks `/health` of both programs and ends with 0 only when both are well.

**Compose** starts three services: `proxy` (built from `caddy:2.11.9`), `server` and `database` (`postgres:18.7`). Before the database, `settings` runs once.

- **`settings` runs `container/settings.ts`** from the server's image, with no network, and ends. The database starts only when it ended with 0. Postgres keeps
  the password of its first start, so a bad one was kept although the server refused it (found by the review).
- **The Caddyfile is inside the proxy's image**, and `caddy validate` reads it during the build. When it was lent to the container as a file, Compose saw no
  change in it, and an update said DONE while the old rules went on (found by the review).

- **Two networks.** `front` holds the proxy and the server; `back` holds the server and the database and has no way out. The proxy cannot reach the
  database (tried).
- **The proxy's address is fixed** at 172.31.250.2 on `front` (a network of 8 addresses). `LEAFPEEK_NETWORK` gives other first three numbers, for a
  computer where these are taken. It held through a restart and a full stop and start
  (tried).
- **The proxy and the server must share only that one network.** When they shared two, the proxy's requests came from the other network's address,
  and the fixed one was never seen (tried). A comment in the file says so, and a criterion checks it.
- **Addresses that Docker gives out come from the upper half** of `front`. Else the server could get the proxy's when it starts first.
- **The proxy does not wait for the server** (`depends_on`). Docker would then also stop them one after the other, and a waiting sign-in would hold up both:
  more than 10 seconds.
- **`compose.yaml` names the time to stop**, 10 seconds for the proxy and the server and 30 for the database. Without it Docker 29.8.1 ended them by
  force after 3 (seen in the test).
- The volumes are the database, and Caddy's data, which holds the certificate's key.
- Docker keeps at most 50 MB of log for each container.

**Headers.** Caddy ignores the `X-Forwarded-*` headers a client sends and writes its own [13] (tried). It passes `Forwarded` and `X-Real-IP` on
unchanged, so the Caddyfile removes both. Ports 3000 and 3001 are published nowhere. Caddy also sends `Strict-Transport-Security` for a year, except
when the domain is `localhost`.

**No limit on requests until part 5.** Nothing in part 2 reads a client's address or counts requests. On the Mac's Docker Desktop, Caddy saw every
client as 172.31.250.1 (tried), so with the library's own limit three requests in 10 seconds would have shut out everybody. The same is believed of
players who reach a Linux server over IPv6, since the network has only IPv4 (not tried). Part 5's plan must settle this before it counts by address.

### 10. For an operator: starting, and taking a new version

`official-web-app/README.md` holds these steps, ready to copy, until part 10 writes a guide in `official-web-app/docs/`. They are for a person who is not a developer.

**Not on the open internet yet.** The steps begin with this warning: "Do not open this server to the internet yet. It has no limit on requests: a stranger
could fill its database and make it ask Discord so often that Discord refuses it. Use the domain `localhost`, on your own computer." Part 5 takes it out.

**From nothing to signed in**

1. Have a computer with Docker. From part 5 on, also a domain that points to it, and ports 80 and 443 open to the internet.
2. In Discord's developer portal, make an application. Add the redirect `https://<domain>/api/auth/callback/discord`. Copy its id and secret.
3. Get the repository with `git clone`. Copy `official-web-app/settings/env.production.local` to `official-web-app/.env.production.local`.
4. Fill in the domain, the id and the secret, and two outputs of `openssl rand -hex 32`.
5. Run `docker compose -f official-web-app/compose.yaml up -d --build --wait`. It returns when every service is healthy.
6. **If it says that a container is unhealthy, or ends with an error, run `docker compose -f official-web-app/compose.yaml logs settings server`.** The last lines say
   which setting is wrong and what to do.
7. Open `https://<domain>/` and sign in.

Step 6 is needed because Compose itself does not show the sentence: it says only that `settings` "didn't complete successfully", or that a container is
unhealthy.

With the domain `localhost`, Caddy makes its own certificate, and the browser warns once.

**How an operator learns of a new version.** The server never asks an outside address by itself. The steps say:

- On LeafPeek's GitHub page, choose **Watch**, then **Custom**, then **Releases**. GitHub then sends an e-mail for each release [9].
- Without a GitHub account, follow `https://github.com/brocef/LeafPeek/releases.atom` in any feed reader.
- A release that fixes a security fault of the server has a title that begins with "Security:".
- `git describe --tags`, in the repository's folder, says which version is there now.

**Taking a new version.** In a terminal on Linux or macOS, in the repository's folder, change the first line to the new version's tag and paste the whole
block:

```
NEW=v1.2.0
! git show-ref -q --verify "refs/heads/$NEW" &&
BACKUP=~/leafpeek-backups/$(date +%Y-%m-%d-%H%M%S)_$(git describe --tags --always).sql &&
mkdir -p ~/leafpeek-backups && chmod 700 ~/leafpeek-backups &&
docker compose -f official-web-app/compose.yaml exec -T database pg_dump -U leafpeek leafpeek > "$BACKUP.unfinished" &&
mv "$BACKUP.unfinished" "$BACKUP" &&
echo "The backup is $BACKUP" &&
git fetch --tags &&
git checkout -q "$NEW" &&
docker compose -f official-web-app/compose.yaml pull --ignore-buildable &&
docker compose -f official-web-app/compose.yaml build --pull &&
docker compose -f official-web-app/compose.yaml up -d --wait &&
echo "DONE: the server is now $NEW" ||
echo "STOPPED: if a line above says 'The backup is', go back with the next block. If none does, nothing was changed."
```

- **A branch is refused**: after `git fetch`, the local `main` is still the old one, and the block said DONE.
- `&&` runs a line only when the one before it worked, so nothing runs after a failure, and the last line says which of the two it was.
- The backup is a file with a date of its own, outside the repository, and its name ends in the version it belongs to. A half-written one keeps the
  ending `.unfinished`. No run writes over an older backup.
- Players stay signed in; open pages connect again.

**Going back.** Change the first line to the file that the update named, and paste the whole block:

```
BACKUP=~/leafpeek-backups/2026-12-22-140812_v1.1.0.sql
grep -q "PostgreSQL database dump complete" "$BACKUP" &&
OLD=$(basename "$BACKUP" .sql) &&
git checkout -q "${OLD#*_}" &&
docker compose -f official-web-app/compose.yaml build &&
docker compose -f official-web-app/compose.yaml stop server &&
docker compose -f official-web-app/compose.yaml up -d --wait database &&
{ cat "$BACKUP" && echo "create table public.all_arrived ();"; } | docker compose -f official-web-app/compose.yaml exec -T database psql -U leafpeek -d leafpeek -q -1 -v ON_ERROR_STOP=1 -c "drop schema public cascade; create schema public" -f - -c "drop table public.all_arrived" -c "delete from public.sign_in_sessions" &&
docker compose -f official-web-app/compose.yaml up -d --wait &&
echo "DONE: the server is ${OLD#*_} again" ||
echo "STOPPED: nothing after the failed line was run. Check the file's name in the first line and paste the block again."
```

- It serves both cases: an update that stopped, and one that worked and is not wanted. What was stored after the backup is lost.
- The database is put back in one transaction (`-1`): if the file is damaged, the data stays as it was.
- **A backup that is cut off is refused**, by the line that ends every whole one. Before that was checked, one cut off after its rows was put back without
  its keys and rules, and the block said DONE (seen in the test).
- **A backup of which only a part arrives is refused too.** When the terminal was closed midway, Postgres's `psql` took the end of the input for the end of the
  backup, and kept the half (seen in the test). The table `all_arrived` is made by the last line that is sent, and removing it fails when that line is missing.
- **Everybody signs in again.** Else a session that was signed out after the backup would be good again.
- After an update that stopped, go back first and only then try again. Else the next backup would carry the new version's name.

Tried on 2026-12-22, with these blocks but shorter last sentences, in `bash` and `zsh`, on Postgres 18.7 in containers, with a small made-up server and
made-up tables: an update that works; one whose second of two migrations fails; going back after each; a file that is missing; a damaged file; a backup
that fails. Each ended as written here.

- The backups hold Discord ids and names, so they are kept as carefully as the server, and deleted after 30 days, as the parent advises.
- **Once a month, run the update block even with no new version**, with the version that is there now. The images are named by version and not by
  fingerprint, and their makers build the same version again with fixes to the system under it. The Node image named here was built again 12 days after
  that Node version.

**How we notice a fault in what we use.** GitHub's alerts alone are not enough:

- GitHub's alerts and `npm audit` know only advisories that GitHub has reviewed [19]. On 2026-12-22 its database lacked all ten advisories of
  2026-11-03 that name Better Auth or its Postgres part, one of them critical, and the last four of `ws`. All are fixed in the versions named here.
- Better Auth fixes only its newest version [3], and brings out several a month [2]. So the sure sign is a new version, not an advisory.

So two things of GitHub's own are turned on, and nothing is built:

1. **Dependabot alerts**, a switch in the repository's settings. It reads as off today.
2. **`.github/dependabot.yml`**, which has GitHub propose new versions once a week as pull requests: the packages that the app runs on together in
   one, and the three images. The library's own npm packages, at the repository's root, are an entry of their own. The jump to a new major version of Node or Postgres is left out, since that needs work by hand.

- A proposal is a notice, not something to merge as it is: the usual review of dependencies applies. It changes the app's own lock file, so nothing of
  the library has to be built again.
- Whoever takes it reads the release notes and the project's own advisories page, runs `npm run test:full` and the container's tests, and decides
  whether a release is due.

### 11. Development and tests

**For a developer**, `npm run dev` in `official-web-app/` migrates a local Postgres and starts both programs on `http://localhost:3000` and 3001. Its settings come
from the environment, or from `official-web-app/.env.development.local` and `.env.development`, and the database is `postgres://localhost/leafpeek` unless one is named. This
works in Chrome, which accepts `Secure` cookies on `http://localhost` and sends them to both ports (tried). Other browsers were not tried for
development; in use the address is always `https`, where the names work in every current browser.

**The ordinary tests stay quick.** They are split by what they need. Each command runs in `official-web-app/`:

| Command | Runs | Needs | When |
|---|---|---|---|
| `npm test` | the plain tests and the type check | Node only | after any change to the app |
| `npm run test:full` | the app's build, then the database and browser tests | Postgres 17 or newer (or Docker), Playwright's own Chromium, `openssl` | after any change to the app or its packages |
| `npm run test:container` | the image, Compose and the proxy | Docker | after a change to the container's files or images, and before a release |

- `test:full` starts one Postgres for the whole run, and each test file gets a database of its own, so files run side by side. With neither
  Postgres nor Docker it fails and says what to install: a skipped security test would look like a passed one.
- **The browser tests run at an `https` address.** A small stand-in for Caddy, made of Node's own `https`, sits in front of both programs with a
  certificate made for the run. The browser is Playwright's own Chromium, without a window, and never the person's Chrome. In it `play.example`, a
  neighbouring host and `discord.com` lead to that stand-in, which plays the made-up Discord's page too, and every other name leads nowhere.
- They run in Vitest, as the database tests do, and share their helpers. `@playwright/test` only drives the browser.

## New packages and images, for the owner's review

Checked on 2026-12-22 at the npm registry [1], Docker Hub [20] and the projects' pages. Each is the newest version of its line. "Brings" counts the other
packages that come with it, on any system. Nothing is merged before the owner agrees to this table.

| Name | Version | Licence | Why it is needed | Brings | Install scripts |
|---|---|---|---|---|---|
| `better-auth` | 1.7.31 | MIT | signing in with Discord, sessions, signed cookies | 20, all MIT, all new | none |
| `pg` | 8.23.1 | MIT | talks to Postgres; Better Auth uses it too | 13 (MIT, ISC), all new | none |
| `ws` | 8.23.4 | MIT | the server's side of a WebSocket, which Node lacks | 0 | none |
| `next` | 16.5.3 | MIT | serves the pages; already here as 16.5.2, only for the check | 65, all here already; 44 are for one system each | none |
| `react`, `react-dom` | 19.3.1 | MIT | draw the pages; already here | 1 (`scheduler`), here already | none |
| `@playwright/test` (tests only) | 1.66.1 | Apache-2.0 | tests in a real browser, which `npx playwright install chromium` fetches once; it is in no package | 2 (Apache-2.0), new | none |
| `@types/pg` (tests only) | 8.23.1 | MIT | lets the type check see `pg` | nothing new | none |
| `@types/ws` (tests only) | 8.18.2 | MIT | lets the type check see `ws` | nothing new | none |
| image `node` | 24.24.0-trixie-slim | MIT (Node); Debian's own | runs both programs | 135 Debian packages, and npm with its parts | does not apply |
| image `caddy` | 2.11.9 | Apache-2.0; Alpine's own | the certificate, and the one door to the outside | 38 Alpine packages, 149 Go modules | does not apply |
| image `postgres` | 18.7 | PostgreSQL License; Debian's own | the database | 255 Debian packages, 7 Go modules | does not apply |

**In all:** 41 packages new to the repository's lock file (36 for the server, 5 only for tests), 10 raised from 16.5.2 to 16.5.3 (Next.js and its parts),
and 3 images. The server's image holds 52 npm packages. The one package in the lock file with an install script, `fsevents`, is there today.

**Things to know**

- `ws` had six high advisories in 2026, the last two on 2026-12-18; 8.23.4 is the first version without them [14]. `pg` has one on record, of
  2018 [15].
- Better Auth had 26 advisories in the last 12 months that name the package itself: 2 critical, 11 high. All are fixed by 1.7.16 or earlier [4]. Most are
  about features this server does not use.
- Next.js 16.5.2 fixed eight advisories on 2026-12-15 [11], so nothing older may be used. 16.5.3 has three small changes and no security fix [16].
  Version 16 is the current major version, which gets fixes until the next one is out [17].
- Better Auth's, Next.js's, React's and Playwright's versions carry the registry's signed statement of the build that made them. Those of `pg`, `ws`
  and the `@types` packages do not.
- Next.js brings `sharp`, whose parts for each system are under the LGPL. It stays out of the image (section 9).
- Versions are written exactly, without `^`, for `next`, `better-auth`, `pg`, `ws` and the images.

**Looked at and left out**: a migration tool (our own step is about 40 lines), a log package (one function), a package that runs TypeScript (Node
does), a package that checks settings (six rules), and Better Auth's own command-line tool.

**`web/next-check` stays**, with the Next.js version of the library's own lock file. This spec had it removed at first.

## Acceptance criteria

Each is a test unless it says otherwise. The word in brackets says which command of the app runs it: *plain* (`npm test`), *database* or *browser* (`npm run
test:full`), *container* (`npm run test:container`). "The programs" are both programs run as in production. A number after "parent" is the parent's
criterion. No test waits for a fixed time.

**The workspace**

1. [plain; parent 8] `npm test` in `official-web-app/` runs the plain tests and the type check, and passes on a computer where neither Postgres nor Docker nor a
   browser can be found. At the root, `npm ci`, `npm test` and `npm run check:next` pass and install or run nothing of the app. `tests/test_web_library.py`,
   `tests/test_built_app.py` and `tests/test_official_web_app_apart.py` pass.
2. [plain] Only `official-web-app/shared/sign-in.ts` imports `better-auth`, and nothing in `official-web-app/session/` imports `next` (a test reads the sources).

**Signing in and out**

3. [browser; parent 9] In Chromium, at an `https` address: the button leads to Discord's address; after the made-up Discord's answer the page shows the
   name; a second tab shows it too; "Sign out" in the first takes the second to `/sign-in` within 5 seconds without a reload. The browser can reach no address
   but the test's own during the test.
4. [database] With `LEAFPEEK_ADDRESS=https://play.example`, the start sets exactly one cookie, `__Host-leafpeek.state`, and the callback sets
   `__Host-leafpeek.session_token`; every cookie in every answer of every route begins with `__Host-leafpeek.`, has `Path=/`, `HttpOnly`, `Secure` and
   `SameSite=Lax`, and has no `Domain`. In criterion 3, the browser's own list of cookies holds the same name.
5. [database; parent 12] The address the browser is sent to has `scope=identify` and nothing more, also when the request's body and query ask for `email`
   or carry another return address. It has `prompt=none`.
6. [database] After a sign-in, a search of every column of every table finds the Discord id, the name and the picture's address, and finds none of: the
   access token, the refresh token, the browser's name, the client's address. Writing a value in any of those columns by hand is refused.
7. [database] A second sign-in with a new Discord name changes the name and makes no second account.
8. [database] Each failure in section 5's table makes no session and gives its own sentence on the page. The made-up Discord answers with
   `access_denied`, `invalid_grant`, `invalid_client` (with 400 and with 401), 500, HTML in place of JSON, and nothing at all (the test sets a shorter
   limit). `state` is used twice, is missing, and comes with another browser's cookie. The page shows none of Discord's own text, and
   `/sign-in?problem=<script>` shows only the last sentence. **A late answer**: the made-up Discord holds its answer until the page has said that Discord is
   not answering, and then gives a good one. The log says that the sign-in was refused as too late, and there is no session row.
9. [database] After `invalid_client`, the log has section 7's sentence and neither the id nor the secret.
10. [database] `POST` to `/sign-in/start`, `/sign-out`, `/sign-out/everywhere` and `/session/renew` with another site's `Origin`, with `null` and with none is
    answered 403 and changes nothing. A `GET` of each is answered 405.
11. [database] `/api/auth/list-sessions`, `/api/auth/get-session`, `/api/auth/sign-in/social`, `/api/auth/sign-up/email`, `/api/auth/update-user` and
    `/_next/image` are answered 404.
12. [database] Every page and route answers with `Cache-Control` holding `no-store`, signed in and not, on success, redirect and failure. Every page has the
    other three headers of section 4.
13. [database] A session made 88 days ago and renewed now expires 90 days after it was made; one made 91 days ago is signed out. Setting `expires_at` or
    `created_at` by hand to a later time does not go past the 90 days. **Daily use**: with a session due for renewal, `GET /` and `GET /sign-in` leave its row as
    it was; `/session/renew` then moves `expires_at` to 7 days from now and sends the cookie again with 7 days.
14. [database] A sign-in is started in browser B; the account signs out everywhere from browser A; B's callback then arrives. A's session and every older
    one are gone, and B's new one works.
15. [database] With the sessions table out of reach, `/sign-out` keeps the cookie, says that the player is still signed in, and the session still works
    once the table is back.
16. [database] With Postgres stopped, and with Postgres that takes connections and never answers: `/` and `/sign-in` show the database sentence within
    10 seconds and no name; `/session/renew` and `/health` answer 503; the output holds no stack of an error. When Postgres is back, the same cookie shows the
    name with no restart. With the sessions table locked, eight requests for `/` show the sentence, and then no question of theirs is left running in
    Postgres (`pg_stat_activity`).

**The WebSocket**

17. [database; parent 10] An opening request is refused without an upgrade, with the status of section 6: no cookie, a forged one, an expired session, a
    signed-out one, an account being deleted (401); another site's `Origin`, `null`, none, and the address with another port (403); another path (404).
    With a session and the right `Origin` it opens.
18. [database; parent 11] Two WebSockets on one session and a third on another of the same account: signing out closes the first two with 4401 within 5
    seconds and leaves the third open; signing out everywhere closes the third.
19. [database; parent 11] When a session's `expires_at` is moved into the past, its WebSocket is closed with 4401 within 5 seconds. One whose session was
    renewed stays open.
20. [database] A session that ends between the check and the upgrade (a test holds the request there) ends with a closed WebSocket within 5 seconds.
    When the check's answer is held for longer than 1 second, the request gets 503, though the session is good.
    **A WebSocket that opens while a look is waiting for its answer** (a test holds the answer) is still open after that answer and after the next look.
21. [database] **A database that goes silent.** The session program reaches Postgres through a stand-in that the test tells to stop passing bytes, with every
    connection left open. A session's row is then deleted. Its WebSocket and every other are closed with 1013 within 5 seconds of the deletion, and a new
    one gets 503. When the bytes pass again, a good session's WebSocket opens, with no restart. **One missed answer**: the stand-in swallows the answer to one
    look and passes everything after it; no WebSocket is closed, and the next look is good.
22. [database] **A look that fails.** The test renames the sessions table, so that the question is answered with an error. The same as criterion 21, with
    the same times.
23. [database] A client that never confirms a close is cut 0.9 seconds after it (the test allows half a second more), and is sent nothing more. Also when
    Postgres goes silent, less than 5 seconds pass from the end of the session to the cut.
24. [database] A client's message closes its socket with 1008, and other sockets stay open.

**Settings, the database and logs**

25. [plain for the rules, database for the programs] For each rule of section 3's table, each program and the migration step end with code 2, name the
    setting, do not print a secret's value, and answer no request. The same for a variable beginning with `BETTER_AUTH_`. `https://Play.Example`, a slash at
    the end and `:443` are each refused with the corrected address in the sentence.
26. [database; parent 13] Two migration steps started at once on an empty database apply each file once. When the first of two new files works and the second
    fails, neither has left a change or a row. Each program, started on a database one number behind and one ahead, ends with code 2 and the sentence
    of section 8, and never answers.
27. [database] Setting `deleting_since` does what section 8 says. Deleting the account's row leaves no row that holds its id or Discord id.
28. [database] With a sign-in, a refused one, a sign-out and a database error at each route (a table renamed by the test), the output of both programs
    holds none of: the cookie's value, the token, `state`, `code`, a secret, the Discord id, the name. Neither does the log of the Postgres the tests
    started, with the settings of section 7.
29. [database] Twenty sign-ins started within a second from one address are all answered with a redirect to Discord: no limit is on.

**The container**

30. [container; parent 14] With a filled `.env.production.local` and the domain `localhost`, section 10's command ends with code 0; `https://localhost/` leads to the sign-in
    page; `/ws` with a wrong `Origin` is refused with 403 through the proxy; the image has `NEXT_TELEMETRY_DISABLED=1`; only ports 80 and 443 are published.
31. [container] With an empty secret, no container starts. With a Discord id of letters, the command ends with a code other than 0, and `docker compose
    logs settings server` holds the sentence for `DISCORD_CLIENT_ID`. `official-web-app/README.md` holds both commands exactly as section 10 has them, and its warning about the
    internet stands before the first step.
32. [container; parent 15] In the server's container, a process of the user `nobody` with an empty environment cannot read the environment of any of the
    server's processes, cannot use Postgres without the password, and ends no session by any request to ports 3000 and 3001. The session stays signed in.
33. [container] A request with its own `X-Forwarded-For`, `Forwarded` and `X-Real-IP` reaches the server with only Caddy's `X-Forwarded-For`, from the proxy's
    fixed address, also after `docker compose down` and `up`. The image's files and history hold none of the secrets in `.env.production.local`, and the image holds neither
    Playwright nor `sharp`.
34. [container] When either program is ended, the container ends and is started again. `docker compose stop` ends within 10 seconds, and open WebSockets
    get 1001.
35. [container] Section 10's two blocks, taken out of `official-web-app/README.md` and changed only in their first line, are run in a clone made for the test, with
    a home folder of its own and a player who is signed in:
    - to a version with one more migration: the end is DONE, the backup holds the account, and the player is still signed in;
    - to a version whose second of two new migrations fails: the end is STOPPED and the database is at its old number. Going back ends with DONE, the old
      version answers, the account is there, and the player must sign in again;
    - going back from the version that worked: the same, and the new version's table is gone;
    - with the database stopped, the update ends with STOPPED, the version is unchanged, and the earlier backups are byte for byte as they were;
    - with a damaged backup, going back ends with STOPPED and the accounts are still there.

**By a person**

36. The owner signs in with the real Discord (QA plan, scenario 1). No test can show that Discord's own page asks for nothing but the name and picture.
    A real Discord application has shown what a new player sees with `prompt=none` (2026-12-22, section 5). What a player sees the second time is left to scenario 1.
37. The owner agrees to the table of packages and images before the merge.

## Risks

- **Better Auth needs steady updates**, and only its newest version is supported. Section 10 says how we notice and how an operator takes one. An operator
  who does neither runs old sign-in code; nothing in the server can prevent that. What is closed off in section 4 lowers how many faults matter.
- **An update could store more, or open more.** Criteria 4, 6, 8, 11, 13 and 28 are written to fail then, and versions are pinned.
- **There is no limit on requests before part 5.** A stranger can add rows of attempts and cause requests to Discord without end, and Discord may refuse a
  server that asks too often. The server should not be public before part 5; the operator's steps begin by saying so (section 10).
- **A database that is silent for about 2 seconds at a bad moment closes every WebSocket**, because two looks then miss their answer. Nobody is signed
  out, and the pages connect again by themselves. From part 4 on, a share must outlive this; the parent's 60-second grace does.
- **Going back loses what was stored after the backup**, and signs everybody out (section 10).
- **Changing `LEAFPEEK_SECRET` signs everyone out**, and is the right thing to do if it leaks. The local file says so.
- **A database password that is changed only in `.env.production.local`** does not change it in an existing database, and the server cannot connect.
  The local file says so.
- **Discord down** means nobody new can sign in. Sessions go on.
- **`npm test` no longer shows a fault that only the database or browser tests see.** `AGENTS.md` makes `npm run test:full` part of every change to
  `official-web-app/`.

## Assumptions

Changes to the parent's design, each the smallest that works:

1. **No test sign-in provider exists** (criterion 9 of the parent names one). The tests load a stand-in for Discord's answers into the Next.js process
   from `official-web-app/test/`. So the real Discord settings are what is tested, and the shipped server has no switch that could be left on.
2. **The channel is Postgres**, read every 2 seconds rather than announced by `LISTEN`/`NOTIFY`. The parent's criterion 15 is therefore checked as
   criterion 32: no password, no channel.
3. **`npm test` does not build the app.** `npm run test:full` does (the first review's eighth fix). The parent's criterion 8
   asked for the build, and was changed on 2026-12-22 to say this.
4. **Python, LeafPeek and the pool are not in the image yet.** Nothing in part 2 runs them. Part 3 adds them with the launcher.
5. **The proxy's address is fixed, but no setting names it yet.** Only part 5 reads it.
6. **Sign out everywhere** has a button here, since the parent's criterion 11 needs it.
7. **The picture's address is stored** as the parent says, though no page of part 2 shows it.

Not known: whether Discord skips its page for a player who has allowed the application before (section 5). The QA plan's first scenario checks it. If it does
not, signing in still works, with one more press at each sign-in.

## Choices for the owner

| Choice | Recommendation |
|---|---|
| The packages and images in the table above | agree |
| GitHub's alerts switched on, and `.github/dependabot.yml`, which has a robot of GitHub open pull requests once a week | yes to both; without the second, the ten advisories of section 10 would have gone unseen |
| How soon a security release follows when a fault touches what the server uses. Section 10 promises operators the word "Security:" and no time | aim for 7 days, and promise nothing in writing |
| A server that asks GitHub by itself whether a newer version exists, and tells the operator | no: it would tell GitHub of every server, and the e-mail does the same |

## QA plan

To be posted as the item's `QA plan` comment.

For the project owner. Scenario 1 needs a Discord account and an application made in Discord's developer portal with the redirect
`https://localhost/api/auth/callback/discord`; Docker; and Chrome.

1. **Sign in** (new). If you allowed this application before (the check with the link did), remove it in Discord's settings under "Authorized Apps". Fill in
   `official-web-app/.env.production.local`, start the server as `official-web-app/README.md` says, open `https://localhost/` and accept the
   browser's warning. Press "Sign in with Discord". Expected: Discord shows its page, which does not ask for your e-mail
   address, your servers or anything else beyond who you are. Afterwards the page says "Signed in as" and your Discord name.
   **Then press "Sign out" and "Sign in with Discord" again.** Expected: you are signed in again, and Discord does not show its page. If it does show it,
   say so: signing in still works, but the server's documents then need a correction.
2. **Sign out** (new). Open the page in a second tab and press "Sign out" in the first. Expected: both tabs show the sign-in page within 5 seconds.
3. **Sign out everywhere** (new). Sign in from Chrome and from a private window. Press "Sign out everywhere" in one. Expected: both are signed out.
4. **Cancel at Discord** (new). Remove the application in Discord's settings under "Authorized Apps", press "Sign in with Discord", and press Cancel.
   Expected: the sign-in page says that you did not finish at Discord.
5. **A wrong setting** (new). Change one character of `DISCORD_CLIENT_SECRET` in `.env.production.local`, start again and sign in. Expected: the page asks you to tell the
   person who runs the server, and `docker compose -f official-web-app/compose.yaml logs server` says which two settings to copy again.
6. **A forgotten secret** (new). Empty `LEAFPEEK_SECRET` in `.env.production.local` and start again. Expected: it does not start, and says which setting is missing.
7. **Unchanged.** `leafpeek run` shows its page as before.

Not tested by hand: refused WebSockets, forged requests, expiry, a database that is away, logs, taking a new version and going back (automated); a
real domain and certificate (part 10);
sharing, which does not exist yet; how the pages look (the server's pages item).

## Sources

Read on 2026-12-22.

1. https://registry.npmjs.org/better-auth, and the same address for each package
2. https://github.com/better-auth/better-auth/releases
3. https://github.com/better-auth/better-auth/blob/main/SECURITY.md ("We only support the latest version")
4. https://github.com/better-auth/better-auth/security/advisories
5. The published package 1.7.31: `better-auth/dist/cookies/index.mjs` (`createCookieGetter`), `better-auth/dist/api/routes/` (`sign-in.mjs`,
   `sign-out.mjs`, `callback.mjs`, `session.mjs`), `@better-auth/core/dist/social-providers/discord.mjs`
6. https://www.better-auth.com/docs/concepts/cookies; https://www.better-auth.com/docs/concepts/oauth ("Handling Providers Without Email")
7. https://www.better-auth.com/docs/concepts/database
8. https://nodejs.org/docs/latest-v24.x/api/typescript.html
9. https://github.com/brocef/LeafPeek/releases
10. https://www.better-auth.com/docs/reference/telemetry
11. https://github.com/vercel/next.js/security/advisories
12. https://www.postgresql.org/docs/17/explicit-locking.html
13. https://caddyserver.com/docs/caddyfile/directives/reverse_proxy ("Defaults")
14. https://github.com/websockets/ws/security/advisories
15. https://github.com/advisories?query=ecosystem%3Anpm+affects%3Apg
16. https://github.com/vercel/next.js/releases/tag/v16.5.3
17. https://nextjs.org/support-policy
18. https://docs.discord.com/developers/topics/oauth2 (scopes, `prompt`, PKCE, redirects)
19. https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-alerts ("Limitations")
20. https://hub.docker.com/_/node, https://hub.docker.com/_/caddy, https://hub.docker.com/_/postgres (also Postgres's folder since version 18)
