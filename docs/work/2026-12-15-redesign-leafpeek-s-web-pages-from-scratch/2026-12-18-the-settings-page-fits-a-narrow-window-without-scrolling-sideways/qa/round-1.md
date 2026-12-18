---
verdict: accepted
judges: 1
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything. The orchestrator ran the real
programs on the Mac from this branch, with a throwaway data folder and a headless Chromium. The full suite passed on b1a75c0b: 5,061 passed,
117 skipped. After main was merged in (172fe055, which brought two test files and a design section), seven related test files: 369 passed.

- **700 px:** passed for LeafPeek and the three plugins. The page is 700 px wide, the owners are above the form, nothing lies outside the window and no
  text is cut. The orchestrator looked at a picture of LeafPeek's own settings at that width.
- **999, 1000 and 1366 px:** passed. The owners are above the form at 999 px, and beside it from 1000 px on, as before.
