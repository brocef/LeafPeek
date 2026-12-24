# Plan

1. **`tests/test_market_misread_sale.py`** (new): a test for each row of the spec's table and for criteria 1 to 3. Done when those for the misreading fail on the code as it is.
2. **`leafpeek/plugins/market_analyzer/checks.py`**: `misread`, and `_take_back` goes by it.
3. **`leafpeek/plugins/market_analyzer/visits.py`**: `Visit.look` holds back a picture with a sold row until that place is read again; `Visit.settle` ends the waiting when the shop goes out of
   sight. Done when step 1's tests pass, and each rule broken by itself makes one of them fail.

## Documentation Sync

- `docs/design.md`, 12.5: the rule, for listings and checks, and the count.
- `docs/release-notes/upcoming/2026-12-23-market-analyzer-one-picture-that-misreads-a-row-as-sold-records-no-sale.md`: one note under `## Fixed`.
- No other entry fires: no command, setting, message, interface or limit of a reader changes.

## Verification

- The tests of the Market Analyzer and of the shops, `check-rules leafpeek/`, `tcw validate`.
- The count is made with scripts outside the repository, since the pictures and records hold other players' names.
