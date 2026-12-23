# Plan

Written on 23 December 2026, after the change was built and merged. It describes what was done (2f2f6939 and d36bf721), not what was planned before.

## Steps

1. **The window to lie beneath** (criteria 1 and 3). `leafpeek/platform/win/stacking.py`: hidden windows above the game are passed over.
   Tests: `tests/test_win_stacking.py`.
2. **"Are we in the right place already?"** (criterion 2). `leafpeek/platform/win/overlay.py`: this check passes over them too.
   Tests: `tests/test_win_overlay_logic.py`.
3. **The live tests.** `tests/platform_contract/test_win_overlay.py`: they pass over hidden windows, as the overlay does.

## Documentation Sync

- `docs/design.md` [Design-Decision]: the paragraph "Stacking".
- **Not written:** a release note. A player on Windows notices this change, so [User-Visible] fires.
- `docs/compatibility.md`: no line changes. It says that the overlay is supported, and says nothing of windows over the game.

## Verification

- On Windows: the full tests, and the live tests with the game closed.
- Criterion 4 needs the real game and a person: Chrome over the game, then away again.
