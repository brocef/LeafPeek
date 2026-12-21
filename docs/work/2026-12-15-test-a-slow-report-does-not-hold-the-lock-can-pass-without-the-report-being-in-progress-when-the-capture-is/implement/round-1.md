Branch `slow-report-test`, worktree `.claude/worktrees/slow-report-test`, started from `test-speed-mac` at 2cfd6e80.

## What was done

1. **The gaps were shown** with a pytest plugin kept outside the repository. It put a 2 s delay or a defect into the collector and
   printed the order of events. No file in the repository was changed for this, so there was nothing to take out.
2. **The slow report.** `hold_frames` returns a `Held` (until now `HeldMove`, which `held_move` still uses), whose `reached` is set
   when a frame write begins. `test_a_slow_report_does_not_hold_the_lock` waits for it before it asks for the capture.
3. **The refused report.** `test_a_report_never_lands_between_a_result_and_its_complete_line` uses a `WaitedLock`, which says when
   a thread finds the lock taken, in place of `asking.join(0.3)`. That wait's entry in tests/test_no_fixed_sleeps.py is removed.

## Evidence

| Put in | Old test | New test |
|---|---|---|
| Slow report: 2 s delay | passes; capture answered at 0.05 s, slow part begins at 2.06 s | passes; slow part begins at 2.03 s, then the capture is asked for and answered, then the slow part ends |
| Slow report: delay, and the lock held during the slow part | passes | fails: the capture request was not answered within 10 s |
| Refused report: its line written without the lock, no delay | fails | not run |
| Refused report: 2 s delay | not run | passes |
| Refused report: 2 s delay, and its line written without the lock | passes | fails: `blocked` is false |

## Test results

- The two changed tests: 30 of 30 runs passed.
- tests/test_collecting.py and tests/test_no_fixed_sleeps.py: 159 passed, 1 skipped (the skipped one is for Windows).
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors, 0 warnings.
- The full suite was not run, on the orchestrator's instruction.

## What the plan or spec got wrong

Nothing was found wrong. The line numbers of tests/test_collecting.py in the spec are those before this change.

The QA plan stands in the plan's Verification section. It was not posted as a comment, because builders in this run may not use
`tcw work comment`.

## Records

No taxonomy or capability record changed, no documentation entry fires, and no release note is needed. This round answers no
rejection.
