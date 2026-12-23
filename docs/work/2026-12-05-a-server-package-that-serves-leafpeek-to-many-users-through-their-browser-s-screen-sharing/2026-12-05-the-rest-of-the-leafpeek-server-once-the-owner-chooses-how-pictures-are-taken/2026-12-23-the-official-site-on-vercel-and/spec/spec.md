# Spec: the official site on Vercel and Supabase

Written on 2026-12-23. Child 33 of the official web app; "the parent" is `../../spec/spec.md`. The app is `official-web-app/` on the branch `supabase-sign-in` at `8d147e9a`, together with `main` at `515d9a2d`.

- **Read** means: in the two companies' documentation, or in the code of a program, on 2026-12-23. The pages stand at the end.
- **Tried** means: tried on this computer for this spec. Nothing in the owner's accounts was looked at or changed.
- **Assumption** means: neither. Each one names the step that settles it.

## Capability changes

| | Capability | What it says |
|---|---|---|
| none at stop 1 | – | The same app, at an address that only the owner can open. |
| changed at stop 2 | `official-web-app/self-host` (made by child 23) | As the operator, I make a backup with one command and put it back, and I see how full the database is, which limits were reached and how old the last backup is. |

Bringing a new version to Vercel is for the official site alone, so it is no capability of the app.

## Problem

- **The app runs only where a program stands by.** `container/start.ts` works out the version, changes the database and starts Next.js; `Caddyfile` gives out the reader's files with their headers. Vercel runs neither.
- **The app cannot reach Supabase's Postgres as it is.** It asks for no encryption (`shared/database.ts:12`). It sends its time limit with each new connection (line 13), which a shared connection cannot keep.
- **A build on the owner's computer could give secrets away.** Vercel's build program packs `.env.production.local` into every function when the file is there *(read in its code, 59.20.0)*. That is the file with the secrets of Docker.
- **The one table left has no row level security** *(tried)*, which the parent asks of every table.

## Goals

**Stop 1, for the owner alone**

1. The owner opens https://leafpeek.app, signs in with Discord, and uses all that the app can do at that time.
2. Nobody else gets a page, a file or an answer of the app.
3. One command brings a version there. If any part fails before the switch, the domain stays where it was; a migration that went through stays. After the switch the command says that the new version is live, what failed, and the one line that goes back.

**Stop 2, before players come** (the parent's criteria 52 to 56)

4. A new version, also one with a migration, disturbs no open page, and one can go back a step.
5. Backups can be made, and put back.
6. The operator sees how full the database is before players notice.
7. A check proves that Supabase's own web access gives none of our tables.

## Non-goals

- Taking off Vercel's protection. The owner does that at the opening, by the list in section 11.
- Limits on requests (12), addresses of their own for Python and the packages (35), the new stamp after a backup is put back (32), the notice (16).
- A connection to GitHub: each push would then go online.
- Trial deployments. Only production ones are made, so no other gets a secret.
- Paid plans, and whether the free plan allows the site for the public (the public server item).

## Design

### 1. Built on the owner's computer, sent ready-made

**`npm run site -- deploy`** builds everything here with `vercel build` and sends only the result with `vercel deploy --prebuilt`.

| | Built here | Built at Vercel |
|---|---|---|
| **Library, outside the app's folder** | there already | needs the setting for files outside the root folder |
| **The reader's files** | `tools/build_reader.py`, with the 20 MB that it has kept | downloaded again for each build |
| **What is tested is what goes up** | byte for byte | no |
| **Our source at Vercel** | none | all of it |

**It builds from a fresh clone of the commit, in a temporary folder.** So no ignored file, and no settings file with a secret, can get in. The site always is a commit that can be named.

**Limits** *(read)*: 100 MB for what one command sends, on the free plan. One version of the reader is 30 MB, two are 60. A function may have 250 MB, and 100 deployments a day are allowed.

**No package is added.** `vercel` is the operator's own tool, as Docker is. The command asks for 65.12.0 or newer: from there on `vercel curl` never hands its secret on to another site. This computer has 59.20.0.

### 2. The reader's files

They go into `public/reader/<version>/` of the clone, so they are plain files of the deployment and none of our code runs for them.

**Their headers come from `next.config.mjs`,** by the same function that `npm run dev` uses (`shared/reader-files.ts`). It writes a rule for **each file by its name**. A rule for the whole folder would also mark a missing file as "keep for a year".

| | In Docker (`Caddyfile`) | On Vercel |
|---|---|---|
| Policy, `nosniff`, a year's keeping; `no-cache` for `worker.js` | Caddy | `next.config.mjs` |
| The types of `.mjs`, `.wasm`, `.whl` | Caddy | the same rule, so that nothing rests on Vercel's own list |
| The host in the policy | from the request | from `LEAFPEEK_ADDRESS`, at the build |
| Addresses with `%2f` or `%5c` | Caddy | `proxy.ts` answers 404 |
| Compression | brotli, made beforehand | Vercel, for the types on its list |

**`proxy.ts` leaves out exactly the form of a reader's file,** and no longer all under `/reader/` (line 13). Only so does it see the odd addresses.

**The size of a first visit** *(tried with the files of today, in million bytes)*

| Compressed | Sum |
|---|---|
| By Vercel: script, WebAssembly and JSON, no `.zip` or `.whl` | 22.0 to 23.0, by its strength |
| Every file, beforehand, at the highest strength | 19.7 |

- **So Vercel's own compression does not surely keep the parent's 22 MB** (criterion 56). `leafpeek.zip` is the reason: it is packed without compression.
- **Stop 1 takes Vercel's as it is.** Stop 2 puts the files there compressed, with `Content-Encoding: br`. Every browser that can run the reader takes that. Assumption: Vercel passes the header on. If it does not, `leafpeek.zip` gets a type on Vercel's list.

### 3. The pages

- **`proxy.ts` and `next.config.mjs` work on Vercel** *(read)*: the first becomes Vercel's "Routing Middleware", which runs with Node.js, before anything is answered from a store.
- It runs in several regions and not only in Portland. So for a player far away, renewing a sign-in goes a longer way to Supabase.
- **https** is Vercel's: it adds `Strict-Transport-Security` for our domain by itself *(read)*.
- **`X-Forwarded-For`** is written by Vercel, and what a stranger wrote is thrown away *(read)*. `shared/sign-in.ts` reads it already.
- **Vercel's toolbar is switched off.** It is a script of another site, on by default *(read)*, and our policy would refuse it with an error on every page.

### 4. Reaching Postgres

| Question | Answer |
|---|---|
| **Which address** | The shared pooler: a program of Supabase's that lends out its connections. Requests use port 6543 (one connection for one transaction), migrations port 5432 (one for the whole session). The direct address has only IPv6 on the free plan. |
| **How many connections** | One for each process, as Supabase advises. |
| **How long** | Closed after each use (`maxUses: 1`). A process that Vercel froze would else ask over a connection that has died, and hang. Vercel's own help for this is a package. Assumption: a new connection within Oregon costs few milliseconds; stop 2 measures it. |
| **Certificate** | Checked, against Supabase's own root, which no system knows. It stands in the repository as text: it is public. *(Tried without signing in: both ports show a certificate for `*.pooler.supabase.com` that this root signed. The root ends in April 2031, the pooler's own in March 2030.)* |
| **Time limits** | They belong to the database's user, since a pooler keeps no setting of a session. The app no longer sends its own there. |

**The address needs no `?`,** since the code sets all of this. So the rules in `shared/settings.ts` stay (lines 35 and 37), and the 64 hexadecimal digits too: the app has a user of its own, whose password we make.

`postgres://leafpeek_app.<ref>:<64 digits>@aws-<n>-us-west-2.pooler.supabase.com:6543/postgres`

- **The app knows the pooler by its name,** `….pooler.supabase.com`. No new setting is needed.
- **`<n>` cannot be guessed** *(read)*. The owner copies the address from Supabase.

### 5. The database's user

**`leafpeek_app` owns our tables and has no other right.** It may use and create in the schema `public`. It cannot read the players' sign-ins, make users, or see other schemas *(tried on Supabase's own Postgres 17.6: both were refused)*.

- **Its tables are closed to Supabase's web access from the start.** Supabase gives `anon`, `authenticated` and `service_role` rights only on tables that `postgres` or `supabase_admin` makes *(tried: none of the three can read ours)*.
- **The same user changes the tables.** A second one would need another password and a rule on every table. It would protect little: whoever has the app's rights can read and delete every row anyway.
- **It is made in Supabase's SQL Editor,** with a text that our command prints. The text holds a checksum of the password (SCRAM-SHA-256), so the password reaches no saved query and no log *(tried)*.

### 6. Migrations

**The command runs them on the owner's computer,** as `leafpeek_app`, on port 5432. The password stands in `official-web-app/.env.site.local`, which Git ignores.

- Vercel never runs one: two processes could start at once, and an old version might still answer.
- **`migrate.ts` first takes off the user's limit of 5 seconds** for its own session, since it may wait for the lock.
- **Two wrong passwords shut an address out for 30 minutes** *(read)*. So the command never tries a second time.
- **Nothing of ours needs Postgres 18** *(read in both migrations; tried on 17.6)*.

### 7. What of the container's start stays

| Part | On Vercel |
|---|---|
| `instrumentation.ts`: settings, the database's number | At the start of each process, as in Docker. **New, in both:** wrong settings or a wrong number end it, a database that does not answer does not. Else every page would fail while only the database is away. |
| `app/only-ours.ts` | Stays. Assumption: it works there or does nothing. Then odd requests only write lines into a log that is kept for an hour. The first deployment shows it. |
| `container/start.ts`: the version | At the build. The command hands `LEAFPEEK_VERSION` and `LEAFPEEK_READER_VERSION` to the deployment. |
| `container/start.ts`: migrating; `container/reader.ts`: the volume; `container/settings.ts` | No place. The command migrates; each deployment holds its own files. |
| `container/health.ts` | The command asks `/health`. |
| Clean-up by the clock | Nothing of ours grows old since the sign-in moved to Supabase. It comes at stop 2, for what children 12 and 29 keep. |

### 8. Vercel's protection, and signing in behind it

"Vercel Authentication" on "All Deployments" lets in only the owner's Vercel account, for pages, files and `proxy.ts` alike. The free plan has it *(read)*.

| Step | Why it works |
|---|---|
| **The pages** | Vercel asks the owner to sign in there once, and then sets a cookie for `leafpeek.app`. |
| **Discord, and the way back** | No other company's server ever asks ours. Discord sends the browser to Supabase, and Supabase sends it to `/sign-in/end`. It is the owner's browser, with the cookie. |
| **Our server and Supabase** | Our server asks, never the other way round. |
| **The worker and its downloads** | They come from the same site, and each request carries the cookie: the worker's own, and Pyodide's, which says `same-origin` *(read in the code)*. |

- **Assumption:** the cookie also comes along when the browser arrives from Supabase. If not, Vercel sends it through its own sign-in and back to the same address. The owner's first sign-in settles it.
- **When Vercel's cookie runs out,** an open page gets answers without news, and stays as it is (`readNews`). Its buttons fail until it is loaded again.
- **The command passes the protection** with a secret that Vercel makes for the project ("Protection Bypass for Automation"). `vercel curl` fetches it by itself, and it is written nowhere.

**A second lock.** Anybody who learns the Supabase address could make an account there, though the site stays closed to them. So after the owner's first sign-in "Allow new users to sign up" is switched off until the opening.

### 9. One command for a new version

`npm run site -- deploy`, in this order. Each step ends the command when it fails.

1. Look at the settings, the version of `vercel`, that the commit is on `main` (or on the branch that `--from` names) with nothing uncommitted, and that Vercel Authentication stands on all deployments.
2. Clone, install, build the library, the reader's files and the app. Refuse a result that holds a settings file of this computer or a program part for a Mac.
3. Send it up **without the domain** (`--prod --skip-domain`). Then ask **as a stranger**, who must get nothing of ours, at its own address and at the project's `vercel.app` address.
4. Migrate, then look at the tables' rights.
5. Ask the new deployment: health, version, sign-in page, each reader's file with its headers and checksum, an address with `%2f`.
6. Move the domain to it (`vercel promote`).
7. Ask the domain the same, **and once as a stranger**, who must get nothing of ours.

**Until step 6 the domain stays where it was, but a migration that went through stays.** At stop 1 a page of the old version may fail between steps 4 and 6, when a process starts there; only the owner could notice.

**After step 6 ending undoes nothing.** The command then says that the new version is live, what failed, and the line with `vercel rollback` that goes back. When there is no version before, it gives the line that takes the site offline.

**A commit without the reader's worker** goes up without the reader, and the command says so. So the first deployment need not wait for "share the game".

**Stop 2 adds** (the parent's section 16)

- **The oldest version that still works.** Each migration says it, and the table `migrations` keeps it. A program then also starts on a database that is ahead.
- **The reader's files of the live version,** fetched from the site and compared by checksum. If one is missing, the command stops.
- **`npm run site -- back`** moves the domain to the deployment before. The free plan allows one step *(read)*.

### 10. Stop 2: backups, overview, the proof

**Backups: `npm run site -- backup`,** once a week, by hand

- One `pg_dump`, from the image of Postgres that the app uses anyway, as `postgres` on port 5432. One run gives one moment for all tables.
- **It holds** the rows of our tables, and of `auth.users` and `auth.identities`. **It leaves out sessions and passes:** players sign in again, and a stolen backup opens no account. This departs from the parent's "all tables, those of the sign-in too"; its criterion 55 still holds.
- **Encrypted** with Node's own AES-256-GCM. The key stands in `.env.site.local`, and a copy in the owner's password manager: without it a backup is worth nothing.
- Backups older than 30 days are removed, once the new one was read back whole.

**Putting back: `npm run site -- restore <file>`** goes only into a database without players. It migrates to the backup's number, puts the rows in, migrates to today's number, and gives each account the new stamp (child 32).

**The overview: `npm run site -- overview`** shows the database's size against the limit, limits reached (as child 12 notes them), the age of the last backup, the live version, and whether strangers are let in.

**The proof that Supabase's web access is closed**

- **A test** makes a database as Supabase does, runs all migrations, and looks at every table: row level security is on, and none of the three roles has a right.
- **The command** looks at the same in the real database at each deployment. From outside it asks REST and GraphQL with the public key, and tries to sign up by e-mail, with a password and as a guest. Any success stops it.

**The clean-up by the clock** is an address that Vercel's schedule calls every 6 hours, with a secret. Supabase asks for "a few user requests each day", and pauses a free project after a week with less *(read)*. So the parent's once a day may be too little.
Nothing was found on whether a schedule gets past Vercel Authentication (assumption: it does; tried at stop 2). After the opening it no longer matters.

### 11. What the owner sets by hand

`<ref>` is the project's word in its Supabase address. Every value for Vercel is for **Production alone**.

**Stop 1, in this order**

| | Where | What | Value |
|---|---|---|---|
| 1 | this computer | `npm install -g vercel@latest`, then `vercel login` | – |
| 2 | this computer | `npm run site -- prepare` | makes `.env.site.local`, and asks, without showing it, for a new secret key (Supabase > Project Settings > API Keys) |
| 3 | Supabase > SQL Editor | paste the text that step 2 printed, **Run** | makes `leafpeek_app` |
| 4 | this computer | `npm run site -- deploy` | the first deployment |
| 5 | https://leafpeek.app | sign in once | – |
| 6 | Supabase > Authentication > Sign In / Providers | Allow new users to sign up | **off** |

**Step 2 hands the two secrets to Vercel itself,** with `vercel env add`: `LEAFPEEK_DATABASE` and `SUPABASE_SECRET_KEY`. A value goes to its standard input, so it stands in no argument and in no list of programs. The pooler's address and the numbers of project and team stand in the pattern of `.env.site.local`: none is a secret.

**Set already, on 2026-12-23:** at Vercel `SUPABASE_URL`, `LEAFPEEK_ADDRESS`, the domain, the toolbar off, and Vercel Authentication on All Deployments; at Supabase the rows "Now" of the sign-in's plan, and SSL enforced.

**Stop 2**

| Where | What | Value |
|---|---|---|
| Supabase > Database Settings > Database access > Password access | Reset database password | into `.env.site.local`, for backups. The app does not use it |
| password manager | the key for the backups | a copy of the line in `.env.site.local` |
| Supabase > Project Settings > API Keys | the publishable key | into `.env.site.local`, for the proof from outside |
| Supabase > Project Settings > API Keys | the older keys `anon` and `service_role` | disabled: nothing of ours uses them |
| Vercel > the project > Environment Variables | `CRON_SECRET`, type **Secret** | from `.env.site.local` |
| Vercel > the project > Firewall > Configure > + New Rule | Rate Limit, by IP address | the number that child 12 sets |

**At the opening:** Vercel Authentication from "All Deployments" to "Standard Protection", which leaves only the domain open; new users on; `LEAFPEEK_SITE_CLOSED=no` in `.env.site.local`, by which the command knows what a stranger may see. Any other word, or none, means closed.

### 12. What the free plans allow

| Limit | What happens past it |
|---|---|
| **Vercel:** 100 GB of traffic, 1 million requests, 1 million calls of functions, 4 hours of computing a month | The site can be paused: visitors see an error 503. **It does not come back by itself after 30 days,** as the parent assumed; one has to write to Vercel, or pay |
| **Supabase:** 500 MB of data, as a month's average | After a notice and one time of grace, requests get an error 402 |
| **Supabase:** a disk of 2 GB | At 95 % nothing can be written |
| **Supabase:** 5 GB out a month | As with the data |
| **Supabase:** little use for a week | A mail, and about a week later the project is paused, until the owner presses "Resume project" |
| **Supabase:** no backups of its own | Section 10 |

- **Each page counts twice at Vercel:** once for `proxy.ts` and once for the page.
- **At stop 1** none of this is near, but the pause: when the owner does not play for a week, the mail comes.

## Acceptance criteria

**Stop 1**

1. With made-up reader's files in `public/reader/`, the built app gives each one with the status, type, policy and keeping that `readerAnswer` gives. For a missing file, a folder, and an address with `%2f` or `%5c` it gives a 404 that is not kept.
2. The version of the app is the same whether the rules for `public/reader/` are in the build or not, as long as the reader is the same.
3. The app's connection to a name under `.pooler.supabase.com` is refused when the certificate is signed by another root or is for another name. It sends no time limit of its own, and is closed after one use.
4. On Supabase's own Postgres 17, the text of `prepare` makes a user as whom all migrations run, also one that takes longer than the user's limit. It cannot read `auth.users`. The text holds no password.
5. After all migrations every table in `public` has row level security, and `anon`, `authenticated` and `service_role` have no right on any. A made-up migration without them fails the test.
6. With the database away the sign-in page opens, and `/health` says 503. With a wrong number no page is given.
7. `deploy`, tried with a stand-in for `vercel`, keeps the order of section 9. A failure at each step before the switch leaves the domain where it was, and a gap for strangers is found before the database is touched. After the switch a failure says that the new version is live, and how to go back. With a file `.env.production.local` in the working folder, none of its values is in the result.
8. **On the real site:** a stranger's request for `/`, `/sign-in`, `/health` and `worker.js` gets nothing of ours, on the domain, on the project's own `vercel.app` address and on that of the deployment.
9. **On the real site:** the owner signs in with Discord, stays signed in over a reload, and signs out. If sharing the game is built by then, they share it, and the reader starts.

**Stop 2**

10. **(Parent 52)** The database tests pass on Postgres 18 and on Supabase's 17, there as `leafpeek_app` and with one use for each connection. Signing in, news, settings and history work on the real site.
11. **(Parent 53)** Over a version with a migration, the version before works until the switch, also in a process that starts after the migration, and again after `back`. An open page still gets each file of its reader.
12. **(Parent 54)** Criterion 5, and each deployment asks from outside as in section 10. When a table is given, or one of the three sign-ups works, the command stops before the switch.
13. **(Parent 55)** A backup put into an empty database gives the same accounts, settings and history, and players can sign in. A backup with one changed byte, or cut off, is refused before anything is written. It holds no session.
14. **(Parent 55)** With the database at its limit, records are refused, and settings and deletions go through. The overview shows size, limits reached, and the last backup's age.
15. **(Parent 56)** On the real site a first visit loads at most 22 MB, and no reader's file runs our code. In Docker, a "news" and a sent record take at most 14 ms of computing each at the median, with a new connection each time.
16. The clean-up refuses a call without its secret, and Vercel's own list shows four runs a day.

## Risks

| Risk | What is done |
|---|---|
| **A switch at Vercel opens the site before its time** | Step 1 of the command looks at the switch, steps 3 and 7 ask as a stranger; new accounts are off at Supabase |
| **The first deployment meets something that no page says** | Every assumption here is settled by it, with only the owner there |
| **Vercel's build program changes** | The command looks at the result, and the site stays as it was when that fails |
| **Supabase changes its root certificate** | The app then refuses the database, and the command says so before the switch. The file is replaced |
| **A one-time code of a sign-in stands in Vercel's log for an hour** (it keeps addresses with what follows the `?`) | It works once, and only with a cookie of the same browser. The notice names the log (child 16) |
| **Only one computer can bring a version or read a backup** | `.env.site.local` can be made again but for the backups' key. Hence its copy |
| **The two stops lie far apart:** stop 2 waits for 11, 12, 29, 32 and 35 | The plan can be split after its step 6 |

## Sources

- **Vercel** (`vercel.com/docs/`): `cli/deploy`, `cli/build`, `cli/curl`, `cli/promote`, `cli/rollback`, `limits`, `plans/hobby`, `limits/fair-use-guidelines`, `functions/usage-and-pricing`, `deployment-protection` with "Vercel Authentication" and "Protection Bypass for Automation", `how-vercel-cdn-works/compression`,
  `routing-middleware`, `functions/configuring-functions/region`, `headers/request-headers`, `encryption`, `environment-variables/sensitive-environment-variables`, `vercel-toolbar/managing-toolbar`, `logs/runtime`, `schedules` with `handle-runs` and `limits`, `vercel-firewall/vercel-waf/rate-limiting`.
- **Supabase** (`supabase.com/docs/guides/`): `database/connecting-to-postgres`, `database/connection-management`, `database/postgres/roles`, `database/postgres/timeouts`, `platform/ssl-enforcement`, `platform/free-project-pausing`, `platform/database-size`, `platform/billing-faq`, `platform/backups`, `api/securing-your-api`, and the notes on hanging connections and on "Connection refused".
