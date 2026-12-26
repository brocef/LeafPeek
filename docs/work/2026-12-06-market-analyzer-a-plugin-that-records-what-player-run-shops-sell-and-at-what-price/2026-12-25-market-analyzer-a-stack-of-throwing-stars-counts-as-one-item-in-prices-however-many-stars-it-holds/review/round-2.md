---
verdict: accepted
judges: 2
---

# Review round 2

The orchestrator read the code of implement round 2 in full (b136889e) and accepts it. They wrote none of it.

- The rule stands in one place, and a row without an item number leaves it after one look.
- The market's and the prices' tests pass: 2,774. The full suite runs once this branch is joined with `glow-names`, on both computers, before the merge.
- Still unknown: how a sold stack looks in the player's own shop. The owner's test can show it.

## The full runs, joined with `glow-names` (a0475d5d)

- **Mac:** 16,744 passed, 218 skipped; timing 146 passed, 2 skipped.
- **Windows:** 16,429 passed, 517 skipped; timing 144 passed, 5 skipped.
- **The owner's records on the Windows PC:** of 50,144 values 584 differ from main, all of the 8 throwing stars. That is 5 more than in round 1: lines of "Newest listings" that now carry the note "a whole stack". No price changed since round 1.
