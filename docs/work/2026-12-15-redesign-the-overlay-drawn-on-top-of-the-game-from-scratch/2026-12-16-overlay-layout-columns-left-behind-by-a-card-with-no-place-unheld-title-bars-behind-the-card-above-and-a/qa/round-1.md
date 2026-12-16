---
verdict: accepted
judges: 2
decided-by: Brian Cefali (standing rule, 2026-12-13)
---

# QA round 1

Defect fixes in the overlay layout, with no platform or dependency change, so accepted under the owner's standing rule.

- Mac: full suite on main after the merge (93c6b2f8), 4122 passed, 112 skipped.
- Windows (peer session) at 93c6b2f8: full suite 3914 passed, 303 skipped, 0 failed; the Windows twins pass, worst case 2.68 ms
  at scale 1.0 and 2.81 ms at 1.5 against 10 ms.
- For the owner's qa of the parent layout item: one title bar may hang past a chat-box column's end by less than its own height,
  and where no column has room a title bar goes over the chat box rather than dimmed over the status bar (design 12.8).
