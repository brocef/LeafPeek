---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at 06f112e8 (be81afca..06f112e8) by a separate, read-only agent (the `column-hold-review` reviewer). Its verdict:
NOT DONE ("merge after the fix below"). The orchestrator checked both findings against the code and accepted them.

## Checks the reviewer ran

- Each new test fails with its own change taken out, one change at a time in copies; the defect 2 test passes on `main`, as
  stated.
- `check-rules` on a copy: exit 0. The new and changed tests pass in a copy.
- The sweep (`fuzz4.py`, seeds 1000 to 1599) and its own generator (seeds 0 to 399): no overlap and nothing past a column's
  end; fewer moves, dimmed pictures, flips and pictures over the band than on `main`.
- Not run: the full suite and `tcw validate` (it relied on implement/round-1.md), Windows.

## Findings

1. **Blocking, accepted.** At 1366 x 768 and text size 1.5, each time the inventory and player shop open during play, the
   Debugger folds for want of room while its column hold still holds the column it had open. Its title bar lands at
   (556, 630), in the long plugin's room, so the long card folds from 10.5 s to 16.5 s, again on every opening. On `main` it
   stayed open. Fix (the reviewer's direction): a change of drawn form counts as a move, and takes the natural place.
2. **Significant, accepted.** The wording: the built-in plugins test's docstring and implement/round-1.md ("1 s to 4 s",
   "7 s"; the probe shows 0.5 s to 3.5 s and 6.5 s), and the decision log's trade line. The overlay capability's Gaps text
   ("about the first 3.5 seconds") is right again once finding 1 is fixed (measured in implement round 2), so it is not
   changed.

## Filed separately

The reviewer's three notes describe behaviour already on `main` and are not part of this change; the orchestrator files them
on their own:

- A card with no place at all leaves behind the columns its search made, and sets no `widest` on the column it is drawn in.
- A title bar whose card went back, behind the card above, gets no column hold (the main source of the remaining flips).
- A title bar can sit past a chat-box column's end, since `_start` and `end_of` always leave a title bar's room.
