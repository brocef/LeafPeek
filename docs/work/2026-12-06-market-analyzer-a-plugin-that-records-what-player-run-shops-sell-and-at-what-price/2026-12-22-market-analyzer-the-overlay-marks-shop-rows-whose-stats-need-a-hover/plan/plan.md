# Plan: a mark beside shop rows whose stats need a hover

"Criterion N" is the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. Names of players in tests are made up.

**Two parts, each reviewed and merged by itself.** Part 1 is built. Part 2 brings later visits and the web page, on top of part 1.
It finds the checks that part 1 stored, and the table `slots`, which is built already (e060496a).

## Part 1: built (branch `checks-by-slot`)
- **`leafpeek/helpers/shop_slots.py`:** `ShopSlots`, the true place of each row, for the Debugger's numbers and the checks alike.
- **`MA/checks.py`:** `needs_hover`, `Check`, `Checks` (each check in its slot; `see`, `add`, `tried`, `state`, `slot`, `copy`) and `moves`, the ways a page can have moved up.
- **`MA/hovers.py`:** `Places` and `Hover`, which row a hover belongs to. **`MA/main.py`:** `_check`, `_mark`, `_hint`, `_boxes`. **`MA/visits.py`:** `Visit.checks`. **`MA/store.py`:** the table `checks`.
- **Tests:** `tests/test_market_checks.py`, `tests/test_shop_slots.py` (criteria 1 to 12). Two of them change in part 2: `test_a_later_visit_asks_again` and
  `test_the_check_of_a_row_that_sells_goes_into_the_next_part_of_the_own_shop_s_visit`.

## Part 2: later visits and the web page (each step's tests are written first, seen failing, and pass at its end)
1. **Comparing lists:** `MA/later.py`, new, with no database and no drawing. Tests in `tests/test_market_later.py`, new.
   - `Name`: item, price, bundle, time read and stats of a check. `Shown`, frozen: what a slot showed (None: not read), whether its number is certain, and the check hovered there or None.
   - `Earlier`, frozen, one earlier visit: `slots` (number to `Shown`), `loose` (checks without a slot), `listings` (how many rows of each item, price and bundle) and `ended` (the names of checks that ended in it).
   - `ways(before, now, total, most)`: the fewest changes between two lists by slot, and for each slot now the slots it can come from in a way with so few; None when they are more than `most`. 1 each: a row taken out; a slot
     with another item, price or bundle, a sold piece for sale again, or two checks with other stats. 0: a sale, a row put up after the last known one, a slot not read. `total` is the last slot when the last page was seen,
     else None. Nothing differs: no table. Else one of the rows before by the rows taken out so far, filled from both ends; it begins with 2 taken out and doubles that until the changes found are no more.
   - `origins(earlier, now, total)`: the same for one `Earlier`; `most` is a third of the rows known in the shorter list, and None says set up anew. Where a last page is not certain it tries each page from 2 to one more than
     the other list has (both not certain: 2 and 2, 2 and 3, 3 and 2), and takes the fewest changes and rows put up together. Of equally good ones it gives every origin, so that none is taken. It begins with the page that
     fits the number of rows.
   - `taken_over(earlier, now, total, own)`: gives slots now their checks, going through the visits from the newest to the oldest that has a check, while a row that needs a hover is without one. `own` are the names of the visit's own
     checks, ended ones too: they are left out, as are those that ended in this earlier visit or a later one, and those given already. For each row still open:
     - one origin that was read: its check if it has one and nothing differs; if it differs, the row is closed, and older visits are not asked for it. Several origins of which one was read: closed too. Put up since,
       where the earlier list has a last page of fewer than six rows: closed, as it was not there yet. Else open.
     - `origins` gave None, or the visit has no slots: the check of the one row alike to it, then and now. Sold then and for sale now, the item there but not at that price, or not there in a list read to its end: closed.
     - a loose check: to the one row alike to it, then and now, and only where both lists were seen whole (after the code review); none when two loose ones fit that row (added in the build).
     - a check that is left out closes the row, and so does a visit with neither slots nor listings (after the code review). A visit without a hover that shows the same as a newer one is passed over.

   | Test, one visit before | Before | Now | Expected |
   |---|---|---|---|
   | same place | A B B | A b B (small: sold) | all three keep theirs, the second as sold |
   | taken out | A B B C | B B C | the checks of slots 2, 3 and 4 |
   | one of two alike | A B B C | A B C | slot 2 none, slot 3 the check of 4 |
   | all alike | 12 × B, `7?` | page 1; then 11 in all; then a hover on 5 that reads what 6 had | the same six; none; 6 to 11 those of 7 to 12 |
   | page 2 later | A to L, certain; the same at `7?` | A C D E F G; then H to L too | page 1 at once, at `7?` without G, which can be the seventh row or the thirteenth; H to L from slot 7 on |
   | `7?` both times | A to H, H | the same, the last sold | all nine |
   | the page between, seen in one of the two | A to N, N, certain; or pages 1 and `7?` | pages 1 and `7?`; or all, certain | M, N and N keep theirs, at 13 to 15 |
   | the shop shrank | 13 different | 12, without the second, last page `7?` | twelve checks, 7 to 12 on the last page |
   | new price | A B C D | A B C' D | slot 3 none, the others theirs |
   | set up anew | A B C D E E | E D B E A C | A to D theirs, both E none |
   | a new one for the old | A B C D E F | A C D E F B | B none, the others theirs |
   | another shop's rows | A to F | U to Z | none |
   | loose, or no slots | a check of B; one B, or two | one B; two B | it; none, also with two before |

   | Test, three visits | First, all hovered | Second, no hover | Third | Expected |
   |---|---|---|---|---|
   | a page not seen | A to L | A C D E F G | A C to L | each of the eleven its own |
   | the same, all alike | 12 × B | page 1 | 11 × B | none |
   | a row not read | A B C; B B B | A ? C; B ? B | as the first | all three |
   | the last page guessed | A to L, B B | A to F, B B at `7?` | A to L, B B, M N O P B B | 1 to 14 theirs, 15 to 20 none |
   | another price, by slots; by listings alone | A B C D | B at another price; the same price | as the first | B none; all |
   | sold in between | A B C D | A b C D | as the first | B none |
   | not there yet | A C B | A C; as the first | as the first | B none; all |
   | an end | A B C | the check of B ended; not ended | as the first | B none; all |

   Every row of both tables is also run with the rule it tests taken out, and must then fail.
2. **Measure at once, before anything uses it.** `later.py` in the model of round 6 (`later9.py`, `run9.py`) in place of the model's own rule: asks and wrong must be the round's within chance, over 4 and 30 visits. Its
   speed with 150 visits, on this Mac: under 10 ms for 20 rows. The numbers go into the implement round, not into a test.
3. **Storing.** `MA/store.py`, `MA/checks.py`, `MA/main.py`.
   - `SCHEMA` gets the index `checks_by_visit`: without it one visit's checks take 5 ms to find in a database of 36,500 visits.
   - `Store.earlier(visit)`: the matching visits (spec 5), newest first, each an `Earlier`, until one was last `seen` more than 7 days before the next one, or this visit, `started`, or the seller's next older visit has another title or map, read in both. A slot's check is the one of that visit
     that its `read` names. `loose` are checks without an end that no slot names; one read before that visit's `started` was only taken over, and is left out. **Changed in the build:** where the visit has rows in `slots`, a
     sold one is left out too. Its piece can have been cleared from a slot whose number was not certain, and another one that sold later would get its check.
   - **Added in the build:** a visit between them whose title was not read is an `Earlier` too, with `gives` False: it can only close rows, also those hovered in it, and the 7 days are counted without it.
   - **Added in the build:** a page that nobody looked at since a piece before it was taken out is not in `slots`, and its checks have no `slot`: under the old numbers a later visit took each alike piece for the one after it.
   - **Added after the code review:** neither is an earlier page once a later one's rows moved up from its top, until it is seen again (`Checks._doubt_before`).
   - **The own shop, changed after the code review:** `Check.sold_here` (not stored): it was still for sale earlier in this part. `_at_top` gives the next part its copy first, then `Checks.before(listed, began)` turns each check
     that sold in the finished part, and that this part lists for sale, back to for sale there, its slot too.
   - Tests: criterion 18's rows in `checks` and `slots`, each also after a visit is written again and the database opened anew; a check only taken over is in no row of `slots`, at a certain slot and at `7?`; two checks
     of one time and other stats stay two; an older database opened for writing, and for reading only without `checks`, `slots` or the column `slot`, its bytes unchanged.
4. **Later visits in play.** `MA/checks.py`, `MA/main.py`.
   - `Checks.earlier`: what `Store.earlier` gave. `_check` asks for it when a visit or its next part has a title, and again whenever title or map changes.
   - `taken_over` is asked again when what the slots show, `total` or the own checks have changed. Its answer is kept beside the own checks and never mixed with them, so a check that no longer fits goes by itself.
   - **Added after the code review:** `Checks.sights`, what the slots showed before one of them changed, each an `Earlier` with `gives` False. `follow` asks them by the same `_says` as an earlier visit, and ends a check they speak
     against. Only what was seen while the bar was read is kept there. Tests in `tests/test_market_seen_before.py`.
   - `state` and `slot` ask the own checks first, then the answer. `add`: the same numbers as the check taken over in that slot add nothing; other numbers make an own check, and the one taken over goes without an end.
   - Iterating over `Checks` gives the own ones and those taken over, so that `Store.write` stores both; `slots` names only own ones.
   - Tests in `tests/test_market_checks.py`, with the analyzer and a store: criteria 13 to 17. Days 1, 5, 10 and 15, and days 1 and 9, by the test's clock. Titles T, U, T, and the same with the map: the third visit asks. Each condition alone, and beside it the same shop without the
     condition, which asks for nothing. The older LeafPeek's visit of criterion 17 is one whose rows in `checks` and `slots` are deleted.
5. **The web page.** `MA/page.py`, `MA/store.py`, `MA/prices.py`, `MA/main.py`; tests in `tests/test_market_page.py`.
   - `Store.checked_listings` gives each listing of an item the checks of its visit, price, bundle and `sold` that have no end, each with its slot, and how many such rows its slots showed. Without the table, none.
     **Changed in the build:** `Store.listings` stays as it is, since the usual prices ask it for every item and need no checks.
   - **Added in the build:** `MA/sold.py`, the rule for sold pieces with no database and no drawing. `Store.sold` reads the records for it. **Changed after its review** (`spec/review-round-8-page.md`): `same_shop` in
     `MA/store.py` says for `Store.earlier` and `Store.sold` which visits are of one shop, and a visit's `Seen` has the item's rows and checks by slot too.
   - `prices.item`: one line for each check of a listing and one for its other rows. "Sold in the last 7 days" (price, stats, seller, where, sold): `Store.sold(name)` puts one seller's checks of one `Name` together over
     all visits, dated by the `started` of the first with `sold` 1, leaves out a sold row hovered again (spec 6), and adds the lines `not checked` from the rises in the number of sold rows (spec 2); only then are those of the last 7 days taken, the newest first.
   - `Page.item`: the column "Stats" and the sold table for an item that needs a hover, and the sentence of spec 2. `shop_section`: the stats as the note under the item's name, by `_page_shop`, which adds each row's check by its slot.
   - `stats_words(check)`: `DEX 9 (+3), LUK 10 (+10), 0 slots left`; a stat with nothing added has no brackets.
   - **The limits:** `SHOPS` becomes `LINES = ((10, 5), (5, 5), (3, 3))`: the lines of a table in the item opened last and in the others. `Page.parts` counts its parts with `leafpeek.host.ui_parts.check_panel` and a `Count`, and
     takes the first pair with at most 18,000 letters and 1,450 entries. **Changed after the review:** each section is built once, with the first pair, and its tables are cut to the others.
   - Tests: criterion 19, and 20 by `Drawing.of` with the fullest overlay and panel, for each of the three pairs; a table's title says the number of lines it has.
   - Tests of the sold table, by the number of lines drawn: for sale, sold, sold again: one; 8 days after the sale: none; hovered when sold already: one; hovered again when sold, same stats: one, others: two; one sold and cleared since, another sold later, both hovered, and neither: two; two alike,
     both checked: two; a visit written again: one; one checked and two not: two, the second with `2 rows`; hovered 8 days ago, sold 3 days ago: one, not two.

## Documentation Sync
- **[Public-API]** `README.md`, "Market Analyzer": a later visit asks for no hover again; the stats on the page, in an item's details too.
- **`docs/plugins.md`,** the Market Analyzer's row of the table.
- **[Design-Decision]** `docs/design.md`, "Checks of equipment": later visits, the fewest changes and why, the table `slots`, the own shop's finished part, the page's lines.
- **[Compatibility]** `docs/compatibility.md`: the marks' row from a browser, now with the page.
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover.md`: takes out "its equipment asks for a hover again, for now", and says what asks again.
- **Records:** the capability `plugins/market-analyzer` (description and Gaps), and the term `equipment-check`.
- Not fired: commands, the Python interface, the examples, displays, game data, item pictures, recordings, contributing and agent rules. `look.json` does not change.

## Verification
- **Checks:** `tests/test_market_*.py`, `tests/test_shop_slots.py`, `tests/test_debugger.py`, `tests/test_web_panel.py`; `check-rules leafpeek/`; `tcw validate`. The full suite, here and on Windows: the orchestrator.
- **An older LeafPeek,** by hand, on a copy of a database that part 2 wrote, with two folders outside the repository. It must write a visit, not only open the store. Then the new code opens the copy: the new visit's
  listings are there, `checks` and `slots` are as before, and a checked piece that the older one saw at another price asks. The older code is taken from bb8ec8c1, before the table `checks`.

  ```bash
  git archive bb8ec8c1 leafpeek | tar -x -C <old code>
  PYTHONPATH=<old code> <main tree>/.venv/bin/python <script> <copy>
  ```

  The script makes a `Visit` with two rows, one of them that piece, writes it with `Store.write` as open and again as finished, and prints `leafpeek.__file__` and `counts()`.
- **In the game,** the owner, by the QA plan. How often a shop is set up anew, and whether a removed piece moves the others up as the model has it, only play can say.
