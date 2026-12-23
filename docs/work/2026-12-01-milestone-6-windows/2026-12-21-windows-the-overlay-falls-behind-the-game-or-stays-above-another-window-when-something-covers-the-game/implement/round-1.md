# Implement round 1

The fix made on 2026-12-21 in the `home-overlay` worktree, now on a branch of its own from main, `overlay-stacking`. The code is unchanged.

- Files: `stacking.py`, `overlay.py`, their tests `test_win_stacking.py` and `test_win_overlay_logic.py`, and the paragraph "Stacking" in `docs/design.md`.
- Tests on Windows, 2026-12-22: the overlay's tests that show no window, 371 passed, 1 skipped; `check-rules leafpeek/` 0; `tcw validate` clean.
- With the real game on 2026-12-21, by `leafpeek overlay --app`: the order was Chrome, overlay, game.

**Still to do, with the game closed:** the full tests, and the live tests in `tests/platform_contract/test_win_overlay.py`, which show windows.
**Still to do, in play:** the overlay's return to the top once the cover is gone, and Chrome's sharing bar.
