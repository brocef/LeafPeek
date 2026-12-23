# Implement, round 1: steps 3, 4 and 2, and a beginning of step 5

Steps 1, 6, 7 and 8 are not begun: they need the branch `browser-reader`. So **no game can be shared yet**, and the item is not ready for review. It answers no rejection.

Branch `share-the-game`, worktree `.claude/worktrees/share-the-game`.

## What was done

1. **Step 3, the pages' policy** (d28da83e, and 4e9102d2 for what was found later). `shared/policy.ts`, `proxy.ts`, `Permissions-Policy`, and the page for unknown addresses drawn for each request.
2. **Step 4, `npm run dev` makes the reader's files** (fbba4fb9). `scripts/reader.ts` looks for Python and runs the tool. The page is given the version, and nothing loads it yet.
3. **Step 2, `top` and `says` of the library's `App`** (88cb48d0), with the local app's built files.
4. **Step 5, unfinished** (5df63d2a). `sharing.ts` and `sharing-words.ts`, tested with a made-up reader. No page uses them.
   - The file says itself what it needs of a reader (`Reader`), since the real one has no `checking`, `begin()` and `lines()` before step 1. The type check says then whether they fit.

## What the plan or the spec got wrong

- **A `proxy.ts` changes how Next.js treats bodies.** It reads each one into its memory before a route is asked. The spec's trial ran only the browser tests; the database tests showed it.
  - A connection that was cut off wrote an error with its stack into the log. So did, with `npm run dev`, a page that gave up a question. `app/only-ours.ts` now keeps both quiet.
  - A body of more than 10 MB would write a line with the address into the log. A request with more than 100,000 bytes, or with a body of a length that it does not say, is now answered 404. The second was 413 before.
  - Two of these mends lean on how Next.js 16.5.3 works inside. The tests see it when a newer one differs.
- **The matcher lacked a slash:** the 404 page of `/_next/staticx` had no policy. The plan is corrected.
- **`test/plain/imports.test.ts` could not stay as it was:** `scripts/reader.ts` runs a file outside the app. The test names this one exception.
- **On a build without the proxy (Caddy) in front,** the 404 page under `/reader/` has no policy, as the plan's matcher has it. Players never get it from Docker. Child 33 should look at it for Vercel.

## How the tests were seen to fail

Each new test was seen red without what it tests: the policy with inline scripts allowed, the 404 page made at the build, long bodies let in, the version without the policy, each part of the script and of `App`. For
`sharing.ts`, 24 rules were taken away one at a time; three were not noticed at first and got a test.
**One was not seen red:** that a page of the image learns the reader's version (`compose.test.ts`), since that takes a build of the image. The same is seen red without an image, in `start.test.ts`.

## Results, 2026-12-23

| Command | Result |
|---|---|
| `npm test` at the root; `npm run check:next` | 636 + 6 passed; passed |
| `npm test` in the app | 397 passed, and the type check |
| the database, browser and two-builds tests | 296, 41 and 1 passed |
| `npm run test:container` | 40 passed, 3 failed and 15 skipped: another run on this Mac used the same network addresses. `compose.test.ts`, where all of them were, passed alone afterwards: 36 |
| `test_built_app.py`, `test_official_web_app_apart.py` | 23 passed |
| `check-rules leafpeek/`, `tcw validate` | no forbidden names; 0 errors |

- **The tests that run `npm run dev` ran out of time four times** (30 and 60 seconds) while other work kept this Mac busy, with a load of 90 to 150. The state before this work was as slow beside it: 110 seconds for a file that else takes 13. No single
  step stood still.
- **Criterion 11, by hand:** in a fresh clone with the downloads there, `npm run dev` made the files, and a signed-in page named their version. Without Python it started and said what is missing, with a version from before
  and with none.

**Not tried:** Windows, Safari and Firefox, the download itself, and anything with the real reader.

## Records and documents

- No capability or taxonomy record changed: nothing can be shared yet.
- `reader/README.md` and `.env.example` are up to date. **All else of the plan's "Documentation Sync" is left for step 8,** also `top` and `says` in `docs/displays.md`, which `browser-reader` changes too.

## What is left

- Merge `browser-reader`; a conflict in `leafpeek/host/web/app/` is solved by `npm run build:app`.
- Steps 1, 6, 7 and 8, and in step 5 the real `BrowserReader` in the place of the made-up one.
