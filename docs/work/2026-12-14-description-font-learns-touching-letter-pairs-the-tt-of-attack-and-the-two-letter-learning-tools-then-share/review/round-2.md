---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed:** a fresh adversarial code reviewer, on origin/fix-letters (f5cee00; code f28e3ad). Codex was past its usage
limit. This was set in advance as the item's last round.

**ACCEPT**, nothing in this change to fix:
- The new "change nothing" check is correct: the pair pass only adds data, so every gap seen in the first pass survives or
  raises Clash; the one thing that can move is a space width no word gap settled, and the group-shift test catches it. Sums
  across joined groups and unset sides were never observed and reading does not depend on them (descriptions reads these
  letters with no start position). real.py's line "Wand Magic Attack Scroll: Greater" is now taken, M's before moving 0 to 1.
- Mutations confirm every test claimed in round 2: round 1's comparison, `if False:`, the group-shift test, and fixes 3, 4 and 5
  each fail the tests named.
- Fixes 3 (reason kept), 4 (empty runs) and 5 (a pair and a letter with one ink) are correct and tested.

Two notes moved to a follow-up item: the settled-space test in `_changed` can never fire; and a correct pair line that settles
a width at another value than the first pass's guess is set aside, which the `learn` docstring and spec overstate.

The learned letters files are byte-for-byte the same as before the change on the Mac data folder's 41 name lines and the 12
committed Windows lines.

## Autonomous decisions

- Accepted at the pre-set last round (Mac session); the two notes go to a low follow-up item.
