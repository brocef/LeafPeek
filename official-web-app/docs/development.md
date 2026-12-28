# Working on the official web app

Setting it up is in the [README](../README.md), "For developers". Run every command below in this folder, `official-web-app/`.

## Commands

| Command | What it does | Needs |
|---|---|---|
| `npm run library` | builds the library as it is now, installs the app's packages again with a fresh copy of it, and makes missing settings files | the root's packages (`npm ci --ignore-scripts` there) |
| `npm run dev` | starts Postgres and Supabase's sign-in program (`compose.dev.yaml`), brings the database up to date, makes the reader's files and starts the app at `http://localhost:3000`. With `LEAFPEEK_NAME_SIGN_IN=yes` one signs in there by typing a name | Docker, `.env.development.local`, and for the reader Python 3.13 or newer, or Rust while `shared/which-reader.ts` says `rust` |
| `npm run settings` | makes `.env.development.local` and `.env.production.local` where they are missing; `npm run library` does it too | Node only |
| `npm test` | the plain tests and the type check | Node and `git` |
| `npm run test:full` | builds the app twice, the second time as the official site with made-up reader's files, compares the two versions and asks for these files, then runs the database tests and the browser tests | see below |
| `npm run test:other-reader` | `npm test` and `npm run test:full` with the other word in `shared/which-reader.ts`, which it puts back at the end. Run it too after a change to how the reader is made, loaded or told of, until one of the two readers goes | as `test:full`, for both readers |
| `npm run test:container` | builds the image and runs the container's tests; some minutes | Docker, and `git` |
| `npm run build` | builds the app's pages | Node only |
| `npm run pictures` | makes the pictures of the site that the README shows (below) | `npm run build` before it, Docker, and what the browser tests need |

After any change here, run `npm test` and `npm run test:full`. After a change to the container's files or images, and before a release, run
`npm run test:container` too.

**What `test:full` needs**

- Docker running. `test/supabase.ts` starts Postgres, the sign-in program and a made-up Discord once for the database tests and once for the browser's, on free ports and under names that begin with
  `leafpeek-test-`. They are removed at the end, also when the run is stopped.
- `openssl`, and Playwright's own Chromium (`npx playwright install chromium`, once).
- Without one of them it fails and says what is missing.
- The browser has no window and is not your own, and no request leaves the computer: Discord is a made-up one, whose certificate only the sign-in program trusts.
- **All test files share the one sign-in program,** so each makes players of its own (`test/discord.ts`). Tables of ours are in a database of each test's own.
- One test needs the ports 54329 and 9999, and is skipped while `npm run dev` has them.
- **For the tests of sharing** (`test/browser/share.test.ts`): what the reader in `shared/which-reader.ts` needs. The one in Rust needs Rust, which compiles it before the first of them (`test/build-reader.ts`), and no Python. The one in Python needs Python 3.13 or newer and its downloads, and so do the tests of a player who changes from it to the one in Rust: fetched once with `python tools/build_reader.py --download-only` at the repository's root. Without what they need, tests are
  skipped and say why. With `LEAFPEEK_READER_DOWNLOADS` set they fail in place of that.
- **No test shares a real window.** `test/browser/canvas.ts` takes the browser's `getDisplayMedia` away before the page loads, and puts a canvas with a made picture in its place. A test that shares goes through it.

- **The overlay in the tests is a made-up one** (`test/overlay-program.ts`), on a free port to which the browser is led, so a real overlay on the same computer is not touched. `test/browser/overlay.test.ts` has the pages count as those of a site on the internet,
  so that the browser asks before one of them reaches the computer. The test gives the answer through the browser's debugging interface.

**Next.js allows one `next dev` in a folder at a time.** So only `test/database/name-sign-in.test.ts` may run it among the database tests, which run side by side,
and no `npm run dev` of your own may run in this folder meanwhile.

**`npm run dev` loads open pages anew** when it is started again. Only Next.js's development tools do that; on a real site an open page stays as it is.

**The reader's files** stand in `reader/` with `npm run dev`, which makes them at each start out of LeafPeek as it is in the clone. After a change in the worker itself
(`web/library/src/reader/`), run `npm run build:reader` at the repository's root first. [The folder's page](../reader/README.md) says what belongs there. The route that gives them out is `app/reader/[...path]/route.reader.ts`. The ending
of its name keeps it out of every build. Change its rules in `shared/reader-files.ts` and in the `Caddyfile` together, and run `npm run test:container`, which compares them. `npm run test:full` compares them with the build of the official site (`rulesFor`, `proxy.ts`).

**Which reader players get** is one word in `shared/which-reader.ts`, `rust` or `python`. The tools, the page's texts, the licences and the tests follow it. It says `python` until the owner decides the switch ([official-site.md](official-site.md), "The switch to the reader in Rust, and the way back"). Once nobody needs the way
back any more, the word goes, with all that asks for it. The tests of a player who comes from the reader in Python, and of one that breaks, run only with `rust`.

## What a player's browser loads

Measured on 2026-12-27 on a Mac, in Chromium with a profile of its own, from the press of "Share the game" until the status bar was read. Without a press nothing of the reader is loaded.

| | The reader in Python | The reader in Rust |
|---|---|---|
| **First visit,** requests | 10 | 2: `worker.js` and `leafpeek.wasm` |
| Bytes, compressed with brotli as well as it can | 22,926,665 | 1,992,971 |
| Bytes, with brotli at level 4, as a server does it that compresses while it answers | 23,689,085 | 2,578,135 |
| Bytes, with gzip | 23,849,579 | 2,815,318 |
| Bytes, not compressed | 30,977,510 | 8,181,951 |
| **Each later visit** with the same version | 1 request, `worker.js`, answered 304 without content | the same |

- **How they were counted:** the requests as the tests' own server (`test/browser/front.ts`) got them, and the bytes by compressing these files. `.whl` and `.zip` count as they are, since servers do not compress them. The headers of the answers are not in it.
- **How well Vercel compresses `leafpeek.wasm`** was not measured. The page says "about 3 MB" (`shared/which-reader.ts`).
- **A new version of LeafPeek** is loaded whole again, since its files have other addresses.
- **The pages' own scripts and styles** are the same with both, 11 requests.

## More on the tests

**The news that the server tells an open page** stand word for word in `test/plain/news.test.ts`, since pages of the version before are still open during an update. Add
lines there, and change none; see [design.md](design.md), "The news".

**On Windows** the tests of what a program does when it is asked to stop are skipped, and say so: Windows has no SIGTERM, and `kill` ends a program there before it can do anything.
The app itself runs in Linux containers there too.
Nor does a program read the reader's files there while `test/plain/keep-reader.test.ts` ends starts midway: Windows may refuse to replace a file that is open.

**A program that a test starts ends with the test**, also when the test's process is killed. Start one that starts others with `runTied` (`test/program.ts`): it and they hold a
connection to the test, and end when that closes. None of them may wait for the standard input to end instead. They share it, and on Windows one that reads it holds up the others.

**The tests of `npm run site`** (`test/two-builds/deploy.test.ts`, `test/plain/prepare.test.ts`) need only Node and `git`. `test/site/programs.mjs` stands in for `vercel`, `npm`, Python and the tool of the reader in Rust, and the repository is a made-up one,
so nothing reaches Vercel or Supabase and no `vercel` need be installed. When the command calls `vercel` in a new way, teach the stand-in the same. On Windows they are skipped: the command is made for a Mac.

**What `test:container` does**

- It runs the README's own commands and blocks, so those cannot drift from what works. Change the README and the test together.
- It runs in a copy of the repository with settings files of its own, and never reads yours.
- Everything it makes in Docker has a name that begins with `leafpeek-test-`, and is removed at the end, also when the run is stopped. The images it is built
  from and Docker's build cache stay.
- It uses free ports. **It cannot run beside a copy of the app that is running on the same computer**, because the network's addresses are fixed: Docker then
  says "Pool overlaps with other one on this address space". Take that copy down first, without `--volumes`.

## The README's pictures of the site

`npm run pictures` makes `docs/pictures/sign-in.png` and `docs/pictures/reading.png` (`test/pictures/readme.test.ts`). Run it after a change to what they show, after `npm run build`, and look at both before you commit them.
`LEAFPEEK_PICTURES=<folder>` writes them somewhere else first.

Nothing real is in them. The site runs on this computer beside a made-up Discord, the player is made up, and a canvas stands in for the game's window. It shows `test/pictures/game-1.png` and then `game-2.png`, which were drawn for this:
the shop, its seller and the numbers are invented. It checks nothing, so `npm run test:full` leaves it out.

## How the app takes the library

- **The app has its own `package.json` and `package-lock.json`.** It is no workspace of the root, so `npm ci` at the root installs nothing of the app.
- **`@leafpeek/web` is `file:../web/library`, installed as a copy** (`.npmrc`, `install-links=true`), as if it came from a registry. Only what the library
  publishes is there. A link in its place would lead to the React of the repository's root, and a page would hold two.
- **The copy does not follow the library.** After a change under `web/library/`, or a merge that brings one, run `npm run library`.
- `npm ci` alone copies the library as it was last built. If it was never built, the type check and the build say that `@leafpeek/web` cannot be found.

## Settings files

[design.md](design.md), "Settings files", says which there are.

- **A new setting** that is the same for everybody goes into the tracked file; one that a person must fill in, or a secret, goes into the pattern in `settings/`, empty.
  `test/plain/settings-files.test.ts` lists the names that the tracked files may hold, and fails for any other.
- **Each new setting also goes into `.env.example`.** `test/plain/example.test.ts` reads the code, Compose's files and the `Caddyfile`, and fails when the list lacks a setting, names one that
  nothing reads, or is wrong about the files it stands in.
- No test opens a settings file of this computer. Those that run `npm run dev` give it a folder of their own.

## A migration that takes long

Docker calls the server unhealthy after about 2.5 minutes, and the update then says STOPPED while the migration still runs. If a migration could take longer on a
large database, raise the server's `start_period` in `compose.app.yaml` in the same change.

## Packages

Versions are written exactly for all packages that the app runs on. A new package, or a newer version, is reviewed by a person before it is merged.

**The images** are named by version in `Dockerfile` (`node`, three times, `caddy` and `postgres`), and in `compose.app.yaml` (`supabase/gotrue`, the sign-in program). `compose.dev.yaml` names the same `postgres` and `supabase/gotrue`, and
`test/keep-postgres.ts` the same `postgres`: change them together.

**When Dependabot opens a pull request**

GitHub's Dependabot looks for new versions of what the app runs on, not of the tools for tests and builds, once a week (`.github/dependabot.yml` at the repository's root). A pull request of it is a notice, and not something
to merge as it is.

1. Read the release notes, and the project's own page of security advisories: GitHub's alerts miss some of them.
2. Take the change into a branch, and see that the lock file brings no package that nobody has reviewed.
3. Run `npm run library`, `npm test`, `npm run test:full` and `npm run test:container`.
4. If the new version closes a fault that touches this app, make a release whose title begins with "Security:".

A new major version of Node or Postgres is never proposed. Postgres cannot read the files of an older major version, so that needs steps of its own.
