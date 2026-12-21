---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Whether white can become text anywhere else, and whether something over the row can give a wrong name or price. White is tried only in the
  shop's own list, in the game's own pictures, when the name's line holds white; such a line was never read before. The tests lay every form of the hand, and boxes of four
  colours, over the row at many places: the result is the right row or none.
- **The committed picture** shows one shop row only.
- **Tests.** Full suite on the Mac on 429e9541, which holds main and the shop-row item: 5,513 passed, 117 skipped, none failed. `check-rules` exit 0, `tcw validate`
  0 errors. Not run on Windows.

## Findings

None to fix.

## Acceptance criteria

All met, by implement round 1 and the tests. Criterion 1 was measured once by the builder over 2,155 shop windows, and not repeated here.

## Autonomous decisions

- **A browser's pictures are left for an item of their own,** which waits for the owner's pictures: `2026-12-19-npc-shop-read-the-selected-row-from-a-browser-s-screen-sharing`.
  The collection task names that item now.
- **A row with one white and one dark line stays unread.** It was never seen.
