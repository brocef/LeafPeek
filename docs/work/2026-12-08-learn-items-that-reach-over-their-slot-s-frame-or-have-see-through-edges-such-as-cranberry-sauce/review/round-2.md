---
verdict: accepted
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer). Review round 1's three findings are answered:

1. The pointer test passes, and fails (only it) with the pointer check taken out of `_framed`, in a copy of the
   repository.
2. `reading/learned-items`'s description matches the change and claims nothing more.
3. The Checks section is present; the full suite ran on round 1's code, and round 2 changed only that test and the
   description. `tests/test_learning.py` 15 passed; tcw validate 0 errors.

Belongs to this change: nothing. Separate: nothing new (round 1's, a pointer wholly outside the slot, can only record a
picture with no name).
