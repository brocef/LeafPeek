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
| The finished code, at random moments (the test's own function, three times 300) | 900 | 29: the first 17 times, the second 12 | 0 |
| The same, but killed right after a save was confirmed | 900 | 0 | 0 |

**The second row shows nothing about the second copy.** The test first killed only at that moment. Now the page itself calls out a random moment of the next save, and the test kills then.

## Seen failing

- 15 places were broken one at a time: 12 in `pair.ts`, 1 in `keeping.ts`, and 2 in `store.ts` (only one copy; the bucket not held). 14 were noticed at once. The other one, a file cut short that is passed on, got a test, and is noticed now.
- **A mistake of this change was found by the site's test:** while the reader looked for a lost store, the old one failed with an error, and the reader stopped. `pair.test.ts` failed with the same error, and passes with the mend.

## Test results on the Mac, on the finished code

- `npm test` at the root: 797 passed in the library, 14 in the local app. In `official-web-app/`: 500 passed. Both with their type checks.
- `share.test.ts`, whole, with the real reader: 29 passed.
- `test_store_in_browser.py`, `test_kept_in_browser.py`, `test_hold_in_browser.py`, `test_reader_in_browser.py`, `test_reader_page.py`, `test_built_app.py`, `test_in_browser.py`, `test_no_fixed_sleeps.py`, `test_official_web_app_apart.py`: 109 passed.
- `leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.

**Not run:** the full Python suite and the timing tests, the site's other browser, build and database tests, anything on Windows or in Edge, and a power cut.

## What the plan or spec got wrong

- **The task wanted a save to be done with the first copy.** It is done with both, or with one when the other failed (spec, section 3).
- **"100 kills" alone was too weak** (above), so criterion 1 was made sharper, and the damage by hand was added.
- **A reader that ends within a minute after a failed second write leaves that copy behind** until the next start. The spec had not said so. Seen in the whole reader's test, with the copies at saves 9 and 6.

## Left open

- `keptParts()` and `deleteKept(part)`: spec, section 5, says what they must do with two copies.
- Clearing the data on the browser's own settings page was not tried, only the header `Clear-Site-Data` and the developer tools' command. It is in the QA plan.

## Records changed

As `capabilities.yaml` declares: `official-web-app/kept-between-visits`, its description and its gap. No taxonomy.
