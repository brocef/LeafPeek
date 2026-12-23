# Plan: a price of equipment counts only within its price group

"Criterion N" and "section N" are the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. The reader part (`implement/round-1.md`) is built. Work in the worktree `equipment-prices`, after the
code it needs is merged into it. Names of players in tests are made up. Tests pass after each step. **Two parts, each reviewed and merged by itself.**

## Part 1: groups, sold pieces, the game (after the hover item's part 1 and the two values)

1. **The groups.** `MA/groups.py`, new, which knows nothing of shops or the database, and `tests/test_market_groups.py`, new, seen failing first (criteria 1, 2, 4 and 9; the name's forms).
   - `PRIMARY`: Type to a tuple of stat names, one line for each of `equipment.TYPE_KINDS`, so that Gloves and Shoes can each gain a word. `ITEMS`, by name, empty.
   - `record(name, check)`: the one piece of `equipment.of` that fits the check's gender, Type and numbers (`verdict.misfit`); None when pieces that differ in build are left.
   - `Group`, frozen: name, kind, the totals in the list's order, enhancements left. `group_of(name, check)`, `average(record)` (None without a number of enhancements), `short(group)`, `full(group)`.
   - Tests on the tables: every kind in `equipment.json` has a line, and every word on the list is one of `equipment.stat_names()`. See each fail once, with a kind removed and a word misspelt.

2. **A sold piece's check** (section 4). `MA/checks.py`, `MA/store.py`, `MA/main.py`; tests in `tests/test_market_checks.py` (criteria 7 and 8).
   - The tie asks `pair` with every place as for sale. The key of a check gains `sold`. `1 of 2 checked` counts sold rows and rows for sale apart.
   - `Checks.see`: where the visit has shown one row of the key in all and it turns sold, its check moves to the sold key; otherwise it ends, as before. A sold key's check ends only when a newer replaces it.
   - `Store`: the column `sold` in `SCHEMA` and in `ADDED`, `integer not null default 0`. If the hover item is not yet built when this is read, put the column there and drop this line.
   - The mark beside a sold row: `SOLD_TEXT` on `SOLD_BACKING`.
   - The verdict's own pairing does not change: it still refuses a sold row. A test hovers one and finds no verdict.

3. **A group's prices.** `MA/store.py`, `MA/prices.py`; tests in `tests/test_market_groups.py` (criteria 3, 5 and 14).
   - `Store.checked(name, since)`: rows in the form of `Store.listings`, one for each check, with its stats and enhancements left. It leaves out every check whose seller, key and time read have an end in any visit.
     An older database opened for reading only, without the table, gives none.
   - `prices.group_values(rows, group, leave_out)`: `sold_from` and `listed_from` over the group's rows. `prices.few(rows, group, leave_out)`: each shop's one price, sold and listed, where there is no value.
   - The row's own group comes from the open visit's checks, so its label changes at once. The prices it is compared with come from the database, where the judged shop is left out anyway.

4. **On the game.** `MA/main.py`, `value_words` in `MA/prices.py`; tests in `tests/test_market_groups.py` (criteria 6, 9 and 10).
   - `Analyzer._values`: by name when `not checks.needs_hover(row.name)`, which now takes in cosmetic pieces; else by the group of the row's check. Kept in `_caches`, by group.
   - `_beside_row` gets the group's short name in the mark's place, the words of the few prices, and the second line. Order of giving way as section 6 says.
   - The trial in the scratch folder (`proto`, `patch.py`) draws all cases. It is a picture's code, not to be copied: it does not handle the own price of cosmetic pieces or an open description in both lines.

5. **"Shop open now"** on the page: `_page_shop` and `shop_section` in `MA/page.py` (first line of section 8's table). Tests in `tests/test_market_page.py`.

6. **Tests that change, and why.** Look at each before changing it.
   - Equipment now has values where checked, and cosmetic pieces always: in `tests/test_market_row_values.py` `test_equipment_shows_its_recorded_value_and_no_percent`, `test_the_page_has_every_kind_of_row`,
     `test_the_own_shop_s_rows_with_no_market_value_and_a_bundle`; in `tests/test_market_deals.py` `test_rows_with_nothing_to_show_get_no_label_…`; in `tests/test_market_analyzer.py`
     `test_rows_with_a_market_price_get_a_label_…`. Only those whose item is cosmetic, or whose row is sold, should fail.
   - Sold rows get a mark: the hover item's criterion 2 in `tests/test_market_checks.py`, and equipment's sold rows in the sold rows' tests.
   - `tests/data/market-drawings.json`: compare old and new first; only equipment's labels may differ. Then write it again as the two values' plan says.

## Part 2: the page, the verdict, later visits (after the hover item's part 2)

7. **A sold row in a later visit** (criterion 13): `checks.same_shop`'s caller in `MA/main.py` also asks for the key as for sale, and moves the check to the sold key. Test in `tests/test_market_checks.py`.
8. **The verdict and the command** (criterion 11). `Analyzer.low` and `leafpeek/tools/price.py:171` ask a new `prices.clean(store, name, record, …)`: the clean, average group's listed value, else `low` without the
   rows known to be uneven, marked `about`. `verdict.lines`, `sentence` and the command say which. Tests first in `tests/test_market_scroll_overlay.py`, `tests/test_price_command.py` and
   `tests/test_scroll_verdict.py`. The ones there that expect `(clean 12k)` from unchecked rows then say `(clean about 12k)`.
9. **The page** (criterion 12): `item` in `MA/prices.py` gives the groups; `MA/page.py` draws "Prices by stats", the figures, the groups in the lists and the line below the chart. Tests in `tests/test_market_page.py`,
   where `test_the_usual_price_of_equipment_is_about` and `test_equipment_says_that_its_prices_mix_…` change. `tests/data/market-page.json` is written again after a comparison.

## Documentation Sync, with each part what it changes

- **[Design-Decision]** `docs/design.md`: a paragraph "Price groups of equipment" (decided 2026-12-22) with sections 1 to 6; "sold rows have no mark" and "a sold piece can no longer be checked" are corrected there. In
  part 2 the verdict's paragraph. A dated line of the review.
- **[Public-API]** `README.md`, "Market Analyzer". `docs/plugins.md`, its row of the table. **[Public-CLI-API]** `README.md`, "Commands": `leafpeek price`, in part 2.
- **[Compatibility]** `docs/compatibility.md`: equipment's values on Windows (a bow never gets one, for want of the "%") and from a browser (the page only).
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-…md` exists for the reader part: add `## New`. The settings' descriptions in `MA/plugin.yaml`
  (`show_checks`, `show_values`) say what they now cover.
- **Records:** the capabilities `plugins/market-analyzer` and `tools/price`; the terms `price-group` (new), `equipment-check` and `market-value`.
- Not fired: the Python interface, examples, displays, game data, item pictures, recordings, contributing, agent rules, `look.json`.

## Verification

- **Tests:** `tests/test_market_*.py`, `tests/test_scroll_*.py`, `tests/test_price_command.py`, `tests/test_look.py`, `tests/test_web_panel.py`; `npm test`; `check-rules leafpeek/`; `tcw validate`. Each new rule is
  broken once and a test seen failing. The orchestrator runs the full suite, and the Windows session runs it there before the merge.
- **The picture:** draw the made-up shops with the finished code, in memory, at text sizes 0.6, 1, 1.32 and 1.5, and compare it with the one the spec was judged by. Not committed.
- **How many groups the owner's PC could fill,** by the Windows session on a copy of its database, before part 1 if it can. Numbers only. For 0.42 see the spec, section 5:

  ```python
  import sys; from leafpeek.tables import equipment; from leafpeek.plugins.market_analyzer.store import Store
  s = Store.read_only(sys.argv[1]); since = s.last_seen() - 7 * 86400; q = 0.58
  for sold in (False, True):
      shops = [len({r["seller"] for r in s.listings(i["name"], since) if r["sold"] == sold}) for i in s.items(0) if any(e.slots != 0 for e in equipment.of(i["name"]))]
      print(sold, sum(n > 0 for n in shops), sum(n > 2 for n in shops), sum(1 - q**n - n * .42 * q**(n-1) - n * (n-1) / 2 * .42**2 * q**(n-2) for n in shops if n > 2))
  ```
- **In the game,** the owner, by the QA plan. Whether the own shop opens a description over a sold row is the first thing to learn.
