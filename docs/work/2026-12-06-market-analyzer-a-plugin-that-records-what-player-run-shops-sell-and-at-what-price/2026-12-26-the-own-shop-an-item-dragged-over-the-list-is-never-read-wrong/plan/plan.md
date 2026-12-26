# Plan

## Steps

1. **Failing tests for the reader.** New file `tests/test_player_shop_dragged.py`: a helper that lays an item picture at half strength and a closed hand over a drawn shop; then the sweeps of
   criteria 1 to 5, and the twelve cuts (criterion 6). Done when the tests for counts, edges, empty slots and cuts fail on the code as it is, and the one for names and prices, which passes, has been
   seen to fail with a price changed on purpose.
2. **The hand below a window.** `leafpeek/builtin/pointer.py`: `hand_dragging` takes how many columns left and right and how many rows below the window the hand is looked for, with the inventory's as they are now
   where nothing is given. Done when `tests/test_pointer_hand.py` passes unchanged.
3. **Counts.** `leafpeek/builtin/player_shop.py`: `_hand_over` asks for the dragged item's place too, from the picture round the window where it is known, and searches a wider part (`COUNTS`) of a browser's picture.
   Done when the tests for counts and edges pass.
4. **Empty slots.** `leafpeek/builtin/player_shop.py`: `_empty_under` gets the two rules of the spec. Done when the tests for empty slots, for no lost row and for the cuts pass, with `tests/test_shop_empty_slots.py`.
5. **The Market Analyzer.** New file `tests/test_market_dragged.py`: pictures of a shop read in order and shown to the plugin (criterion 7), and a check and labels that stay (criterion 8). Its sale test is run on the code from before step 3 and
   must fail there. Only when a test fails after step 4 is anything in `leafpeek/plugins/market_analyzer/` changed, and then `visits.py` or `checks.py`, not `hovers.py`.
6. **Time and sweep.** The measuring scripts are run again as before the change (criterion 9), and the wide sweep of the spec's table again, with other places. The numbers go into the implement round.
7. **Near tests.** The player shop, shop, inventory, pointer, learning and Market Analyzer tests, `tests/test_reader_in_browser.py` with `-rs`, `leafpeek check-rules leafpeek/`, `tcw validate`.

## Documentation Sync

- `docs/design.md`, [Design-Decision]: the player shop's part, on the hand and the dragged item, and "Empty slots", on the second rule.
- `docs/compatibility.md`, [Compatibility]: the row for player shops from a browser, on what a dragged item leaves unread.
- `docs/capabilities/reading/player-shops/tcw-capability.yaml` and `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml`: the gaps, as the spec says.
- `docs/release-notes/upcoming/2026-12-26-the-own-shop-an-item-dragged-over-the-list-is-never-read-wrong.md`, [User-Visible]: under "Fixed".
- No other entry fires: no command, setting, plugin interface, look or way of working changes.

## Verification

- The game itself drawing an item straight over a count of two digits is not in any picture we have. QA scenario 1 is the check.
- The tests on both computers' systems: the Windows run is the team lead's, before the merge.
