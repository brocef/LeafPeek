# Plan: the official web app gives out the reader's files, and its pages change without asking the server

For the spec beside it. Paths are in `official-web-app/` unless they begin with `web/`, `docs/` or `leafpeek/`. "Seen failing" means: run the new test before the change, and note the failure in
`implement/round-1.md`. After each step `npm test` passes, and after steps 2 to 4 `npm run test:full` too. No package is added, and no migration.

**The trial's code** is in `/private/tmp/claude-501/s/919548999155/scratchpad/web-app-reader-files/`, if it is still there: to look at, not to copy, since it was written without tests.

## Step 1: the library shows an app's own notices

- **Change** `web/library/src/pages/App.tsx`: the property `notices?: readonly ViewNotice[]`, drawn with `Banner` above the page in every state, also before there is a view and with `route={null}`.
- **Tests,** seen failing: `web/library/test/pages/app.test.tsx`, in each of the five states, with `route={null}`, and none without `notices`.
- **Then** `npm run build:app` at the root, and commit what it writes in `leafpeek/host/web/app/`.
- **Done when** `npm test` and `npm run check:next` at the root, and `tests/test_built_app.py`, `tests/test_web_library.py` and `tests/test_official_web_app_apart.py` pass (criterion 15).

## Step 2: one page, with the part behind `#`

- **New:** `app/(player)/pages.ts` (`PROFILE`, `pageAt(hash)`), `app/(player)/Profile.tsx` (today's `profile/page.tsx`, drawn in the browser).
- **Change:** `app/(player)/page.tsx` (asks who is signed in; the card while the database is away; else `Shell`), `app/(player)/Shell.tsx` (reads the `#` with `useSyncExternalStore`, whose value on
  the server is null; plain links; takes over `Live`), `shared/sign-in.ts:316` (where a failed sign-out leads), `app/player.ts` (its comment).
- **Remove:** `app/(player)/layout.tsx`, `Live.tsx`, `routes.ts`, `plugins/`, `settings/`, `profile/`, and `test/plain/routes.test.ts`.
- **Tests,** seen failing: new `test/plain/pages.test.ts` (each address, `#/profile`, names that are no text) and `test/browser/without-server.test.ts` (criteria 1 and 2, with Postgres of its own, so
  that it can be stopped; what reaches the stand-in for the proxy is counted there). `test/browser/chromium.ts` and `front.ts`: a trusted certificate, and a list of requests.
- **Change with them:** `test/browser/pages.test.ts`, `test/database/pages.test.ts` (one page; the old addresses are 404), `attack.test.ts:88` (routes), `database-away.test.ts`, `sign-out.test.ts`,
  `name-sign-in.test.ts`. The tests of `app/only-ours.ts` stay: the address that is no text now gets 404 either way, and must still write nothing into the log.
- **Done when** criteria 1, 2, 3 and 5 (without its last sentence) pass.

## Step 3: the welcome, the version and the account

- **New:** `shared/messages.ts` (the welcome's form, and `readMessage`, which gives nothing for what it does not know), `shared/mark.ts` (the account's mark), `shared/version.ts` (`ourVersion()` from
  `LEAFPEEK_VERSION`, else `development`; `versionOf(static folder, reader folder)`).
- **Change:** `session/sockets.ts` (sends the welcome in the callback of `handleUpgrade`; `#check` also gives the account), `app/(player)/stay-connected.ts` (reads it; leaves for another account; tells
  the version; renews every 24 hours while connected, and leaves at 401), `page.tsx` and `Shell.tsx` (version, mark, `notices`), `container/start.ts` (works out the version), `.env.example`
  (`LEAFPEEK_VERSION`, in the part for programs).
- **Tests,** seen failing: `test/plain/messages.test.ts` (criterion 8, with the welcome word for word), `test/plain/version.test.ts` (criterion 13, with made-up folders; Next.js's folder with the
  build's number changes nothing), `test/plain/stay-connected.test.ts` (another account, a new version and the old one again, 24 hours by the test's clock), `test/database/session-program.test.ts`
  (the welcome comes first and holds no id), `test/browser/versions.test.ts` (criteria 4 and 7; the programs are started with another `LEAFPEEK_VERSION`).
- **By hand, once:** `npm run build` twice, and compare what `versionOf` gives. Write both into `round-1.md`.
- **Done when** criteria 4 to 8 and 13 pass.

## Step 4: the reader's files in development and tests

- **New:** `shared/reader-files.ts` (path and host to an answer, with the types that Caddy gives), `app/reader/[...path]/route.reader.ts`, `reader/README.md` (what belongs there, and who puts it there).
- **Change:** `next.config.mjs` (the ending `reader.ts` for the development server alone; `reader/` left out of the pages' headers), `scripts/dev.ts` (gives the folder `reader` beside the settings files
  as `LEAFPEEK_READER`), `.env.example`, `.gitignore` (`/reader/*`, `!/reader/README.md`), `test/browser/front.ts` (answers `/reader/` with the same function), `test/plain/imports.test.ts:8` (leaves `reader` out).
- **Tests,** seen failing: `test/plain/reader-files.test.ts` (headers, types, each kind of 404, paths that lead out of the folder), `test/browser/reader.test.ts` (criterion 10, also with a
  WebAssembly module of 8 bytes and a second version), `test/browser/dev.test.ts` (one file and one 404 through the route), `test/database/name-off.test.ts` (a build holds no such route).
- **Done when** criterion 10 and the second half of 14 pass.

## Step 5: the volume

- **New:** `container/reader.ts` (`keepReader(from, to)` and `oneAtATime(database, work)`, with a lock number of its own).
- **Change:** `container/start.ts`: with a third argument, the volume's folder, it keeps the reader's files before it changes the database. Without one it copies nothing, as in tests.
- **Tests,** seen failing: `test/plain/keep-reader.test.ts` (versions in a row, going back, nothing to give out, a damaged file, an unfinished folder left behind) and
  `test/database/keep-reader.test.ts` (two starts at once; a start that is killed when its unfinished folder appears, which the test hears from `fs.watch`).
- **Done when** criterion 12 passes but for the full disk.

## Step 6: the image and the proxy

The riskiest step, since it changes how the site is started. Everything that it joins is tested by then.

- **New:** `container/compress.mjs`.
- **Change:** `Dockerfile` (a stage that compresses `reader/`; `/app/reader`; a fixed number for `leafpeek-app`; the empty folder `/var/lib/leafpeek-reader`, which belongs to it; the third argument in
  `CMD`), `compose.app.yaml` (volume `reader`: writable for `server`, `read_only` for `proxy` at `/srv/reader`), `Caddyfile` (`handle /reader/*` with a rule for files that are there, and 404 with
  `no-store` for all else).
- **Tests,** seen failing: `test/container/compose.test.ts` (criterion 9 against `shared/reader-files.ts`; the proxy cannot write; the user's number), `test/container/update.test.ts` (each made-up version
  gets a reader of its own, added with `git add --force`; criterion 11, with the version in the welcome), new `test/container/full-disk.test.ts` (a small `tmpfs`; the sentence, and the version before is whole).
- **Done when** `npm run test:container` passes, and with it criteria 9, 11, 12 and 14.

## Step 7: documents and records (Documentation Sync)

| Document | What changes |
|---|---|
| `docs/design.md` | "The pages": one page, `#`, no part of the script loaded later, who is signed in, the mark (today it says that the browser gets the name and nothing else). "The container": the volume, the lock, the user's number. "New versions": the welcome, the rule for messages, how the version is made |
| `README.md` | "Take a new version": open pages say so, and the disk needs room for two versions of the reader. Step 7 of "Run it on your own computer": the sentence about the full disk |
| `docs/development.md` | the folder `reader/`, the route of development, the messages kept word for word, that `npm run dev` loads open pages anew after a restart |
| `docs/displays.md` of LeafPeek [Public-Display-API] | `notices`, under "A web app of your own can show the same pages" |
| `docs/release-notes/upcoming/<this item's folder>.md` [User-Visible] | for developers: `App` takes `notices` |
| `docs/capabilities/official-web-app/plugin-pages`, `profile` | the wording of the spec's "Capability changes"; both stay Partial |

Not touched: the entries for games, recordings, plugins, commands, `docs/compatibility.md` and `AGENTS.md`. `docs/design.md` of LeafPeek [Design-Decision] stays too: `notices` follows its section on the web app.

**Done when** `tcw validate` reports no error and `python -m leafpeek check-rules leafpeek/` finds nothing.

## Verification: what tests cannot check

- **The QA plan** (`../spec/qa-plan.md`), by a person; step 5 there is the only try of an update with a real window.
- **On Windows:** `npm test` and the browser tests on the Windows PC before the merge. The tests that stop a program with SIGTERM cannot pass there (`docs/development.md`).
- **Real files of the reader:** child 4 tries the policy with Pyodide, child 7 the whole way.
