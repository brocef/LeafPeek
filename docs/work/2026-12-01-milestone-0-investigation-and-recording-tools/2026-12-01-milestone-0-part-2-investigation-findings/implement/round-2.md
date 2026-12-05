# Implement round 2: Milestone 0 part 2, investigation findings

Answers review round 1 (`review/round-1.md`). Only documents and one comment changed.

| Finding | What changed |
|---|---|
| 1 | Design 6.2: `unsupported_display_mode` follows 20 passes without a winner while an anchor is visible; a covered status bar only leaves the mode unknown |
| 2 | Design 5.1 and findings question 1: which frames must not be read, and why size does not tell |
| 3 | Design 3 and 5.1: "drawing size" has one meaning, in a window and in full screen |
| 4 | Design 5.3: the fallback is not used, and the permission reminders are not recorded yet |
| 5 | Findings question 8: 1280 × 720 and the slower recordings added, and the answer widened |
| 6 | Findings question 3: the shift also follows a moved window |
| 7 | The comment in `leafpeek/platform/mac/windows.py` |

Criterion 10: question 2 says that its timings were not saved; question 6 has an effect on the design; question 9 has evidence and an
effect. Scores from one-off scripts that were not kept are marked as such.

The two findings that need a separate change are filed as their own work item.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 120 passed, 4 skipped (this includes milestone 1 part 1's tests, which landed meanwhile).
`check-rules`: "No forbidden names found." `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

Nothing new. Round 1 was wrong to say that every question had all three parts.

## Records changed

None.
