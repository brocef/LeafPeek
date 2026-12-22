# Windows: the overlay falls behind the game, or stays above another window, when something covers the game

**Seen on 2026-12-21** while the owner played on the Windows PC, borderless full screen at 2560x1440. With a window over the game (Chrome's small sharing bar, or Chrome itself), the overlay was once behind the game, and once stayed above Chrome. The owner: "I don't see the overlay", then "Found it, I just had to hide that little Chrome modal".

It was seen with `leafpeek overlay --app`. The cause is in the Windows platform layer, so `leafpeek run --overlay` should have it too.

## Cause, as the Windows session found it

The overlay is placed under the first window above the game. That window is a hidden one of the game's own, for typing text (IME). Windows refuses to place another program's window beneath it (`SetWindowPos`, error 5, access denied; measured with a hidden window of the session's own). The refusal is logged only at debug level, and the overlay stays where it was.

## A fix exists, not committed

It is in the `home-overlay` worktree on the Windows PC. **Do not build it again.**

- The reference is now the first **visible** window above the game, and `in_place` passes over hidden windows.
- Files: `stacking.py`, `overlay.py`, `test_win_stacking.py`, `test_win_overlay_logic.py`, and the Stacking paragraph in `docs/design.md`.
- 64 related tests and `check-rules` passed. With the real game the order became Chrome, overlay, game.

**Still to check:** the full suite; the 15 live tests in `test_win_overlay.py`; the overlay's return to the top once the cover is gone; Chrome's sharing bar with the fix.

**Also to decide:** whether a refusal should be logged where the player can see it.

## Before it is merged

It changes `leafpeek/platform/`, so the owner reviews it (design section 2). It belongs on a branch of its own from `main`, not in `home-overlay`, which waits for other work.
