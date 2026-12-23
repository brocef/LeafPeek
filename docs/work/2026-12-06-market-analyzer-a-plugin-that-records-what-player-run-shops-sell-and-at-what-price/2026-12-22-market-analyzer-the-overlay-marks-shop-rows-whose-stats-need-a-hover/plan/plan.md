# Plan: a mark beside shop rows whose stats need a hover

"Criterion N" is the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. Names of players in tests are made up.

**Two parts, each reviewed and merged by itself.** Part 1 is built. Part 2 brings later visits and the web page, on top of part 1 with the review's faults fixed. It finds the checks that part 1 stored, so no hover
is lost by the order.

## Part 1: built (branch `checks-by-slot`)
- **`leafpeek/helpers/shop_slots.py`:** `ShopSlots`, the true place of each row, for the Debugger's numbers and the checks alike.
- **`MA/checks.py`:** `needs_hover`, `Check`, `Checks` (each check in its slot; `see`, `add`, `tried`, `state`, `slot`, `copy`) and `moves`, the ways a page can have moved up.
- **`MA/hovers.py`:** `Places` and `Hover`, which row a hover belongs to. **`MA/main.py`:** `_check`, `_mark`, `_hint`, `_boxes`. **`MA/visits.py`:** `Visit.checks`. **`MA/store.py`:** the table `checks`.
- **Tests:** `tests/test_market_checks.py`, `tests/test_shop_slots.py` (criteria 1 to 12). Two of them change in part 2: `test_a_later_visit_asks_again` and
  `test_the_check_of_a_row_that_sells_goes_into_the_next_part_of_the_own_shop_s_visit`.

## Part 2: later visits and the web page
Each step leaves the tests passing. Its tests are written first and seen failing.

1. **Comparing two lists:** `MA/later.py`, new, with no database and no drawing. Tests in `tests/test_market_later.py`, new.
   - `Shown`, frozen: a slot's item, price, bundle, count, `sold`, when it was seen, whether its number is certain, and its check or None.
   - `ways(before, now, total)`: the fewest changes between two lists by slot, and for each slot now the slots it can come from in a way with so few. A table of rows by rows, filled once from the top and once from the
     bottom. A row taken out is 1, a slot that shows another item, price or bundle, or a sold piece for sale again, is 1; a sale, a row put up after the last known one, and a slot not read are 0. `total` is
     the last slot when the last page was seen, else None. In the model it takes 0.3 ms for 24 rows and 4.4 for 96.
   - `last_page(before, now, total)`: where one or both last pages are not certain, tries each page from 2 to one more than the other list has (both not certain: 2 and 2, 2 and 3, 3 and 2). It takes the one with the
     fewest changes and rows put up together, and of equals the fewest pages. A number settled so, with the other one certain, is certain.
   - `taken_over(before, loose, now, total)`: gives each slot now its check. One slot to come from: that one's check. More changes than a third of the rows known in the shorter list: none. Then for every row
     still without one: the only check of its kind, if one such row was known before and one is now, and `ways` does not put that piece in a slot not seen. `loose` are the checks without a slot.
     It also gives what is known of the slots not seen now.

   | Test | Before | Now | Expected |
   |---|---|---|---|
   | same place | A B B | A b B (small: sold) | all three keep theirs, the second as sold |
   | taken out | A B B C | B B C | the checks of slots 2, 3 and 4 |
   | one of two alike | A B B C | A B C | slot 2 none, slot 3 the check of 4 |
   | all alike | 12 × B, `7?` | page 1; then 11 in all | the same six; then none |
   | page 2 later | A to L | A C D E F G; then H to L too | page 1 at once, H to L from slot 7 on |
   | last page | A to N, certain | page 1 and M N at `7?` | M and N are 13 and 14, G to L are kept |
   | the shop shrank | 13 different | 12, without the second, last page `7?` | twelve checks, 7 to 12 on the last page |
   | the shop grew | 12 different | three more, last page `7?` | G to L are kept unseen, the three have none |
   | new price | A B C D | A B C' D | slot 3 none, the others theirs |
   | set up anew | A B C D E E | E D B E A C | A to D theirs, both E none |
   | another shop's rows | A to F | U to Z | none |
   | loose | a check of B without a slot | one B; two B | it; none |

   Every row of the table is also run with the rule it tests taken out, and must then fail.

2. **Storing.** `MA/store.py`, `MA/visits.py`, `MA/checks.py`, `MA/main.py`.
   - `SCHEMA` gets `slots` (visit, slot, certain, name, price, per_bundle, count, sold, seen, read) with an index on the visit. `REQUIRED` stays as it is. `Store.write` deletes and writes a visit's slots with
     its checks, in the same transaction.
   - `Checks.shown()`: what each slot showed last, with its check. A loose check stands in the one slot that shows such a row; with several it stands in none. `see` keeps the count too.
   - `_check` in `main.py`: a second tie of one picture gets the time `now + 0.001`, a third `now + 0.002`.
   - **The own shop:** `Check.sold_since`, not stored, says when the piece was first seen sold. `_at_top` gives the next part its copy first, then `Checks.before(began)` turns each check that was seen sold from
     `began` on back to for sale in the finished part, its slots too.
   - `Store.before(visit, since)`: the newest matching visit (spec 5) with its slots and checks. Left out are checks whose item, price, bundle and time read have an end in any visit of that seller. A visit without rows
     in `slots` gives its checks as loose ones, but none of a kind of which its listings have more than one row.
   - Tests: criterion 18; the row in `slots` after a sale, a removal and a refused write; an older database opened for writing, and for reading only without `checks`, without `slots` and without the column `slot`, its bytes unchanged.

3. **Later visits in play.** `MA/checks.py`, `MA/main.py`.
   - `Checks.earlier`: what `Store.before` gave. `_check` asks for it once for each visit, when its title is first read, and drops it when the title or map is read later and differs.
   - `taken_over` is asked again when what the slots show, or `total`, has changed. Its answer is kept beside the visit's own checks and never mixed with them, so a check that no longer fits goes by itself.
   - `state` and `slot` ask the own checks first, then the answer. `add`: the same numbers as the check taken over in that slot add nothing; other numbers put that one among the own checks with its end, and the new one holds.
   - Iterating over `Checks` gives the own ones and those taken over, so that `Store.write` stores both; `shown` adds the slots not seen now, with their older `seen`.
   - Tests in `tests/test_market_checks.py`, with the analyzer and a store: criteria 13 to 17, each condition alone. A third visit for: page 2 not shown in the second, a second without a hover, one written without the two tables' rows.

4. **The web page.** `MA/page.py`, `MA/store.py`, `MA/prices.py`, `MA/main.py`; tests in `tests/test_market_page.py`.
   - `Store.listings` gives each listing the checks of its visit, item, price, bundle and `sold` that have no end, each with its slot. Without the table, none.
   - `prices.item`: one line for each check of a listing and one for its other rows. "Sold in the last 7 days" (price, stats, seller, where, seen): each shop's newest visit that shows them, one piece once, the newest first.
   - `Page.item`: the column "Stats" and the sold table for an item that needs a hover, and the sentence of spec 2. `shop_section`: the stats as the note under the item's name, by `_page_shop`, which adds each row's check by its slot.
   - `stats_words(check)`: `DEX 9 (+3), LUK 10 (+10), 0 slots left`; a stat with nothing added has no brackets.
   - **The limits:** `SHOPS` becomes `LINES = ((10, 5), (5, 5), (3, 3))`: the lines of a table in the item opened last and in the others. `Page.parts` counts its parts with `leafpeek.host.ui_parts.check_panel` and a `Count`, and
     takes the first pair with at most 18,000 letters and 1,450 entries. The pair is part of what each section is built from.
   - Tests: criterion 19, and 20 by `Drawing.of` with the fullest overlay and panel, for each of the three pairs; a table's title says the number of lines it has.

5. **Measure again.** The finished `later.py` in the model of round 5 in place of the model's own rule: the numbers must be the spec's within chance. Then over copies of the two databases. Say in the round what differs.

## Documentation Sync
- **[Public-API]** `README.md`, "Market Analyzer": a later visit asks for no hover again; the stats on the page, in an item's details too.
- **`docs/plugins.md`,** the Market Analyzer's row of the table.
- **[Design-Decision]** `docs/design.md`, "Checks of equipment": later visits, the fewest changes and why, the table `slots`, the own shop's finished part, the page's lines.
- **[Compatibility]** `docs/compatibility.md`: the marks' row from a browser, now with the page.
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover.md`: takes out "its equipment asks for a hover again, for now", and says what asks again.
- **Records:** the capability `plugins/market-analyzer` (description and Gaps), and the term `equipment-check`.
- Not fired: commands, the Python interface, the examples, displays, game data, item pictures, recordings, contributing and agent rules. `look.json` does not change.

## Verification
- **Checks:** `tests/test_market_*.py`, `tests/test_shop_slots.py`, `tests/test_debugger.py`, `tests/test_web_panel.py`; `check-rules leafpeek/`; `tcw validate`. The orchestrator runs the full suite, and the
  Windows session runs it there before the merge.
- **An older LeafPeek,** by hand, on a copy of a database that part 2 wrote, with two folders outside the repository. It must write a visit, not only open the store. Then the new code opens the copy:
  the new visit's listings are there, and `checks` and `slots` are as before. The older code is taken from bb8ec8c1, before the table `checks`.

  ```bash
  git archive bb8ec8c1 leafpeek | tar -x -C <old code>
  PYTHONPATH=<old code> <main tree>/.venv/bin/python <script> <copy>
  ```

  The script makes a `Visit` with two rows, writes it with `Store.write` as open and again as finished, and prints `leafpeek.__file__` and `counts()`.
- **In the game,** the owner, by the QA plan. How often a shop is set up anew, and whether a removed piece moves the others up as the model has it, only play can say.
