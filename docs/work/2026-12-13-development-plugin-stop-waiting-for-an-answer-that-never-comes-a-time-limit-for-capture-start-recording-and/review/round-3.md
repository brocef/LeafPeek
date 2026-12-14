---
verdict: accepted
judges: 3
---

# Review round 3

**Who reviewed:** the Mac session read round 3 (db201ad) against Codex's round-2 REJECT, with this round set beforehand as the last.

## Against round 2's findings

1. **A `failed` before `started` was ignored until the limit.** Fixed: before `started`, a refusal or a failure for the task ends
   the wait, unless it names a recording this run gave up on (the new `given_up` set). Tests: a failure before `started` ends the
   wait at once; a late `failed` or `saved` of a recording given up on ends no later wait, before or after that one's `started`.
   The "before `started`" cases fail on round 2's code.
2. **A delayed `started` from an earlier run can claim a new wait.** Accepted as a limit in spec decision 3: answers carry no
   request or run id, and `started` is the writer thread's first statement.

## Earlier verdicts

Round 1: adversarial code reviewer ACCEPT (with test gaps, filled in round 2), Codex REJECT (a late `saved` ended the next
recording; fixed in round 2). Round 2: Codex REJECT (point 1 above).

## Checks

test_development, test_collecting and test_task_folders: 257 passed, 1 skipped. Full suite: 2987 passed, 46 skipped.
`check-rules` exit 0; `tcw validate` 0 errors.

## Autonomous decisions

- Accepted after the round set as the last. The limits round 3 records (a given-up recording with no known name; a `failed`
  before `started` from an earlier run ending a new wait early) lose no result and leave nothing stuck past its limit: the wait
  still ends at its time limit, and the host still refuses a second recording while one runs.
