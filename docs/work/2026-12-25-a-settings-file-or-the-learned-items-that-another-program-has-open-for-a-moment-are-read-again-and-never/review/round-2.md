---
verdict: accepted
judges: 2
---

# Review round 2

The orchestrator read the code of implement round 2 in full and accepts it. They wrote none of it.

- **Windows, full suite at 4b31ed58:** 16,393 passed, 516 skipped; timing 144 passed, 5 skipped.
- **Mac, joined with main (fc0ca5d7):** 16,825 passed, 1 failed, 221 skipped; timing 146 passed, 2 skipped.

## The one failure, on both computers

`test_a_whole_visit_without_threads_programs_or_waits` had failed once on Windows too, without a kept output. **The cause was a new test of this item,** not the change itself. `test_run_does_not_start_when_the_settings_stay_held` calls `leafpeek run`, which keeps the first log lines for its host (`leafpeek/host/early.py`) and ends before it has one. The next test in the same process that started a host got the lines of all tests between them. Which tests share a process changes from run to run, so it failed rarely.

Run in that order, it failed at once. The test now lets the lines go at its end, and the same order passes. In play the program ends there, so nothing is kept.

## The full runs at 3d9b0403, both items together

- **Mac:** 16,833 passed, 221 skipped; timing 146 passed, 2 skipped.
- **Windows:** 16,521 passed, 517 skipped; timing 144 passed, 5 skipped. The four files of browser tests ran, and passed once more on their own.
