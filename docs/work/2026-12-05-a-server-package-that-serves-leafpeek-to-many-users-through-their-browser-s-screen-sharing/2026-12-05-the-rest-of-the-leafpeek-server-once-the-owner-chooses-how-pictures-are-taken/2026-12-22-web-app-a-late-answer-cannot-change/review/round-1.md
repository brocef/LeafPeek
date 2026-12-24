---
verdict: accepted
judges: 1
---

# Review round 1

Codex had reached its limit, so a second reviewer agent took its place, as the owner allowed on 23 December 2026.

| Reviewer | What it read | Result |
|---|---|---|
| The orchestrator | 02589511, and the mends up to b044f055 | The code is right. The mends were read to the end |
| A reviewer agent, new to it | 02589511 | The code is right. Five points on tests, words and comments, all mended |

## What was checked beyond the tests

- **Nobody is signed out by the change.** The version that was online (5926d27a) was built and signed in to, and its cookies were taken to the new one, with a short name and with the longest. The player stays signed in, a pass that has run out is renewed, signing out works, and signing in again gives the new names. This was done by hand on Windows.
- **Joined with the licences page,** which stands beside `/privacy` in the list of pages that renew nothing.

## Tests

| | Mac, a77f2cd0 | Windows, b044f055 |
|---|---|---|
| Plain | 727 passed | 716 passed, 11 skipped |
| Build | 102 passed | 50 passed, 52 skipped |
| Database | 373 passed | 370 passed, 3 skipped |
| Browser | 101 passed | 100 passed, 1 skipped |
| Containers | 62 passed | not run |

Merged into `main` on 23 December 2026. Online at the official site since 23 December 2026, 23:29 EST (a1cd146f).
