---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed at c79a1ee (the changes since 4ca3de3) by the orchestrator, against round 1's report.

- Finding 1: `_read` times the loop that reads and drops the rest of a too-long line and counts its bytes; `_read_line` adds both
  to `work` and `bytes_left`. A synchronous test with a stand-in clock checks the exact numbers.
- Finding 4: `_refusal` records the refusal under the lock in the same block that clears `_checking`; the log line is written
  after the lock is released, as before.
- Findings 2, 3, 5, 6 and 7: tests tightened and documents corrected as asked; each new or tightened test was shown to fail with
  its fix undone. The builder also added `test_a_renewal_allows_two_checks_and_no_more`, since the flood test could not catch a
  third check.
- Full suite in the worktree: 4049 passed, 112 skipped; check-rules exit 0; tcw validate 0 errors.
- Windows: round 1 (4ca3de3) passed in full there (3839 passed, 0 failed); round 2 is being run there before the push.
- No platform code and no dependency change, so design section 2's person review does not apply.

Round 1's "separate" points (`_Process.end` still polls for the program to end; readline time itself is not counted) are left
for later work.
