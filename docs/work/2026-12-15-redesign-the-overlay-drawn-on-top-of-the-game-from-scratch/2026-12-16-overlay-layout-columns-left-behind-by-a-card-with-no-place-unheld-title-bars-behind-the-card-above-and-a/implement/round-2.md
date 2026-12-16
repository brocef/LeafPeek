# Implement round 2

Fixes review round 1 (review/round-1.md), with the orchestrator's decisions. No behaviour changes.

## The code

- `_hold` in `leafpeek/host/overlay_layout.py`: the condition that moves a card at once is now `k > column`. The term
  `(column < current and not went_back)` is gone, since it never decided anything. With it went `_hold`'s two parameters
  that only it used (`went_back`, `current`), and the one call in `place`. The comment now says what the code does: a later
  column moves at once (the held column was tried first and the card did not fit, or it lies behind the card above); an
  earlier column is held, whether or not it lies behind the card above.

## The documents

- Design 12.8, decision log: the defect 1 sentence now says the next column's x stays the same where the dimmed card's
  place, when it has one, is in the column it is drawn dimmed in, and that a card whose place would be in another column
  can still change it, left to a separate item.
- The spec: change (1), "What changes on the owner's screen" and criterion 1 are narrowed the same way; change (2) notes
  that the move-at-once rule was removed in this round.

## Checks

- fuzz5 (scratchpad `nop/fuzz5.py`) seeds 0 to 299 with every example listed: output byte for byte the same before and
  after this round.
- The full suite in the worktree: 4122 passed, 112 skipped. `check-rules`: exit 0. `tcw validate`: 0 errors.
