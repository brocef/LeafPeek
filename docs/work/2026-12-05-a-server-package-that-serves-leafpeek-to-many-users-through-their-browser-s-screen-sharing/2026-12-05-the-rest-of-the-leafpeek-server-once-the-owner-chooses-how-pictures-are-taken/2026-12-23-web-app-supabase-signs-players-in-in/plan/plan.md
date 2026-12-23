# Plan: Supabase signs players in, in place of Better Auth

Paths are in `official-web-app/`. It starts from `main` once "plain requests" is merged there. After each step `npm test` and `npm run test:full` pass.
Each new test is seen failing first. Change nothing in the owner's Supabase or Vercel accounts.

## Step 1: the sign-in program beside Postgres (criterion 11 in part)

- `database/sign-in-program.sh` (new), run by Postgres when it makes a new volume: the role `supabase_auth_admin` with the database's password, and the schema `auth` that it owns.
- `compose.dev.yaml` (new): `postgres:18.7` and `supabase/gotrue:v2.200.0`, on `127.0.0.1` at 54329 and 9999, with a health check, e-mail accounts on and confirmed by themselves, and secrets that stand in the file and open nothing elsewhere.
- `compose.app.yaml`: the service `auth` in the networks `front` and `back`, with e-mail, phone and guests off, only errors in its log and no audit rows; the database's user is `postgres`, on a new volume `postgres`; the server waits for `auth`. `Caddyfile`: `/auth/v1/callback`
  without its first part goes to `auth:9999`, every other address under `/auth/` is a 404.
- `database/discord.ts` (new), `offerDiscord(database, id, secret)`: writes the row `custom:discord` of `auth.custom_oauth_providers`, with `email_optional` and the scopes `openid identify`, or brings it up to date. `container/start.ts` and `scripts/dev.ts` call it when Discord's values are there.
- `test/supabase.ts` (new, in place of `test/one-postgres.ts`): starts Postgres, the program and the made-up Discord once for a run, under names of its own, and removes them at the end, also when the run is killed (as `test/keep-postgres.ts` does). `test/discord.mjs` becomes that
  Discord: https, the name `discord.com` in their network alone, a certificate made for the run. The code that it is given holds the player, so it keeps nothing. `test/discord.ts` keeps `newPlayer` and `agree`.
- **Done when** `test/database/sign-in-program.test.ts` (new) signs a player in by plain requests to the program.

## Step 2: ask the real Discord (the owner, ten minutes)

- **What is asked:** does `https://discord.com/api/oauth2/userinfo` answer a sign-in with the scopes `openid identify` with `sub`, `nickname` or `preferred_username`, and `picture`, and without an address?
- **How:** a collection task is not needed, since nothing of the game is involved. The orchestrator gives the owner one page of steps: add the redirect `http://localhost:9999/callback` to the Discord application, start the two containers of step 1 with its id and
  secret in a file that Git ignores, and open one address. The program's answer is read from `auth.identities`, by the names of its fields alone.
- **Yes:** way A. **No:** way B: `PROVIDER` in step 4 is `discord`, step 1's `offerDiscord` becomes four settings of the program, and criterion 2 changes to "with the address". The spec is corrected before going on.
- This step waits for the owner's answer to the spec's question, and step 4 waits for this one. Steps 1 and 3 do not.

## Step 3: Supabase's packages come, a commit of its own, reviewed by a person

- `package.json`, `package-lock.json`: `@supabase/ssr` 0.12.7 and `@supabase/supabase-js` 2.121.0, exactly. The lock file is written with `--package-lock-only`. Installing them needs the orchestrator's word, since agents install nothing.

## Step 4: `shared/sign-in.ts` anew (criteria 2 to 10)

- **`shared/sign-in.ts`:** `createServerClient` for each request, with the two cookie options, the player's address in `sb-forwarded-for` when `SUPABASE_URL` is https, and one `fetch` (429 and 5xx become 503; `/auth/v1` taken away for `http:`). `startSignIn`, `finishSignIn`,
  `signInByName`, `signOut` and `currentPlayer` keep their names and take the request's `Headers`. New: `renew(request)` for `proxy.ts`. `renewSession` goes. `Player` is `account`, `name`, `by` and `lasting` (the Discord id or the name). Each waits at most 4 seconds for Supabase.
- **`proxy.ts`** (new): every address but `/_next/`, `/health`, `/reader/` and `/sign-in/end`.
- **Routes:** `app/sign-in/end/route.ts` (new) in place of `app/api/auth/callback/discord/route.ts`; `app/session/renew/` goes; `app/sign-in/start`, `app/sign-in/name`, `app/sign-out/answer.ts`, `app/answer-who.ts`, `app/player.ts` pass the headers on.
- **The mark is the account's id:** `shared/mark.ts` goes; `app/(player)/page.tsx`, `app/answer-who.ts`, `test/visitor.ts` (`markOn`).
- **`app/(player)/follow-news.ts`:** asks `/news` alone; `DAY`, `renewedAt` and `renews` go. `shared/problems.ts`: four sentences go, `database` gets its new words.
- **`shared/settings.ts`:** `SUPABASE_URL` (https, or `http:` to `localhost` or `auth`) and `SUPABASE_SECRET_KEY` come; `LEAFPEEK_SECRET`, `DISCORD_CLIENT_SECRET` and the check for `BETTER_AUTH_` leave the app's settings. `container/settings.ts` goes on checking the two secrets
  and Discord's values before Postgres starts. Signing in by name is also refused when `SUPABASE_URL` is not on `localhost`.
- **`next.config.mjs`:** the address that `logging` leaves out is now `/sign-in/end`.
- **`scripts/dev.ts`:** starts `compose.dev.yaml` with `--wait`, and stops it at the end. `.env.development` holds both addresses.
- **Tests, in the same commit:** `sign-in`, `sign-out`, `attack`, `name-sign-in`, `name-off`, `news`, `logs`, `pages` in `test/database/`; `supabase-away.test.ts` (new, in place of `database-away.test.ts`) with `test/silent.ts` and a server that answers with one status;
  `follow-news`, `settings`, `settings-files`, `example`, `imports` in `test/plain/` (`mark.test.ts` goes); `accounts`, `pages`, `dev` in `test/browser/`. An expired pass is made by changing `expires_at` in the cookie, so no test waits for a clock.

## Step 5: the tables (criteria 12, 13)

- `database/migrations/0002-supabase.sql` (new): drops `discord_identities`, `sign_in_sessions`, `sign_in_attempts`, `accounts` and `session_ends_after_90_days`; adds `oldest integer` to `migrations`. Its first line is `-- oldest: 2`.
- `database/migrate.ts`: reads that line of each file from 0002 on, and stops without it; stores it; then switches on row level security for every table in `public` and takes the rights of the three roles where they exist, in the same transaction. The clean-up of the two old tables goes.
- `shared/database.ts`: `NUMBER = 2`; `checkNumber` also passes a higher number whose `oldest` is not above ours; `Connection` goes, which only the sign-in library needed.
- Tests: `test/database/migrate.test.ts` (roles and default rights made as at Supabase; a table that a test's own migration adds), `start.test.ts`, `test/plain/migrations.test.ts` (each file from 0002 on has the line).
- It comes after step 4, since the old sign-in needs the tables.

## Step 6: Better Auth goes (criterion 1), a commit of its own, reviewed by a person

- `package.json`, `package-lock.json`: without `better-auth`, again with `--package-lock-only`. Nothing uses it after step 5.

## Step 7: the container (criteria 11, 14)

- `compose.yaml`, `settings/env.production.local`: the same four values; the redirect in the comments. `test/container/`: `app.ts`, `compose`, `other-user`, `update`. The README's block for going back empties `auth.sessions` in place of `sign_in_sessions`, and drops `auth` with `public`.

## Step 8: Documentation Sync

- `README.md` of the app: the redirect, "Without Docker, for developers" (Docker in place of Postgres), going back, what the host keeps. `docs/design.md`: signing in, names, the database, the container, new versions, and a line in "What reviews changed". `docs/development.md`: what the tests need, the image's version.
- `.env.example`: both new settings; who uses `LEAFPEEK_SECRET` and Discord's values.
- `docs/capabilities/official-web-app/sign-in/description.md`: "until I sign out".
- No entry of `tcw work docs` fires: the site is not public, so there is no release note.

## Verification

- `npm test`, `npm run test:full`, `npm run test:container`, `tests/test_official_web_app_apart.py`, `tcw validate`, and the searches of criterion 1. The same on the Windows PC.
- **Not checked by tests:** the real Discord (step 2 and the QA plan); Supabase's own cloud, its limits and its settings (child 33); a browser other than Chromium.
- **For the parent's criteria:** 57 is this spec's; of 54 the part about tables; 43 again if child 23 is there, whose `npm run local` then uses `compose.dev.yaml`.
