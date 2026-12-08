# Plan

1. Measure first (done for the spec): the seller's box, its blue per row, the title's box, where the ink sits, and every
   reading today on all frames with the window, saved in the scratchpad as hashes (no names). No crops kept.
2. `leafpeek/builtin/player_shop.py`: `TITLE` (10, 17, 493), `SELLER` (137, 13, 85), new `SELLER_BLUE`; `_only` helper
   with `_line` calling it; the title read by `_line`, the seller by `_only(..., centred=True)`; the module docstring.
   Done when the scratchpad script finds every reading the same as before (spec criterion 1) and the old tests pass.
3. `tests/test_player_shop.py`: tests for spec criteria 2-6, comparing with the uncovered reading only. Done when they
   pass, and the block, strip and end cases fail against the old module (criterion 7).
4. `reading/player-shops`: the description (`docs/capabilities/reading/player-shops/description.md`) and Gaps via
   `tcw capabilities set`.
5. (Implement round 2, review round 1 finding A.) `TITLE_END = 8`: the title is unread with ink in its line's last 8
   columns, as its white box goes on past the line. A test cuts real titles off inside each word space and expects None
   (spec criterion 9). Done when it passes, fails with the old 2-column end, and every reading is still the same as HEAD's.

## Documentation Sync

`CLAUDE.md` has no Documentation Sync entries. `docs/design.md` does not describe the player shop reader's areas, so it is
unchanged. The capability record is step 4.

## Verification

- `.venv/bin/pytest -q tests/test_player_shop.py`, then the full suite once, `.venv/bin/leafpeek check-rules leafpeek/`,
  `tcw validate`.
- Not checkable by tests: other display setups (the blue's exact shades); QA covers the live game.
