# Implement round 2

Merged into `main` as `32be661a` on 2026-12-23, with step 1 of `2026-12-23-web-app-two-tabs-slow-computers-and-a` (the lock). It answers no rejection: it says what changed after round 1, and why the item stays open.

## Why the item stays open

**Criteria 1 and 2 do not hold in full.** A browser that is killed in the middle of a write can find its database damaged at the next start, and Chromium then deletes all of it: after 14 of 307 kills on the Mac, during saves of 6 MB without a pause. Edge on Windows lost none in 360 kills. The item `2026-12-23-web-app-a-second-copy-of-what-plugins` mends this, and blocks this one. The saving does not go online before it.

## What was mended after round 1

| Finding | Now |
|---|---|
| A second press of "Sign out" left the page past the last save | It waits for the same save |
| The sign-out was lost when the player went to another page during the save | The choice belongs to the whole site (`signing-out.ts`) |
| "Sign out everywhere" was never sent when another tab signed out during the save | Every way off the page goes through one function, and the one that ends the most holds |
| Of several failed saves only the last was looked for when the store was lost | All since the last good one |
| "Whatever was kept before is untouched" could be untrue | It says only that LeafPeek has changed nothing |
| The test with 20 kills took a deletion by the browser for a fault of ours, now and then | It accepts one only when the browser's log says so, and then asks for an empty store |
| The guard of the built worker forbade `indexedDB` | It allows it |

Each of the mends about signing out has a test that was seen failing without it.

## Test results

| | Mac | Windows |
|---|---|---|
| All Python tests, at `dcbc9f16` | 12,498 passed, 2 failed (the last two rows above) | 12,155 passed, 6 failed: the guard, and 5 by a browser that could not start there, which pass with Edge |
| Python tests near the later changes | 45 passed | 57 passed |
| Timing tests, at `922d7f65` | 141 passed | 139 passed. One had been too slow in the run before (0.073 s against 0.06), for no known reason |
| Library, and local app | 760 and 14 | 760 and 14 |
| Site: plain, build, database, browser | 503, 94, 257, 71 | 495, 50, 254, 70 and 1 skipped |
| Containers | 61 | not possible there |

The build, database and container tests on the Mac ran at `dcbc9f16`. After it only the site's sign-out, one sentence of the reader, tests and documents changed. The 71 browser tests are of two runs: 42 at `14a4f6bf`, and all 29 of `share.test.ts` at `8fd078e4`.

## Reviews

Three independent reviewers, and Codex after each round of mends. Codex's last verdict was NOT DONE for one file that it had not been given. That file, `store.ts`, was then read: opening a store deletes nothing.
