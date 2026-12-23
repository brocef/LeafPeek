# Round 4: the reader's files, given out by the proxy and kept in a volume

Steps 4 to 6 of the plan with their share of step 7, the second of its two merges. Branch and worktree `reader-files-2`, from `main` (d99c6da4). Paths are in `official-web-app/`. It answers no rejection.

## What was done

1. **Development and tests (step 4):** `shared/reader-files.ts` holds the rules, and `app/reader/[...path]/route.reader.ts` gives the files out with `npm run dev`. The app's version counts the reader's version and policy.
2. **The volume (step 5):** `container/reader.ts`, called by `container/start.ts` around the migration, under one lock.
3. **The image and the proxy (step 6):** the stages `reader` (empty) and `compressed` in the `Dockerfile`, `container/compress.mjs`, the volume in `compose.app.yaml`, the rules in the `Caddyfile`.
4. **Documents:** `docs/design.md` (two new sections), `docs/development.md`, `README.md`, `.env.example`, `reader/README.md`.

No capability or term changed in this round, no package and no migration was added.

## Tests

| What | Result |
|---|---|
| `npm test` | 340 passed |
| `npm run test:full` | 1, 359 and 36 passed (build, database, browser) |
| `npm run test:container` | 58 passed |
| `tests/test_official_web_app_apart.py` | 5 passed |
| `check-rules`, `tcw validate` | nothing found, 0 errors |

Not run: the full Python tests, the root's `npm test` (nothing under `web/` changed), and anything on Windows.

**Seen failing before the change**

- For lack of their file alone: `reader-files.test.ts`, `keep-reader.test.ts` (plain), `compress.test.ts`.
- For the behaviour: 3 tests of the version, the import rule, the development route, 5 of `compose.test.ts`, 5 of `update.test.ts`, `full-disk.test.ts`, and the lost lock.
- **Passed at once, or were red only for lack of a file, so the code was broken for a moment:** the worker's policy, its `no-cache` and the encoded slash (browser); a route of development in a build; the lock, the
  replacing by renaming, the order around the migration, the list and the clean-up after a full disk (volume); four rules of the `Caddyfile` and the volume's owner. Each time a test failed.
- The test over HTTP/2 was written after the rules. One of the broken rules made it fail.

## What the plan and spec got wrong

- **The pages' headers** are left out for `/reader/` in development alone. In a build it is an unknown page, and a test asks that every page has them.
- **The lock can be lost early.** Node closes a SQLite file, and so frees its lock, once nothing refers to it. The test with two containers found it. The app itself was not affected; `lockVolume` now keeps the file.
- **`additional_contexts` must stand at both services** that are built from the image. With one alone, Docker mixed up the two builds. `compose.app.yaml` gives both the same build, so only the tests can meet this.
- **Added:** `withReader`, which holds the order of a start, so that the tests run the same one; an `ETag` and 304 in `shared/reader-files.ts`, so that the browser test meets a 304 as with Caddy.

The plan and spec were corrected for these.

## Good to know

- **On Windows,** `test/plain/keep-reader.test.ts` runs without the program that reads meanwhile, since Windows may refuse to replace an open file. Nothing here was tried there.
- **A test run that is ended by force together with its helper** leaves its images. They were removed by name.

## Not proven until there is a real reader

- That Pyodide runs under the policy (child 4), and the whole way with a share (child 7).
- How long real files take to compress and to copy, and how much room they need.
- A page of the version before that loads its files after an update: tested by request, not with an open page.
