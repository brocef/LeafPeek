# Plan

1. **`tests/test_player_shop_browser.py`**: criteria 1 and 2, with the seller's box drawn with its white edge. Done when every strip case fails with the old limits and the plain
   names read.
2. **`leafpeek/builtin/player_shop.py`**: limits of their own for the seller's blue, used in `_restored_lines`. Done when step 1's tests pass and every one of the 495 real pictures
   reads as before (compared in a script, no name printed).
3. **Records**, in the same change: the comment above `SELLER`, and the Gaps in `docs/capabilities/reading/player-shops/tcw-capability.yaml` and
   `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml`. Done when `tcw validate` has no errors.

## Documentation Sync

- `docs/design.md`: the player shop in section 6, and a dated line in the review history [Design-Decision].
- `docs/compatibility.md`: the rows for player shops and the Market Analyzer's record, with the figures measured again [Compatibility].
- `docs/release-notes/upcoming/<item folder>.md`: a note under `## Fixed` [User-Visible].
- No other entry fires: no command, setting, message or interface changes.

## Verification

- The player shop's and the Market Analyzer's test files with `-n 2`, `check-rules leafpeek/`, and `tcw validate`.
- The room under each limit, the random strips, and the titles and rows are measured by scripts outside the repository; the spec holds the figures.
