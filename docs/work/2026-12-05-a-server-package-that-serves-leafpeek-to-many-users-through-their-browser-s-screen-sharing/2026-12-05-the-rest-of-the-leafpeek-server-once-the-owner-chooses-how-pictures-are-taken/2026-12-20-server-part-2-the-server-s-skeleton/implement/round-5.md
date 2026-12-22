# Implement, round 5: the app apart from the library

This round carries out **the owner's decision of 2026-12-22** (the parent's comments of that day): the code is the official LeafPeek web app, and no part of the
library. It also puts right the two findings of the review of round A. Steps 12 to 15 are not begun.

Branch `server-part-2`, worktree `.claude/worktrees/server-part-2`. `origin/main` was merged first.

## What was done

1. **The move** (754e0cbf). `server/` is `official-web-app/`, with `git mv`. It has its own `package.json`, lock file, commands, settings example, README and
   `docs/`, and is no workspace of the root. The root's npm files and `web/next-check` are again as on `main`, but for two comments.
2. **The review's findings** (b568c9b0).
   - A test requires the migration files' numbers to be 1, 2, 3 and so on, each once. It needs only Node, so `npm test` runs it.
   - A test shows that a renewal with no answer is given up after 30 seconds, and tried again.
3. **The library's comments** (2007e4a0) spoke of "the server" in five files of `web/library/` and two of `web/next-check/`. The local app was built again (36690dd5):
   only its list of inputs changed.
4. **Documents** (acc3b0b5). `CONTRIBUTING.md` is `main`'s again. The app has one short paragraph in `README.md` and one in `docs/design.md`; the rest is in
   `official-web-app/docs/`.
5. **Records and the test** (716a9703). The term is `official-web-app`, the capability `official-web-app/sign-in`. `tests/test_official_web_app_apart.py` keeps the two
   apart.
6. **The spec and the plan** (6ad860b1): a section "Apart from the library" in each, and corrected names, folders, commands and steps 12 to 15.

## How the app takes the library

- `@leafpeek/web` is `file:../web/library`, installed as a copy (`install-links=true` in `official-web-app/.npmrc`).
- npm's usual way is a link. The library would then look for React from its own folder and find the root's, beside the app's own.
- The copy holds what the library publishes, so the library must be built first. `npm run library` in the app's folder builds it and installs.

**What each install brings, seen in a fresh clone**

| Command | Packages | Holds |
|---|---|---|
| root `npm ci --ignore-scripts` | 110 | the library's, as on `main`: no `better-auth`, `pg`, `ws` or Playwright, and nothing in `official-web-app/` |
| app `npm ci --ignore-scripts` | 103 | the app's, and the copy of the library; without `dist/` if the library was not built, and the type check then says so |
| app, as the image will (`--omit=dev --omit=optional`) | 51 | neither Playwright nor `sharp` |

The app's lock file was made from the approved one. Every package in it but the library has the version and fingerprint of the approved file, and none is new.

## How the tests were seen to fail

- Migration numbers: with a file 0003 and no 0002, and with two files 0001.
- The renewal's limit: without the limit, with 60 seconds, and with 20.
- The app's imports: with a file that imports `../../web/library/src/index.ts`.
- The library's test: with a file in `web/` that names the app, and with the app as a workspace of the root.

## Results, 2026-12-22

| Where | Command | Result |
|---|---|---|
| root | `npm ci --ignore-scripts`, `npm test`, `npm run check:next` | passed; 520 + 6 tests |
| app | `npm run library`, `npm test` | passed; 72 tests and the type check |
| app | `npm run test:full` | passed; 268 database and 10 browser tests |
| root | 22 Python test files: web library, built app, host process, UI parts, the new test, and those that read documents | 1559 passed, 7 skipped |
| root | `check-rules leafpeek/`, `tcw validate` | no forbidden names; 0 errors |

## Departures

- **Two texts of the app changed**, because they held the old name: the sign-in page says "Sign in to LeafPeek with your Discord account.", and the log's sentence
  about a refused id or secret names `official-web-app/.env`.
- **`npm run test:server` is now `npm run test:full`.** The app's `npm test` includes the type check.
- The container's user, not built yet, is `leafpeek-app` in the spec and the plan.

## Where the old names still stand

- `docs/work/`: history, and the parents' specs.
- `official-web-app/docs/design.md`: one sentence that says what the app was called when the spec was written.
- `docs/findings-m0-situations.md`: `server/` is a folder of another project.
- `tests/test_port_in_use.py` and `tests/test_web_page.py`: "leafpeek_server" in two tests' names means the small web servers of `leafpeek run`.

## What is left

- The parents' `capabilities.yaml` still declare `server/share-screen`, `server/plugin-pages`, `server/kept-between-visits`, `server/kept-pictures` and
  `server/self-host`. None exists yet. They should go under `official-web-app/` before the parts that write them.
- `AGENTS.md` was left alone, as asked. Lines for it are proposed in the report to the orchestrator.
- Round B: steps 12 to 15.
