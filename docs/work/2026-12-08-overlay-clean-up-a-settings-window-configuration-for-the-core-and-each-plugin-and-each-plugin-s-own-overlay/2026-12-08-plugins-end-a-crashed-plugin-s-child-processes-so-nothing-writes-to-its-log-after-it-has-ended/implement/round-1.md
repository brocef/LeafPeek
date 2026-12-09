# Implement round 1: end a plugin's own programs with it, and let nothing of an ended run reach its log

The first implement round; there is no earlier rejection. It answers the plan review comment of 2026-12-09T16:49:34Z
(five edits), recorded in the plan under "Changes after plan review 1". Nothing is committed.

## What was done, step by step

Baseline before any change: `.venv/bin/pytest -q`, 1599 passed, 4 skipped.

### Step 1. A closed `LogFile` stays closed (criterion 8)

- `leafpeek/host/logs.py`: `LogFile` has a flag `_shut` (review edit 4: not the standard library's `_closed`), set by a new
  `close()` under the handler's own lock before `FileHandler.close`; `emit` returns at once while it is set. The class
  docstring says that once closed it writes nothing and never opens its file again.
- `tests/test_logs.py`: `test_a_closed_log_is_never_opened_again`. Seen red before the code (the second line reopened the
  file), green after.
- Full suite: passed.

### Step 2. The test plugins

- `tests/plugins/orphans/` and `tests/plugins/escapes/` (`plugin.yaml`, `main.py`), as the plan says. Each plugin program
  also has a 30-second timer (a daemon thread calling `os._exit`), so it ends by itself even if the host never closes its
  standard input (see "What the plan got wrong").
- `tests/test_plugins.py`: helpers `alive` (signal 0 only), `pids_of`, `threads_of`, `after_line`, and `crash` (starts the
  only plugin, waits for its ids, clicks `crash`, steps only until the crash is noticed).
- Full suite: passed.

### Step 3. One way to end a run (criteria 1, 2, 4, 5, 9; review edit 1)

`leafpeek/host/plugins.py`, `_Process`:

- `running` asks with `os.waitid(P_PID, pid, WEXITED | WNOHANG | WNOWAIT)` and never reaps; `False` once `returncode` is
  set or on `ChildProcessError`; `poll()` where there is no `waitid`. The docstring says why it must not reap.
- `end(until)`: wakes the writer (`_ending`, notify), waits without reaping in steps of at most 0.02 seconds, notes
  `forced`, calls `_end_group()`, then `wait()`. The docstring says every end goes through here and that one run is handled
  by one thread at a time (and by which).
- `_end_group()` (new): nothing if already reaped or there is no `killpg`; otherwise asks `waitid` itself just before the
  signal (review edit 1). On `ChildProcessError` it signals nothing and writes to the core's log `the plugin <name> had
  already been collected by something else, so the programs it started were not ended`. Otherwise
  `os.killpg(pid, SIGKILL)`, ignoring `ProcessLookupError` and `PermissionError`. Its docstring names it the one place that
  knows about process groups, to become the Windows job object at milestone 6.
- `how_it_ended`'s docstring: called only after `end`.

`Running`: `crashed` takes `told` as text or a function, called after `end(0.0)`; `step` passes
`self._process.how_it_ended` (the method), so the exit code is read after the group was ended and the program reaped.

Tests, `tests/test_plugins.py`: `test_a_crash_ends_the_programs_the_plugin_started` (1, 2),
`test_ending_politely_ends_the_programs_too[turn off|close]` (4), `test_the_group_is_ended_only_while_its_leader_is_unreaped`
(5), `test_a_program_collected_behind_the_host_s_back_is_not_signalled` (review edit 1; uses `good`, which has no programs of
its own, so nothing is left running when the host rightly does not signal). All five were run against the host code of
`HEAD` (with the finished test plugins) and failed; all pass with the new code. Criterion 5's test was also run against a
deliberately broken `end()` that reaped first and signalled after: it failed with `[(9559, False), (9560, False)]`.

Hand check the plan asks for, the scratchpad script `crashkids/threads2.py` (forks plugin), run just now:

    1.5 s after the first crash: []
    6 s after close: []

Before this change the same script printed 3 threads and 1 thread.

Full suite after step 3: 1610 passed, 4 skipped.

### Step 4. A run that has ended writes nothing more (criteria 3, 6, 7; review edits 3 and 4)

`_Process`: `_quiet` and `_quiet_lock`, set up before the threads start; `silence()`; `_read_errors` writes a line only under
the lock and only while not silenced, and goes on reading otherwise. `Running._say`: with `after`, the run is silenced after
the wait for its output and before LeafPeek's lines are written. `Running.turn`: the thread it starts, after `ended(...)`,
waits for the run's output (at most `OUTPUT_WAIT`) and calls `process.silence()` itself (review edit 4: the simpler
design; `Running.ended` is unchanged).

Tests: `test_nothing_follows_leafpeek_s_line_about_a_crash` (3), `test_a_program_outside_the_group_is_left_alone_and_silent`
(6), `test_a_closed_plugin_log_is_not_opened_again` (7, which also asserts the `escapes` program is still alive after the
0.5-second wait: review edit 3), and one not in the plan, `test_a_run_turned_off_is_silenced_once_its_output_had_its_time`.

Red before green: criterion 6's test failed before the code (`| child still here` lines after `LeafPeek: crashed:`).
Criterion 3's test passed before step 4, as the review said it would (it proves step 3). Criterion 7's test passed before
step 4 because of step 1; with step 1's guard switched off it failed (the log's stream was open again). The added turn-off
test failed with the `silence()` line in `turn` switched off.

Full suite after step 4: 1 failed, 1613 passed, 4 skipped. The failure was
`tests/test_debugger.py::test_with_everything_off_the_debugger_draws_nothing_and_keeps_running`, a timing test (3-second
limits) on the bundled debugger plugin; it passed alone and then three times in a row with its whole file (36 passed each),
and in the final full run. Other agents were running the suite on the same computer at the same time. Not caused by this
change as far as can be seen, but noted for the reviewer.

### Step 5. Documents

- `docs/plugins.md`: a new paragraph after the one on crashes (line ~124): every program still in the plugin's process group
  ends with it, however it ends; at once, with `SIGKILL` and no chance to save, as soon as the plugin's program has ended,
  often well before the 2 seconds; so a plugin that starts a helper must wait for it before ending (review edit 2); a
  program in a session of its own is not ended and nothing it writes reaches the log. "Logs", first bullet: LeafPeek's line
  about how a run ended is the last line of that run (for a run turned off, nothing later than 1 second after it ended). No
  other line of the file was touched (another agent is editing its "Settings" paragraph).
- `docs/design.md` 12.5, the "restart an app that crashes" bullet: the "built for plugins" sentence of the plan.
- `docs/capabilities/host/manage-apps/description.md` and `docs/capabilities/host/logs/description.md`: the spec's
  "Capability changes" sentences; status fields unchanged. No other record mentions plugins' programs or process groups.
- The plan: "Changes after plan review 1", and the Linux container note in its Verification section (review edit 5).
- Documentation Sync: the project declares no entries (as the plan says); the documents above are those criterion 10 names.

## Results (commands run just now)

- `.venv/bin/pytest -q`: 1614 passed, 4 skipped in 303 s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `ps` after the last run: no `orphans` or `escapes` program left (three `python main.py` programs seen were children of
  another agent's `pytest` that had just started; they had ended 3 seconds later).

## What the plan or spec got wrong

- **The test plugins could outlive a broken host.** The plan's `orphans` and `escapes` read standard input until it closes,
  so a host that never closed it would keep them running. Each now has a 30-second timer. It must be a daemon thread: my
  first version used a plain `threading.Timer`, and `SystemExit` then waited for the timer, so every polite end and crash
  took 30 seconds and the new tests failed for that reason alone. Found by the first red run; the red-before-green check of
  step 3 was then repeated against `HEAD`'s host code with the fixed plugins.
- **No test covered silencing a run that was turned off** (review edit 4's own path). Added
  `test_a_run_turned_off_is_silenced_once_its_output_had_its_time`, seen red without the `silence()` call.
- **Plan step 4's change to `Running.ended`** (an `else` branch calling `_say(after=process)`) was replaced by review edit 4;
  the plan's step text still describes the old way, and its "Changes after plan review 1" says which applies.
- Line numbers in the plan were those of `5b0a06e` and still matched; nothing else in the plan was disproved.

## Records changed

`docs/capabilities/host/manage-apps/description.md`, `docs/capabilities/host/logs/description.md` (as `capabilities.yaml`
declares: two changed, none new or removed; no taxonomy change).

## Files changed

`leafpeek/host/plugins.py`, `leafpeek/host/logs.py`, `tests/test_plugins.py`, `tests/test_logs.py`,
`tests/plugins/orphans/` (new), `tests/plugins/escapes/` (new), `docs/plugins.md` (two passages), `docs/design.md` (one
bullet), the two capability descriptions, this item's `plan/plan.md` and this round.
