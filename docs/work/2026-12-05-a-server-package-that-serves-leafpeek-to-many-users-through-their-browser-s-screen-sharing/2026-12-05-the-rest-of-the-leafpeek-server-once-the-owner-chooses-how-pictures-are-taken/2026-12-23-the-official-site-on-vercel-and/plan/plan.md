# Plan: the official site on Vercel and Supabase

Paths are in `official-web-app/`, unless they begin with `docs/` or `tools/`. It starts once "Supabase signs players in" and "share the game" (child 7) are merged.

- After each step `npm test` and `npm run test:full` pass, and `npm run test:container` after steps 1, 2 and 3. Each new test is seen failing first.
- **No package is added.** No agent runs `vercel` or `supabase`, or opens the owner's accounts. Tests use a stand-in.
- **Two parts.** Steps 1 to 6 are stop 1 and wait for nothing more. Steps 7 to 13 are stop 2 and wait for children 11, 12, 29, 32 and 35. Best is an item of its own for the second part, "The official site is ready for players", which takes over criteria 10 to 16; it then blocks 16 in place of this one.

# Stop 1: the site for the owner alone

## Step 1: the app reaches Supabase's Postgres (criteria 3, 6)

- **`shared/supabase-root.ts`** (new): the text of Supabase's root certificate, "Supabase Root 2021 CA", with its end (2031-04-26), where it comes from (Database Settings > SSL Configuration > Download Certificate), and its SHA-256: `807025AD50D4ED219D2C9C7D299C004F824EB00CF7F65AFEF607D07B72E6CAFA`.
- **`shared/database.ts`:** `optionsFor(address, limit)` in place of `options`, exported for the test. When the host ends in `.pooler.supabase.com` it gives `ssl: { ca }`, `max: 1`, `maxUses: 1`, and no `statement_timeout`. `query_timeout` and `connectionTimeoutMillis` stay. For any other host nothing changes.
- **`database/migrate.ts`:** the client takes its certificate from the same function, without any limit. Its first question is `set statement_timeout = 0`, before the lock.
- **`instrumentation.ts`:** only a `StartProblem` ends the process. Any other error of `checkNumber` is written down ("the database does not answer"), and the start goes on.
- **Tests:** `test/plain/database.test.ts` (new): a small server that answers Postgres's question for encryption, with certificates of `test/certificate.ts`. `pg` takes a `stream` of our own that leads every name to it, so the name `x.pooler.supabase.com` is really checked: right root and name pass, another root or name is refused.
  `test/database/health.test.ts` and `start.test.ts`: started without a database, the sign-in page opens and `/health` says 503; at a wrong number the program ends.

## Step 2: our table is closed (criteria 4, 5)

- **`database/migrations/<next number>-closed.sql`** (new): `alter table migrations enable row level security;`, and at its top the rule for every later table. `NUMBER` in `shared/database.ts` follows. The owner of a table is not held back by it.
- **`scripts/site/user.ts`** (new): makes the password (32 random bytes as hexadecimal digits) and gives the text for the SQL Editor. This was tried, on `supabase/postgres:17.6.1.167`, as `postgres`:

  ```sql
  create role leafpeek_app login noinherit password 'SCRAM-SHA-256$4096:<salt>$<stored key>:<server key>';
  alter role leafpeek_app set statement_timeout = '5s';
  alter role leafpeek_app set idle_in_transaction_session_timeout = '10s';
  grant usage, create on schema public to leafpeek_app;
  ```

  With Node's `crypto`: `salted = pbkdf2Sync(password, salt, 4096, 32, "sha256")`; the stored key is the SHA-256 of `HMAC(salted, "Client Key")`, the server key is `HMAC(salted, "Server Key")`; all three in base64. Run a second time, the text must say that the user is there: `prepare --new-password` gives an `alter role` for that.
- **`scripts/site/closed.ts`** (new): asks a database for each table in `public` without row level security, and each right on one that `anon`, `authenticated` or `service_role` has. Gives the list of what is open.
- **Tests:** `test/supabase-postgres.ts` (new) starts `public.ecr.aws/supabase/postgres:17.6.1.167` as `test/keep-postgres.ts` does, on a free port. `test/database/supabase-postgres.test.ts` (new): the text of `user.ts` as `postgres`, then `migrate` as `leafpeek_app`; a migration of its own with `pg_sleep(6)` passes; `auth.users` is refused;
  `closed.ts` finds nothing, and finds a made-up table that `postgres` makes.

## Step 3: the reader's files without a proxy (criteria 1, 2)

- **First, tried in a copy:** that Next.js takes the new matcher, and that `proxy.ts` sees `%2f` as it was sent. If it does not, `next.config.mjs` gets a rule for such addresses instead.
- **`shared/reader-files.ts`:** `headersOf(host, version, name)` is taken out of `readerAnswer`: policy, keeping, `nosniff`, type. New: `rulesFor(folder, host)`, one rule for each file by its name. `TYPES` gets `whl` (`application/octet-stream`).
- **`next.config.mjs`:** when `public/reader/` is there, the rules of `rulesFor`, with the host of `LEAFPEEK_ADDRESS`. The rule for all pages leaves these files out.
- **`proxy.ts`:** first a 404 with `no-store` for a path with `%2f` or `%5c`. The matcher leaves out `reader/<version>/<file>` exactly, in place of `reader/`.
- **`shared/version.ts`:** passes over the rules whose address begins with `/reader/`: reader and policy are counted already.
- **`.gitignore`:** `/public/reader/`. **`Dockerfile.dockerignore`:** the same folder, so that no image holds it.
- **Tests:** `test/two-builds/site.test.ts` (new): a build with made-up files in `public/reader/`, run by `next start`, against `readerAnswer`, over the addresses of `test/container/compose.test.ts`, which move to a file of their own. `test/plain/reader-files.test.ts`, `version.test.ts`.

## Step 4: the command (criterion 7)

- **`vercel.json`** (new): `framework` `nextjs`, `regions` `["pdx1"]`, `buildCommand` `node scripts/build.mjs`, `installCommand` empty, since the command has installed all before.
- **`settings/env.site.local`** (new), the pattern: `SUPABASE_POOLER`, `VERCEL_PROJECT_ID`, `VERCEL_ORG_ID`, `LEAFPEEK_DATABASE` (written by `prepare`), `LEAFPEEK_SITE_CLOSED=yes`; for each a line that says where it comes from. `scripts/settings.ts` makes the file only for this command, not for every developer.
- **`package.json`:** `"site": "node scripts/site.ts"`.
- **`scripts/site.ts`** (new): `prepare`, `deploy`. **`scripts/site/prepare.ts`:** makes the file, says what is empty; takes host and `<ref>` out of `SUPABASE_POOLER`, writes `LEAFPEEK_DATABASE`, prints the text of step 2.
- **`scripts/site/deploy.ts`:** the seven steps of the spec's section 9. For whoever builds it:
  - `vercel` is run in the clone's `official-web-app/`, with `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`, `VERCEL_TELEMETRY_DISABLED=1`: `--version`, `whoami`, `pull --yes --environment=production`, `build --prod`, `deploy --prebuilt --prod --skip-domain --env LEAFPEEK_VERSION=… --env LEAFPEEK_READER_VERSION=…`, `curl`, `promote --yes`.
    Its output is shown, but for the lines of `curl`.
  - The clone: `git clone --quiet` of this repository into a new temporary folder, at the commit. Then `npm ci --ignore-scripts` and `npm run build` at its root, `npm ci --ignore-scripts` in the app, `python tools/build_reader.py --to official-web-app/public/reader`, with the search for Python that child 7 wrote for `npm run dev`. The folder is removed at the end, also after an error.
  - Refused in `.vercel/output`: a name `.env*.local`, a name ending in `.node`, more than 90 MB, no `static/reader/<version>/worker.js` when child 7 is merged.
  - The migrations run through `migrate()` with the address of `LEAFPEEK_DATABASE` at port 5432. An error of the password (`28P01`) ends the command, with the sentence about the 30 minutes.
- **`scripts/site/ask.ts`:** one request through `vercel curl <address> --include --output <file>`, and what must come back:
  `/health` 200; `POST /news` with our `Origin` and no cookie: 401, with our version in the news, which proves that the two values of the command arrived; `/sign-in` 200 with the pages' policy; each reader's file with status, headers and SHA-256; `/reader/x%2f..%2fnews` 404.
  As a stranger, by plain `fetch` without following: 401, 403, a redirect to `https://vercel.com/`, or Vercel's own `DEPLOYMENT_NOT_FOUND`, and no `leafpeek-news`. This for the deployment's address and the project's own before the migration, and for the domain too after `promote`.
  The protection itself is asked first, before anything is built: `vercel api /v9/projects/<id>` must say `ssoProtection.deploymentType` `all`.
- **Tests:** `test/site/vercel.mjs` (new), the stand-in: writes down how it was called, and answers `curl` from a `next start`; it can fail at a named call. `test/two-builds/deploy.test.ts` (new): the order; an error at each step before `promote`, after which it was never called; one after it, which says that the new version is live; an `.env.production.local` with a marked value that is nowhere in the result.

## Step 5: Documentation Sync, stop 1

- **`docs/official-site.md`** (new): what runs where, the owner's table (spec, section 11), bringing a version, what the messages of the command mean, the limits.
- **`docs/design.md`:** a section "On Vercel": built here, the rules for the reader's files in three places, the pooler, the user, what of the container has no place. "The database" gets the rule for new tables. A line in "What reviews changed" for what the reviews find.
- **`docs/development.md`:** Supabase's Postgres image that the tests need, and the stand-in. **`README.md`:** one line that leads to `docs/official-site.md`. **`.env.example`:** the values of `.env.site.local`.
- **No entry of `tcw work docs` fires:** no player can see the site, so there is no release note. `CONTRIBUTING.md`, `AGENTS.md`: unchanged.
- **The parent's spec, section 16:** the size of a first visit, that a paused site at Vercel does not come back by itself, four clean-ups a day, backups without sessions.

## Step 6: the first deployment, with the owner (criteria 8, 9)

1. The orchestrator asks the owner for the word, after the reviews and the merge into `main`.
2. The owner goes through the table of the spec's section 11, steps 1 to 3.
3. The owner runs `npm run site -- deploy`, or tells an agent to.
4. The owner goes through the QA plan, stop 1.
5. **What it settles is written into the implement round:** the way back from Supabase through Vercel's sign-in, `app/only-ours.ts` (a request with `next-action`, and what the log says), compression and headers of the reader's files, how long a cold start takes, whether the pooler takes our user.

**If something fails that the tests could not know,** it is mended here before stop 1 counts as done. The site is closed meanwhile.

# Stop 2: before players come

## Step 7: an update that nobody notices (criterion 11)

- **`database/migrations/<next>-oldest.sql`:** the table `migrations` gets a column `oldest`, the lowest number whose program still works. Each later file says it in its first line, `-- oldest: <n>`; `migrate.ts` refuses a file without it, and writes it down.
- **`shared/database.ts`:** `checkNumber` lets a program start when the database is ahead and `oldest` is not above its own `NUMBER`, and writes a line that says so.
- **`scripts/site/deploy.ts`:** fetches the live version's reader files (named by its `packages.json`, or the list of child 35) through `ask.ts` into `public/reader/`, compares the checksums, and stops when one differs. `shared/version.ts` counts only the version of its own.
- **`scripts/site/back.ts`** (new): `vercel rollback --yes` to the deployment before, then asks the domain. The next `deploy` moves the domain forward again by its `promote`.
- **Tests:** `test/database/two-versions.test.ts` (new): a version with a made-up next migration, and the one before started after it. `deploy.test.ts`: two versions of the reader; a changed file stops it.

## Step 8: at most 22 MB, and the cost of a request (criteria 15, 10 in part)

- **`container/compress.mjs`** can write the compressed file in the place of the plain one. `rulesFor` then adds `Content-Encoding: br` and `Vary: Accept-Encoding` for it; `ask.ts` compares the checksum after unpacking.
- If the first deployment with it shows that Vercel drops the header: plain files again, and `leafpeek.zip` with the type `application/x-tar`, which is on Vercel's list.
- **Measured in Docker:** the computing of a "news" and of a sent record, over 1,000 of each, with `maxUses: 1`. Above 14 ms, the package `@vercel/functions` (its `attachDatabasePool`) is put before the owner.

## Step 9: all tests on both databases (criterion 10)

- **`test/supabase.ts`** takes the image from `LEAFPEEK_TEST_POSTGRES` (`18` or `supabase`). On Supabase's, the app runs as `leafpeek_app`, with the pooler's options. **`package.json`:** `test:full` runs the database tests a second time on it.
- A test of the code: no named statement, no `listen`, no `set` without `local`, and no lock that outlasts a transaction, anywhere but in `migrate.ts`.

## Step 10: the proof from outside (criterion 12)

- **`scripts/site/doors.ts`** (new), run by `deploy` before the switch: with the public key, `/rest/v1/<each table>` and `/graphql/v1`, then a sign-up by e-mail, with a password, and as a guest at `/auth/v1/signup`. Each must be refused. An address that does not exist (`@example.invalid`) is used, so no mail is sent.
- **Tests:** against a small server that gives a table, or takes a sign-up.

## Step 11: backups (criterion 13)

- **`scripts/site/backup.ts`** (new): `docker run postgres:<the version in the Dockerfile> pg_dump --data-only`, for `public.*` without `migrations`, `auth.users` and `auth.identities`, over an encrypted connection with the root of step 1. The password goes in by the environment and never by an argument.
  - The file: a first line with form, number of the database, version and time; a random start value; the encrypted rows; the check value. All of it is guarded by AES-256-GCM. It is written under another name, read back whole, and then renamed. After that the ones older than 30 days go.
- **`scripts/site/restore.ts`** (new): refuses a database with a player in `auth.users`; checks the whole file before it writes; `migrate` to the backup's number; the rows in one transaction with `session_replication_role = replica`; `migrate` to today's; the command of child 32 for the new stamp.
- **`settings/env.site.local`:** `SUPABASE_OWNER_PASSWORD`, `LEAFPEEK_BACKUP_KEY` (made by `prepare`), `LEAFPEEK_BACKUPS`, the folder.
- **Tests:** `test/database/backup.test.ts` (new): two players who signed in by the made-up Discord, with settings and history; into an empty database with the sign-in program; both sign in and find all. On both images. A changed byte and a file cut off are refused.

## Step 12: overview and clean-up (criteria 14, 16)

- **`scripts/site/overview.ts`** (new): `pg_database_size` against child 12's limit, the limits that it noted, the newest backup's age, the live version, whether a stranger is let in. A backup older than 8 days is said first.
- **`app/clean-up/route.ts`** (new): refuses without `CRON_SECRET`, compared in constant time; calls the one clean-up that children 12 and 29 wrote. In Docker the app goes on calling it by itself.
- **`vercel.json`:** `schedules`, one for `/clean-up`, at 0, 6, 12 and 18 o'clock.
- **Tests:** `test/database/clean-up.test.ts`; a database at its limit, over HTTP.

## Step 13: Documentation Sync, stop 2, and the real site

- **`docs/official-site.md`:** backups, putting back, the overview, the list for the opening. **`docs/design.md`**, **`docs/development.md`**, **`.env.example`** as above.
- **`docs/capabilities/official-web-app/self-host/`,** by the skill `tcw:capabilities-create`: backups and overview.
- The owner sets the second table of the spec's section 11, an update with a migration is brought, and criteria 10, 11, 12, 15 and 16 are looked at on the real site. Then the QA plan, stop 2.

# Verification

- `npm test`, `npm run test:full`, `npm run test:container`, `tests/test_official_web_app_apart.py`, `tcw validate`. The orchestrator has the same run on the Windows PC; the command itself is made for the owner's Mac, and its tests are skipped on Windows, and say so.
- **Only the real site can show:** criteria 8, 9, 15 and 16, and every assumption that the spec names.
- **Not checked at all:** what happens past a limit of a free plan. It is taken from the two companies' pages.
