---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read all of the text and test changes, compared the old and new letters, and looked at the six new pictures: none shows a player's name. No second reviewer.
- **Full test suite** on the Mac at 438b35c3, with main and both branches (eight-three, type-words) merged in: 6749 passed, 117 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Corrected here:** the round says that no letter changed. The shapes of r and t are the same, but their spacing is now measured and no longer predicted. **Accepted:** words whose letter has one witness stay unread
(Shoes, Crossbow, Average, Fast). **Not run:** the full suite on Windows, since the game was open; the related files passed there (1,285 passed, 115 skipped).

## Acceptance criteria

All met, by the figures of the session on the Windows computer: 16 of 51 different descriptions read with their names (8 before), none of 771 stat lines that read before changed, and 24 descriptions were compared by eye, all
right. The 15 names that do not read are explained, and the collection task was shortened to what is missing.

## Autonomous decisions

- **The missing digit 9** is an item of its own, since the digits are shared with the Mac.
