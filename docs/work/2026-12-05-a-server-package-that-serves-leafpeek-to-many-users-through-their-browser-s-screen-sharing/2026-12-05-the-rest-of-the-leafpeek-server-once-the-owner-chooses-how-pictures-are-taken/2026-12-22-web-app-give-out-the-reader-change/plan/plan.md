# Plan: the official web app gives out the reader's files, and its pages change without asking the server

For the spec beside it. Paths are in `official-web-app/` unless they begin with `web/`, `docs/` or `leafpeek/`. "Seen failing" means: run the new test before the change, and note the failure in
`implement/round-1.md`. After each step `npm test` passes, and after steps 2 to 5 `npm run test:full` too. No package is added, and no migration.

**Two merges:** first the pages (steps 1 to 3), then the files (steps 4 to 6), each with its share of step 7. Before each, the project's Python tests pass too (`.venv/bin/python tools/test.py`). **The trials' code** is in
`/private/tmp/claude-501/s/919548999155/scratchpad/web-app-reader-files/` (`fix/` for step 5, `revise/` for the rest), if it is still there: to look at, not to copy, since it was written without tests.

## Step 1: the library shows an app's own notices

- **Change** `web/library/src/pages/App.tsx`: the property `notices?: readonly ViewNotice[]`, drawn with `Banner` above the page in every state, also before there is a view and with `route={null}`.
- **Tests,** seen failing: `web/library/test/pages/app.test.tsx`, in each of the five states, with `route={null}`, and none without `notices`.
- **Then** `npm run build:app` at the root, and commit what it writes in `leafpeek/host/web/app/`; and `npm run library` in `official-web-app/`, since the app uses a copy of the library.
- **Done when** `npm test` and `npm run check:next` at the root, and `tests/test_built_app.py`, `tests/test_web_library.py` and `tests/test_official_web_app_apart.py` pass (criterion 15).

## Step 2: one page, with the part behind `#`

- **New:** `app/(player)/pages.ts` (`PROFILE`, `pageAt(hash)`), `app/(player)/Profile.tsx` (today's `profile/page.tsx`, drawn in the browser).
- **Change:** `app/(player)/page.tsx` (asks who is signed in; the card while the database is away; else `Shell`), `app/(player)/Shell.tsx` (reads the `#` with `useSyncExternalStore`, whose value on
  the server is null; plain links; takes over `Live`; takes `?problem=` out of the address), `shared/sign-in.ts:316` (where a failed sign-out leads), `app/player.ts` (its comment). The words for how one signs in come from `page.tsx`: a site's script may not mention signing in with a name
  alone (`test/database/name-off.test.ts`). **Also new:** `app/Again.tsx`, since a plain link "Try again" loses what stands behind `#`.
- **Remove:** `app/(player)/layout.tsx`, `Live.tsx`, `routes.ts`, `plugins/`, `settings/`, `profile/`, and `test/plain/routes.test.ts`.
- **Tests,** seen failing: new `test/plain/pages.test.ts` (each address, `#/profile`, names that are no text), a line in `test/plain/imports.test.ts` (nothing in `app/(player)/` holds `next/link`,
  `next/navigation`, `next/dynamic` or `import()`), `test/browser/without-server.test.ts` (criteria 1 and 2, with a stand-in before Postgres that can be stopped, `test/silent.ts`). `test/browser/chromium.ts` and `front.ts`: a
  trusted certificate, and a list of requests.
- **Change with them:** `test/browser/pages.test.ts`, `test/database/pages.test.ts` (one page; the old addresses are 404), `attack.test.ts:88` (routes), `database-away.test.ts`, `sign-out.test.ts`,
  `name-sign-in.test.ts`. The tests of `app/only-ours.ts` stay: the address that is no text now gets 404 either way, and must still write nothing into the log.
- **Done when** criteria 1, 2, 3 and 5 pass (without the 24 hours; a session that ends while the page is connected, and one that ends while the server is away).

## Step 3: the welcome, the version and the account; then the first merge

- **New:** `shared/messages.ts` (the welcome's form, and `readMessage`, which gives nothing for what it does not know), `shared/mark.ts` (the account's mark), `shared/version.ts` (`ourVersion()` from
  `LEAFPEEK_VERSION`, else `development`; `versionOf(.next folder)`, which also takes the pages' headers; the reader's folder comes in with step 4), `app/form.ts` (reads a short form, for signing in by name too),
  `app/sign-out/answer.ts` (what both `sign-out` routes share).
- **Change:** `session/sockets.ts` (sends the welcome in the callback of `handleUpgrade`), `app/(player)/stay-connected.ts` (leaves when the welcome or a renewal names another account; tells the version;
  renews every 24 hours while connected), `app/session/renew/route.ts` (the mark in its answer), both `sign-out` routes (the form's mark; at most 1,000 bytes, as in `sign-in/name/route.dev.ts`), `signOut` in
  `shared/sign-in.ts` (ends nothing when it differs), `Profile.tsx`, `page.tsx`, `Shell.tsx`, `container/start.ts` (works out the version), `.env.example`, `vitest.config.ts` and `package.json` (project `build`).
- **Tests,** seen failing: `test/plain/messages.test.ts` (criterion 8), `version.test.ts` (criterion 13, with made-up folders), `stay-connected.test.ts` (another account by either way, a new version and the old
  one again, 24 hours by the test's clock); `test/database/session-program.test.ts` (the welcome comes first and holds no id), `sign-out.test.ts` (another's mark and none, both routes; criterion 6);
  `test/browser/accounts.test.ts` (criterion 4; for (c) the old session is looked at only after the second sign-in), `versions.test.ts` (criterion 7).
- **Two builds, one version:** `test/two-builds/version.test.ts`, which `test:full` runs alone after its build. It builds again in place, which took 2 to 5 seconds, and compares.
- **Done when** criteria 4 to 8 pass, and 13 without the reader's part.

## Step 4: the reader's files in development and tests

- **New:** `shared/reader-files.ts` (path and host to an answer; the reader's version and its policy now count in `versionOf`, which gets the reader's folder), `app/reader/[...path]/route.reader.ts`, `reader/README.md` (what belongs there, and who puts it there).
- **Change:** `next.config.mjs` (for the development server alone: the ending `reader.ts`, and `reader/` left out of the pages' headers. In a build it is an unknown page, which has them), `scripts/dev.ts` (gives the folder `reader` beside the settings files
  as `LEAFPEEK_READER`), `.env.example`, `.gitignore` (`/reader/*`, `!/reader/README.md`), `test/browser/front.ts` (answers with the same function),
  `test/plain/imports.test.ts:8` (leaves out the top folder `reader/` by its path, so that `app/reader/` is still read).
- **Tests,** seen failing: `test/plain/reader-files.test.ts` (headers, `no-cache` for `worker.js`, types, each kind of 404, the odd addresses of the trial), `test/browser/reader.test.ts` (criterion 10, also with a
  WebAssembly module of 8 bytes, a second version, and a policy that is tightened), `test/browser/dev.test.ts` (one file and one 404 through the route), `test/database/name-off.test.ts` (a build holds no such route).
- **Done when** criteria 10 and 13 and the second half of 14 pass.

## Step 5: the volume

- **New:** `container/reader.ts`: `lockVolume(to, limit)` with `node:sqlite`, `bring(from, to)` before the migration, and `started(from, to)` after it. `withReader` puts them around the migration, so that the tests run the same order as the start. All call a function `step` after each change, which does nothing outside tests.
- **Change:** `container/start.ts`: with a third argument, the volume's folder, it does the four steps of the spec's section 6 under one lock. Without one it copies nothing and takes no lock, as in tests.
- **Tests,** seen failing: `test/plain/keep-reader.test.ts` (versions in a row, going back, a failed update, no version, `.started` unreadable; ended by force at each step while a program reads: a new version, a published one with a damaged,
  a missing and a strange file, going back) and `test/database/keep-reader.test.ts` (held at each step, its Postgres connections ended: another start gives up after a short limit, or goes on when the first has ended).
- **Done when** criterion 12 passes but for the full disk.

## Step 6: the image and the proxy; then the second merge

- **New:** `container/compress.mjs`. **Change:** `Dockerfile` (the empty stage `reader`, with a comment for child 3; a stage that compresses what it holds; `/app/reader`; a fixed number for the app's user,
  who owns the empty folder `/var/lib/leafpeek-reader`; the third argument in `CMD`), `compose.app.yaml` (volume `reader`: writable for `server`, `read_only` for `proxy` at `/srv/reader`), `Caddyfile` (the 404
  for odd addresses first; `handle /reader/*` with rules for `worker.js`, for other files that are there, and 404 with `no-store` for all else).
- **Tests,** seen failing: `test/container/compose.test.ts` (criterion 9 against `shared/reader-files.ts`; the proxy cannot write; the user's number), `test/container/update.test.ts` (each made-up version
  fills the stage `reader` by `additional_contexts` in its `compose.app.yaml`, for both services that are built from it: with one alone, Docker mixed up the two builds; criterion 11; a failed update removes nothing; a second container waits for the lock), new `test/container/full-disk.test.ts` (a small `tmpfs`).
- **Done when** `npm run test:container` passes, and with it criteria 9, 11, 12 and 14.

## Step 7: documents and records (Documentation Sync)

| Document | What changes |
|---|---|
| `docs/design.md` | "The pages": one page, `#`, no part of the script loaded later, who is signed in, the mark and which requests hold it (today it says that the browser gets the name and nothing else). "The container": the volume, the lock, the user's number. "New versions": the welcome, the rule for messages, how the version is made |
| `README.md` | "Take a new version": open pages say so, and the disk needs room for three versions of the reader. Step 7 of "Run it on your own computer": the sentence about the full disk |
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
