---
verdict: accepted
judges: 2
decided-by: Brian Cefali (standing rule, 2026-12-13)
---

# QA round 1

Defect fixes in the overlay layout, with no platform or dependency change, so accepted under the owner's standing rule.

- Mac: full suite on main after the merge (da025333), 4119 passed, 112 skipped.
- Windows (peer session) at da025333: full suite 3911 passed, 303 skipped, 0 failed; the Windows twins pass, worst case 2.73 ms
  at scale 1.0 and 2.69 ms at 1.5 against 10 ms.
- Known trade, for the owner's qa of the parent layout item: at 1366 x 768 with text size 1.5 and the windows closed at the start,
  the long card opens at 6.5 s rather than 3.5 s (design 12.8).
