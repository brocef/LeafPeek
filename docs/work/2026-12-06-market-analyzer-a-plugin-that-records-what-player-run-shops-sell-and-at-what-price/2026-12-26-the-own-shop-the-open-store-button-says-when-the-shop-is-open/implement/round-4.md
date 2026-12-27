# Implement round 4 (26 December 2026)

Branch `open-store-button`, with main (014e94bc) merged in, the item dragged over the list included. This round answers the two reviews of the code at e54a5ae7: false sales were solved, but too many true sales were missed.

## Done

1. **The whole list is followed while the shop is stocked** (`stocking.Listed`, new), page by page. A second stack put up on a later page, a row put up while a carried item covers the one before, and a third page no longer put the pages before in doubt. It takes the place of `Checks.whole_list`; how hovers' checks are kept is not touched.
2. **While the list is known, the first record lists the whole shop** with what is left of each row, so pages not read since the opening count as they were read just before it.
3. **A sale that is seen counts**, whatever is known of other pages (`Watched`, and the known list). The first record counts it itself, with the time at which it was seen, so it is not counted against the next record too.
4. **A world that is not known counts as any:** a test for `is_shop` and for `Store._opened`, stocked without a world and opened with one, the other way round, and with LeafPeek killed in between.
5. **A database from before the table `stocked`** had a test already: `test_a_database_from_before_the_table_is_used_and_one_with_it_is_read_only`.
6. **Documents:** spec, plan, QA plan, design, `docs/bundled-plugins.md`, the capability and the release note.
7. **The follow-up:** no new item. `2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not`, at the request stage, asks for what would mend it, so the three cases and the measured cost were added there.

## The comparison

The habits of `habits.py`, 8 evenings each: items made up, and true sales found. "Honest" is main without the shop of the day before, so without the false sales that hide which true ones it finds.

| Shop | Habit | Main | Main, honest | Round 3 | Round 4 |
|---|---|---|---|---|---|
| 10 items | last page in sight, page 1 looked at now and then | 843, 80% | 0, 78% | 0, 78% | 0, 78% |
| | last page in sight all evening | 900, 100% | 0, 100% | 0, 51% | 0, 100% |
| | both pages at each look (two habits) | 900, 100% | 0, 100% | 0, 100% | 0, 100% |
| | the first page at each look | 900, 49% | 0, 49% | 0, 49% | 0, 49% |
| | any one page at each look | 591, 56% | 0, 42% | 0, 42% | 0, 42% |
| 10 rows, 3 of them second stacks | last page in sight, page 1 now and then | 429, 42% | 0, 38% | 0, 36% | 0, 47% |
| | last page in sight all evening | 475, 50% | 0, 45% | 0, 0% | 0, 73% |
| | both pages at each look, scrolled at the opening | 446, 47% | 0, 45% | 0, 45% | 0, 45% |
| | both pages at each look, not scrolled | 446, 51% | 0, 45% | 0, 42% | 0, 45% |
| | the first page at each look | 426, 55% | 0, 51% | 0, 51% | 0, 51% |
| | any one page at each look | 874, 74% | 522, 63% | 400, 57% | 400, 59% |
| 16 rows, 4 of them second stacks | last page in sight, page 1 now and then | 861, 43% | 0, 38% | 0, 31% | 0, 54% |
| | last page in sight all evening | 852, 74% | 0, 55% | 0, 0% | 0, 67% |
| | both pages at each look, scrolled at the opening | 785, 61% | 0, 51% | 0, 45% | 0, 51% |
| | both pages at each look, not scrolled | 812, 70% | 0, 51% | 0, 45% | 0, 51% |
| | the first page at each look | 809, 56% | 0, 47% | 0, 47% | 0, 47% |
| | any one page at each look | 1,695, 55% | 845, 38% | 525, 32% | 525, 35% |

With 5 rows all find 100%, main with 680 items made up.

| | Main | Round 3 | Round 4 |
|---|---|---|---|
| The owner's stocking of 2026-12-19, then 20 made-up sales, the window away once, twice, five times | 20, 20, 20 | 0, 10, 16 | 20, 20, 20 |
| 3,604 played evenings (`ev.py`, `long.py`): evenings with more sold than true | 1,509 | 42 | 45 |
| Items too many in them | 71,094 | 1,550 | 1,758 |
| True sales found | 66.5% | 53.9% | 68.0% |

- **No false sale is new in these evenings.** Those that have more sold than in round 3 were compared record by record: each false record is in round 3 too, where a true sale that was missed made up for it in the sum. And each of the 3,962 sales that the first record counted itself in the second set of evenings was set against what was
  sold in that time: none is too high.
- **In the owner's stocking by dragging** (`stock.py`, the real reader, exact and as from a browser): 48 made-up stockings, 432 of 432 sold items found, none too many.
- **Two evenings of an older script are newly wrong**, by 10 and 30 items (`fuzz.py`, 1,200 evenings). It changes a stack's count where the stack stands, on a page out of sight. As far as was seen, a stack is taken back and put up at the end. With that in the script, no evening is wrong that was not in round 3. It is under Risks.

## What is still lost against main, and why

- **Any one page at each look, with second stacks:** 59% and 35%, against 63% and 38% of honest main. The first record knows both stacks, and a record that saw one of them is not compared with it. Main compares them, which is right when it is the same stack and a false sale when it is the other: 522 and 845 items made up.
- **The rest of what main finds more** (its first column against the second) is found by false sales that happen to be of an item that also sold.
- **LeafPeek started, or the window away, while stocking,** and not every page seen since: a sale out of sight, or while the window was away for over a minute, is missed once for each item.

## Two things to know

- **Two LeafPeeks on one database**, both watching the own shop, each count a sale that they see in the first record. Under Risks.
- **`2026-12-23-market-analyzer-a-sale-on-a-later-page-of-the-own-shop-has-the-time-at-which-it-was-first-seen`** is done by this for the first record after the opening, and not for later ones.

## Test results

- `tests/test_market_own_opening.py` has 149 tests and `tests/test_market_stocking_list.py` 16. Ten of the first failed with the code of round 3. 37 parts of the change were broken one at a time, and a test failed for each.
- Five tests of round 3 say something else now: rows known from stocking are listed with their counts, so the tests of rows stored 0 times have the window away first; and one sale that was missed after a kill is found.
- The 60 test files that name the player's shop or the Market Analyzer, with main merged in: 9,015 passed, 86 skipped. The own shop's drawn picture in `tests/test_player_shop_dragged.py` has the grey button now, as round 3 said it must.
- `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Not verified

The full run on both computers, criterion 19 on the Windows computer, and a real opening and a real sale with this code.
