---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (adversarial-code-reviewer), on the uncommitted tree against 2d38a7d, which holds only this
item's work.

## Checks

- Full suite, after the late fix: 1805 passed, 4 skipped.
- check-rules exit 0; `tcw validate` clean.
- **Before and after:** old modules from `git show HEAD:`, compared by sha256 over all 6,741 frames of every recording
  and capture.
  - 0 differences in the player-shop reading and its reason, gain lines, and unread gains.
  - All 1,393 window frames read a seller, before and after.
  - Titles read: 1,384 before and after.

## Criteria

- 1, 2: met, over every frame rather than only the named recordings.
- 3, 4: covered by passing tests. The old-code counts come from the implement round.
- 5 to 11: met.

## Trying to break it

- **Seller centring** uses the same letter splits and advances as the reading.
  - The window's position cannot move it: one seller reads at eight window positions and five screen widths.
  - A 2× interface is halved before the reader sees it (engine/analysis.py:125).
  - A real reading never holds a space.
- **The refusal count** is changed under a lock, holds no name, and is logged at INFO at most once a minute.
- **Titles:** a title starting with a letter that has no empty column on its left, or with a digit, uses that
  letter's own split. An empty title gives None, as before.
- **Gain messages:** 0 differences, and the first-ink wording is consistent everywhere.
- **No assert in the changed tests prints a real seller or title.**

## Findings

None blocks this change.

1. `player_shop._advance` copies `gain_messages._advance`, and the same sum is inside `Font.draw`. Filed: a public
   `Font.advance`.
2. Refusals counted after the last log line are written only if another comes a minute later, so the last batch can
   go unlogged. The first line always appears. Filed with item 1.

Needs a separate change, added to the names-font item:
- a title typed with a leading space is now left unread, though this does not affect recording a shop;
- sellers whose name ends in 'f' or '1', whose right spacing has not been confirmed.
