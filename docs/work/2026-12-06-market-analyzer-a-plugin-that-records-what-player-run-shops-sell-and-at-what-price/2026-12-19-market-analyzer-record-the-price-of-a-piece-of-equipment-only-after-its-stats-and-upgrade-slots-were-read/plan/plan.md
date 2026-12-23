# Plan: a price of equipment counts only within its price group

"Criterion N" and "section N" are the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. The reader part (`implement/round-1.md`) is built. Work in the worktree `equipment-prices`, after the
code it needs is merged into it. Names of players in tests are made up. Tests pass after each step. **Two parts, each reviewed and merged by itself.** The order of
the items: the hover item's part 1, its page (part 2), the two values, then this.

## Part 1: groups, the game, the page

1. **The groups.** `MA/groups.py`, new, which knows nothing of shops or the database, and `tests/test_market_groups.py`, new, seen failing first (criteria 1, 2, 4 and 9; the name's forms).
   - `PRIMARY`: Type to a tuple of stat names, one line for each of `equipment.TYPE_KINDS`, so that Gloves and Shoes can each gain a word. `ITEMS`, by name, empty.
   - `record(name, check)`: the one piece of `equipment.of` that fits the check's gender, Type and numbers (`verdict.misfit`); None when pieces that differ in build are left.
   - `Group`, frozen, so that it can be a key: name, kind, the totals in the list's order, enhancements left. `group_of(name, check)`, `average(record)` (None without a number of enhancements), `short(group)`, `full(group)`, and
     `order(group)`: the clean, average one first, then the enhancements left, most first, then each total.
   - Tests on the tables: every kind in `equipment.json` has a line, and every word on the list is one of `equipment.stat_names()`. See each fail once, with a kind removed and a word misspelt.

2. **A sold piece** (section 4; criteria 7, 8 and 13). No product code: the tie, the column `sold`, the mark beside sold rows and "sold at its own place of the list" are the hover item's part 1. Tests in
   `tests/test_market_groups.py`, on prices alone: sold in place; sold elsewhere; with an alike row; sold between two visits. See each fail once with the hover item's rule for the place left out.
   Check first in the finished code that a sold row of a later visit gets no check from a row for sale, as its spec's section 4 says.

3. **A group's prices.** `MA/store.py`, `MA/prices.py`; tests in `tests/test_market_groups.py` (criteria 3, 5 and 7).
   - `Store.checked(name, since)`: rows in the form of `Store.listings`, one for each check, with its stats and enhancements left. It leaves out every check whose seller, key and time read have an end in any visit.
     An older database opened for reading only, without the table, gives none.
   - `prices.group_values(rows, group, leave_out)`: `sold_from` and `listed_from` over the group's rows. `prices.few(rows, group, leave_out)`: each shop's one price, sold and listed, where there is no value.
   - `prices.groups(rows, name)`: the item's groups in the last 7 days with their values, few prices and when last seen, from one reading of the store. For the page.
   - The row's own group comes from the open visit's checks, so its label changes at once. The prices it is compared with come from the database, where the judged shop is left out anyway.

4. **On the game.** `MA/main.py`, `value_words` in `MA/prices.py`; tests in `tests/test_market_groups.py` (criteria 6, 9 and 10).
   - `Analyzer._values`: by name when `not checks.needs_hover(row.name)`, which now takes in cosmetic pieces; else by the group of the row's check. Kept in `_caches`, by group.
   - `_beside_row` gets the group's short name in the mark's place, the words of the few prices, and the second line. Order of giving way as section 6 says.
   - The trial in the scratch folder (`proto`, `patch.py`) draws all cases. It is a picture's code, not to be copied: it does not handle the own price of cosmetic pieces or an open description in both lines.

5. **The page** (section 8; criterion 12). `item` in `MA/prices.py` takes a group; `MA/page.py`. Tests first, in `tests/test_market_page.py`.
   - **What is set:** `Page.chosen`, the item's name to a `Group`; without an entry it is the clean, average one, or the piece seen last where there is none. `set_to(name, group)` counts in `_done`, as `choose` does,
     so the page is drawn anew. `unfold` of a row of that name and `search` take the entry out.
   - **"Prices by stats"** and **"Or change one number":** two `Table`s whose cells hold `Cell(button=Button(…, id=…))`. An id names the place it is open in (one item can be open in three, and no two ids may be alike) and the
     group it sets, so that a click on a page not yet drawn anew sets what its button said. Both tables and the line below the figures are always there, so that no part changes its place.
   - **The list:** `_figures` asks for the clean, average group where `checks.needs_hover(name)`, by the rows it reads anyway. The search uses the same rows.
   - **The rest:** the chart, "Listed now", "Sold in the last 7 days" (both the hover item's, with its column "Stats") by group; "Not checked"; "Shop open now" (`_page_shop`, `shop_section`); "Newest listings".
     The hover item's sentence about mixed prices goes, with its test.
   - **The limits** (200 ids, 1,500 entries, 20,000 letters): `Page.parts` counts with `check_panel` and `Count`, and shortens the items opened earlier as section 8 says. Test: a shop of 24 rows, full lists, three
     items open with 20 groups and 9 numbers each, the longest names and stats. `m9.py` of the scratch folder has such a page; its ids are kept short (the item's ID and the group's numbers, not its name).
   - **What a click costs:** `m8.py` of the scratch folder times it on a copy: 9 ms today, 28 at most. Write the new figure in the round; above 50 ms keep what was read of an item until the next write.
   - The trial `page/parts.py` there makes the picture `page.png` the spec was judged by, from the page's real parts. It is a picture's code, not to be copied.

6. **Tests that change, and why.** Look at each before changing it.
   - Equipment now has values where checked, and cosmetic pieces always: in `tests/test_market_row_values.py` `test_equipment_shows_its_recorded_value_and_no_percent`, `test_the_page_has_every_kind_of_row`,
     `test_the_own_shop_s_rows_with_no_market_value_and_a_bundle`; in `tests/test_market_deals.py` `test_rows_with_nothing_to_show_get_no_label_…`; in `tests/test_market_analyzer.py`
     `test_rows_with_a_market_price_get_a_label_…`. Only those whose item is cosmetic should fail.
   - The page's tests of equipment, `test_the_usual_price_of_equipment_is_about` and `test_equipment_says_that_its_prices_mix_…` or what the items before made of them. `tests/data/market-page.json`: compare, then write it again.
   - `tests/data/market-drawings.json`: compare old and new first; only equipment's labels may differ. Then write it again as the two values' plan says.

## Part 2: the verdict and the command

7. **The verdict and the command** (criterion 11). `Analyzer.low` and `leafpeek/tools/price.py:171` ask a new `prices.clean(store, name, record, …)`: the clean, average group's listed value, else `low` without the
   rows known to be uneven, marked `about`. `verdict.lines`, `sentence` and the command say which. Tests first in `tests/test_market_scroll_overlay.py`, `tests/test_price_command.py` and
   `tests/test_scroll_verdict.py`. The ones there that expect `(clean 12k)` from unchecked rows then say `(clean about 12k)`.

## Documentation Sync, with each part what it changes

- **[Design-Decision]** `docs/design.md`: a paragraph "Price groups of equipment" (decided 2026-12-22) with sections 1 to 6, and section 8's page. In
  part 2 the verdict's paragraph. A dated line of the review.
- **[Public-API]** `README.md`, "Market Analyzer". `docs/plugins.md`, its row of the table. **[Public-CLI-API]** `README.md`, "Commands": `leafpeek price`, in part 2.
- **[Compatibility]** `docs/compatibility.md`: equipment's values on Windows (a bow never gets one, for want of the "%") and from a browser (the page only).
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-…md` exists for the reader part: add `## New`. The settings' descriptions in `MA/plugin.yaml`
  (`show_checks`, `show_values`) say what they now cover.
- **Records:** the capabilities `plugins/market-analyzer` and `tools/price`; the terms `price-group` (new) and `market-value`. The item's title, if the orchestrator takes the one the spec proposes.
- Not fired: the Python interface, examples, displays, game data, item pictures, recordings, contributing, agent rules, `look.json`.

## Verification

- **Tests:** `tests/test_market_*.py`, `tests/test_scroll_*.py`, `tests/test_price_command.py`, `tests/test_look.py`, `tests/test_web_panel.py`; `npm test`; `check-rules leafpeek/`; `tcw validate`. Each new rule is
  broken once and a test seen failing. The orchestrator runs the full suite, and the Windows session runs it there before the merge.
- **The picture:** draw the made-up shops with the finished code, in memory, at text sizes 0.6, 1, 1.32 and 1.5, and compare it with the one the spec was judged by. Not committed. The same for the page and `page.png`.
- **How many groups the owner's PC could fill,** by the Windows session on a copy of its database, before part 1 if it can. Numbers only. For 0.42 see the spec, section 5:

  ```python
  import sys; from leafpeek.tables import equipment; from leafpeek.plugins.market_analyzer.store import Store
  s = Store.read_only(sys.argv[1]); since = s.last_seen() - 7 * 86400; q = 0.58
  for sold in (False, True):
      shops = [len({r["seller"] for r in s.listings(i["name"], since) if r["sold"] == sold}) for i in s.items(0) if any(e.slots != 0 for e in equipment.of(i["name"]))]
      print(sold, sum(n > 0 for n in shops), sum(n > 2 for n in shops), sum(1 - q**n - n * .42 * q**(n-1) - n * (n-1) / 2 * .42**2 * q**(n-2) for n in shops if n > 2))
  ```
- **In the game,** the owner, by the QA plan. Whether the own shop opens a description over a sold row is the first thing to learn.
