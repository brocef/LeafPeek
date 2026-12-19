# Plan

Built on one branch, `card-memory`, with 2026-12-18-overlay-layout-a-card-with-n-more-open-... (one change to one file).

1. **Tests** (`tests/test_overlay_layout.py`), seen failing on origin/main 8d23b6d1:
   - missing for 3 s comes back at its height now (criterion 1);
   - folded for room, missing for 3 s, comes back open (criterion 2);
   - dragged then given back, and while dragged, drawn at its height then (criterion 3).
   Guards, passing before and after: missing for 0.1 s and 2.9 s keeps its height (criteria 1 and 4).
2. **Code** (`leafpeek/host/overlay_layout.py`):
   - `Held.forget_card`;
   - `Layout._last_placed` and `_dragged` (`_last_seen` since implement round 2), and `_forget_card` (width, heights, column,
     fold for room);
   - at the start of `place`, forget each card last placed 3 s ago or more, and each whose drag began or ended.
   Done when the layout's and the overlay's tests pass.
3. **The sweep**, shared with the other item: its generator D has cards missing for 0.1 to 6 s and dragged now and then
   (criterion 6). The numbers go in the round.

## Documentation Sync

- [Design-Decision] `docs/design.md` 12.8: a dated line for the 3 s rule.
- [User-Visible] `docs/release-notes/upcoming/<folder>.md`: cards coming back after a plugin was off.
- Not fired: README, plugins.md, displays.md (no interface changes), compatibility.md, recordings.md and the rest.

## Verification beyond the tests

The sweep, and qa in play as the QA plan says.
