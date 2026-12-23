# Plan: two market values, "sold" and "listed"

"Criterion N" and "section N" are the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. Work in the worktree `two-values`, after the code of the sold rows' item and of the hover item's
part 1 is merged into it. If the hover item's part 2 is there too, step 4 keeps its notes. Names of players in tests are made up. Tests pass after each step: step 5's changes are made in the step
that calls for them.

1. **The two values.** `MA/prices.py`, and `tests/test_market_two_values.py`, new, whose tests are seen failing first.
   - Tests: criteria 1 and 2; 3 shops at the edge of the look-back; the count of sold rows (section 2: two visits, alike rows, a noticed sale with and without its sold row).
   - `sold(store, name, now, leave_out=None, days=7)` and `listed(…)` with the same arguments. Both read `Store.listings` and `Store.sales`, so `MA/store.py` does not change.
   - `sales_seen(listings, sales)`: each shop, price and bundle once, with the time first seen and the number of rows. For the page.
   - `against(sold, listed)`: `return sold or listed`, with a comment that the owner's answer changes this line alone.
   - `Usual` is renamed `MarketValue`, here and in `MA/main.py`, `MA/verdict.py`, `leafpeek/tools/price.py` and the tests. `usual` stays until step 4.

2. **The verdict and the command** ask for `listed`: `MA/main.py` (`_verdict`), `leafpeek/tools/price.py:170`.
   - Tests first (criterion 9), in `tests/test_market_scroll_overlay.py` and `tests/test_price_command.py`: 10 noticed sales of a scroll at another price change nothing. This fails today.
     Sold rows alone leave its price missing: this passes today, so see it fail once with `against` in place of `listed`.

3. **On the game.** `MA/prices.py` (`value_words`) and `MA/main.py`.
   - Tests first, in the new file: criteria 3 to 7 and 11, by the helpers of `tests/test_market_row_values.py`. Criterion 5 replaces `against` with `monkeypatch`. The "To sell" dialog and an open
     description in the own shop first assert that both lines are there, then that they go or give way.
   - `value_words` gets the values with their words, whether the shop is the own one and whether the row is sold. It gives the words of the upper and of the lower line, the fullest first.
   - `Analyzer.usual` becomes `sold` and `listed`, each kept in `_caches` as now. `_market` becomes `_values`, which gives both, or none for equipment and names of different items.
   - `_beside_row` takes `lower`. With it: two lines up to 1.32, else one line by section 5's order. Without it nothing in it changes: marks, sold colours and the own price stay as they are.
   - `_page_shop` still gives the page `market` (from `against`) and now `sold` and `listed` too, so the page's tests pass before step 4.

4. **The web page.** `MA/page.py`, and `item` in `MA/prices.py`.
   - Tests first, in `tests/test_market_page.py`: criterion 8, each line of section 6's table.
   - `item` gives `sold`, `listed`, both `how`s and the two counts of rows; `vs_usual` becomes `vs_market`, and `against` says which value it used. The history takes `sales_seen`.
   - `prices.usual`, `ENOUGH_SALES` and the search for a shorter time go. `git grep -n "prices.usual\|ENOUGH_SALES\|Usual price\|Against usual" -- leafpeek tests` must find nothing.

5. **Tests that change, and why.** In the trial copy 56 of 535 cases failed, all for these reasons; look at each before changing it.
   - **The words and the two lines:** `tests/test_market_row_values.py`, most cases that say `market 1,190` or draw the own shop. Those that fail in the trial for a sold row alone belong to the item before.
   - **The rule for 10 sales, which goes:** in `tests/test_market_analyzer.py` `test_the_usual_price_comes_from_sales_…`; in `tests/test_market_deals.py` `test_sales_over_twenty_days_…`,
     `test_the_windows_tried_end_…`, `test_the_shop_s_own_sales_…` and `test_the_page_s_numbers_are_as_before`. Each is replaced by its like for sold values, not only deleted.
   - **Names only:** `prices.usual` becomes `prices.listed` where a test means asking prices; `figures` in `tests/test_market_page.py`; the tables' titles in `tests/test_market_analyzer.py:139`.
   - **Kept drawings:** `tests/data/market-drawings.json` and `tests/data/market-page.json`. Compare old and new first: only labels with a market value may differ in the first, and the panels' counts must not.
     Then write them again with `PYTHONPATH=<worktree>:<worktree>/tests /Users/brian/Projects/LeafPeek/.venv/bin/python <worktree>/tests/test_market_deals.py`, and the same for `test_market_page.py`.

6. **The settings' words.** `MA/plugin.yaml`: the descriptions of `show_deals`, `show_values`, `good_deal_percent`, `bad_deal_percent` and `lookback_days`. No name, default or limit.
   Criterion 10's test, in the new file, reads a file with other values than the defaults, and an older database made as `tests/test_market_analyzer.py:523` makes it. It passes without this change;
   see it fail once with a setting renamed.

7. **Documentation Sync,** in the same change:
   - **[Design-Decision]** `docs/design.md`: a paragraph "Two market values" (decided 2026-12-22) with sections 1 to 5 in short; the paragraphs on each row's values, sold rows, the own shop and the verdict.
   - **[Public-API]** `README.md`, "Market Analyzer". `docs/plugins.md`, the Market Analyzer's row of the table.
   - **[User-Visible]** `docs/release-notes/upcoming/2026-12-22-market-analyzer-two-market-values-sold-and-listed-in-place-of-one.md`: `## New`; `## Changed` for the words, the percent, the page's columns and
     that equipment no longer has a "~" price there.
   - **Records:** `docs/capabilities/plugins/market-analyzer` (description and Gaps) and the new term `docs/taxonomy/market-value`, a Vocabulary term. `cost-to-make` says "listed prices".
   - The descriptions at the top of `MA/main.py`, `MA/prices.py` and `MA/page.py`.
   - Not fired: commands (the output stays), `docs/compatibility.md` (no limit changes), displays, game data, recordings, and `look.json`.

## Checks and verification

- **Tests:** `tests/test_market_*.py`, `tests/test_price_command.py`, `tests/test_look.py`, `tests/test_web_panel.py`; `npm test`, as `market-page.json` is read there too; `check-rules leafpeek/`;
  `tcw validate`. The orchestrator runs the full suite, and the Windows session runs it there before the merge.
- **The look-back, on the owner's PC,** by the Windows session after step 1, on a copy of its database. The records on this Mac are too short to tell 7 days from 30. Numbers only, no names:

  ```python
  import sys; from leafpeek.plugins.market_analyzer import prices; from leafpeek.plugins.market_analyzer.store import Store
  s = Store.read_only(sys.argv[1]); now = s.last_seen(); names = [i["name"] for i in s.items(0) if i["category"] != "Equip"]
  for d in (7, 14, 30): print(d, len(names), *(sum(f(s, n, now, days=d) is not None for n in names) for f in (prices.sold, prices.listed)))
  ```

  If 14 days give half as many sold values again as 7, or more, the owner is told; a player can set 14 at once, and no code waits for it.
- **The picture:** draw the made-up shop with the finished code, in memory, at text sizes 0.6, 1 and 1.5, and compare it with the one the spec was judged by. Not committed. The Windows session does
  the same with Windows' own text.
- **In the game,** the owner, by the QA plan.
