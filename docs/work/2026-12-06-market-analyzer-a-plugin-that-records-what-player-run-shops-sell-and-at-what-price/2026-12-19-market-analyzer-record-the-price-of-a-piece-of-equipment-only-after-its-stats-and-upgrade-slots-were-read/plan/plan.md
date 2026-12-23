# Plan: a price of equipment counts only within its price group

"Criterion N" and "section N" are the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. The reader part (`implement/round-1.md`) is built. All code it needs is in `rule-build`
since b511dda4. Names of players in tests are made up. Tests pass after each step.
**Two parts, 1a and 1b, each reviewed by itself.** 1a can be merged without 1b. No step waits for an answer of the owner.

## Part 1a: groups, store, game

1. **What sold does not come back** (section 4; criterion 8, its end). `MA/later.py`, and `Store._saw`; tests first, in `tests/test_market_later.py` and `tests/test_market_checks.py`.
   - `Earlier.sold`: the names (`name_of`) of all checks that the visit had as sold, those it only took over too. `taken_over` collects them from the newest visit on, and gives none of them to a row for sale. The row then asks,
     and no older visit is asked for it, as with a check that is given already.
   - The sequences: two alike pieces, one sells, is cleared, and another is put up at its price (`AA`, `Aa`, `AA`); and the one round 3 found, over a page that the visit in between shows and the last one does not.
   - All tests of the later visits pass unchanged. The made-up shops of round 3 are played again: no check for sale is one that a visit had as sold.

2. **The groups.** `MA/groups.py`, new, which knows nothing of shops or the database, and `tests/test_market_groups.py`, new, seen failing first (criteria 1, 2, 4 and 9; the name's forms).
   - `PRIMARY`: Type to a tuple of stat names, one line for each of `equipment.TYPE_KINDS`. `ITEMS`, by name, empty.
   - `record(name, check)`: the one piece of `equipment.of` that fits the check's gender, Type and numbers (`misfit`); None when pieces that differ in build are left (Blue Moon alone today). `misfit` and `variation` move here from
     `verdict.py`, which imports `prices`, as `prices` will import this.
   - `Group`, frozen, so that it can be a key: name, kind, the totals in the list's order, enhancements left. `group_of(name, check)`, `average(name)` (None without a number of enhancements, or with several builds),
     `named(group)` and `short(group)` (the game's), `full(group)` (the page's), and `order(group)`: the clean, average one first, then the enhancements left, most first, then each total.
   - Tests on the tables: every kind in `equipment.json` has a line, every word on the list is one of `equipment.stat_names()`, and no name has two records of one kind that differ in build, since a group could not
     tell them apart. See each fail once, with a kind removed, a word misspelt, and a made-up twin.
   - A stat not in the check is 0. That is safe only because the reader gives no stats when a line did not read: a test covers each stat line of a description in turn, and expects no check and `could not read`.

3. **A group's prices.** `MA/prices.py` alone; tests in `tests/test_market_groups.py` (criteria 3, 5, 7 and 8), which write visits with `Store.write` and read them back, never rows made by hand.
   - **There is no second rule for what sold or is for sale.** `prices.pieces(store, name, since)` gives an item's lines as `item` makes them today, and `item` takes them from it: sold, `Store.sold`; for sale, `_lines` of
     `_newest_by_shop` of `Store.checked_listings`.
   - **The newest visit first, then the group,** since `listed_from` looks for that visit among the rows it is given. A group's values are `sold_from((), its sold, leave_out)` and `listed_from(its lines, leave_out)`,
     with both functions as they are, and the time of the newest price behind each (`MarketValue.seen`). `Store.sales` is not asked.
   - `prices.EQUIPMENT_DAYS = 30`, and `look_back(name, days)`: the longer of the two for a name that needs a hover, else `days`.
   - `prices.Few`: each shop's one price, sold and listed, where there is no value, by the same code as in those two functions. `prices.by_group(name, pieces)`: the lines of each group and those not checked, from one
     reading; the page counts a group's pieces and shops from them. `prices.of_group(pieces, leave_out)`: a group's values and few prices.
   - `own_last` gives the last price of cosmetic pieces too. The page's cell says `not for equipment` of them until step 6 (`Page._own_last`, its `equipment`).

4. **A sold piece and later visits** (sections 3 and 4): tests only, with the analyzer and a store. `tests/test_market_page.py` holds what counts as sold already. New is what groups add: every case of criterion 8; the
   shop's newest visit with another group of the item only; two alike sold pieces with other stats, hovered in two visits, are two; one piece in three visits is one piece, one shop; and in random made-up shops each line is in one group or not checked.

5. **On the game.** `MA/main.py`, `value_words` in `MA/prices.py`; tests in `tests/test_market_groups.py` (criteria 6, 9 and 10).
   - **One check and one group for each row, found once for each drawing** (`Checks.held`, which `state` asks too) and passed to value, percent, name and few prices. What is worked out is kept by item, group, shop left out and days;
     the lines read, by item and days; both until the next write or for a minute (`Analyzer._caches`). `Store.sold` reads all visits of the sellers: 22 ms a name with a made-up year of 36,500 visits (92 at most), 2 ms with 3,500.
   - **Tests with no write in between:** a check is made, changes, ends, is taken over; two alike rows with other checks. Name, few prices, value and percent are of one group each time.
   - `Analyzer._values`: a name that `needs_hover` by the group of its check, no longer by its category, so that cosmetic pieces are priced by name; a name of different items (Leaf) still has no value.
   - `_beside_row` takes the group's name, full and short, as its `mark` until the group has a value, so that a row with both values still has no mark; the words of the few prices; and the second line where the own last
     price stands, which equipment that needs a hover never has. Order of giving way as section 6 says.
   - The hovered row keeps its labels already (`_boxes`), but not between rows of the same item, where the box was taken with its maker's line, 24 pixels higher: there the hand's point (`mouse`) says whether
     it has one. New is equipment's second line: test it at all 36 heights of the mouse, between alike rows, and with the cost to make beside the description.
   - `_page_shop` keeps what it gives for equipment, cosmetic pieces too, until step 6, so that the page does not change in part 1a.
   - Tests to change here, tried: `test_two_pictures_that_agree_make_a_check_and_the_mark_goes`, `test_hovers_change_nothing_else` and `test_a_later_visit_does_not_ask_again` in `tests/test_market_checks.py`, which read a
     checked row. None on the game names a cosmetic piece. `tests/data/market-drawings.json` stays as it is: no row in it was hovered.
   - **Measured** (2026-12-23), a drawing with six checked rows of equipment in which nothing changed: 8.74 ms after and 8.76 before on the made-up year, 0.34 and 0.25 on 1,100 visits. The first drawing after a write,
     every 10 seconds while a shop is open, reads the six items again: 24 ms on 1,100 visits, 510 on the made-up year, nearly all of it in `Store.sold`.

## Part 1b: the page

6. **The page** (section 7; criteria 11 and 12). `item` in `MA/prices.py` takes a group; `MA/page.py`. Tests first, in `tests/test_market_page.py`.
   - **What is set:** `Page.chosen`, the item's name to a `Group`; in "Shop open now" the slot's number, or the row's place in sight while that is not known. When a place gets its number, its entry moves to the number: a test does
     that. `_page_shop` passes on each row's number and place, and the row's id has it too, so that alike rows open apart. Without an entry the clean, average piece is set, or the piece seen last where there is none.
     `set_to` counts in `_done`, as `choose` does, so the page is drawn anew. The button `Back to clean, average` takes the entry out; `search` empties `chosen`; `unfold` leaves it.
   - **"Prices by stats"** and **"Or change one number":** two tables of `Cell(button=Button(…, id=…), note=…)`, the note being the price a button leads to; the first is a `Lines`, so that it is cut as the others are.
     An id names the place it is open in (one item can be open in three) and the group it sets, so that no two are alike and a click on a page not yet drawn anew sets what its button said.
   - **The list:** `_figures` asks for the clean, average group where `checks.needs_hover(name)`, from `prices.pieces` over `look_back`. The search uses the same. The counts are its pieces and shops. "7 days" and
     the chart's listed points take the group's `_lines` of every visit. With 15 pieces of equipment in sight `Store.sold` adds 0.5 s to each building in the made-up year, 0.04 with 3,500 visits: see
     `2026-12-23-market-analyzer-the-overlay-waits-while-the-web-page-is-built-longer-with-every-record`.
   - **What is read again** (after the page's review): `Page.checked` keeps an item until a seller who ever had it is written, and for a minute at most. `Store.written_of` says so, from the names this run wrote, and for
     earlier runs from the listings, by `listings_by_name`, the checks and the slots.
   - **30 days in words too:** the figures' title and "Sold in the last 30 days" for what needs a hover; every other item keeps 7. Each value has the age of its newest price.
   - **The rest:** "Listed now" and "Sold in the last 30 days" by group, before `MOST_LISTINGS` cuts them; "Not checked", the lines of both without a group; "Shop open now" (`_page_shop`, `shop_section`); "Newest
     listings". `prices.by_stats`, the note `depends on its stats`, `not for equipment` for cosmetic pieces, the sentence about mixed prices, and for equipment "Seen sold", "Seen listed" and both averages go.
   - **The limits:** built (`LINES`, `Lines`, `_cut`). `LINES` gets `(3, 0)` and `(0, 0)`; at 0 `_cut` puts the line in place of the item's parts, in a row's `detail` and for the item searched.
   - **Its tests:** three pages, each at its step: ordinary ones (2 items open, 12 rows in the shop), the longest names and stats (3 and 24), and the worst, also with the longest sellers, titles and places and every row clicked before;
     the worst with the fullest overlay and panel through `Drawing.of`. `sync/steps.py` and `revise/whole.py` of the scratch folder have these pages, and `page/parts.py` made the picture `page.png`: not to be copied. Ids are short:
     the item's ID and the group's numbers, not its name.
   - **The lines of closed rows:** `OPENING` becomes `Opening…`. `Page` keeps the ids that were clicked, so that a row let go of, still open in the browser, says how to open it again.
   - **Tests to change here:** `test_the_page_has_every_kind_of_row` (`tests/test_market_row_values.py`); in `tests/test_market_page.py` `test_equipment_has_no_market_value`, `test_equipment_says_that_its_prices_mix_…`
     and the sentence in `test_an_item_s_details_show_the_stats_…`. The helpers `details` and `sold_on` there take the lines of all groups and "Not checked" together, and no expectation of what sold or is for sale changes.
     `tests/data/market-page.json`: compare, then write it again.

## Documentation Sync, with each part what it changes

- **[Design-Decision]** `docs/design.md`: "Price groups of equipment" with sections 1 to 6; in part 1b section 7's page. A dated line of the review.
- **[Public-API]** `README.md`, "Market Analyzer". `docs/plugins.md`, its row of the table.
- **[Compatibility]** `docs/compatibility.md`: equipment's values on Windows (a bow never gets one, for want of the "%") and from a browser (the page only).
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-19-market-analyzer-record-the-price-of-a-piece-…md` has the reader part: add `## New`. In `MA/plugin.yaml`: what `show_checks`, `show_values` and `lookback_days` cover.
- **Records:** the capability `plugins/market-analyzer`; the terms `price-group` (new) and `market-value`. The item's title, if the orchestrator takes the one the spec proposes.
- Not fired: the commands, the Python interface, examples, displays, game data, item pictures, recordings, contributing, agent rules, `look.json`.

## Verification

- **Tests:** `tests/test_market_*.py`, `tests/test_scroll_*.py`, `tests/test_price_command.py`, `tests/test_look.py`, `tests/test_web_panel.py`; `npm test` with part 1b; `check-rules leafpeek/`; `tcw validate`. Each new rule is
  broken once and a test seen failing. One full run at the end of each part; the Windows session runs it there before the merge.
- **The picture:** the made-up shops drawn with the finished code, in memory, at text sizes 1 and 1.5. Not committed. The same for the page and `page.png` in part 1b.
- **In the game,** the owner, by the QA plan. Whether the own shop opens a description over a sold row is the first thing to learn.
