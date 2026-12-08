---
verdict: rejected
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer); plugin tests 41 passed.

Round 1's findings: all fixed (the crash double count, with its test failing without the fix; the notes on combining
sold rows and drops and on criterion 10; the address printed once; the docs wording; the made-up example seller).

Rejected for one new finding belonging to this change, reproduced: round 2's stack check counted only unsold rows, so
when one stack sells out (shown sold) and another of the same item and price drops, the drop was not counted (1 or 10
recorded instead of 15). Fix: count sold rows as seen.

Separate, rare: turning the plugin off and quickly on again lets the old process write its open visit once more after
the new store marked it finished; and a shop that added a stack while the visit missed another can show a false drop.
