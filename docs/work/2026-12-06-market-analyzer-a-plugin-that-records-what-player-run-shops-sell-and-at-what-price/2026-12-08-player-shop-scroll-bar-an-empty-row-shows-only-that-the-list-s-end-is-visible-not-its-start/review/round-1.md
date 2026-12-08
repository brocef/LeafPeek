---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Player-shop tests 38 passed (the frame 304 test ran); check-rules and tcw
validate clean; criteria 1 to 6 met.

1. First row visible is now True only with the thumb exactly at the top of an exactly matching track; last row visible
   is True for an empty row only when both its lines are exactly the plain background. No defect.
2. m0-p2-dell-2-2026-12-03: 653 frames (True, False), frame 304 (None, True), the others with the pointer or a tooltip
   (None, None), 76 without a window. No defect.
3. The Debugger shows "part of the list unknown" for (None, True): true but incomplete; better than the old wrong
   "start and end shown". Separate change.

Needs a separate change: Debugger wording for (None, True); possibly note in the gaps that a list the game draws blank
before filling it, never seen, would read its end as visible.
