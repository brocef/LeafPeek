# Implement round 1 (26 December 2026)

Branch `open-store-button`, in the worktree `.claude/worktrees/open-store-button`, with `two-fixes` (32b28780) merged in. The first round, so it answers no rejection. The two reviews of the spec are answered in
the spec and the plan (2577f69c).

## Done

1. **The pictures.** Three templates: the orange and the grey face of "Open Store", from the Windows cuts 855 and 870, and the face of "BUY ITEM". Two fixtures of "BUY ITEM", plain and lit. The cut 870 equals the
   Mac's grey button in all its 42 by 88 pixels.
2. **The reader.** `PlayerShop.own_open`, by `_own_open` in `leafpeek/builtin/player_shop.py`. The rows' code is not touched. It takes 0.03 ms a picture, and 0.07 ms from a browser.
3. **The Windows recording.** Criterion 19 is a test, `test_the_opening_that_was_recorded`. It has not run yet: see below.
4. **Visits.** `Visit.opens` is the opening, and `Visits._button` the spec's table. A shop being stocked is left out where visits are written (`Analyzer._write_all`), so one place covers the regular write, the end, the
   closing of LeafPeek and a visit that waits for a locked database.
5. **The panel's line** "Your shop, not open yet".
6. **Records:** the capabilities `reading/player-shops` and `plugins/market-analyzer`, `docs/plugins.md`, `docs/bundled-plugins.md`, `docs/design.md` (6.5 and the Market Analyzer's decisions),
   `docs/compatibility.md` (player shops and the Market Analyzer's record, from Chrome on a Mac and on Windows) and the release note.

## Test results

- `pytest -n 4` over the 99 test files that name the player's shop or the Market Analyzer, without `tests/test_player_shop_browser.py`: 7,541 passed, 53 skipped. That file by itself, after step 2, the last change to the
  reader: 575 passed, 33 skipped. No old test was changed, but for the list of fields in `tests/test_reading_privacy.py`.
- `tests/test_reader_in_browser.py` ran in a browser. Two of its tests were skipped: one only for Windows, and one that needs the built web library.
- `leafpeek check-rules leafpeek/` and `tcw validate` pass.
- The new tests were red before the code. Then 16 parts of the change in `visits.py` and `main.py` were broken one at a time: a test fails for each but one (below).

**Played runs.** 1,500 made-up runs of three shops each, with rows and the button unread now and then and lists of two pages:

| | Runs with more sold than true | Items too many |
|---|---|---|
| The button not read, as before | 1,144 | 78,064 |
| With the button | 41 | 1,405 |
| Only the open shops, each by itself, as before | 52 | 1,407 |

So what is left comes from the rules of an open shop, and not from stocking.

## What the plan or spec got wrong

- **Pages.** A player's shop turns whole pages. The first tests scrolled by single rows, as a reviewer's script did, and were corrected, with criterion 10b.
- **Which rows are kept from stocking.** On a list of two pages the number of a slot on the last page is never certain. So `opens` keeps every slot that is known, certain or not. Only the row's name and price count there.
- **The tests of the button** got a file of their own, since those of `tests/test_player_shop.py` run only with the owner's data.
- **Stored as finished.** A visit left open by a crash is marked as finished at the next start anyway (`Store.__init__`). What protects after a crash is that the opening is written at once. Both are done, as decided.
- **The part that no test needs:** emptying `last` at the opening. A row counts only when two pictures in a row read it alike, so the first of them being from before the opening changes nothing. It is emptied all the same,
  as decided in the review.

## Not verified

- Criterion 19, on the Windows computer.
- The full run of `tools/test.py`, on both computers. It comes once, before the merge.
- A real opening with this code running, and a real sale after it: no recording has one.
- The own shop from a real browser.

The branch also has cuts of the Cash Shop (`tests/fixtures/windows/cash-shop/`), from a merge before this work. They belong to another item.
