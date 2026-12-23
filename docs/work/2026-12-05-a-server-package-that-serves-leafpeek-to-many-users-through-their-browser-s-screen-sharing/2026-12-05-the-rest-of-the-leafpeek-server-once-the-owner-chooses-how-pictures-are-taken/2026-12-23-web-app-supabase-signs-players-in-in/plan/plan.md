# Plan: Supabase signs players in, in place of Better Auth

Paths are in `official-web-app/`. It starts from `main` once "plain requests" is merged there. After each step `npm test` and `npm run test:full` pass, except where a step says otherwise.
Each new test is seen failing first. Change nothing in the owner's Supabase or Vercel accounts, and read nothing there. Ask nothing of the Windows PC: the orchestrator does.

## What the trials showed, for whoever builds

All of it with `supabase/gotrue:v2.200.0`, the sign-in program. Its settings begin with `GOTRUE_`.

- **The database.** The program makes its own tables at the start. It needs the user `postgres`, a role `supabase_auth_admin`, and the schema `auth`, before that:

  ```sql
  create role supabase_auth_admin noinherit createrole login password '<the database password>';
  create schema auth authorization supabase_auth_admin;
  grant create on database <name> to supabase_auth_admin;
  alter role supabase_auth_admin set search_path = auth;
  ```

- **Settings that worked:** `API_HOST=0.0.0.0`, `API_PORT=9999`, `API_EXTERNAL_URL` (this one without `GOTRUE_`), `DB_DRIVER=postgres`, `DB_DATABASE_URL` (as `supabase_auth_admin`), `SITE_URL`, `URI_ALLOW_LIST`, `JWT_SECRET`, `JWT_EXP=3600`, `JWT_AUD=authenticated`, `JWT_DEFAULT_GROUP_NAME=authenticated`,
  `EXTERNAL_EMAIL_ENABLED`, `EXTERNAL_DISCORD_ENABLED`, `EXTERNAL_DISCORD_CLIENT_ID`, `EXTERNAL_DISCORD_SECRET`, `EXTERNAL_DISCORD_REDIRECT_URI`, `EXTERNAL_DISCORD_EMAIL_OPTIONAL=true` (Supabase's "Allow users without an email"). `GET /health` says when it is up.
- **Never set `MAILER_AUTOCONFIRM`,** also not in development or tests: it is "Confirm email" switched off. Nobody needs it, and with it a stranger gets into the account of a player who has an address stored (the spec's section 3).
- **It has no first part `/auth/v1`** in its addresses, and Supabase's library writes one. At Supabase their gateway takes it away.
- **The administrator's key** outside Supabase's cloud is a pass of our own making: HS256 with `JWT_SECRET`, the claims `role: "service_role"` and an `exp`. With it `POST /admin/users` makes an account (`email`, `password`, `email_confirm: true`).
- **A made-up Discord** is reached when it has the name `discord.com` in the containers' network, https on port 443, and its certificate stands in a file that the program gets as `SSL_CERT_FILE`. It answers `POST /api/oauth2/token` and `GET /api/users/@me`
  (`id`, `username`, `global_name`, `avatar`, `discriminator`, `email`, `verified`). The access token can be the code itself, and the code can hold the player and the scopes, so it need keep nothing. It gives `email` only when the scopes hold `email`, as Discord does. `avatar: null` needs `discriminator: "0"`.
- **Changing `scope` in Discord's address** is nothing that the program looks at: its `state` alone ties the answer to the attempt. So a browser can put `email` back. With an address that is not confirmed the program then answers `provider_email_needs_verification`, and `over_email_send_rate_limit` within 60 seconds;
  Supabase's cloud answers `email_address_not_authorized`, as the program does with `EXTERNAL_EMAIL_AUTHORIZED_ADDRESSES=owner@example.org`. All of them are "failed" to us.

## Step 1: Supabase's packages come, a commit of its own, seen by the owner before the merge

- `package.json`, `package-lock.json`: `@supabase/ssr` 0.12.7 and `@supabase/supabase-js` 2.121.0, exactly. The orchestrator has allowed to install these two in the worktree (2026-12-23), with `--ignore-scripts` as the README does. Nothing uses them yet.

## Step 2: the sign-in program beside Postgres (criterion 9 in part)

- **`database/sign-in-program.sh`** (new), run by Postgres when it makes a new volume (`/docker-entrypoint-initdb.d/`): the four statements above, with the password from its environment.
- **`compose.dev.yaml`** (new): `postgres:18.7` and the sign-in program on `127.0.0.1` at 54329 and 9999. E-mail on, for names. `SITE_URL=http://localhost:3000/sign-in/end`, `URI_ALLOW_LIST=http://localhost:*/sign-in/end` (assumption: `*` takes any port; `npm run dev` may be given one),
  `EXTERNAL_DISCORD_REDIRECT_URI=http://localhost:9999/callback`, `EXTERNAL_DISCORD_EMAIL_OPTIONAL=true`, Discord on only when its two values are there. The password and `JWT_SECRET` stand in the file: they open nothing but this computer's own.
- **`compose.app.yaml`:** the service `auth`, in the networks `front` (it must reach Discord) and `back`, with e-mail, phone and guests off (`EXTERNAL_EMAIL_ENABLED`, `EXTERNAL_PHONE_ENABLED`, `EXTERNAL_ANONYMOUS_USERS_ENABLED`), only errors in its log (`LOG_LEVEL=error`), and no audit rows in the database
  (`AUDIT_LOG_DISABLE_POSTGRES=true`). These five names are from the program's source and were not tried, but for e-mail. `EXTERNAL_DISCORD_EMAIL_OPTIONAL=true`. `JWT_SECRET` is `LEAFPEEK_SECRET`; the redirect is `https://$LEAFPEEK_DOMAIN/auth/v1/callback`; the site's address and the only allowed one are `https://$LEAFPEEK_DOMAIN/sign-in/end`.
  - A health check by `/health`. `server` waits for it. `auth` waits for `database`, which waits for `settings` as today.
  - `POSTGRES_USER` becomes `postgres`, the database's name stays `leafpeek`, on a new volume `postgres`. The app's `LEAFPEEK_DATABASE` follows.
  - The app gets `SUPABASE_URL=http://auth:9999` and `SUPABASE_SECRET_KEY=not-used-in-docker`, and no longer the secret and Discord's values. The service `settings` still gets all of them.
- **`Caddyfile`:** `/auth/v1/callback`, and only that, goes to `auth:9999` without `/auth/v1`. Every other address under `/auth/` is a 404, looked at as the rules for `/reader/` do it (as sent, and decoded).
- **`test/supabase.ts`** (new, in place of `test/one-postgres.ts`; `vitest.config.ts` names it): starts Postgres, the program and the made-up Discord once for a run, under names of its own on free ports, and removes them at the end, also when the run is killed (as `test/keep-postgres.ts` does).
  E-mail on, for names. `test/discord.mjs` becomes the made-up Discord, in which every player has an address, confirmed or not; `test/discord.ts` keeps `newPlayer` and `agree`, which puts the scopes that it was asked for into the code, or others that a test gives. The certificate is made for each run.
- Tests that need a database of their own keep `test/database.ts`. The sign-in program has one database for the run, so tests of signing in share it and each make players of their own.
- **Done when** `test/database/sign-in-program.test.ts` (new) signs a player in by plain requests to the program.

## Step 3: `shared/sign-in.ts` anew (criteria 2 to 8, 10, 12)

- **`shared/sign-in.ts`:** `createServerClient` for each request, with `cookieOptions` (`name: "__Host-leafpeek"`, `httpOnly`, `secure`, `sameSite: "lax"`, `path: "/"`), cookies read from the request's `Headers` and gathered for the answer. Two more lines, and no other handling of our own:
  - a header `sb-forwarded-for` with the player's address (`X-Forwarded-For`, which Vercel writes itself; one function reads it) when `SUPABASE_URL` is https;
  - a `fetch` that takes `/auth/v1` away when it is `http:`.
- **`startSignIn`:** `signInWithOAuth({ provider: "discord", options: { redirectTo: <address>/sign-in/end, queryParams: { prompt: "none" }, skipBrowserRedirect: true } })`, then `fetch` of its address with `redirect: "manual"`. The `Location` is taken only when it begins with `https://discord.com/`; anything else is `database`. In it `searchParams.set("scope", "identify")`: **this is the one line** that goes if addresses are ever wanted (the spec's second decision says what comes with it).
- **`finishSignIn`:** the spec's table in section 3, in its order. **`signInByName`:** `createUser` through a plain `createClient(SUPABASE_URL, SUPABASE_SECRET_KEY)`, its failure ignored, then `signInWithPassword`.
- **`currentPlayer`:** no cookie, or a refusal with 401 or 403: nobody. Every other error: away. `Player` is `account` (`user.id`), `name` and `by`: `discord` when `app_metadata.provider` says so, else `name`, which is nobody unless the setting is on.
  The name is `user_metadata.custom_claims.global_name`, else `full_name`; for a name account `email` before the `@`.
- **`signOut`:** `local` also when nobody can say who is signed in; `everywhere` says "still signed in" then, and `already_signed_out` as today.
- **`renew(request)`** for **`proxy.ts`** (new), written as Supabase's guide has it, for every address but `/_next/`, `/health`, `/reader/` and `/sign-in/end`. `renewSession` goes.
- **Routes:** `app/sign-in/end/route.ts` (new) in place of `app/api/auth/callback/discord/route.ts`; `app/session/renew/` goes. `app/sign-in/start`, `app/sign-in/name`, `app/sign-out/answer.ts`, `app/answer-who.ts` and `app/player.ts` pass the `Headers` on and not the cookie alone.
- **The mark is the account's id:** `shared/mark.ts` goes; `app/(player)/page.tsx`, `app/answer-who.ts`, `test/visitor.ts` (`markOn`).
- **`app/(player)/follow-news.ts`:** asks `/news` alone; `DAY`, `renewedAt` and `renews` go.
- **`shared/problems.ts`:** `refused`, `setup`, `discord` and `deleting` go; `database` and `still_signed_in` say "the sign-in is not answering".
- **`shared/settings.ts`:** `SUPABASE_URL` (https, or `http:` to `localhost` or `auth`) and `SUPABASE_SECRET_KEY` (with https it must begin with `sb_secret_`) come. `LEAFPEEK_SECRET`, `DISCORD_CLIENT_SECRET` and the check for `BETTER_AUTH_` leave the app's settings.
  `container/settings.ts` checks the two secrets and Discord's values, by the same rules, before Postgres starts. `DISCORD_CLIENT_ID` stays only for development: the page shows Discord's button unless names are on and it is empty. Names are also refused when `SUPABASE_URL` is not on `localhost`.
- **`next.config.mjs`:** the address that `logging` leaves out is now `/sign-in/end`.
- **`scripts/dev.ts`:** starts `compose.dev.yaml` with `--wait` before `migrate`, gives it Discord's values, and stops it at its own end. Without Docker it says so in one sentence. `.env.development` gets both addresses and the administrator's key of step 2's `JWT_SECRET`, with a line that it opens nothing but this computer's own program.
- **Tests, in the same commit:**
  - `test/database/`: `sign-in`, `sign-out`, `attack` (criterion 12 here), `name-sign-in`, `name-off`, `news`, `logs`, `pages`. `supabase-away.test.ts` (new) takes the place of `database-away.test.ts`: a small server that answers 500 or 503, and a closed port.
  - `test/plain/`: `follow-news`, `settings`, `settings-files`, `example`, `imports` (`@supabase/` only in `shared/sign-in.ts`; no key in a file for the browser), `pages`. `mark.test.ts` goes. `test/reader.ts` and `test/settings.ts` name old addresses and settings.
  - `test/browser/`: `accounts`, `pages`, `dev`.
  - An expired pass is made by changing `expires_at` in the cookie, so no test waits for a clock. Drop what the spec's section 10 names; do not carry a test over only because it is there.

## Step 4: our tables go

- `database/migrations/0002-supabase.sql` (new): drops `discord_identities`, `sign_in_sessions`, `sign_in_attempts`, `accounts` and the function behind `session_ends_after_90_days`. `NUMBER` in `shared/database.ts` becomes 2. `0001-accounts.sql` is not edited.
- `database/migrate.ts`: the clean-up of the two old tables goes, and nothing takes its place. `shared/database.ts`: `Connection` goes, which only the old library needed.
- Tests: `test/database/migrate.test.ts` loses what it says of the old tables' columns and days; `start.test.ts`; `test/plain/migrations.test.ts`.
- It comes after step 3, since the old sign-in needs the tables.

## Step 5: Better Auth goes (criterion 1), a commit of its own, seen by the owner before the merge

- `package.json`, `package-lock.json`: without `better-auth`. Nothing uses it after step 3.

## Step 6: the container (criteria 9, 11, 12)

- `compose.yaml` and `settings/env.production.local`: the same four values; the redirect in the comments is `https://localhost/auth/v1/callback`. `settings/env.development.local`: `http://localhost:9999/callback`, and no `LEAFPEEK_SECRET`.
- `test/container/`: `app.ts`, `compose`, `other-user`, `update`.
- The README's block for going back uses the user `postgres`, drops the schema `auth` with `public`, and empties `auth.sessions` in place of `sign_in_sessions`.
- `npm run test:container` passes from here on; between steps 2 and 6 it need not.

## Step 7: Documentation Sync

- **`README.md` of the app:** the redirect (three places), "Without Docker, for developers" (Docker in place of Postgres), going back, and what the host keeps: Discord ids and names, also in backups, as today.
- **`docs/design.md`:** signing in, names, the mark, the database, the container, and a line in "What reviews changed". **`docs/development.md`:** what the tests need, the program's version and where it stands.
- **`.env.example`:** both new settings; who uses `LEAFPEEK_SECRET` and Discord's values; the line about `BETTER_AUTH_` goes.
- **`docs/capabilities/official-web-app/sign-in/description.md`,** by the skill `tcw:capabilities-create`: "A sign-in lasts 7 days from my last visit, and 90 days at the longest" becomes "A sign-in lasts until I sign out". "Which tells the app only who I am, my name and my picture" stays true.
- No entry of `tcw work docs` fires: the site is not public, so there is no release note.

## Verification

- `npm test`, `npm run test:full`, `npm run test:container`, `tests/test_official_web_app_apart.py`, `tcw validate`, and the search of criterion 1. The orchestrator has the same run on the Windows PC.
- **Not checked by tests:** the real Discord (the QA plan); Supabase's own cloud, its limits and its switches (child 33); a browser other than Chromium.
- **For the parent's criteria:** 57 is this spec's. 54 is child 33's. 43 again if child 23 is there, whose `npm run local` then uses `compose.dev.yaml`.

## The switches that the owner sets by hand

`<ref>` is the project's own word in its Supabase address. The names are those of Supabase's dashboard on 2026-12-23. **Now** can be set at once and changes nothing else; **33** waits for child 33, since the site is not up.

### The official site, at Supabase

| When | Where | Switch | Value |
|---|---|---|---|
| **Now** | Authentication > Sign In / Providers | **Confirm email** | **on, and never off.** Off, a stranger can get into the account of a player whose address is stored |
| done | the same, Discord | Allow users without an email | on. Without it nobody can sign in |
| done | the same, Discord | Discord enabled; Client ID; Client Secret | as they are |
| Now | the same, Email | Enable email provider | off. If "Confirm email" can then no longer be seen, look at it first |
| Now | Authentication > Sign In / Providers | Enable Phone provider; Allow anonymous sign-ins; Allow manual linking | off |
| Now | the same | Allow new users to sign up | **on:** otherwise no new player can come |
| Now | Authentication > URL Configuration | Site URL | `https://leafpeek.app/sign-in/end` (errors without a sign-in of ours land there) |
| Now | the same | Redirect URLs | `https://leafpeek.app/sign-in/end` and no other: none with `www`, `localhost`, `*` or Vercel's own addresses |
| Now | Authentication > Rate Limits | Enable IP address forwarding | on |
| Now | Authentication > Audit Logs | Write audit logs to the database | off |
| Now | Authentication > Sessions | Access token expiry time; Detect and revoke potentially compromised refresh tokens; Refresh token reuse interval | 3600; on; 10 (as Supabase sets them). "Time-box user sessions" and "Inactivity timeout" cost $25 a month and stay empty |
| Now | Project Settings > JWT Keys | the key in use | ECC (P-256), as new projects have it. With an older kind all works too, with one more question to Supabase for each request |
| Now | Integrations > Data API | Enable Data API | off |
| 33 | Project Settings > API Keys | a secret key for the app (`sb_secret_…`) | copied into Vercel, nowhere else |

### The official site, elsewhere

| When | Where | Switch | Value |
|---|---|---|---|
| Now | Discord's developer page > OAuth2 > Redirects | the callback | `https://<ref>.supabase.co/auth/v1/callback`, as it is |
| 33 | Vercel > Settings > Environment Variables, for Production alone | `SUPABASE_URL` | `https://<ref>.supabase.co` |
| 33 | the same, as a secret | `SUPABASE_SECRET_KEY` | the key above |

### Development, and a copy in Docker

- **At Supabase nothing:** `npm run dev` and the tests have their own sign-in program, and never use the official project.
- **At Discord** only for who wants to try the real one there. Better a second application, so that the official secret stays off developers' computers. Its redirect is `http://localhost:9999/callback` for `npm run dev`, and `https://<domain>/auth/v1/callback` for a copy in Docker.
