# Plan

Written on 23 December 2026, after the change was built and merged. It describes what was done, not what was planned before. `MA` stands for `leafpeek/plugins/market_analyzer`.

## Steps

1. **The hovered row's labels** (criteria 1 and 2; 41f54125). `MA/main.py`: `_no_maker`, `_boxes`, and the shorter `HINTS`. Tests: `tests/test_market_checks.py`.
2. **The cost to make at the right** (criteria 3 and 4; 51706609, 1d4769ad). `MA/main.py`: `_verdict`. Tests: `tests/test_market_scroll_overlay.py`, and the kept drawings in `tests/data/market-drawings.json`.

## Documentation Sync

- `docs/design.md`: both changes.
- The release note of the hover mark (`docs/release-notes/upcoming/2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover.md`) has a line on the cost to make (16ba3d4c). There is no line on the labels.
- **Still to do:** the capability `plugins/market-analyzer` says "see below a hovered scrolled piece of equipment's description".

## Verification

- The tests above, and the full tests.
- In the game, by the owner: whether the labels stay, and whether the lines at the right are in the way.
