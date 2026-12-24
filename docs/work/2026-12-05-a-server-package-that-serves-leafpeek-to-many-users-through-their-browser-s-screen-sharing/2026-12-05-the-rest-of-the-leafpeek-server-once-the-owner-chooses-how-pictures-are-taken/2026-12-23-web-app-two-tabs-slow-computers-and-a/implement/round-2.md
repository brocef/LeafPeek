# Implement round 2

Branch `use-it-here`, worktree `.claude/worktrees/use-it-here`, from `second-copy` at `de4c83c1`. It answers no rejection: no review or qa round has judged round 1.

**It covers step 2 of the plan, "Use it here"** (criteria 5 to 9). Steps 3 to 5 follow; the item stays open until then.

## What was done

1. **The lock can be asked for** (`a3ea8101`): `Hold.take(true)` in `hold.ts`, the reader's option `waits` and `take()`, and `leaving` in its state. The reader that is asked saves for the last time, and frees the lock only when that is confirmed.
2. **A test with whole readers** (`0f128e79`): one takes the data over from another, with Python in both.
3. **The button and its sentences** (`2eec7876`), with the documents and the spec's table of differences.
4. **A stronger test of the closed chooser** (`24a49a5e`), and the built page's record.

`store.ts`, `pair.ts`, `keeping.ts`, `ShareStrip.tsx` and the share kit are unchanged.

## How each criterion is proved

| | Test | Seen failing with |
|---|---|---|
| 5 | `share.test.ts`, there and back again, with a setting changed just before | a button that does not ask |
| 6 | `test_hold_in_browser.py`: 20 rounds of workers that save without a pause, two asking at once, one killed in a save. `test_kept_in_browser.py`: the same with whole readers, and one asked while it loads | a lock that is freed before the last save |
| 7 | `share.test.ts`, and the plain test that `take()` comes only after the choice | a reader that stands in line at once |
| 8 | `share.test.ts`, with a worker that loops for ever | a button that does not ask |
| 9 | `share.test.ts`, with no room; once there is room the setting arrives in the other tab | a button that does not ask |

- **The clocks of two workers differ by some tenths of a millisecond.** So the spans may overlap by 1 ms, and `test_hold_in_browser.py` checks that each save takes longer.
- **Asking before a window is chosen** is caught by the plain test only. In the browser test the chooser is closed before the reader would ask.
- **The kills end a worker,** not the whole browser. `test_store_in_browser.py` kills whole browsers.

## Test results on the Mac

- `npm test` at the root: 830 and 14 passed, with the type checks. In `official-web-app/`: 518 passed, with the type check; `npm run build` passed.
- `share.test.ts`: 34 passed. Its group "two tabs" passed twice more, 7 each.
- `test_hold_in_browser.py`, `test_kept_in_browser.py`, `test_built_app.py`, `test_built_worker.py`: 28 passed, none skipped. `test_reader_in_browser.py`, `test_official_web_app_apart.py` and `test_no_fixed_sleeps.py` passed too.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

**Not run:** the full Python suite, the app's other browser files and its database tests, and anything on Windows.

## What the plan or spec got wrong

The table at the spec's beginning has all of it. The two that matter most:

- **"mine" could not decide between two tabs that ask at once.** One that had just got the lock could let go for one that had just given up. A second lock lets only one ask at a time.
- **Asking while Python still loads** would have stopped the other tab seconds too early, and for nothing if the loading failed. The new reader loads first.

## Records changed

None yet. The capability records belong to step 5, as the plan says. Until then the gap in `share-screen` names only the slow computer and the silent reader, which is still true.
