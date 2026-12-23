# Plan: a price of equipment counts only within its price group

"Criterion N" and "section N" are the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. The reader part (`implement/round-1.md`) is built. All code it needs is in `rule-build`
since b511dda4. Names of players in tests are made up. Tests pass after each step.
**Three parts, 1a, 1b and 2, each reviewed by itself. 1a and 1b are merged one right after the other.** Before 1a the owner's answer on the two stats marked "asked" goes in, before 1b the one on `opens_on`.

## Part 1a: groups, store, game

1. **The groups.** `MA/groups.py`, new, which knows nothing of shops or the database, and `tests/test_market_groups.py`, new, seen failing first (criteria 1, 2, 4 and 9; the name's forms).
   - `PRIMARY`: Type to a tuple of stat names, one line for each of `equipment.TYPE_KINDS`, so that Gloves and Shoes can each lose the word the owner was asked about. `ITEMS`, by name, empty.
   - `record(name, check)`: the one piece of `equipment.of` that fits the check's gender, Type and numbers (`verdict.misfit`); None when pieces that differ in build are left (Blue Moon alone today).
   - `Group`, frozen, so that it can be a key: name, kind, the totals in the list's order, enhancements left. `group_of(name, check)`, `average(record)` (None without a number of enhancements),
     `named(group)` and `short(group)` (the game's), `full(group)` (the page's), and `order(group)`: the clean, average one first, then the enhancements left, most first, then each total.
   - Tests on the tables: every kind in `equipment.json` has a line, every word on the list is one of `equipment.stat_names()`, and no name has two records of one kind that differ in build, since a group could not
     tell them apart. See each fail once, with a kind removed, a word misspelt, and a made-up twin.
   - A stat not in the check is 0. That is safe only because the reader gives no stats when a line did not read: a test covers each stat line of a description in turn, and expects no check and `could not read`.

2. **A group's prices.** `MA/prices.py` alone; tests in `tests/test_market_groups.py` (criteria 3, 5, 7 and 8), which write visits with `Store.write` and read them back, never rows made by hand.
   - **`Store` does not change, and there is no second rule for what sold or is for sale.** `prices.pieces(store, name, since)` gives an item's lines as `item` makes them today, and `item` takes them from it: sold,
     `Store.sold`; for sale, `_lines` of `_newest_by_shop` of `Store.checked_listings`. A line for sale whose check (`later.name_of`) is among the sold is given without it: a wrong take-over, 3 in 15,179 lines of made-up shops.
   - **The newest visit first, then the group,** since `listed_from` looks for that visit among the rows it is given. A group's values are `Values(sold_from((), its sold, leave_out), listed_from(its lines, leave_out))`,
     with both functions as they are. `Store.sales` is not asked.
   - `prices.few(…)`: each shop's one price, sold and listed, where there is no value, by the same code as in those two functions. `prices.groups(…)`: the item's groups in the last 7 days with their values, few prices,
     pieces, shops and when last seen, from one reading of the lines.
   - **The lines are kept by name and look-back** until the next write or for a minute (`Analyzer._caches`). `Store.sold` reads all visits of the sellers: 22 ms a name with a made-up year of 36,500 visits (92 at most), 2 ms with 3,500.
   - The row's own group comes from `Analyzer._held(row, spot)`, so its label changes at once. The prices it is compared with come from the database, where the judged shop is left out anyway.

3. **A sold piece and later visits** (sections 3 and 4): tests only, with the analyzer and a store. `tests/test_market_page.py` holds what counts as sold already. New is what groups add: every case of criterion 8; the
   shop's newest visit with another group of the item only; two alike sold pieces with other stats, hovered in two visits, are two; one piece in three visits is one piece, one shop; and in random made-up shops each line is in one group or not checked.

4. **On the game.** `MA/main.py`, `value_words` in `MA/prices.py`; tests in `tests/test_market_groups.py` (criteria 6, 9 and 10).
   - `Analyzer._values`: a name that `needs_hover` by the group of its check, no longer by its category, so that cosmetic pieces are priced by name; a name of different items (Leaf) still has no value.
   - `_beside_row` takes the group's name, full and short, as its `mark` until the group has a value, so that a row with both values still has no mark; the words of the few prices; and the second line where the own last
     price stands, which equipment never has. Order of giving way as section 6 says.
   - The hovered row keeps its labels already (`_boxes`). New there is equipment's second line: test it at all 36 heights of the mouse, with the cost to make beside the description.
   - `_page_shop` keeps what it gives for equipment until step 5, so that the page does not change in part 1a.
   - Tests to change here, tried: `test_two_pictures_that_agree_make_a_check_and_the_mark_goes`, `test_hovers_change_nothing_else` and `test_a_later_visit_does_not_ask_again` in `tests/test_market_checks.py`, which read a
     checked row. None on the game names a cosmetic piece. `tests/data/market-drawings.json`: compare first; only equipment's labels may differ. Then write it again as the two values' plan says.
   - The trial in the scratch folder (`proto`, `patch.py`) draws all cases. It is a picture's code, not to be copied: it does not handle the own price of cosmetic pieces or an open description in both lines.

## Part 1b: the page

5. **The page** (section 8; criteria 12 and 13). `item` in `MA/prices.py` takes a group; `MA/page.py`. Tests first, in `tests/test_market_page.py`.
   - **What is set:** `Page.chosen`, the item's name (in "Shop open now", the row's slot) to a `Group`. `_page_shop` passes on each row's `spot`, or its place in sight where that is not known, and the row's id has it too, so
     that alike rows open apart. Without an entry `opens_on` says it: the row's own group there, else the clean, average one, or the piece seen last where there is none. `set_to` counts in `_done`, as `choose` does, so
     the page is drawn anew. The button `Clean, average` sets that group; `search` empties `chosen`; `unfold` leaves it.
   - **"Prices by stats"** and **"Or change one number":** two tables of `Cell(button=Button(…, id=…), note=…)`, the note being the price a button leads to; the first is a `Lines`, so that it is cut as the others are.
     An id names the place it is open in (one item can be open in three) and the group it sets, so that no two are alike and a click on a page not yet drawn anew sets what its button said.
   - **The list:** `_figures` asks for the clean, average group where `checks.needs_hover(name)`, from `prices.pieces`. The search uses the same. The counts are its pieces and shops. "7 days" and
     the chart's listed points take the group's `_lines` of every visit. With 15 pieces of equipment in sight `Store.sold` adds 0.5 s to each building in the made-up year, 0.04 with 3,500 visits: see
     `2026-12-23-market-analyzer-the-overlay-waits-while-the-web-page-is-built-longer-with-every-record`.
   - **The rest:** "Listed now" and "Sold in the last 7 days" by group, before `MOST_LISTINGS` cuts them; "Not checked", the lines of both without a group; "Shop open now" (`_page_shop`, `shop_section`); "Newest
     listings". `prices.by_stats`, the note `depends on its stats` and the sentence about mixed prices go.
   - **The limits:** built (`LINES`, `Lines`, `_cut`). `LINES` gets `(3, 0)` and `(0, 0)`; at 0 `_cut` puts the line in place of the item's parts, in a row's `detail` and for the item searched.
   - **Its tests:** the three pages measured in section 8, each at its step; the worst with the fullest overlay and panel through `Drawing.of`.
     `sync/steps.py` and `revise/whole.py` of the scratch folder have these pages, and `page/parts.py` made the picture `page.png`: not to be copied. Ids are short: the item's ID and the group's numbers, not its name.
   - **The lines of closed rows:** `OPENING` becomes `Opening…`. `Page` keeps the ids that were clicked, so that a row let go of, still open in the browser, says how to open it again.
   - **Tests to change here:** `test_the_page_has_every_kind_of_row` (`tests/test_market_row_values.py`); in `tests/test_market_page.py` `test_equipment_has_no_market_value`, `test_equipment_says_that_its_prices_mix_…`
     and the sentence in `test_an_item_s_details_show_the_stats_…`. The helpers `details` and `sold_on` there take the lines of all groups and "Not checked" together, and no expectation of what sold or is for sale changes.
     `tests/data/market-page.json`: compare, then write it again.

## Part 2: the verdict and the command

6. **The verdict and the command** (criterion 11). `Analyzer.low` and `leafpeek/tools/price.py:171` ask a new `prices.clean(store, name, record, …)`: the clean, average group's listed value, else `low` without the
   rows known to be uneven, marked `about`. `verdict.lines`, `sentence` and the command say which. Tests first, one with 2 checked shops and 1 unchecked, in `tests/test_market_scroll_overlay.py`,
   `tests/test_price_command.py` and `tests/test_scroll_verdict.py`. The ones there that expect `(clean 12k)` from unchecked rows then say `(clean about 12k)`.

## Documentation Sync, with each part what it changes

- **[Design-Decision]** `docs/design.md`: "Price groups of equipment" with sections 1 to 6; in part 1b section 8's page; in part 2 the verdict's paragraph. A dated line of the review.
- **[Public-API]** `README.md`, "Market Analyzer". `docs/plugins.md`, its row of the table. **[Public-CLI-API]** `README.md`, "Commands": `leafpeek price`, in part 2.
- **[Compatibility]** `docs/compatibility.md`: equipment's values on Windows (a bow never gets one, for want of the "%") and from a browser (the page only).
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-19-market-analyzer-record-the-price-of-a-piece-…md` has the reader part: add `## New`. In `MA/plugin.yaml`: what `show_checks` and `show_values` cover.
- **Records:** the capabilities `plugins/market-analyzer` and `tools/price`; the terms `price-group` (new) and `market-value`. The item's title, if the orchestrator takes the one the spec proposes.
- Not fired: the Python interface, examples, displays, game data, item pictures, recordings, contributing, agent rules, `look.json`.

## Verification

- **Tests:** `tests/test_market_*.py`, `tests/test_scroll_*.py`, `tests/test_price_command.py`, `tests/test_look.py`, `tests/test_web_panel.py`; `npm test`; `check-rules leafpeek/`; `tcw validate`. Each new rule is
  broken once and a test seen failing. The orchestrator runs the full suite, and the Windows session runs it there before the merge.
- **The picture:** draw the made-up shops with the finished code, in memory, at text sizes 0.6, 1, 1.32 and 1.5, and compare it with the one the spec was judged by. Not committed. The same for the page and `page.png`.
- **How many groups the owner's PC could fill,** by the Windows session on a copy of its database, before part 1a if it can. Numbers only. For 0.42 see the spec, section 5:

  ```python
  import sys; from leafpeek.tables import equipment; from leafpeek.plugins.market_analyzer.store import Store
  s = Store.read_only(sys.argv[1]); since = s.last_seen() - 7 * 86400; q = 0.58
  for sold in (False, True):
      shops = [len({r["seller"] for r in s.listings(i["name"], since) if r["sold"] == sold}) for i in s.items(0) if any(e.slots != 0 for e in equipment.of(i["name"]))]
      print(sold, sum(n > 0 for n in shops), sum(n > 2 for n in shops), sum(1 - q**n - n * .42 * q**(n-1) - n * (n-1) / 2 * .42**2 * q**(n-2) for n in shops if n > 2))
  ```
- **In the game,** the owner, by the QA plan. Whether the own shop opens a description over a sold row is the first thing to learn.
