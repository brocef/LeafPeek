---
verdict: accepted
judges: 2
---

# Review round 2

The orchestrator read the code of implement round 2 in full (b136889e) and accepts it. They wrote none of it.

- The rule stands in one place, and a row without an item number leaves it after one look.
- The market's and the prices' tests pass: 2,774. The full suite runs once this branch is joined with `glow-names`, on both computers, before the merge.
- Still unknown: how a sold stack looks in the player's own shop. The owner's test can show it.
