# Implement, round 1

Branch and worktree `debug-picture-at-once`, `.claude/worktrees/debug-picture`. `Failures` also keeps since when a failing panel is closed, and when it was last opened after 5 seconds or longer.

The first test failed before the change (a picture at 302 in place of 307). The other three hold what stays, and passed before and after. `tests/test_clips.py` and `tests/test_needed.py`: 522 passed, 2 skipped, on Windows.
