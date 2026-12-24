# Implement round 1

Merged into `main` as `b70bc367` on 2026-12-23, together with the privacy notice, which names the button. Built on the Windows PC (the last commit there is `93813099`), with three mends after the review on the Mac (`755cdea8`).

## Still open

**What a browser keeps will lie in two storages** (`2026-12-23-web-app-a-second-copy-of-what-plugins`), and the deletion has to take both. That item builds it, and blocks this one. Until then both are true for one storage only. The site does not get a new version before that.

## Where it differs from the spec

| Spec | Built | Why |
|---|---|---|
| `deleteKept` tells when it is blocked | The page goes by the clock, 10 seconds | A worker that hangs need not cause `blocked` |
| A second press when nobody is signed in deletes the browser's data | They stay, and the sign-in page says that nobody knows | Nothing in the browser is touched before the server has said that the account is gone |
| One deletion | Two, half a second apart | A tab that stood in line can make a new, empty database in between |
| `last()` gives null when the data were deleted | So it is now; on `main` it gave a reason | Else a page would have asked "Leave without saving?" |

Besides, `checkNumber` accepts a database that is ahead of the program, and `docs/design.md` has the rule that a migration must leave the version before it working.

## Mended after the review

1. After no answer the button says "Not now", and no longer "Keep my account", since the account may be gone.
2. An open question closes when the player signs out or the page is left. Before, a late yes could delete in the middle of the last save.
3. "Delete all of it" on `/privacy` looks once more before it says that nothing is left.

Each has a test that was seen failing without it.

## Test results

| | Mac | Windows |
|---|---|---|
| All Python tests | 12,501 passed at `93813099` | 12,163 passed at `755cdea8` |
| Timing tests, at `755cdea8` | 141 passed | 139 passed |
| Library, and local app | 762 and 14 | 762 and 14 |
| Site: plain, browser, at `755cdea8` | 566, 86 | 555, and `delete.test.ts` 11 |
| Site: build, database, at `93813099` | 97, 293 | database 288; 2 asked for the old behaviour, were changed, and passed |
| Containers, at `93813099` | 62 | not possible there |

## Reviews

The server's part: an independent reviewer, and Codex (no defect that needed a mend). The page's part: the orchestrator, and Codex, whose three findings above were taken. Rejected, with the reasons: a reload in the middle leaves the browser's data (intended, `/privacy` deletes them); a mark that stays when the browser refuses to remove it; the notice's sentence, since the page says when the browser refuses.

## Only the owner can test

The deletion of a real account on the real site, by `spec/qa-plan.md`: whether Supabase accepts the site's key for it.
