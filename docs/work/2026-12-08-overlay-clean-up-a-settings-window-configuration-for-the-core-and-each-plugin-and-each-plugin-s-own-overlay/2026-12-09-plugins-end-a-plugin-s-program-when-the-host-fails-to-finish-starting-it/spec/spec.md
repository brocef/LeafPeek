# Spec: end a plugin's program when the host fails to finish starting it

Part of the epic `2026-12-08-overlay-clean-up-…`. Found by plan review 1 of the crashed-children item
(`2026-12-08-plugins-end-a-crashed-plugin-s-child-processes-…`), and builds on that item's commit efff7c4.

Words used here, as in that item. A plugin's **run** is one start of its program, one `_Process`
(`leafpeek/host/plugins.py:195`). Its **process group** is the group of processes the operating system can signal as
one; each run's program leads a new group whose number is its own process id (`start_new_session=True`,
`plugins.py:216-217`). **Reaping** a process is collecting its exit code (`Popen.wait()`); until then its process id, and
so the group's number, cannot be given to another process.

## Capability changes

- **Changed: `host/manage-apps`.** Its sentence "When a plugin ends, however it ends (turned off, crashed, hung, too
  slow, or LeafPeek shutting down), every program it started that is still in its process group ends with it" adds one
  more way to end: LeafPeek failing to finish starting it. The plugin's own program is ended then too.
- Taxonomy: none new or changed.

## Problem

What exists now, from the code (`leafpeek/host/plugins.py`):

1. **`_Process.__init__` can fail after the program has started.** It starts the program with `subprocess.Popen`
   (`:216-217`), then calls `started()` (`:218`, which writes LeafPeek's "started" line to the plugin's log), queues the
   `hello` message (`:219`), and starts three threads, the writer, the reader and the reader of standard error
   (`:220-221`). Any of the last three steps can raise; the request's example is a thread that cannot start
   (`RuntimeError: can't start new thread`, which Python raises when the system refuses another thread).
2. **When it does, nothing ends the program.** `Running.step` makes the run inside a `try` (`:490-496`):
   `self._process = _Process(...)` never completes, so `self._process` stays `None`, and the `except Exception` calls
   `self.crashed(now, f"could not start: {error}")`. `crashed` ends a run only through `self._forget()` and
   `process.end(0.0)` (`:513-515`), which it skips because there is no `self._process`. The `_Process` object, and with
   it the only handle on the program (`self._program`), is dropped. The program keeps running, the programs it starts
   keep running in its group, and the threads that did start keep waiting on its pipes. A program that waits for `hello`
   on its standard input, as every plugin does (`leafpeek/plugin.py:162`), waits for ever when the writer never started.
3. **What already works.** If `_subscribe` fails (`:492`), `self._process` has already been set, so `crashed` ends the run
   through `end(0.0)`. If `data_folder.mkdir` (`:202`) or `Popen` itself fails, there is no program to end.
4. **The way to end a run safely already exists.** `end(until)` (`:334-350`) wakes the writer (`_ending`), waits until
   `until`, ends the group with `_end_group` (`:352-367`) and reaps the program. `_end_group` signals the group only
   while the program has not been reaped, as the operating system says at that moment (`os.waitid` with `WNOWAIT`,
   `:359`), so the group's number cannot belong to anything else; it signals nothing once something else has collected
   the program (`:360-362`), and nothing where there are no process groups (`:356`).

**Sweep for the same defect elsewhere.** Every `subprocess.Popen` in `leafpeek/` was looked at
(`grep -rn "Popen" leafpeek/`). Only the plugin host keeps a program running after the call that starts it.
`leafpeek/desktop.py` starts `open`, `explorer` or `notepad` and leaves it running on purpose (crashed-children spec,
"Sweep"). Inside the plugin host, the only code between `Popen` and the run being kept is `_Process.__init__`
(`:218-221`) and the assignment in `Running.step` (`:491`); the call to `_subscribe` after it is covered (item 3).

## Goals

1. If `_Process.__init__` fails at any point after `Popen` has returned, the run is ended exactly as `end(0.0)` ends a
   crashed run: the writer, if started, is woken; the program's process group is ended by `_end_group`, with its
   safeguards unchanged (only while the program is unreaped; nothing once something else collected it; nothing on a
   system without process groups); and the program is reaped.
2. The original error then reaches `Running.step` unchanged, so the player sees `<title> could not start: <error>` and
   the logs say `crashed: could not start: <error>` and when it starts again, as today.
3. No thread of that run is left once its program has ended: the threads that did start end, as they do after any
   other end.

## Non-goals

- Windows. `_end_group` does nothing there (`:356`), so `end` waits for the program (`:349`); if the writer never started,
  nothing closes its standard input and that wait never ends, freezing the host. Milestone 6 must end the program (a job
  object, or `kill()`) before waiting, for this way of ending too. (Changed after plan review 1.)
- The "started" line. `started()` runs before the step that fails, so the plugin's log says "started (LeafPeek …)" and
  then "crashed: could not start: …". It is true (the program did start) and is left as it is.
- Closing pipes by hand. A pipe whose reader never started is closed when the dropped `Popen` object is garbage
  collected, as the standard output of every run is today (`_read` never closes it).
- A failure in `Popen` itself, or before it: there is no program to end (Problem item 3).

## Design

In `_Process.__init__`, everything after `Popen` returns (`started()`, the `hello`, the three thread starts) is wrapped
so that any exception, `BaseException` included, first ends the run with `self.end(0.0)` and is then raised again
unchanged. `end` is reused rather than `_end_group` alone because it is the one way every run ends (its docstring,
`:335-341`): it also wakes a writer that did start, and it reaps. Its docstring gains this case. Its rule that one run's
`running` and `end` are called from one thread at a time holds: nothing else has the object yet.

If `end` itself raises in that case, its error is raised instead, with the original attached by Python's exception
chaining; `Running.step` still reports "could not start". This is not expected (`end` raises nothing on a run whose
program it can signal), and is not tested.

`Running.step` and `crashed` do not change.

## Acceptance criteria

One new test in `tests/test_plugins.py`, parametrized over which of the three thread starts fails, the first (the
writer; `hello` is never written) or the third (the standard-error reader; the writer and reader run, `hello` is sent).
It uses the `orphans` test plugin (`tests/plugins/orphans/main.py`), which on `hello` starts a program in its group that
starts another, writes their ids to `<data folder>/pids`, and would otherwise run for 30 seconds. In the test:

- Thread starts are made to fail by wrapping `threading.Thread.start` with `monkeypatch`: a thread named
  `leafpeek plugin orphans` is counted, and the chosen one raises `RuntimeError("can't start new thread")` instead of
  starting. For the third, the wrapper first waits (at most 5 seconds) for the `pids` file, so that the plugin's other
  programs exist before the failure. Every other thread starts normally.
- The run is caught by wrapping `host._Process.__init__` so that the test keeps `self` before the real `__init__` runs;
  that gives the test the program (`self._program`) although `__init__` fails.
- `os.killpg` is wrapped, as `test_the_group_is_ended_only_while_its_leader_is_unreaped` does (`tests/test_plugins.py:498`),
  to record each group signalled and whether its leader was unreaped at that moment.

Then, after stepping only until `plugin.problem` is set:

1. `plugin.problem == "orphans could not start: can't start new thread"`.
2. The plugin's program has been reaped (`program.returncode is not None`) and is no longer alive (the test's `alive`).
3. For the third-thread case, every id in the `pids` file is no longer alive within 2 seconds (each would otherwise run
   for 30).
4. The `killpg` record is exactly `[(program.pid, True)]`: the run's own group, once, while its leader was unreaped.
5. Within 2 seconds, no thread named `leafpeek plugin orphans` is alive.

Each fails today: the program is left running (2), its programs keep running (3), nothing is signalled (4), and in the
third-thread case the reader stays blocked on the open pipe (5). The implementer runs the test before changing the code
and records how it failed.

6. Every existing test still passes, in particular the crashed-children tests (`tests/test_plugins.py:474-560`);
   `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` is clean.
7. `docs/plugins.md:126`, `docs/capabilities/host/manage-apps/description.md` and `docs/design.md:1213` list this way of
   ending among the ways in "however it ends".

## Risks

- **Wrapping `threading.Thread.start` affects every thread in the test process.** The wrapper passes every thread
  through except the counted ones, and `monkeypatch` restores it at the end of the test. LeafPeek's log thread for the
  plugin is named `leafpeek log orphans`, so it is not counted.
- **Timing in the third-thread case.** The failure is held until the plugin's other programs have written their ids, so
  there is something in the group to end; the wait is bounded (5 seconds) and the test fails clearly if the file never
  appears.
- **The test must fail before the change for the right reason.** Without the fix the program and its group live 30
  seconds, longer than every bound in the test; the `orphans` plugin's own 30-second end keeps a failing run from
  leaving programs behind.

## Open questions

1. **Reuse `end(0.0)` or call `_end_group()` and `wait()` directly?** Recommended: `end(0.0)`. It is what `crashed` already
   uses for a run that cannot go on, it wakes a writer that did start, and it keeps "every run ends in `end`" true.
2. **Catch `BaseException` or only `Exception`?** Recommended: `BaseException`. A `KeyboardInterrupt` arriving between
   `Popen` and the threads would otherwise leave the program running; the error is raised again either way, so nothing
   is swallowed.
