---
verdict: accepted
judges: 2
decided-by: Brian Cefali (standing rule, 2026-12-13)
---

# QA round 1

A defect fix with no platform or dependency change, so it is accepted under the owner's standing rule.

- Mac: full suite on main after the merge, 4050 passed, 112 skipped (8d8963e, pushed).
- Windows (peer session), at c79a1ee: full suite 3843 passed, 301 skipped, 0 failed; tests/test_plugins.py and
  tests/test_ui_parts_host.py 322 passed, 2 skipped, none among the slowest.
