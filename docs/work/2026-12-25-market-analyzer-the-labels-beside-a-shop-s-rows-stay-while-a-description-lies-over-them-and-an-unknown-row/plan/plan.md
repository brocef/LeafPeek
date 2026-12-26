# Plan: the labels beside a shop's rows stay over a description, and an unknown row gets a "?"

1. **Tests first:** `tests/test_market_labels_stay.py`, one or more for each criterion. See them fail on the old code.
2. **The labels stay** (criteria 1, 3 and 9): in `leafpeek/plugins/market_analyzer/main.py` `_beside_row` keeps off the lines of the cost to make alone. `_boxes` and `_no_maker` go, and `_all_covered` goes by the description's name.
3. **The sign** (criteria 2 and 4 to 9): `_there` says which places surely hold a row, `_follow_not_known` since when each is unknown, and `_beside_rows` draws the `?`.
4. **Tests of the old rule** are removed or turned round, as the spec names them: `tests/test_market_checks.py`, `test_market_row_values.py`, `test_market_two_values.py`, `test_market_groups.py`, `test_market_scroll_overlay.py`, `test_market_unread_seller.py`, `test_market_deals.py`, `tests/data/market-drawings.json`.
5. **Stored pictures** go through the code before and after, for the spec's counts and for pictures to look at. The scripts and pictures are not kept in the repository, since the pictures show players' names.
6. **Rows that the page still knows** (round 2, criteria 10 to 16): tests first, then `by_bar` in `leafpeek/helpers/remembered.py` and `_from_page` in the plugin. All stored pictures again, before and after.
7. **The faults of review round 1** (round 3, criteria 17 to 21): tests first, then rule 7 of `leafpeek/helpers/remembered.py`, `unknown_differs` in `covered.py`, and `_there` and `_description_over_all` in the plugin. Made-up sequences and all stored pictures, before and after.
8. **The faults of review round 2** (round 4, criterion 18): tests first, then `_hovered` and `_hear` in `leafpeek/helpers/remembered.py`, and two tests in `tests/test_market_deals.py`. The stored pictures and the made-up shops again.

## Documentation Sync

- `docs/design.md` [Design-Decision]: the labels beside a shop's rows, and checks of equipment.
- `docs/bundled-plugins.md` [Bundled-Plugins]: the Market Analyzer's section.
- `docs/release-notes/upcoming/` [User-Visible]: one file for this item.
- `docs/capabilities/plugins/market-analyzer`: the description and its known gaps.
- `docs/plugins.md` [Public-Plugin-API]: `by_bar` (round 2), `moved_from`, `under_mouse` and `unknown_differs` (round 3).
- No other entry fires. The README's pictures show no open description.

## Verification

- All `tests/test_market*.py`, `check-rules leafpeek/` and `tcw validate`. The full run belongs to the merge.
- **Tests cannot show** how the labels feel over a description in play. That is for the owner to see in the game.
- **Not tried live:** that no picture of the game holds the overlay's labels.
