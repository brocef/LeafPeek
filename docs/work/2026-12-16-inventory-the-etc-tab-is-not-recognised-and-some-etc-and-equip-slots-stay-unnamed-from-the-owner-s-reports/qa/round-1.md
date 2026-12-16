---
verdict: accepted
judges: 1
decided-by: Brian Cefali (standing rule, 2026-12-13)
---

# QA round 1

A defect fix (the chosen inventory tab not read while it flashes), not a feature, with no platform or dependency change:
accepted under the owner's standing rule. The tests run the owner's four reports (the Etc tab read, Leaf's id 4000011, the
hovered Blue Snail Shell named 4000002 from an empty learned-items folder). The full suite passed on main after the merge:
4210 passed, 112 skipped; check-rules and `tcw validate` clean.
