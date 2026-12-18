---
verdict: accepted
judges: 1
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything. The orchestrator ran the real
programs on the Mac from this branch, with a throwaway data folder and a headless Chromium. The full suite passed on b1a75c0b: 5,061 passed,
117 skipped. After main was merged in (172fe055, which brought two test files and a design section), seven related test files: 369 passed.

In place of live play, a recorded level-up (44 to 45, 148 pictures) went through the real engine and the Debugger's own drawing code.

- **Passed:** the EXP label was green. 0.3 seconds before the level-up was accepted it turned violet, with its age. With the level-up it was
  green again, with the new EXP.
- **Not tested:** the label on the overlay in the running game.
