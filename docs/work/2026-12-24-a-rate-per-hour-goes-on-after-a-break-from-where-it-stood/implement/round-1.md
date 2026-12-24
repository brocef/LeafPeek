# Implement, round 1

Branch `rates-count-time`, worktree `.claude/worktrees/rates-count-time`.

- 16 tests failed on the old code and pass now.
- Through the tracker's own `Session` (60 minutes with 324,000 EXP an hour, 12 minutes minimised, the same gains again): before, no rate for the first 30 seconds after the return; now 324,000 from the first gain on.
- Gains are kept for twice the window, counted from the gain before the newest, so that a stretch told late, after the gain that ends it or by up to a window, still finds the gains before it.
- Compared with a plain second-by-second calculation over 4,000 random sessions (38,658 rates, with breaks that touch, overlap and are told late): no difference. The comparison found three ways in which a gain or an older break was forgotten too early; each has a test now.
