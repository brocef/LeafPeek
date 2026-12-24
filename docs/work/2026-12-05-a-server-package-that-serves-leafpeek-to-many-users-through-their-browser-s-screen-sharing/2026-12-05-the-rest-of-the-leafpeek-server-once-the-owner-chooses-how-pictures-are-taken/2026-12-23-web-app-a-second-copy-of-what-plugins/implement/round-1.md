# Implement round 1

Branch `second-copy`, worktree `.claude/worktrees/second-copy`. It answers no rejection, since this is the first round.

## What was done

1. **`web/library/src/reader/pair.ts`** makes one store of two copies (spec, sections 3 to 5). `keeping.ts` changed in one condition: it also saves when a copy is behind.
2. **`store.ts`** says where the copies lie (`copiesOf`): the usual database, and one in the bucket `leafpeek-second`, which is held for as long as the worker lives. Each list has a `count`.
3. **Tests:** `pair.test.ts`; two new tests in `tests/test_store_in_browser.py` (100 kills with both copies, and each copy damaged by hand). The whole reader's test and the site's `share.test.ts` now change and delete both copies, and take one away alone.
4. **The built files,** and the documents: `docs/design.md` 12.5, `docs/displays.md`, and the table at the beginning of the saving's spec. The saving's release note already promises what now holds, so there is no new one.

## The kills

| | Kills | One copy deleted by the browser | Confirmed saves lost |
|---|---|---|---|
| The code before the review, at random moments (the test's own function, three times 300) | 900 | 29: the first 17 times, the second 12 | 0 |
| The same at de4c83c1, with the time limit and the review's mends | 900 | 39: the first 19 times, the second 20 | 0 |
| 975ab7bb, with the page's mark gone each time | 900 | 39: the first 25 times, the second 14 | 0 |
| The same, with a look at the small database `leafpeek-had:` before the kill and at the next start | 900 | 59: the first 30 times, the second 29 | 0 |
| The first code, but killed right after a save was confirmed | 900 | 0 | 0 |

**The small database goes with a dropped first storage:** it was there before each kill. At the next start it was gone all 30 times that the first storage had been dropped, and there all 870 other times. That look was made with a changed copy of `store-worker.js`, which is not in the repository.

**The last row shows nothing about the second copy.** The test first killed only at that moment. Now the page itself calls out a random moment of the next save, and the test kills then.

## Seen failing

- 15 places were broken one at a time: 12 in `pair.ts`, 1 in `keeping.ts`, and 2 in `store.ts` (only one copy; the bucket not held). 14 were noticed at once. The other one, a file cut short that is passed on, got a test, and is noticed now.
- **A mistake of this change was found by the site's test:** while the reader looked for a lost store, the old one failed with an error, and the reader stopped. `pair.test.ts` failed with the same error, and passes with the mend.

## The review of the code

Added after it, each with a test that fails without it:

- **A time limit** for each question at the start: 10 seconds, and 30 for a file. Tried in a real browser too, where a deletion that waits for an open connection keeps an opening waiting for ever.
- **A browser that refuses buckets** begins with the first copy alone.
- **A second copy that was ahead** and is silent for one visit does not win later with older data.
- **Data deleted during a search** for a lost store are noticed, and the other copy is deleted too. The lost store is closed when another takes its place.
- Tests that were missing: the times of failed saves are forgotten after a good one, and a bucket that is not held gets stuck.

## After the version with one copy had gone online

- **Lists without a count** are of that version. Then the time of the save decides.
- **`deleteKept` and `keptParts`** know both storages. An empty save goes into each copy first, so a deletion that breaks off brings nothing back.
- **What a page of that version deletes** goes out of the second copy too (spec, section 5). The page's mark and a small database beside the first copy tell it from a damage. Both are needed: each alone was tried or thought through, and has a case where the only whole copy would be deleted.
- **A small database that is left over** is taken away by the deletion, and by a reader that finds neither copy. A test kills the deletion after each step, and then lets only the second copy take the next save. It found one step where that save would have been lost. The mend of that opened another hole, after a deletion by an old page, which the review found; now the order of the steps covers both (spec, section 5).
- **A fault of this change, found by `test_kept_in_browser.py`:** the reader's end cut off the deletion of the other copy. Now it waits for it.

The second review found three things more:

- **The mark was read too early,** when the player pressed Share. Data that an old page deleted while Python loaded came back. Now the reader asks when it finds the first copy empty.
- **No test had a real damage while the deleting rule was active.** Now the kills and the damage by hand run with the mark gone.
- **The empty save of a deletion could be too low** when a copy gave no answer.

Each new rule was broken on purpose, and a test noticed each. The deletion by an old page was also tried with the worker and the `deleteKept` of the version that was online (5926d27a).

## Test results on the Mac, at 975ab7bb

- `npm test` at the root: 962 passed in the library, 14 in the local app. In `official-web-app/`: 640 passed. Both with their type checks.
- `delete.test.ts` and `share.test.ts`, whole, on a build with the real reader: 44 passed.
- `test_deleting_in_browser.py`, `test_store_in_browser.py`, `test_kept_in_browser.py`, `test_hold_in_browser.py`, `test_reader_in_browser.py`, `test_reader_page.py`, `test_reader_page_in_browser.py`, `test_built_app.py`, `test_in_browser.py`, `test_no_fixed_sleeps.py`, `test_official_web_app_apart.py`: 118 passed, twice.
- `leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.

**Not run:** in this branch the full Python suite and the timing tests, the site's other browser, build and database tests, anything on Windows or in Edge, and a power cut.

## What the plan or spec got wrong

- **The task wanted a save to be done with the first copy.** It is done with both, or with one when the other failed (spec, section 3).
- **"100 kills" alone was too weak** (above), so criterion 1 was made sharper, and the damage by hand was added.
- **A reader that ends within a minute after a failed second write leaves that copy behind** until the next start. The spec had not said so. Seen in the whole reader's test, with the copies at saves 9 and 6.

## Left open

- What Edge on Windows does when one copy's files are damaged: another session tries it. Until then a silent first copy means `off`.
- `keptParts()` has no time limit.
- Clearing the data on the browser's own settings page was not tried, only the header `Clear-Site-Data` and the debugging port's `Storage.clearDataForOrigin`. It is in the QA plan.

## Records changed

As `capabilities.yaml` declares: `official-web-app/kept-between-visits`, its description and its gap. No taxonomy.
