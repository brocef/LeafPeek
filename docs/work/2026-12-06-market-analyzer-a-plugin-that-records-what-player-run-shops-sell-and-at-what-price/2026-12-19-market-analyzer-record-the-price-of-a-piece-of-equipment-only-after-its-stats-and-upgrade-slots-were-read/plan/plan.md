# Plan: a price of equipment counts only within its price group

"Criterion N" and "section N" are the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. The reader part (`implement/round-1.md`) is built. Work in the worktree `equipment-prices`, after the
code it needs is merged into it: the hover item's part 1, its later visits and page (part 2), the two values, and the labels of 51706609. Names of players in tests are made up. Tests pass after each step.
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

2. **A group's prices.** `MA/store.py`, `MA/prices.py`; tests in `tests/test_market_groups.py` (criteria 3, 5, 7 and 8), which write visits with `Store.write` and read them back, never rows made by hand.
   - `Store.checked(name, since)`: one row for each piece, in the form of `Store.listings`, with its stats and enhancements left. In this order, over all visits, whatever their age:
     1. The rows of `checks` with the same seller and the same `Name` (item, price, bundle, time read and stats; the hover item's `MA/later.py`) are one piece, put together as its `Store.sold` does: one helper for
        both. With an end in any of them it is left out.
     2. With `sold` in any of them it is sold, dated by the first visit that has `sold`. Left out is one first read as sold when an earlier visit of that seller had a sold check of the same item, price, bundle and stats.
     3. Else it is for sale, by the newest visit that holds it. A newer visit of that seller leaves it out when `slots` has its slot there, certain and read; or when that visit had the item and the slot is not known on
        one of the two sides: none with the check, or there an uncertain number or no rows in `slots`.
     4. Only then `since` is applied. A piece for sale is given with the number of its shop's newest visit that had the item, so that `listed_from`, which looks for that visit again, keeps all of them.
   - An older database opened for reading only gives none without `checks`; without `slots` or the column `slot` no slot is known. The query is asked once for an item, until the next write, as `Store.listings` is.
   - `prices.group_values(rows, group, leave_out)`: `sold_from` and `listed_from` over the group's rows. `prices.few(rows, group, leave_out)`: each shop's one price, sold and listed, where there is no value.
   - `prices.groups(rows, name)`: the item's groups in the last 7 days with their values, few prices, pieces, shops and when last seen, from one reading of the store. For the page.
   - The row's own group comes from the open visit's checks, by its slot, so its label changes at once. The prices it is compared with come from the database, where the judged shop is left out anyway.

3. **A sold piece and later visits** (sections 3 and 4). No product code beyond step 2: which row a check belongs to, `sold` and what a later visit takes over are the hover item's. Tests with the analyzer and a store, each
   of three visits, and each seen failing with its rule of step 2 taken out: every case of criterion 8; the same with the slot not known; a second hover that reads other numbers, in the same visit and in a later one;
   a visit in between without a hover; the shop's newest visit with another group of the item only; two alike sold pieces with other stats, hovered in two visits: two. And one piece in three visits is one piece, one shop.

4. **On the game.** `MA/main.py`, `value_words` in `MA/prices.py`; tests in `tests/test_market_groups.py` (criteria 6, 9 and 10).
   - `Analyzer._values`: by name when `not checks.needs_hover(row.name)`, which now takes in cosmetic pieces; else by the group of the row's check. Kept in `_caches`, by group.
   - `_beside_row` gets the group's name, full and short, in the mark's place, the words of the few prices, and the second line. Order of giving way as section 6 says.
   - The hovered row keeps its labels already (`_boxes`). New there is equipment's second line: test it at all 36 heights of the mouse, with the cost to make beside the description.
   - `_page_shop` keeps what it gives for equipment until step 5, so that the page does not change in part 1a.
   - Tests to change here, looked at first: in `tests/test_market_row_values.py` `test_equipment_shows_its_recorded_value_and_no_percent` and `test_the_own_shop_s_rows_with_no_market_value_and_a_bundle`; in
     `tests/test_market_deals.py` `test_rows_with_nothing_to_show_get_no_label_…`; in `tests/test_market_analyzer.py` `test_rows_with_a_market_price_get_a_label_…`. Only those whose item is cosmetic should fail.
     `tests/data/market-drawings.json`: compare first; only equipment's labels may differ. Then write it again as the two values' plan says.
   - The trial in the scratch folder (`proto`, `patch.py`) draws all cases. It is a picture's code, not to be copied: it does not handle the own price of cosmetic pieces or an open description in both lines.

## Part 1b: the page

5. **The page** (section 8; criteria 12 and 13). `item` in `MA/prices.py` takes a group; `MA/page.py`. Tests first, in `tests/test_market_page.py`.
   - **What is set:** `Page.chosen`, the item's name (in "Shop open now", the row's slot) to a `Group`. `_page_shop` gives each row its slot, or its place in sight where that is not known, and the row's id has it too, so that
     alike rows open apart. Without an entry `opens_on` says it: the row's own group there, else the clean, average one, or the piece seen last where there is none. `set_to` counts in `_done`, as `choose` does, so
     the page is drawn anew. The button `Clean, average` sets that group; `search` empties `chosen`; `unfold` leaves it.
   - **"Prices by stats"** and **"Or change one number":** two `Table`s of `Cell(button=Button(…, id=…), note=…)`, the note being the price a button leads to; both are there at every step but the two that leave only a
     line. An id names the place it is open in (one item can be open in three) and the group it sets, so that no two are alike and a click on a page not yet drawn anew sets what its button said.
   - **The list:** `_figures` asks for the clean, average group where `checks.needs_hover(name)`, by the rows it reads anyway. The search uses the same rows. The counts are `prices.groups`' pieces and shops.
   - **The rest:** the chart, "Listed now", "Sold in the last 7 days" (both the hover item's, with its column "Stats") by group; "Not checked" (each shop's newest visit that had the item, less its checks);
     "Shop open now" (`_page_shop`, `shop_section`); "Newest listings". The hover item's sentence about mixed prices goes, with its test.
   - **The limits:** `Page.parts` builds at step 1, counts with `check_panel` and `Count`, and goes on to the next step until 18,000 letters, 1,450 entries and 195 ids hold. The step belongs to what each section is
     built from (`given` of `_section`). It is kept, and looked for again only when something else in `given` changes, or each drawing would build every section several times.
   - **Its tests:** the three pages measured in section 8, each at its step; the worst with the fullest overlay and panel through `Drawing.of`; an item shortened by a second one, then alone again, is drawn as before.
     `revise/size.py` and `revise/whole.py` of the scratch folder have these pages, and `page/parts.py` made the picture `page.png`: not to be copied. Ids are short: the item's ID and the group's numbers, not its name.
   - **The lines of closed rows:** `OPENING` becomes `Opening…`. `Page` keeps the ids that were clicked, so that a row let go of, still open in the browser, says how to open it again.
   - **Tests to change here:** `test_the_page_has_every_kind_of_row` (`tests/test_market_row_values.py`); `test_the_usual_price_of_equipment_is_about`, `test_equipment_says_that_its_prices_mix_…`, or what the items
     before made of them; those that name `OPENING`. `tests/data/market-page.json`: compare, then write it again.
   - **What a click costs:** `m8.py` of the scratch folder times it on a copy: 9 ms today, 28 at most. Write the new figure in the round; above 50 ms keep what was read of an item until the next write.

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
