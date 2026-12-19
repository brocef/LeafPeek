# Plan

1. **`tests/test_market_scroll_overlay.py`**: tests through `Plugin.receive`, with `Messages` of `tests/test_market_analyzer.py`, one or more for each
   criterion of the spec. The existing helpers that drew one picture twice (`_drawn`, and the player's own shop in `test_no_verdict_is_drawn`)
   show two pictures instead. Done when the tests for criteria 1 to 4 fail on the code as it is.
2. **`leafpeek/plugins/market_analyzer/main.py`**: `_hover` keeps the pairing and the two `read_at` times of the first picture that made it, and
   `_verdict` asks that both differ. Done when every test passes, and each test of criteria 2 to 5 fails against a wrong fix.

## Documentation Sync

- `docs/release-notes/upcoming/<item folder>.md`: one note under `## Fixed`.
- No other entry fires: no interface, command, setting, message or design decision changes.

## Verification

- The Market Analyzer's test files pass, `check-rules leafpeek/` exits 0 and `tcw validate` has no errors.
- The late description is shown with made-up shops only. The real game is left for qa.
