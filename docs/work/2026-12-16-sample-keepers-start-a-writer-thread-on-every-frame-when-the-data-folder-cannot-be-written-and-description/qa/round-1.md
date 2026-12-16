---
verdict: accepted
judges: 2
decided-by: Brian Cefali (standing rule, 2026-12-13)
---

# QA round 1

A defect fix with no platform or dependency change, so it is accepted under the owner's standing rule.

- Mac: full suite on main after the merge (168d42b6), 4114 passed, 112 skipped.
- Windows (peer session) at 168d42b6: full suite 3906 passed, 303 skipped, 0 failed. The "a file in its place" variants of
  both failed-write tests ran and passed there; the chmod variants skip, as Windows ignores a folder's read-only setting.
