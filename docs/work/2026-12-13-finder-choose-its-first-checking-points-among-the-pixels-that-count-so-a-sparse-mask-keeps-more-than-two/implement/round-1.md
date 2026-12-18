# Implement round 1

Branch `reader-fixes`, worktree `.claude/worktrees/reader-fixes`.

## What was done

Measured, and not built. `leafpeek/engine/find.py` is the same as on main.

- The program has one masked Finder, a description's dot. It keeps 4 checking points now and would keep 5.
- On all 7,028 recorded frames both ways find the same 823 places.
- Full comparisons fall from 1,940 to 824 over all frames, about one fewer in six frames, each of a 5 x 5 picture. Every search
  would do one more check for that.

## Not done

The timing is open: other test runs were going on this Mac. The decision rests on the counts, which do not depend on that.

## Test results

No code changed. The branch this is on: the full suite on 9d71678f, the last commit that changes code (main merged in): 5,143 passed, 117 skipped, none failed, in
14 min 41 s. `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` has 0 errors.

## What the plan or spec got wrong

The request expected several sparse masks. There is one, and its mask counts half of its pixels.

## Records changed

None.

## Rejections answered

None: first round.
