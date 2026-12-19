---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer: the change is one added condition, which can
  only refuse a pairing and never makes a new one.
- **On the Mac's recordings.** 7,028 recorded pictures: one picture alone gave 116 pairings before, 7 of them wrong, and gives 39 now, 3 of them wrong. In those 3 the mouse had moved on while the old description was still shown. The rule that the picture before must show the same line over the same text, which both the tool and the kept samples apply, refuses all 3. In the three recordings that hold them, that rule confirms 10 pairings, all right. (Right or wrong was judged by the name the description's own reader reads.)
- **Tests.** Full suite on the Mac on 976e23c6, with main merged in: 5,292 passed, 117 skipped, none failed. On Windows on e3363b4b:
  5,063 passed, 321 skipped. `check-rules` exit 0, `tcw validate` 0 errors.

## Findings

None to fix.

- **The cost is accepted:** on the Windows pictures 14 of 30 pairings are given up, and all 14 were right. That costs examples to learn letters from. A
  wrong pairing could teach a wrong letter.
- **An idea, not filed:** the box's tint shows how far it reaches above the name, so it might tell whether the owner's line is there. Only one Windows
  picture has that line, which is too few to build on.

## Acceptance criteria

All met.

## Autonomous decisions

- **The same text at both points, not the same row.** The request suggested the same row. Two rows with the same text name the same item, so the letters
  are right whichever row the mouse is on.
