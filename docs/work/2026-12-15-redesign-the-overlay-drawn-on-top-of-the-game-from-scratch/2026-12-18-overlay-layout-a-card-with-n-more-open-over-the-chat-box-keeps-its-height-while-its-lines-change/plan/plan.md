# Plan

Built on one branch, `card-memory`, with 2026-12-18-overlay-layout-a-card-that-was-hidden-or-dragged-... (one change to one file).

1. **Tests** (`tests/test_overlay_layout.py`), seen failing on origin/main 8d23b6d1:
   - an open card over the chat box whose lines go 24 and 14 by turns keeps 530, and the card after it its place (criterion 1);
   - it shrinks 3 s later (criterion 2);
   - a guard that a card without "N more" open is still cut back at the column's end (criterion 3).
2. **Code** (`leafpeek/host/overlay_layout.py`, `Layout.place`): the cut at the column's end is skipped for `box.more_open`
   instead of `opened`. Done when the layout's and the overlay's tests pass.
3. **The sweep**, before and after, shared with the other item (criterion 5); its numbers in the round.

## Documentation Sync

- [Design-Decision] `docs/design.md` 12.8: a dated line for this rule.
- [User-Visible] `docs/release-notes/upcoming/<folder>.md`: steadier cards over the chat box.
- Not fired: README, plugins.md, displays.md (no interface changes), compatibility.md, recordings.md and the rest.

## Verification beyond the tests

The sweep, and qa in play as the QA plan says.
