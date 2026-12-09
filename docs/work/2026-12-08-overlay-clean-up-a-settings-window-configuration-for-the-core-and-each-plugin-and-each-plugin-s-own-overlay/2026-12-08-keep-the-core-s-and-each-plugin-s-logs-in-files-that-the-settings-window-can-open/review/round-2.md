---
verdict: accepted
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer). Checks run then: full suite 1385 passed, 4 skipped (they need the game);
the three new tests (tests/test_logs.py:482 in both cases, :499, :526) pass; check-rules exit 0; `tcw validate` clean;
the home folder and ~/LeafPeekData unchanged, with no logs folder. Scripts: scratchpad logs-r2/ (a_cases.py,
a_plugins.py, load4.sh, c_orders.py, c_oldest.py).

Round 1's findings:

- A, fixed. Early's echo skips records marked `printed` (early.py:28); `_say_once` logs the notice only when the
  `leafpeek` logger has a handler (logs.py:202).
  - The notice is the only record ever marked `printed`, so nothing else is hidden.
  - In separate processes, the notice appeared exactly once on standard error in every set-up: as `run` sets the host
    up, as `host-process` does, while lines are held then released, with no handler at all, and with the overlay's log.
  - Other warnings still appeared once each: before the core's log opened, while it was open, and after the host
    stopped.
  - The notice still reaches core.log when only the plugins' folder cannot be written.
- B, fixed. The loud-plugin test lists the files only after the plugin's output has been read to its end
  (tests/test_plugins.py:283-293), and keeps the 0.1-second step check. It passed 12 of 12 with four busy loops per
  processor core.
- C, fixed. Moving to a new file puts `.moving` back on any failure, and finishes a left-over `.moving` before
  anything else (logs.py:169-194).
  - The reviewer checked after every line written: lines in order, none lost unless dropped on purpose, no file past
    twice the size, no extra files, the failure said at most once.
  - Failure orders tried, all clean: a rename of `.1` or `.2` failing twice in a row; putting `.moving` back failing;
    every rename but the first failing over 5 moves; the folder read-only partway (several windows); and 400 random runs.
  - Against round 1's move (swapped in), the same checks found lost lines in 3 scripted orders and failed 354 of the
    400 random runs. So the checks do catch the old fault.

Criteria: 10 now met (A). 11 met, and holds when a move fails at any step (C). 4 and 5 met, with the loud-plugin test
reliable under load (B). 1-3, 6-9 and 12-17 met as in round 1, untouched by round 2. The records still describe the
code.

Belongs to this change: nothing. A note: when `.2` to `.3` has worked but `.1` to `.2` then fails, the oldest file's
lines are already gone though no new file was begun. Those are lines the next successful move would delete anyway, so
nothing the settings say to keep is lost; round 1 did the same.

Needs a separate change, both under the item about a crashed plugin's child processes:
- a crashed plugin's child processes are not ended;
- after `Plugins.close`, a reader still emptying the pipe reopens the closed log file.
