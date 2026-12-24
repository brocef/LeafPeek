# Implement round 1

Branch `keep-in-browser`, worktree `.claude/worktrees/keep-in-browser`. It answers no rejection, since this is the first round. It also holds `tab-lock` up to `e8972178`.

## What was done

1. **Steps 1 to 6 of the plan** were built on the Windows PC: `f3bb21b0`, `7fc8767e`, `28d9ff36`, and the commits before them. The comment of 2026-12-23 hands them over.
2. **The findings of the independent review and of Codex,** mended on the Mac:

| Finding | Now |
|---|---|
| One failed write closes the browser's connection, and that was taken for deleted data | The reader opens the database again without making one. If the newest save is there, it goes on. Else nothing is written back |
| A computer that slept during a save stopped the saving for hours | The pause is 30 seconds at most. A save that has not ended after 30 seconds is told as `failing` |
| `finish()` said that all was safe when its save had just turned keeping off | It gives the reason, also when it is asked again |
| Lost data were noticed only when a file changed | At each look |
| A file that is not in the list was deleted silently | It counts as lost, and waits for the player |
| `empty` stayed true after the first save | It ends with it |
| No test that the lock is held until the last save is made, and that a failed `finish()` can be tried again | Both are tested through the real worker (`tests/test_kept_in_browser.py`) |

3. **Step 7:** the documents, with `docs/design.md`, `docs/displays.md` and the table "What was built differently" at the spec's beginning.

## The failing test "without room the page says that LeafPeek cannot save"

**The test was wrong, and a failed save is told.** The browser asks how much room there is only once in 30 seconds, as long as there was enough. So the limit had no effect yet when the test changed a setting, and that save worked. Tried in Chromium 159: it saved
for 30 seconds under a limit of 1,000 bytes, and then came `QuotaExceededError`.

The test now sets the limit before the first save, and is two tests. Both fail when a failed save is not told.

## Seen failing

Each mend was taken out in turn, and one or more of the new tests failed each time. For the closed connection and the cleared data this was also done in a real browser: Chromium's own page `chrome://indexeddb-internals` closes the connection there.

## Test results on the Mac

- The whole of `share.test.ts`, with the real reader: 29 passed. The site's plain tests: 495 passed. Its type check is clean.
- The library's tests: 757 passed, and the local app's 14. Their type checks are clean.
- `test_kept_in_browser.py`, `test_store_in_browser.py` (20 kills), `test_hold_in_browser.py`, `test_reader_in_browser.py`, `test_reader_page.py`, `test_built_app.py`, `test_in_browser.py`, `test_no_fixed_sleeps.py`, `test_official_web_app_apart.py`: 107 passed.
- `leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.

**Not run:** the full Python suite and the timing tests, the site's build, database and other browser tests, and anything of these mends on Windows.

## What the plan or spec got wrong

- **"At most 2 seconds" (section 3) does not hold on a busy computer.** The end of a save is heard only between two steps of LeafPeek. A save that ends during a long step seems to have taken as long as the step, and the pause is ten times that. Measured: a save that
  usually takes 3 ms counted as 547, and a changed setting waited 4 to 7 seconds. It can be 30. This is not mended. The test allows it, where it had allowed 5 seconds.
- **The limit of the browser's room** takes effect up to 30 seconds late (above).
- The other differences stand in the table at the spec's beginning.

## Left open

- A reader that fails makes no last save, as the spec wants it.
- `load()` reads in several transactions. The lock keeps other readers away meanwhile.
- The 2,000 files count pictures of unknown items like settings.

## Records changed

As `capabilities.yaml` declares: `official-web-app/kept-between-visits` is new (Partial), and `apps/reader-in-browser`, `official-web-app/share-screen` and `official-web-app/profile` are changed. No taxonomy.
