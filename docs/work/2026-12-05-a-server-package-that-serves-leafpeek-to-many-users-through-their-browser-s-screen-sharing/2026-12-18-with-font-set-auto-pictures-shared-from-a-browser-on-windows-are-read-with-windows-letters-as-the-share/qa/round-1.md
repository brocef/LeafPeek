---
verdict: accepted
decided-by: Brian Cefali
judges: 1
---

# QA

Accepted by the project owner on 2026-12-18, after the two-computer test: they said it works great, and answered yes when asked to
accept this item by name with six others.

`browser-app` said that the pictures come from a browser on Windows, and read the job (Bandit) with `font_set: auto`. Step 5 of the
QA plan, setting `crossover` by hand, was not tried; a test covers it.

The whole suite on Windows, on main 7e58e0f0, which includes this change: 4,684 passed, 310 skipped, 0 failed, exit 0 (the Windows
agent, 2026-12-18).
