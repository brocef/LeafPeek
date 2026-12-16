# Implement, round 2

Fixes all seven findings of review round 1.

## What changed

1. **The rest of a too-long line counts.** `_read` now times the loop that reads and drops the rest of a line that is too
   long, and counts the bytes it drops. It passes both to `_read_line(line, dropping, dropped)`, which adds them to `work`
   and `bytes_left` with the line's own. Test: `test_a_huge_line_each_step_counts_its_reading_as_work`. Its stand-in
   output moves a stand-in clock one second per `readline`, so it checks exact numbers: 9 s of work, the dropped bytes
   taken from `bytes_left`, and no renewal at a step where 9 s is more than a fifth of the time since.
2. **The thread-start test covers four threads.** It runs for the first (writer), third (checker) and fourth
   (standard-error reader) thread failing to start, and its docstring says so.
3. **Criterion 7's test asserts what can fail.** It counts checks (`count_checks`) and asserts none ran, that
   `checks_left` is 0, and that the run's own drawing (`process.drawing`, not the plugin's fresh one) is empty.
4. **A refusal is recorded before the run settles.** The new `_refusal(why)` records a refusal with the lock held and
   returns the text to log, if any. `_check_once` calls it in the same locked block that clears `_checking`, and logs
   after releasing the lock; `_refuse` uses it too. Test: `test_a_refused_check_is_recorded_before_the_run_settles`, which
   records `refused` at every wake-up after the check.
5. **Criterion 4 counts per step from just before the renewal.** The test wraps `_Process.stepped` and records the check
   count just before it, so a check the step starts counts for that step.
6. **Design 12.5** now says a run stops reading once it has read 1 MB, that one whole line may take it to just under 2 MB,
   and that the rest of a too-long line is read and dropped with its bytes and time counted. The class docstring says the
   same. The spec's sentence ("one line may take it to just under 2 MB") is left as it is: it is true of whole lines.
7. **plugins.md** says a garbled line's refusal is cleared soon after if the drawing sent before it is then accepted.

## Also found

Checking that the tightened criterion 4 test can fail (by raising `MOST_CHECKS` to 3) showed it cannot: with the `flood`
plugin the reader reaches its line limit before the checker wakes more than once or twice, so 19 of 20 steps saw one
check. The limit of two is now shown exactly by `test_a_renewal_allows_two_checks_and_no_more` (one drawing at a time,
synchronous), which fails with `MOST_CHECKS = 3`. The running-plugin test stays, for the whole path.

## Each new or tightened test fails without its fix

- Finding 1: with `plugins.py` from 4ca3de3, `assert 0.0 == 9.0` (work). With only the bytes charge removed,
  `assert 0 == (1000000 - (9 * 1000000 + 11))`.
- Finding 4: with `plugins.py` from 4ca3de3, `assert ([(False, '')] and False)`: woken with the check over and no refusal.
- Finding 3: with `MOST_CHECKS` patched to 1 instead of 0, the test fails (a check takes the waiting drawing).
- The new limit test: fails with `MOST_CHECKS = 3`.

## Checks

- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors, 0 warnings.
- Full suite in the worktree: 4049 passed, 112 skipped (12 min 9 s).
- Windows: not run; still on the owner's QA list.
