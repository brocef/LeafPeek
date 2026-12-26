# Plan: a price is read when only its end, "esos", is covered

1. **Tests first:** criterion 4 in `tests/test_shop_covers.py` (exact) and `tests/test_player_shop_browser.py` (as a browser sends it). See them fail.
2. **The rule:** `_covered_price` in `leafpeek/builtin/player_shop.py`, asked by `_complete`. The docstring says it.
3. **Proof:** all stored pictures before and after (criteria 1 and 2), made-up prices (criterion 3) and the time (criterion 5), with scripts that are not kept. The numbers go into the implement round.
4. **Documents:** `docs/design.md` (6.5), `docs/compatibility.md` and `docs/for-developers.md` (rows read), the capability `reading/player-shops`, a release note.

5. **After the review of the code:** `price_end_covered` in the reader, counted by `_under_dialog` in the Market Analyzer, with made-up dialogs over rows that read. Main, round 1 and round 2 are compared over all stored pictures (criterion 6). `docs/plugins.md` says the new list.

`slots.py` is not touched: counts beside a cover are another item's.

## Verification

- Near tests, `check-rules`, `tcw validate`. The full run on both computers belongs to the branch that this one joins.
- **Tests cannot show** whether covers in play look like the stored ones. For QA: open a shop, hold the mouse over the word "mesos" of some rows, and compare the page with the shop.
