# Implement round 6: the site

Branch `overlay-site`, in the worktree `.claude/worktrees/overlay-site`, on 2026-12-25, on top of main `d47eaf81`. **Step 5 of the plan, and the documents and records of step 7.** Not merged, and not online.
`leafpeek/host/page_link.py`, `web/library/` and the list of packages are unchanged.

## What was done

| Commit | |
|---|---|
| `5c21b781` | the policy and the headers, the page `#/overlay`, the state (`overlay.ts`), the key, the code, the strip's line, deleting, the privacy notice, the sign-in page, and the tests |
| `cd3dad11`, `350fb000` | small mends after the first runs |
| `8e26ebd8` | documents, records, the release note, the plan |

## The criteria

| | Shown by |
|---|---|
| 13 | `test/browser/overlay.test.ts`, with the real reader, in a browser that asks before a page of the internet reaches the computer |
| 14 | `test/plain/policy.test.ts`; `test/plain/reader-files.test.ts`, unchanged; `test/browser/policy.test.ts`: another port of the computer is refused |
| 15 | `test/plain/kept.test.ts`; `test/browser/delete.test.ts`: the account, one's own data, and all data on `/privacy` |
| 18, 19 | `test/plain/overlay.test.ts`, with the library's real connection |
| 20 | `test/browser/overlay.test.ts` |
| 22 | `test/plain/overlay.test.ts` and `test/browser/overlay.test.ts` |

## Test results

On the Mac, on the last code:

- `npm test`: 933 tests passed, and the type check.
- `npm run test:full`: 102, 473 and 126 tests passed.
- `check-rules` ended with 0, `tcw validate` found nothing.
- 260 Python tests near the change passed. **9 entries were skipped,** among them the whole of `tests/test_page_link.py` and `tests/test_overlay_page_in_browser.py`: the package `websockets` is not in the main tree's `.venv`. Nothing under `leafpeek/`, `web/` or
  `tests/` was changed here.

**Seen failing:** the code was written beside its tests, so most passed at their first run. Then 33 rules were broken one at a time, and the plain tests run. Three were not noticed: two conditions were needless and are gone, and for one a test was
sharpened. Seven more places were taken out in three builds, and the browser's and the database's tests failed for each. The two new refusals in `test/browser/policy.test.ts` were not seen failing.

## What the plan or spec got wrong

- **Taking the code out as the page's modules are loaded is too late.** Next.js notes the address before that, and writes it back. A script in the head of every page does it now, and `takeCodes` stays for a code that comes into the open page.
- **The sign-in page gets the code too,** since a browser takes what stands behind `#` along when it is sent on. It is taken out there, dropped, and the page says to sign in and to open the address once more, as section 3 of the spec has it.
- **"The page notices the change" of a refused permission** holds at the next look while the page reads the game, and else at the next press. The page does not listen for it.
- **The line that updates an overlay that is too old** is that of the README's "Updating" today, `git pull` and `pip install`. With the first release that has a ready-made package file it must become that one's (`updateLines` in `overlay-words.ts`). A test compares it with the README.
- **A site without LeafPeek's reader** drops the code as a browser does that cannot share.

## Autonomous decisions

- **The browser is led to a free port in the tests,** so a real overlay on the same computer is not touched.
- **The key and whether the browser asks lie in one entry,** so another tab never sees one without the other.
- **The overlay's key goes with one player's data too,** though it belongs to the browser. The question before deleting says that the overlay has to be joined anew.
- **The strip says one sentence for all that is wrong,** with a link to the page that says what helps. An overlay that does not run, or that another page has, is not told there.
- **`Cross-Origin-Opener-Policy: same-origin`** goes with the pages.
- **The made-up reader of the sharing tests** has a file of its own, since two tests use it now.

## Records

New: `official-web-app/overlay` (Partial). Changed: `apps/overlay`, `tools/settings-window`, `official-web-app/privacy-notice`, `official-web-app/delete-my-data`, and the term `overlay`.

## Open

- **The privacy notice has new text.** The day at its top (`CHANGED`) is set when it goes online.
- **Only the owner can try:** the browser's question on the real site, signing in over Discord there, the drawings on the real game, and Edge (`spec/qa-plan.md`).
- **Not tried:** the site with LeafPeek's own overlay program. Each end was tried with the library's connection, and both hold to the same examples.
- **The README's two commands for a computer without LeafPeek** come with the next release (plan, step 8).
