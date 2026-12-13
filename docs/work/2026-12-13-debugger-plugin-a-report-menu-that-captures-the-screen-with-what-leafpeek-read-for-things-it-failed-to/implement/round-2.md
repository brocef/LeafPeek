# Implement round 2

Answers the code reviews of round 1 (2026-12-13), as the orchestrator collected them: the adversarial code reviewer (merge
after fixes, NOT DONE), Codex (REJECT on two points) and the Windows session's reviewer (approve with changes; its run of the
plan's Windows test files passed, 387 tests). All the changes are in commit b6a6429, on branch `report-menu`.

## Each finding and what was done

1. **The plugin's end waited for a report** (adversarial, significant). `Running._forget` (leafpeek/host/plugins.py) forgets the
   plugin's run before `TaskCollector.end()`, so the `join(2)` there gained nothing: the answer of a report that finished in
   that window was dropped anyway. Meanwhile it held the host's thread for up to 2 seconds when the plugin was turned off or
   crashed. Done: `end()` no longer joins. The report's thread ends whole or removed on its own, and its events line records
   it. The docstring and the spec ("The host") now say so. Test: `test_the_plugin_s_end_does_not_wait_for_a_report`, seen red
   with the join put back.
2. **LeafPeek's stop did not wait for a report** (adversarial note 2). Done: `Host.stop` calls the collector's `join` (through
   `getattr`) after handling the queued messages and before `Plugins.close`. Quitting just after a countdown therefore still
   finishes the report, and its answer reaches the plugin. The wait is `STOP_WAIT = 5` seconds, not the 2 that were asked
   for, because of finding 7: the rename's waits and the removal's waits are about 1.5 seconds each and can follow one
   another, and the picture must be written too. That is the smallest wait that keeps the total under the join, as finding 7
   asks. The spec now says join is for the host's stop. Test:
   `test_stopping_leafpeek_waits_for_a_report_being_saved_before_closing_the_plugins` (the join is called with `STOP_WAIT`,
   and before the plugins are closed).
3. **The criterion 12 test could not fail** (adversarial, significant). With `_note`'s two lines under separate locks, the
   report used to wait in `_save_miss` and write its line much later from its own thread, so the order still looked right.
   Done: the test now files a report refused at once (bad `readers`), which writes its line as soon as it has the lock, while
   the result's `_line` is held. It asserts result, complete, report. Seen red with `_note` split into two `with self._lock`
   blocks (the report line landed between them), then put back.
4. **One clock for the picture's age** (adversarial notes 1 and 4, Windows 2).
   - Before: the record was dropped by the monotonic moment it was processed, and in `process` by game time. A refusal could
     then say the picture was "0.6 seconds old" while needing one "from the last 2 seconds".
   - Done: each frame input gains `now()`, the time on its observations' clock. That is the monotonic clock by default; the
     given clock for `LocalCapture` and `PushInput`; its source's for `Clips` and for `SharedInput`; and for a `Replay` the
     time of the last observation it gave.
   - `KeptPicture` loses `at`. Its age is `now() - time`, counted from when the picture was taken, for dropping it in
     `_kept_picture()` and in the refusal (`_newest_picture_age()` replaces `_newest_picture_at()`).
   - The refusal states an age only when it is over the limit; otherwise it says there is no picture from the last 2 seconds.
   - The spec (decision 4, "What the engine keeps", the refusals, criterion 6) now says this.
   - Tests: the engine's tests move a `PushInput`'s clock instead of patching `time.monotonic`; new
     `test_each_input_tells_the_time_on_its_own_clock` and `test_an_age_within_the_limit_says_there_is_no_picture`.
5. **A thread that cannot start** (Codex 2, Windows 3).
   - Done: if making or starting the report's thread fails after `os.mkdir` succeeded, `_saving` is set back to None under
     the lock. Then, outside it, the folder (this report's) is removed with the usual retries, and the answer and the events
     line are `failed`, the line's `folder` as for any failure.
   - `join` skips a thread that never started.
   - Tests: `test_a_thread_that_cannot_start_fails_the_report_and_removes_its_folder` (`Thread.start` raises; `join` does not
     raise; the next report is saved, not refused as "still being saved") and
     `test_a_thread_that_cannot_start_names_a_folder_it_could_not_remove`.
6. **Nothing kept after stop** (Codex 3). Done: `_keep_picture` checks the engine's `_stopped` under `_kept_lock` and keeps
   nothing once it is set; `stop` sets it before clearing the record under the same lock. Test:
   `test_an_analysis_that_ends_after_stop_keeps_nothing`, seen red with the check removed.
7. **Retries with growing waits** (Windows 1). Done: `WAITS = (0.1, 0.2, 0.4, 0.8)` replaces `TRIES` and `PAUSE`, both for
   removing a failed report's folder and for renaming `readings.json.new`: about 1.5 seconds each, both under `STOP_WAIT`.
   Test: `test_removal_and_renaming_wait_longer_each_time` (the waits are exactly those, rename's then removal's, and their sum
   is under `STOP_WAIT`). The existing retry tests pass unchanged.
8. **An error from the plugin's bridge on the report's thread** (Windows 4). Done: `tell` passes the answer inside a `try` and
   logs a failure in one line (a warning naming the report and the error), so it is not lost with the thread. Test:
   `test_an_answer_that_fails_is_logged_and_the_report_is_kept`.
9. **A report still being saved looks failed** (adversarial note 3). Done: docs/recordings.md, "Reports", now counts a folder
   without `readings.json` as failed only once it is more than a minute old.

Not in this change, as the orchestrator decided: a lost `collected` keeps `Menu.busy` true. One paragraph was added to the
request of the waiting-state item (2026-12-13-development-plugin-stop-waiting-for-an-answer-that-never-comes-…).

## Test result (run just now)

- `PYTHONPATH=<worktree> .venv/bin/pytest -q`: 2453 passed, 45 skipped in 354.60s.
- `PYTHONPATH=<worktree> .venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The spec had the plugin's end join for 2 seconds, which could not deliver the answer it was for (finding 1), and had no
  wait at LeafPeek's stop (finding 2).
- It counted the picture's age on two clocks (finding 4).
- It allowed one quick retry of the rename (finding 7).
- The plan's criterion 12 test did not test what it named (finding 3).
- The spec and plan are corrected: the spec in place, the plan in "Corrected after the code reviews".
- `STOP_WAIT` is 5 seconds rather than the 2 asked for, for the reason given under finding 2.

## Records changed

- No capability or taxonomy change: the capability's description says nothing these fixes alter.
- The waiting-state item's request gains one paragraph.

## Windows

The Windows session should run the plan's Windows test files again on b6a6429. The removal and rename waits changed, and
`Host.stop` now waits for a report.
