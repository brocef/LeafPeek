---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec, all of the code and the tests. No second reviewer.
- **Full test suite** on the Mac at 35668910, with main merged in: 7552 passed, 150 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:**

- White behind only some rows of the name, such as a window's upper edge, still leaves a long name unread.
- With the Mac's letters, a dark cover at least 13 columns wide, other than the pointer's hand, can shorten a name. This is older than this change, and only a made picture showed it.
  No item was filed for it.
- A name that the game writes on two lines stays "covered", as before. The capability now says so.

## Acceptance criteria

All met, by the builder's figures: the 7 names read (310 of 338 in the browser pictures, 303 before), nothing else that is read changed, and in 72,540 made pictures with the hand no name was shortened.

## Autonomous decisions

- **The line ends at the border only where the border shows itself,** not always at a fixed column. A hand over the border would otherwise be cut off with it, and the rest of the name could read.
