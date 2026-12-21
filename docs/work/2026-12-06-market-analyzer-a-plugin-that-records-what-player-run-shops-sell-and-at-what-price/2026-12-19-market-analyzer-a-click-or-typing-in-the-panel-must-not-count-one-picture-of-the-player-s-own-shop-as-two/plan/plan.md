# Plan

1. **`tests/test_market_analyzer.py`**: tests that give `main`'s own plugin the host's messages through `Plugin.receive`, one for each of the
   spec's criteria 1 to 6. Done when those for criteria 1, 2 and 5 fail on the code as it is, and those for 3, 4 and 6 pass.
2. **`leafpeek/plugins/market_analyzer/main.py`**: `Analyzer` remembers the `read_at` of the shop last taken in, and `step` does not hand the same
   one on again. Done when every test of step 1 passes, and the tests for criteria 3 and 4 fail when the fix is made too wide.

## Documentation Sync

- `docs/release-notes/upcoming/<item folder>.md`: one note under `## Fixed`.
- No other entry fires: no interface, command, setting, message or design decision changes.

## Verification

- `tests/test_market_analyzer.py`, `tests/test_market_deals.py`, `tests/test_market_scroll_overlay.py` and `tests/test_plugins.py` pass.
- `check-rules leafpeek/` exits 0 and `tcw validate` has no errors.
- No recorded visit is known to show the fault, so it is shown with made-up shops only.
