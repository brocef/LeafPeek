# Plan: empty slots under a description

Written after the build, as the spec.

1. `leafpeek/builtin/player_shop.py`, `_empty_under`, with `tests/test_shop_empty_slots.py` (criteria 2 and 3).
2. `leafpeek/helpers/shop_slots.py`, `length` and `page_text`, with `tests/test_market_empty_places.py` (criteria 1 and 4).
3. `leafpeek/plugins/market_analyzer/hovers.py`, waiting hovers (criterion 4).
4. `leafpeek/plugins/debugger/main.py`, grey slots and the page, with `tests/test_debugger.py` and `tests/fixtures/hidden_drawings.json` (criterion 5).
5. The stored pictures of both computers before and after, and made-up shops (criteria 6 and 7).

## Documentation Sync

- `docs/design.md`, `docs/plugins.md` (`ShopSlots`), `docs/compatibility.md` (when the browser's rows were counted), `docs/capabilities/reading/player-shops`, and a release note.
- No other entry fires.

## Verification

The owner sees in play that one hover is enough in a shop with fewer than six rows on the page.
