# Plan

1. **`resources/made_up_shops.py`** of this item: the made-up shops, and the count by cause, before anything is changed.
2. **`tests/test_market_alike_pieces.py`** (new): a test for each cause, played through `ShopSlots` and `Checks`. Done when they fail on the code as it is.
3. **`leafpeek/plugins/market_analyzer/checks.py`**: the rules, one cause at a time, each measured. Done when step 2's tests pass and each rule broken by itself makes one fail.
4. **The same shops once more,** and 6,000 fresh ones.
5. **Round 3:** `checks.py` begun again from `main`, with the rules as a layer that only says which checks count, and `tests/test_market_doubt_keeps_sales.py` (new), which compares what is stored with and without them.

## Documentation Sync

- `docs/design.md`, 12.5, "How long a check holds": the rules, the known limits and the numbers.
- `docs/release-notes/upcoming/2026-12-23-market-analyzer-in-a-shop-of-alike-pieces-that-changes-while-it-is-open-a-hover-s-stats-can-end-up-on.md`: one note under `## Fixed`.
- No other entry fires.

## Verification

- The tests of the Market Analyzer and of the shops, `check-rules leafpeek/`, `tcw validate`.
