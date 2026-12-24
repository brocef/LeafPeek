# Implement, round 1

Branch `rates-count-time`, worktree `.claude/worktrees/rates-count-time`.

- 13 tests failed on the old code and pass now.
- Through the tracker's own `Session` (60 minutes with 324,000 EXP an hour, 12 minutes minimised, the same gains again): before, no rate for the first 30 seconds after the return; now 324,000 from the first gain on.
- Gains are kept for twice the window, so that a stretch told late, by up to a window, still finds the gains before it.
