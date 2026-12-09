# Plan: end a plugin's own programs with it, and let nothing of an ended run reach its log

Follows the spec (`../spec/spec.md`), criteria 1 to 10, and recommends "every end" for its open question 1 and "no" for
its open question 2; steps 3 and 4 assume those answers. Each step leaves `.venv/bin/pytest` passing. Line numbers are
those of `main` at `5b0a06e`.

Rule for every step: no test or code here signals any process that the host did not start in a plugin's own process
group; the tests only check whether a process is alive (`os.kill(pid, 0)`), and the test programs end by themselves.

## Step 1. A closed `LogFile` stays closed (criterion 8)

Changes `leafpeek/host/logs.py` and `tests/test_logs.py`.

- In `LogFile.__init__` (`logs.py:109-118`) add `self._closed = False`.
- Add `LogFile.close()`: `with self.lock: self._closed = True; super().close()` (`self.lock` is the handler's
  re-entrant lock, which `FileHandler.close` takes again, and which `Handler.handle` holds around `emit`).
- At the top of `LogFile.emit` (`logs.py:123`), before formatting: `if self._closed: return`.
- Extend the class's docstring by one sentence: once closed it writes nothing and never opens its file again.
- Test, `tests/test_logs.py`, `test_a_closed_log_is_never_opened_again`: a `LogFile` in `tmp_path` handles one
  `logs.line("one")`, is closed; it handles `logs.line("two")`; the file's text is unchanged and `handler.stream is None`.
  Then the file is deleted and it handles `logs.line("three")`; the file does not exist.

Done when the new test passes, with the whole suite.

## Step 2. The two test plugins

Creates `tests/plugins/orphans/plugin.yaml`, `tests/plugins/orphans/main.py`, `tests/plugins/escapes/plugin.yaml`,
`tests/plugins/escapes/main.py`. No test uses them yet.

`orphans/plugin.yaml`: `title: orphans`, `command: [python, main.py]`. `orphans/main.py`, in plain Python with no
LeafPeek import (as `tests/plugins/forks/main.py`):

1. Reads the first line of standard input (`hello`) and takes `data_folder` from it.
2. Starts, with `subprocess.Popen([sys.executable, "-c", CHILD, data_folder])` (so it stays in the plugin's process
   group), a program `CHILD` that: starts `[sys.executable, "-c", "import time; time.sleep(30)"]` the same way; writes
   `"<its own pid> <that program's pid>"` to `<data_folder>/pids.tmp` and renames it to `<data_folder>/pids` (so the
   test never reads half a file); then for 30 seconds prints `child still here` to standard error, flushed, every 0.1
   seconds, and ends.
3. Waits until `<data_folder>/pids` exists (checking every 0.01 seconds).
4. Reads standard input line by line: on `{"type": "goodbye"}` it ends with exit code 0; on `{"type": "click", "id":
   "crash"}` it prints `about to fail` to standard error, flushed, and ends with exit code 4; other lines are ignored.

`escapes/`: the same files, title `escapes`, except that `CHILD` is started with `start_new_session=True` (so it is in
a session and process group of its own, not the plugin's), starts no second program, writes only its own pid, and
prints for 5 seconds instead of 30.

In `tests/test_plugins.py` add the helpers the next steps use:

- `alive(pid)`: `os.kill(pid, 0)`; `True`, or `True` on `PermissionError`, `False` on `ProcessLookupError`.
- `pids_of(tmp_path, name)`: waits up to 5 seconds for `tmp_path / name / "pids"` and returns its numbers.
- `threads_of(name)`: the alive threads named `leafpeek plugin <name>` or `leafpeek log <name>`.
- `after_line(text, line)`: the lines of `text` after the first that contains `line`.

Done when the suite still passes (the plugins are only folders so far).

## Step 3. One way to end a run: wake the writer, end the group before reaping, then reap (criteria 1, 2, 4, 5, 9)

Changes `leafpeek/host/plugins.py` and `tests/test_plugins.py`. This is the step with the risk; it comes after the
test plugins exist, and its tests are written in the same step.

`_Process` (`plugins.py:195-327`):

- `running` (`:221-223`): `False` when `self._program.returncode is not None`; otherwise, where `os` has `waitid`,
  `os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None`, with `ChildProcessError` meaning `False`;
  where it has not (Windows), `self._program.poll() is None` as today. A comment says why it must not reap: the
  process group's number stays the run's own only while the program is unreaped.
- New `_end_group()`: returns at once if `self._program.returncode is not None` or `os` has no `killpg`; otherwise
  `os.killpg(self._program.pid, signal.SIGKILL)`, ignoring `ProcessLookupError` and `PermissionError` (keep the
  existing comment "it ended just now; Mac says the second", and add: with no member left but the unreaped leader,
  Mac answers `PermissionError`). Its docstring says this is the one place that knows about process groups, and that
  at milestone 6 it becomes ending the run's Windows job object.
- `end(until)` (`:316-327`) becomes, in this order: (a) under `self._changed`, set `self._ending = True` and
  `notify()` (wakes `_write`, which then closes standard input and ends; a goodbye already queued is still written
  first, since `_write` empties `_waiting` before it stops); (b) while `self.running` and `time.monotonic() < until`,
  sleep `min(0.02, until - now)`; `forced = self.running`; (c) `self._end_group()`; (d) `self._program.wait()`;
  (e) return `forced`. Its docstring keeps "Whether it had to be ended" and adds that every run, however it ends, ends
  its process group here, before it is reaped, and that one run's `running` and `end` are only ever called from one
  thread at a time (the host's step; the thread `turn(False)` starts after `_forget`; or `Plugins.close` after the
  host's thread stopped).

`Running` (`plugins.py:330-483`):

- `crashed(now, why, told=None)` (`:466`): `told` may be a function; after `process.end(0.0)`, `if callable(told):
  told = told()`. The docstring says so.
- `step` (`:438-442`): the "stopped" case becomes `self.crashed(now, "stopped", self._process.how_it_ended)` (the
  method, not its result), so the exit code is read after the group was ended and the program reaped.
- `how_it_ended` (`:305-308`): its docstring says it is called only after `end()`.

Tests in `tests/test_plugins.py` (all with the `start` fixture; none calls `step` after the crash it waits for, so
the plugin is not started again during the checks):

- `test_a_crash_ends_the_programs_the_plugin_started` (criteria 1 and 2): `start("orphans")`; step until
  `pids_of(tmp_path, "orphans")` exists; `click("crash")`; step until `plugins.all[0].problem`; then `wait_for` (2
  seconds) that neither pid is `alive`, and `wait_for` (2 seconds) that `threads_of("orphans")` is empty.
- `test_ending_politely_ends_the_programs_too` (criterion 4), two cases with `pytest.mark.parametrize` over
  `"turn off"` and `"close"`: start `orphans`, wait for its pids, then `plugins.all[0].turn(False)` or
  `plugins.close()`; `wait_for` (2 seconds) that neither pid is alive and that `threads_of("orphans")` is empty; for
  `"close"`, the log's last line ends with `LeafPeek: ended (shut down)`.
- `test_the_group_is_ended_only_while_its_leader_is_unreaped` (criterion 5): `monkeypatch.setattr(host.os, "killpg",
  spy)`, where `spy(number, sig)` records `(number, unreaped)`, `unreaped` being whether
  `os.waitid(os.P_PID, number, os.WEXITED | os.WNOHANG | os.WNOWAIT)` returned without raising `ChildProcessError`,
  then calls the real `os.killpg`. Start `orphans` and `good`; note each run's `_process._program.pid`; crash
  `orphans` as above; `plugins.close()` (ends `good` politely). Every recorded call has `unreaped` true and a number
  that is one of the two pids, and each pid has at least one call.
- The existing `forks`, `stubborn`, `crashes`, `deaf` and turning-off tests pass unchanged (criterion 9).

Done when these pass with the whole suite, and the scratchpad script `crashkids/threads2.py` (spec, Problem 3) shows no
`leafpeek plugin forks` thread 1.5 seconds after the crash once the script stops stepping (a check by hand, written in
the implement notes).

## Step 4. A run that has ended writes nothing more (criteria 3, 6, 7)

Changes `leafpeek/host/plugins.py` and `tests/test_plugins.py`.

`_Process`:

- In `__init__`, `self._quiet = False` and `self._quiet_lock = threading.Lock()`, before the threads start.
- New `silence()`: `with self._quiet_lock: self._quiet = True`. Docstring: from now on nothing this run writes reaches
  its log; what it writes is still read, so no program waits on a full pipe.
- `_read_errors` (`:296-297`): the write becomes `with self._quiet_lock: if not self._quiet and self._log is not None:
  self._log.handle(...)`. Its docstring adds that it writes nothing once silenced.

`Running`:

- `_say` (`:358-379`), inside `say()`: after the wait for `after.output_ended`, call `after.silence()` before writing
  the lines. The docstring says that with `after`, that run is silenced before LeafPeek's lines are written, so they are
  the last of that run. With `after` given and no lines, it only silences (after the same wait).
- `ended` (`:381-388`): add `else: self._say(after=process)` for the case where there is nothing to say (turned off,
  `why == ""`), so a turned-off run is silenced too. Its docstring says every run it is given is silenced.
- `crashed` already passes `after=process` (`:482`); nothing else changes there.

Tests in `tests/test_plugins.py`:

- `test_nothing_follows_leafpeek_s_line_about_a_crash` (criterion 3): crash `orphans` as in step 3; `wait_for` (3
  seconds) that `LeafPeek: starting it again in 1 seconds` is in its log; read the log; after 0.5 seconds it is the same;
  `after_line(text, "LeafPeek: crashed: stopped with exit code 4")` has no line containing `| child still here`.
- `test_a_program_outside_the_group_is_left_alone_and_silent` (criterion 6): `start("escapes")`, wait for its pid,
  `click("crash")`, step until `problem`; `wait_for` (3 seconds) that `LeafPeek: crashed:` is in its log; sleep 0.5
  seconds; the pid is `alive`; sleep 1.5 seconds; `after_line(log, "LeafPeek: crashed:")` has no `| child still here`.
- `test_a_closed_plugin_log_is_not_opened_again` (criterion 7): start `escapes`, wait for its pid, `plugins.close()`;
  sleep 1 second; `plugins.all[0]._log.stream is None`; the log's last line ends with `LeafPeek: ended (shut down)`;
  delete the log file; sleep 0.5 seconds; it does not exist.

Both `escapes` tests leave its program to end by itself within 5 seconds; its silent reader thread ends then. They
never signal it.

Done when these pass with the whole suite.

## Step 5. Documentation Sync

The project declares no Documentation Sync entries (`tcw work docs` says none; neither `AGENTS.md` nor `CLAUDE.md` has
the section). The documents below are those criterion 10 names, done as one block:

- `docs/plugins.md`, the paragraph at line 122 ("A plugin that crashes, …"): add that when a plugin ends, however it
  ends, every program it started that is still in its process group is ended with it; a program that puts itself in a
  session of its own is not, and nothing it writes reaches the log. In "Logs", first bullet (line 131 onward): add that
  LeafPeek's line about how a run ended is the last line of that run.
- `docs/design.md` 12.5, the bullet "restart an app that crashes …" (line 1212): add "(built for plugins: when a plugin
  ends, however it ends, the programs it started in its process group end with it; on Windows, milestone 6, a job
  object will do the same)".
- `docs/capabilities/host/manage-apps/description.md` and `docs/capabilities/host/logs/description.md`: add the
  sentences of the spec's "Capability changes", in the records' own style. Their status fields stay as they are.
- `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `.venv/bin/pytest` passes; `tcw validate` is clean.

## Verification (what the tests cannot check)

- **Linux.** `os.waitid` with `WNOWAIT` and the `PermissionError`/`ProcessLookupError` answers were checked only on
  this Mac (spec, scratchpad `crashkids/probe.py`). Linux documents the same calls, but there `killpg` on a group whose
  only member is the zombie leader succeeds instead of raising; the code ignores both outcomes. Nobody runs the host on
  Linux yet; when the LeafPeek server is built, run `tests/test_plugins.py` there once. In a container where nothing reaps orphaned
  processes, the programs ended this way stay as zombies, so the tests' `os.kill(pid, 0)` would count them alive; that
  belongs with the server work.
- **One thread per run.** That `running` and `end()` of one run are never called from two threads at once (spec,
  Risks) is checked by reading `Running.turn`, `Running.step`, `Running.crashed`, `Plugins.close` and `Host.stop`, not by
  a test. The reviewer should check it again.
- **The bundled plugins.** By hand, at QA: `leafpeek run`, turn each bundled plugin off and on from the settings window,
  shut down, and read each plugin's log: the same lines as before (QA plan, scenario 4).
- **Windows.** Not run (spec, non-goals).

## Changes after plan review 1

The review (comment of 2026-12-09T16:49:34Z) asked for five edits, made in implement round 1:

1. **Step 3, `_end_group` asks again just before signalling.** It calls `os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG |
   os.WNOWAIT)` itself, right before `os.killpg`. If that raises `ChildProcessError` (something other than the host has
   collected the program's exit code, so its number may already be another's), it signals nothing and writes one line to the
   core's log: `the plugin <name> had already been collected by something else, so the programs it started were not ended`.
   Test: `test_a_program_collected_behind_the_host_s_back_is_not_signalled` (the test collects `good`'s exit code with
   `os.waitpid` after a `goodbye`, then steps; no `killpg` call is made, and the line is in the core's log).
2. **Step 5, `docs/plugins.md`.** It also says that the programs a plugin started are ended at once, with `SIGKILL` and no
   chance to save, as soon as the plugin's own program has ended (often well before its 2 seconds), so a plugin that starts a
   helper program must wait for it before it ends.
3. **Step 4, criterion 7's test** also asserts that the `escapes` program is still alive after the 0.5-second wait (it was
   writing all the while). Criterion 3's test (`test_nothing_follows_leafpeek_s_line_about_a_crash`) proves step 3 more than
   step 4: with the group ended, nothing is left to write. Step 4's proof is the two `escapes` tests (criteria 6 and 7).
4. **The simpler design.** `Running.ended` is not changed: the thread `turn(False)` starts waits for the run's output itself
   (at most `OUTPUT_WAIT`) and then calls `process.silence()`, instead of going through `_say` with no lines. `LogFile`'s flag
   is named `_shut`, not the standard library's private `_closed`.
5. **Linux note**, added to the Verification section's first bullet: in a container where nothing reaps orphaned processes, programs killed by
   `_end_group` stay as zombies, so the tests' `os.kill(pid, 0)` would count them alive. This belongs with the server work.
