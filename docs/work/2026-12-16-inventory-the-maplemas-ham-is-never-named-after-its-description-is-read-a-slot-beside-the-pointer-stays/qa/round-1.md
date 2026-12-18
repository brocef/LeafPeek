---
verdict: accepted
judges: 2
decided-by: Brian Cefali (standing rule, 2026-12-13)
---

# QA round 1

A defect fix (the Maplemas Ham never learned, because its plate reaches over its slot's frame), not a feature, with no
platform or dependency change: accepted under the owner's standing rule. The implementer ran the owner's three reports in
order: the ham is named "Maplemas Ham", 16, 2020036 in reports 2 and 3, and stays unnamed with main's code; the sweep over the
14 inventory and shop recordings newly accepts only the ham's picture. The two committed crops were checked by eye, enlarged:
no name shows.

On main after the merge (with the Etc tab item and web child 4): 4226 passed, 112 skipped, 1 failed. The failure was
`tests/test_minimap.py::test_speed` (6.0 ms a picture against 5 ms) in a run that took 38 minutes instead of about 13, with
other suites running at once; nothing in this batch touches the minimap, and the test passes alone. check-rules and
`tcw validate` clean.
