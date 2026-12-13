# Implement round 3

Answers the second code review of round 2 (2026-12-13, DONE with one small defect and one low note), as the orchestrator
collected it. The Windows session's suite passed on 6204033 (2235 passed).

## Each finding and what was done

A. **Two values called `STOP_WAIT` in host.py.** host.py imported `STOP_WAIT` from collecting.py and then defined its own
   `STOP_WAIT = 5.0` (how long `stop` waits for the host's own thread), which replaced the import. So `_finish_report` used the
   host's value, and the test passed only because both were 5. Done: collecting.py's constant is now `REPORT_WAIT`, which
   host.py imports under that name and `_finish_report` uses. The host's own `STOP_WAIT` is unchanged. The test compares the
   join's timeout with `collecting.REPORT_WAIT`, and the waits test compares their sum with it.
B. **A report could start after `_finish_report` returned.** `Running._collect` does not check `closed`, so a countdown
   ending during `Plugins.close`'s patience could start a report thread that nothing waits for. Done:
   - `TaskCollector.close()` sets a closing flag under `_lock`.
   - `Host._finish_report` calls it (through `getattr`) before `join`.
   - A report asked for after that is refused, as the first check under the lock, with "LeafPeek is shutting down, so no
     report can be saved". Task captures are unaffected.
   - Test: `test_a_report_asked_for_while_leafpeek_stops_is_refused`, seen red with the check turned off. The host test now
     asserts the order: close, then join with `REPORT_WAIT`, then the plugins closed.
   - The spec's "The host" says so.
C. **An older report's answer reaching a new run.** A paragraph was added to the waiting-state item's request: after a crash
   and restart, an older report's `collected` reaches the new run, and `Panel.answered` → `Menu.answered` closes that run's
   open menu or countdown and shows the old text. It also names the possible fixes (match by `about`, or ignore a report's
   answer unless the menu is "saving").
D. **A replay's clock.** One risk was added to the spec: `Replay.now()` is the last entry's time, so in paced playback, during
   a gap, or after the recording ends, an old picture can look fresh. Only tests give a `Replay` a collector today; the risk
   names `time.monotonic() - started` as the fix if that changes.

## Test result (run just now)

- `PYTHONPATH=<worktree> .venv/bin/pytest -q tests/test_collecting.py tests/test_host.py tests/test_plugins.py
  tests/test_development.py`: 326 passed.
- `PYTHONPATH=<worktree> .venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

Round 2 reused the name `STOP_WAIT`, which host.py already used for something else (A). The spec did not cover a report asked
for while LeafPeek stops (B), nor the replay clock's limit (D). The spec and plan are corrected (`REPORT_WAIT`, the collector's
`close`). Round 2's text still says `STOP_WAIT`, as it was written then.

## Records changed

No capability or taxonomy change. The waiting-state item's request gains one paragraph.
