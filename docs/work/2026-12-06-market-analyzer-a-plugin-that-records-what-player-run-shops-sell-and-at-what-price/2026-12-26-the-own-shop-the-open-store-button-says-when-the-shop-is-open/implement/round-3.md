# Implement round 3 (26 December 2026)

Branch `open-store-button`, with main (63ce92b9) merged in. This round answers two reviews of the code at ad335388. The reader was found sound; the Market Analyzer was not ready.

## Done

1. **Stacks of one item on two pages.** Rounds 1 and 2 counted the rows known from stocking, and a page in doubt was left out of that count. The rule is turned round now: a sale is counted against the first part only for an item of which it surely read
   every row. That needs the whole list to be known: each place read since the last gap in sight, and no page in doubt (`Checks.whole_list`). The number of rows seen while stocking plays no part any more.
2. **An opening that was missed.** A shop that was seen being stocked is remembered until it is seen open, in memory and in a new table, `stocked`, with its seller and world. Its next visit is its opening, however long after and also after a restart. The table is
   no visit, and nothing that is shown reads it. An older LeafPeek was tried on a new database, and the new one on the same database afterwards: both work.
3. **Lines that could be undone without a failing test:**
   - `orange = False` after grey, `rows > 0` in `_saw` and in the `older` sums have a test each.
   - `orange` handed to the next part is taken out. At most, orange is then asked for once more.
   - `when >= self.started` is gone with the old count.
   - `written = -inf` in `opens` is needed now, since a shop being stocked is given to be written once. Without it the tests fail.
4. **The real browser recording** of the own shop, `player-shops-20261219-123426`: all 160 pictures of the shop being stocked read `False`, and the open one `True`. There is a test on some of them, skipped where the recording is not. The documents that said that none exists are corrected.
5. **"Lit or pressed gives None"** is corrected where it was said of a browser's pictures too.
6. **The release note** names the wait of up to a minute.
7. **"A stored record is never written over"** now says what is true: its rows, sales and times stay, its `slots` can take the new shop's rows, as on main. That was not mended: the rows seen while the button is waited for would have to be kept apart from the visit's hovers.
8. **The last row taken back just as the shop opens** is gone from the record when its page is seen again. Else its price stays "your last price", as on main; the spec names it.

## Tests that failed since round 1

Five tests in `tests/test_player_shop_browser.py` failed on this branch from round 1 on: they draw the own shop without the button, so nothing of it was recorded for a minute. Round 1 ran that file only before the change to the visits, and round 2 left it out and said so.
They draw the grey button now, and expect what they did. `tests/test_market_two_values.py` lists the database's tables, and has the new one.

## The comparison with main

Made-up evenings, played on main and on the branch, and compared with what was really sold. The numbers are of runs that both played.

| Evenings | Runs | Wrong on main | Wrong on the branch | Items made up, main and branch | True sales found, main and branch |
|---|---|---|---|---|---|
| The reviewer's (`fuzz.py`: read, unread, crash) | 1,115 | 530 | 4 | 27,644 and 191 | 86% and 73% |
| New ones: many stacks of one item and price, up to 16 rows on three pages, gaps up to an hour, kills at any moment, openings out of sight | 1,917 | 711 | 27 | 32,573 and 1,066 | 60% and 48% |

- **Three of the 3,032 runs are wrong on the branch alone**, by 40, 40 and 20 items, all in an open shop and not from stocking. In two, records after a restart each saw another page; main was right by luck, since other rows hid the drop. In the third, a covered row of the opened shop was taken
  for another one.
- **The others that are wrong** are wrong on main too, by as much or more.
- **What is missed more than on main** is mostly the first sale after the opening, while the whole list was not seen. Part of what main finds is found by chance, among its false sales.

**For an item of its own:** doubting every record of the own shop as the first one is doubted here brought 10 wrong runs of 591 down to 1, and found 9% fewer of the true sales. It changes how an open shop is compared, so it is not in this change.

## Test results

- 100 test files that name the player's shop or the Market Analyzer, and `tests/test_reader_in_browser.py`: 8,178 passed, 86 skipped, 7 failed. The 7 are the five above and two of the database's tables. The files concerned were run again after they were mended: 785 passed, 34 skipped.
- `tests/test_market_own_opening.py` has 115 tests. With the code of round 2, 41 of the first 108 failed. 32 parts of the change were broken one at a time, and a test failed for each.
- `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## With the branch `own-shop-drag`

Tried in a scratch copy: 39 tests of `tests/test_market_dragged.py` fail until `shop` in `tests/test_player_shop_dragged.py` hands `own=True` to `drawn`, which draws the grey button. Then all 545 tests of the two dragged files and of `tests/test_market_own_opening.py` pass. Merging the two
conflicts in `docs/compatibility.md` and `docs/design.md` only.

## Not verified

The full run on both computers, criterion 19 on the Windows computer, and a real opening and a real sale with this code.
