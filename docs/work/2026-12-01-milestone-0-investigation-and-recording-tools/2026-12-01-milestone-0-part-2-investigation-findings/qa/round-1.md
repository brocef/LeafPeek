---
verdict: accepted
judges: 3
---

# QA round 1: Milestone 0 part 2, investigation findings

Scenario 8 of the epic's QA plan, run 2026-12-03 on the project owner's Mac with the game open.

- **The findings answer all ten questions with evidence: passed.** Each has an answer, evidence and an effect on the design. All ten
  recordings they name exist, and so do the files and the notes file. Question 9 is answered in part: the project owner put off the
  permission prompts, which have their own work item.
- **Older recordings still work: passed.** `recording info` exits 0 on four recordings made on 2 December, and the labelling code opens two of
  them with their labels.
- **`record` still works: passed.** It saved 8 frames in 2 seconds with no failures. That recording was then deleted.
- **`collect` and the label window: not run by hand.** This change did not touch them, and their tests pass.
