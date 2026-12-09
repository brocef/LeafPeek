# Spec: end a plugin's own programs with it, and let nothing of an ended run reach its log

Part of the epic `2026-12-08-overlay-clean-up-…`. Filed from review round 1 of the logs item
(`…-keep-the-core-s-and-each-plugin-s-logs-…/review/round-1.md`, "Needs a separate change") and widened by the comment
from its implement round 2: after `Plugins.close`, a reader still emptying a plugin's pipe can reopen the closed log file.

Words used here. A plugin's **run** is one start of its program, one `_Process` (`leafpeek/host/plugins.py:195`). Its
**process group** is the group of processes the operating system can signal as one: the host starts each run "in a
session of its own" (`start_new_session=True`, `plugins.py:214-215`), which makes the run's program the leader of a
new group whose number is the program's own process id; every program it starts joins that group unless it asks to
leave. **Reaping** a process is the host collecting its exit code (Python's `Popen.poll()` or `Popen.wait()`); until
then the ended process stays as a "zombie" that holds its process id, so the operating system cannot give that id to
a new process.

## Capability changes

- **Changed: `host/manage-apps`.** Adds: when a plugin ends, however it ends (turned off, crashed, hung, too slow,
  or LeafPeek shutting down), every program it started that is still in its process group ends with it.
- **Changed: `host/logs`.** Adds: LeafPeek's line that says how a run of a plugin ended is the last line of that run in
  the plugin's log; nothing that run or a program it started writes afterwards is added, and a log that has been
  closed is never opened again.
- Taxonomy: none new or changed.

## Problem

What exists now, from the code:

1. **A crash does not end the plugin's other programs.** `Running.step` notices a crash with `_Process.running`
   (`plugins.py:438`), which calls `Popen.poll()` (`plugins.py:221-223`). `crashed()` then calls `process.end(0.0)`
   (`plugins.py:468-470`). `end()` calls `Popen.wait(0)` (`plugins.py:318-320`), which returns at once because the
   program has already ended, so the `os.killpg` that ends the group (`plugins.py:321-327`) is never reached. The
   test plugin `tests/plugins/forks/main.py` starts a program that sleeps 5 seconds and keeps the plugin's standard
   error open; that program runs on after the crash.
2. **The same is true of every end that is not forced.** `end()` signals the group only when the program has not
   ended by the deadline (`plugins.py:321-323`). A plugin that ends politely on `goodbye` (shut down, `Plugins.close`,
   `plugins.py:507-519`) or when turned off (`Running.turn`, `plugins.py:406-413`) leaves its other programs running.
   The request says the host "already does" this on stop; it does so only for a plugin that does not end in time.
3. **The threads of an ended run stay.** Each run has three threads, all named `leafpeek plugin <name>`
   (`plugins.py:218-219`). The two readers (`_read`, `plugins.py:267-284`; `_read_errors`, `plugins.py:286-303`) end
   only when every holder of the pipe's writing end has closed it, which a surviving program delays. The writer
   (`_write`, `plugins.py:245-265`) waits for a message or for `_ending` (`plugins.py:249`); `_ending` is set only by
   `ask_to_end` (`plugins.py:310-314`), which a crash never calls. Measured with the scratchpad script
   `crashkids/threads2.py` (this item's research): 1.5 seconds after `forks` first crashed, its 3 threads were alive;
   6 seconds after `Plugins.close`, when the sleeping program had long ended, one was still alive (the writer of the
   crashed run, waiting for ever). The logs review counted 6 for the same plugin over several crashes.
4. **A reader that outlives its run writes after LeafPeek's last line.** LeafPeek's line about how a run ended is
   written by `Running._say(..., after=process)` (`plugins.py:358-379`), which waits for the run's output to end for at
   most `OUTPUT_WAIT`, one second (`plugins.py:50`, `:374`). A surviving program's lines that come after that second are
   still written by `_read_errors` (`plugins.py:296-297`), after `crashed: …` or `ended (shut down)`.
5. **A closed log is opened again.** `Running.finish` closes the plugin's `LogFile` (`plugins.py:391-396`). `LogFile.emit`
   opens the file again whenever its stream is `None` (`leafpeek/host/logs.py:131-135`), and closing leaves the stream
   `None` (Python's `FileHandler.close`). So a reader's late line after `Plugins.close` reopens the file, which then
   stays open until the handler is garbage-collected (the logs item's implement round 2 comment).
6. **Ending the group later would risk signalling a stranger.** `os.killpg(pid, …)` signals whatever group has that
   number now. Once the program has been reaped and its other programs have all ended, the number is free, and the
   operating system may give it to a new, unrelated process that then starts a group of its own. Today the crash path
   reaps first (`poll()` in `running`, then `how_it_ended()` at `plugins.py:442` and `:307`), so simply adding
   `killpg` after it would carry this risk.

Checked on this Mac (scratchpad `crashkids/probe.py`): `os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)`
reports that a child has ended without reaping it (asked twice, it answers twice, and `Popen.returncode` stays
`None`); `os.killpg` on a group whose leader is such an unreaped zombie and that still has a sleeping member ends that
member; `os.killpg` on a group whose only member is the zombie leader raises `PermissionError` (the "Mac says the
second" of `plugins.py:324`); after reaping, it raises `ProcessLookupError`.

**Sweep for the same defect elsewhere.** Every `subprocess.Popen` and long-lived thread in `leafpeek/` was looked at
(`grep -rn "Popen\|threading.Thread(" leafpeek`). Only the plugin host starts programs that run for long and hands
their output to a log. `leafpeek/desktop.py:48` starts `open`, `explorer` or `notepad` to show a file; leaving the
program it opens running is intended (`desktop.py:121-126`, "left running, and nothing is said"), and its output goes to no log. The other loggers' handlers
(`core.log`, `overlay.log`) are only reached through the `leafpeek` logger, which drops them before closing them
(`logs.attach`'s `detach`, `logs.py:249-259`), so no thread holds a closed one; the closed-log guard of this item covers
them anyway.

## Goals

1. Whenever a run ends, for whatever reason, the host ends every process still in that run's process group, after
   the program itself has ended or been ended, and before it reaps the program.
2. The host never sends a signal to a process group that is not the run's own: it signals the group only while the
   run's program is not yet reaped, so the group's number cannot have been given to anything else.
3. Once LeafPeek has written its line about how a run ended (or, for a run turned off, where no such line is written,
   once that run's output has ended or `OUTPUT_WAIT` has passed after it ended), nothing more from that run is
   written to the plugin's log.
4. A `LogFile` that has been closed writes nothing more and never opens its file again.
5. When every program of an ended run has ended, none of its threads is left: the writer ends with the run, and the
   readers end when the pipes close.

## Non-goals

- **A program that leaves the plugin's process group** (one started in a session of its own, or moved to another group)
  is not reached: the host signals only the plugin's own group (goal 2). It keeps running; nothing it writes reaches
  the log (goal 3); the reader thread holding its pipe stays, silent, until it closes the pipe. Reading in a way that
  can be abandoned (a timed `select` on the pipe) would free that thread, but is a larger change to the readers for a
  case no plugin has; it can be filed separately if one ever does.
- **Windows.** Plugins are not yet run on Windows (`os.killpg` and `start_new_session` do not exist there; milestone 6,
  `docs/design.md` "Milestone 6 — Windows"). The Windows equivalent of a process group is a **job object**: the host
  creates one per run, puts the program in it at start (so its children join it), and ends the whole job with
  `TerminateJobObject`; created with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, the job also ends if the host itself dies.
  Windows keeps a process id from being reused while the host holds the process's handle, so the question of goal 2
  is answered by keeping the handle until the job is ended. This belongs to milestone 6; this item only keeps the
  code shaped so a job object can stand where the process group stands (one function ends "the run's group").
- **Changing when a plugin is asked to end, the patience it gets, the crash counting, or the texts LeafPeek writes.**
  `PATIENCE`, `OUTPUT_WAIT`, the back-off and every log text stay as they are.
- **The core's own children.** The host process itself is not changed; only plugin runs are.
- **`leafpeek/desktop.py`.** Its programs are meant to outlive the call (Problem, sweep).

## Design

### Noticing an end without reaping

`_Process.running` asks the operating system whether the program has ended without reaping it:
`os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)` is `None` while it runs. Once `Popen.returncode` is set
(the run has been reaped), `running` is false without asking. Where `os.waitid` does not exist (Windows), it falls back
to `Popen.poll()` as today. `how_it_ended()` is used only after `end()` has reaped the program, so it reads
`returncode` (it may keep calling `poll()`, which then only returns the stored code).

### Ending a run

`_Process.end(until)` becomes the one place a run ends, for every path (crash, hang, too slow, a failing step, turn
off, shut down):

1. It wakes the writer: under `_changed` it sets `_ending` and notifies, so `_write` stops waiting, closes the program's
   standard input and ends (for a run already asked to end, this changes nothing).
2. It waits, without reaping, until the program has ended (`running` is false) or `until` has passed, checking every
   20 milliseconds or less. Whether the deadline passed with the program still running is the "forced" answer, as now.
3. It ends the group: `os.killpg(pid, SIGKILL)`, only if `Popen.returncode` is still `None` (the program is not reaped,
   so the group number is the run's own), ignoring `ProcessLookupError` and `PermissionError` (no member left but
   the zombie leader). Where `os.killpg` does not exist, this step does nothing until milestone 6.
4. It reaps the program with `Popen.wait()`.

A program that is the leader of a session cannot leave its process group, and the group number cannot be given to
another process while its leader is unreaped (and not while any member lives), so step 3 can reach only the run's own
group. A second call to `end()` finds `returncode` set and signals nothing.

`Running.step` no longer works out `how_it_ended()` before `crashed()` runs. `crashed()` accepts `told` as text or as a
function it calls after `end()`, and the "stopped" case passes `process.how_it_ended` (the function), so the exit code
is read after the group has been ended. The text written stays `stopped with exit code N` or `ended by signal N`.

This adds, on a crash, one `killpg` and one `wait()` on an already ended program to the host's step: microseconds,
well inside the existing test's limit of 0.1 seconds for that step
(`tests/test_plugins.py`, `test_a_crash_noticed_on_a_step_does_not_wait_for_output_that_never_ends`).

### A run that has ended writes nothing more

Each `_Process` gets `silence()`, which, under a lock of the run's own, marks it silent. `_read_errors` writes a line to
the log only under that lock and only while the run is not silent; it keeps reading and dropping lines otherwise, so no
program ever waits on a full pipe. `Running._say(..., after=process)` calls `process.silence()` on its own thread, after
its wait for the run's output (`OUTPUT_WAIT` at most) and before it writes LeafPeek's lines, so LeafPeek's line about
the end is the last line of that run. `Running.ended` schedules this for every run it is given, also when it has no
line to write (a run that was turned off: `why == ""`, `plugins.py:411`), so a turned-off run is silenced too. Lines a
run wrote before LeafPeek's line are kept: with the group ended, the pipes close at once, and the wait for the output
rarely lasts.

### A closed log stays closed

`LogFile` gets a `closed` flag, set under the handler's own lock when `close()` runs. `emit` returns without writing or
opening anything while it is set. This holds for every `LogFile` (the core's, each plugin's, the overlay's); none is
written to after being closed on purpose today.

### Windows (milestone 6)

Step 3 of "Ending a run" is the only place that knows about process groups; at milestone 6 it becomes "end the run's
job object". Nothing else in this design depends on the platform.

## Acceptance criteria

Each is checked by the test named, in `tests/test_plugins.py` unless another file is named. The test plugins are
those of the plan: `orphans` (starts a program, which stays in the plugin's process group and starts another; both sleep 30 seconds and write
their process ids to the plugin's data folder; the first writes `| child still here` to standard error every 0.1
seconds; the plugin crashes with exit code 4 when it is sent the click `crash`, and ends politely on `goodbye`) and `escapes` (the same, but its program starts in a
session of its own, so it is not in the plugin's group, and it ends by itself after 5 seconds).

1. **A crash ends the plugin's programs.** After `orphans` crashes (exit code 4) and the step that notices it returns,
   both its programs have ended within 2 seconds (`os.kill(pid, 0)` raises `ProcessLookupError` for each; their own
   sleep is 30 seconds).
2. **No thread of the crashed run is left.** In the same test, with no further step taken (so the plugin is not started
   again), within 2 seconds no thread named `leafpeek plugin orphans` or `leafpeek log orphans` is alive.
3. **Nothing follows LeafPeek's lines.** In the same test, once `LeafPeek: starting it again in 1 seconds` is in the
   log, the log's text is the same 0.5 seconds later, and no `| child still here` line comes after the
   `LeafPeek: crashed: stopped with exit code 4` line.
4. **Ending politely ends the programs too.** After `orphans` is turned off (`turn(False)`) and, in a second test, after
   `Plugins.close()`, both its programs have ended within 2 seconds and no thread named `leafpeek plugin orphans` is
   alive; after `close()`, the log's last line ends with `LeafPeek: ended (shut down)`.
5. **The group is ended before the program is reaped.** With `os.killpg` wrapped to record calls (monkeypatched on the
   `os` module), every call made while `orphans` crashes and while `good` is shut down by `close()` is made while
   `os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)` for that run's program still answers (does not raise
   `ChildProcessError`), its number is that run's program's process id, and at least one such call is made for each.
6. **A program outside the group is not signalled, and is silent.** After `escapes` crashes: within 0.5 seconds after
   the crash line is written its program is still running (`os.kill(pid, 0)` succeeds), and over the following 1.5
   seconds no `| child still here` line is added after `LeafPeek: crashed: …`. The test never signals that program;
   it ends by itself.
7. **A closed plugin log is not opened again.** After `Plugins.close()` with `escapes` running (its program keeps
   writing for 5 seconds), 1 second later the plugin's `LogFile` has no open stream, the log's last line ends with
   `LeafPeek: ended (shut down)`, and deleting the log file then waiting 0.5 seconds does not bring it back.
8. **`LogFile` stays closed.** In `tests/test_logs.py`: a `LogFile` that wrote one line and was closed writes nothing
   when handed another (the file's text is unchanged; its stream stays `None`), and with the file deleted first, it is
   not made again.
9. **What existed still holds.** The whole suite passes, among it the `forks` test above (the step that notices the
   crash takes under 0.1 seconds, and the plugin is started again on time), the `stubborn` test (`ended forcibly; it
   did not end within 0.5 seconds`), and the `crashes` test (`crashed: stopped with exit code 1`).
10. **Rules and records.** `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` is clean; `docs/plugins.md`,
    `docs/design.md` 12.5 and the `host/manage-apps` and `host/logs` records say what goals 1 to 4 say.

## Risks

- **Ending programs a plugin meant to keep.** A plugin that starts a program to finish some work after it has ended
  would lose that program at every end, not only at a crash. Plugins are told to save before they end
  (`docs/plugins.md:173`, `goodbye`: "save and end within 2 seconds"), and nothing in the repository's plugins starts programs. Open question 1.
- **`os.waitid` on other systems.** It exists on macOS and Linux; `WNOWAIT` was checked here only on this Mac. Linux
  documents the same behaviour. Windows has neither and keeps today's code (non-goals).
- **Two threads ending one run at once.** `running` and `end()` of one run must not race with a reap on another thread:
  if the run were reaped between the `returncode` check and `waitid`, and its number given to a new child of the host,
  `waitid` would ask about that child. Today one run is handled by one thread at a time: the host's step, or the
  thread `turn(False)` starts after the run was taken from the step (`_forget`, `plugins.py:428-433`), or `close()`
  after the host's thread has stopped (`Host.stop`, `leafpeek/host/host.py:122-130`). The plan keeps it that way and says so in a
  comment on `end()`.
- **Timing in tests.** The new tests wait for processes and threads with limits of 2 seconds against sleeps of 30, so
  a pass cannot come from the sleep ending; on a loaded computer the 2-second limits might need to be longer, never
  shorter than the problem they test.

## Open questions

1. **Should a polite end (turn off, shut down) also end the plugin's programs, or only a crash?** The request names
   crashes. Recommended: every end. A program left behind after a polite end holds the same pipes, keeps the same
   threads and can write after `ended (shut down)` (Problem 2); the code is also simpler with one way to end a run.
2. **Should a reader free its thread when a program outside the group holds the pipe?** Recommended: no (non-goals); it
   writes nothing, and no plugin does this.
