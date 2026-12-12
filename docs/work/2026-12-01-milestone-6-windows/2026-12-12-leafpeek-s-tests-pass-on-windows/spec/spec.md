# Spec: LeafPeek's tests pass on Windows

The facts about Windows come from the item's comments: the first run (2026-12-12T16:22, groups A to K), the owner's rule that
system-specific code goes behind interfaces in `leafpeek/platform` (2026-12-12T17:00), notes from part 1's review
(2026-12-12T17:55), the full inventory of failures (2026-12-12T18:14, "the inventory" below; its groups are named by letter), the
cause of the debugger test's failure (2026-12-12T18:16), and plan review 1 (2026-12-12T18:37), whose accepted findings this
version carries.

## Capability changes

- **Changed** `leafpeek.capabilities/host/manage-apps`: the last sentence becomes "When a plugin ends, however it ends (...),
  every program it started that is still in its process group (on Windows, its job object) ends with it; on Windows they also
  end if LeafPeek itself is ended." Status stays Partial; gaps unchanged.
- **Changed** `leafpeek.capabilities/host/process`: the body gains "It stops when its input closes, or when asked to stop (SIGTERM;
  on Windows, Ctrl+Break, sent to a process started in a new process group), giving its plugins their time to save, and ends by
  itself within a few seconds when nobody reads its output any more." Status stays Supported.
- **Taxonomy, changed** `leafpeek.taxonomy/platform-layer`: the description becomes this sentence, written identically in part
  3's spec, since both parts add to the layer:

  > The code that differs between operating systems (finding the window, taking pictures, permissions, hotkeys, the overlay's
  > windows, opening the player's own programs, starting programs and ending them with everything they start, asking a program
  > to stop, and describing the system), behind interfaces.

  It is set once, by whichever of the two parts reaches its records step first; the other checks that the record already reads
  exactly this. No new terms: "job object" and "process group" are defined in design section 5 by this change, not registered
  vocabulary.

Contributors gain no capability record: running the test suite is not a product capability in this ledger.

## Problem

The milestone is done when the frame tests pass on Windows (design section 17, milestone 6). On the owner's Windows PC the suite
does not even start without a setting, and with one it fails 18 tests, hangs 5 and errors 1 (the inventory). The causes fall into
three kinds.

**1. Programs LeafPeek starts, and stopping LeafPeek, use POSIX-only means.** (POSIX is the family of Unix-like systems: macOS
and Linux.)

- K. A plugin's program is started in a **session** of its own (`start_new_session=True`, leafpeek/host/plugins.py:244-245), which
  on POSIX also makes it the leader of a new **process group**: a set of processes that one signal can end together. Ending a
  run kills that group with `os.killpg` (plugins.py:395-409, `_end_group`), and then waits for the program with no time limit
  (plugins.py:392, `self._program.wait()`). Windows has neither: `start_new_session` is ignored there, `_end_group` returns at
  once (`not hasattr(os, "killpg")`, :399), and a plugin that ignores `goodbye` is waited for for ever. Five tests hang and one
  fails (inventory K). Design section 12.5 already says that on Windows "a job object will do the same".
- I. `leafpeek host-process`, `browser-app` and `browser-share` stop cleanly on SIGINT and SIGTERM (host/process.py:202-203,
  tools/browser_app.py:35-36, tools/browser_share.py:216-217). On Windows `Popen.send_signal(SIGTERM)` is `TerminateProcess`: the
  program is ended at once with exit code 1 and no handler runs, so nothing is saved (three tests, inventory I).
- M. When nobody reads host-process's output, its views thread notices (writing fails) and wakes the main thread, which is
  blocked reading standard input, with `signal.pthread_kill` (process.py:124-127). Windows has no `pthread_kill`; the comment
  there assumes the process "ends when its input closes", but in the test the input stays open, so the main thread is never woken
  and the test times out after 10 s (inventory M). Plan step 1 confirms that the write does fail on Windows; it is the only path
  by which `reader_gone` is set. The views thread also writes only when the view changes (process.py:116-129), so even on the Mac
  a reader that has gone is noticed only at the next change, which may never come.
- L. A test helper asks whether a process runs with `os.kill(pid, 0)` (tests/test_plugins.py:63-71). On Windows signal 0 is
  `CTRL_C_EVENT`, so `os.kill(pid, 0)` sends Ctrl+C to every process attached to the console, pytest and its parents included; it
  ended two runs (inventory L). Its clean-up code also uses `os.getpgid` and `signal.SIGKILL` (:655-656).

These files are also on the boundary test's list of allowed system-specific sites (tests/test_os_boundary.py `ALLOWED`), with
`frames/recording.py`, which works out the system's name itself (recording.py:63-64) instead of asking the platform layer. Part
1's rule test (decision 9 of part 1's spec) says parts 2 and 3 empty that list; this part owns the sites in host/plugins.py (6
entries), host/process.py (2), tools/browser_app.py (1), tools/browser_share.py (1) and frames/recording.py (1): 11 of the 16.

**2. The tests' guard and helpers assume a Mac.**

- A. tests/conftest.py stops the run when Python's temporary folder is inside the home folder (conftest.py:199-203). On Windows the
  default (`%LOCALAPPDATA%\Temp`) always is, so today every Windows run needs `TMPDIR`, `TEMP` and `TMP` set by hand (README.md:155-160).
- E. Tests make a folder unwritable with `chmod` (test_logs.py:130, :148, :466, :483) and skip when run as root with `os.geteuid()`
  (test_market_analyzer.py:896). On Windows `chmod` sets only the read-only flag, which does not stop writing into a folder, and
  `os.geteuid` does not exist (inventory E, five tests).
- J. Tests fake the home folder by setting `HOME` (test_recording.py:30, test_logs.py:497). On Windows `Path.home()` reads
  `USERPROFILE`, so the real home folder is used and the guard rightly refuses the write (inventory J).
- The guard does not see through Windows paths written `\\?\Volume{...}\` or `\\?\GLOBALROOT\` (part 1 review round 2), unless
  `os.path.realpath`, which `_real` (conftest.py:122-129) applies before the check, already turns them into drive paths. Not yet
  known; plan step 1 finds out.
- N. A test opens `"/dev/null"` (test_plugins.py:250); test_recording.py:35 uses `"/dev/null/cannot/be/made"` as a folder that
  cannot be made, which on Windows is an ordinary path on the current drive.
- The debugger test `test_with_everything_off_the_debugger_draws_nothing_and_keeps_running` (tests/test_debugger.py:352-363) fails
  on Windows every time, because of a race in the test (comment 2026-12-12T18:16): `_handles(view)` counts every handle, and the
  `host` fixture waits only for the debugger's first drawing, not for every plugin's first panel. On Windows the market
  analyzer's first panel arrives after `before` is counted, so before = 3 (toolbar, debugger, progression) and after = 3 (toolbar,
  market, progression). The debugger itself draws nothing, as it should. No other test counts handles (`_handles` and `HANDLE`
  appear only in tests/test_debugger.py).

**3. Small portability faults in leafpeek/ and the tests.**

- D. Paths shown with the home folder as `~` use the system's separator (`logs.shown`, host/logs.py:45-48, and `_home_as_tilde`,
  :51-53), so on Windows they read `~\LeafPeekData\debug`; three tests expect `/` (inventory D).
- F. Text read and written without an encoding uses the system's default, cp1252 on the Windows PC: three sites in leafpeek/
  (tools/info.py:59, frames/debug.py:25 and :37) and about 200 in tests/ (by a rough `grep`); one test fails today (inventory F).
  Piped standard output and error of a `leafpeek` command use the same default.
- H. `cv2.imwrite` and `cv2.imread` cannot use a path with letters outside ASCII on Windows (inventory H); leafpeek/ calls them 21
  times, 19 of them outside the Mac-only probe (platform/mac/probe.py).
- G. `RecordingWriter.__init__` opens its entries file (recording.py:53) and then writes the header (:57); when that write fails
  the file stays open, and on Windows an open file cannot be deleted, so the clean-up `shutil.rmtree(..., ignore_errors=True)`
  (frames/clips.py:117, :216) leaves the folder behind (inventory G, not yet confirmed: plan step 1).
- Not a test failure but seen in the first run (I): `browser-share` prints a traceback when a reader drops its connection, because
  Windows reports it as `ConnectionResetError` (WinError 10054).

## Goals

1. `pytest` passes on Windows with no per-test time limit and no temporary-folder setting, with the live and Mac-only tests
   skipped as on any computer without them.
2. The Mac suite keeps passing, and the test guard is not loosened anywhere.
3. Every system-specific thing this part touches is behind an interface in `leafpeek/platform/`, chosen without the core asking
   which system it runs on; the boundary test's list keeps only part 3's sites (desktop.py and host/logs.py).
4. No code in leafpeek/ waits for a program, a thread or a pipe without a time limit.
5. No test can send a console control event to the console it runs in.

## Non-goals

- `desktop.py` (opening files and folders) and `host/logs.py` (the log's first line): part
  .../2026-12-12-overlay-and-leafpeek-run-on-windows, which also owns `leafpeek run` and the overlay on Windows, and wiring stop
  requests into `leafpeek run` (decision 1, "For part 3").
- `OPENBLAS_NUM_THREADS` for plugin processes: its own item
  (.../2026-12-12-plugins-on-windows-decide-whether-leafpeek-limits-numpy-s-openblas-threads-for-plugin-processes-and-document),
  since it changes what third-party plugins get on Windows and needs docs/plugins.md. The core's own process is part 3's.
- Further forms for the boundary test (`__import__("ctypes")`, star imports, aliases by assignment, more one-system modules and
  names, and the rest listed in the comment of 2026-12-12T17:55): none is needed for a Windows failure, so they move to the
  separate item about the rules checks.
- A LeafPeek server on Windows; the server's containers are Linux (design 14.4).
- Linux beyond what the POSIX implementation gives for free: no test runs on Linux in this part.
- Tests that skip on Windows today because they need a file without read permission (test_settings.py:672, :693): they stay
  skipped there, with their reason, since an unreadable file is not part of any failure here.

## Design

### 1. Two platform interfaces: child processes and stop requests

Terms used below:

- A **job object** is Windows' way of grouping processes: every process assigned to a job, and every process those start, belongs
  to it, and `TerminateJobObject` ends them all. With the limit `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, Windows also ends them all
  when the last handle to the job is closed, which happens by itself if the program that made the job ends for any reason.
- A **console control event** is how a Windows console tells its programs about Ctrl+C (`CTRL_C_EVENT`) or Ctrl+Break
  (`CTRL_BREAK_EVENT`). Python turns them into `SIGINT` and `SIGBREAK`. A program can send one with `GenerateConsoleCtrlEvent`
  (Python's `os.kill(pid, CTRL_BREAK_EVENT)`), but only to programs attached to its own console: Ctrl+Break to one **console
  process group** (a program started with `CREATE_NEW_PROCESS_GROUP`, and what it starts), Ctrl+C always to the whole console.
- **Reaping** a finished program is collecting its exit code (`wait`); on POSIX its process number may be given to another
  program only after that.

**Decision: two interfaces in `leafpeek/platform/base.py`, beside the capture ones.**

```python
class Child(ABC):
    """A program LeafPeek started, with every program it starts."""
    pid: int
    stdin: BinaryIO | None; stdout: BinaryIO | None; stderr: BinaryIO | None   # the pipes asked for, always binary
    @property
    def returncode(self) -> int | None: ...       # its exit code, once reaped by wait()
    def running(self) -> bool: ...                # whether the program itself still runs; never reaps it
    def wait(self, timeout: float) -> int | None: ...  # reaps it; None if it still runs after `timeout` seconds. No default
    def end_all(self) -> bool: ...                # ends every program still in its group, itself too; safe to repeat.
                                                  # False only when the group could not be ended (below)
    def ask_to_stop(self) -> None: ...            # the system's polite request; only for a child started stoppable

class Processes(ABC):
    def start(self, command: Sequence[str], *, cwd=None, env=None, stdin=None, stdout=None, stderr=None,
              stoppable: bool = False) -> Child: ...

class StopRequests(ABC):
    def handle(self, handler: Callable[[], None]) -> None: ...   # every way this system asks this program to stop; main thread only
    def ignore(self) -> None: ...                                 # from now on they are ignored
```

The pipes are binary only; a caller that wants text wraps them with `encoding="utf-8"` itself (decision 7). Plugins' pipes are
already handled as bytes (plugins.py writes `json.dumps(...).encode()`).

**The order every caller uses, on both systems: `end_all()` before `wait()`.** On POSIX the group may be signalled only while
the program is unreaped, so ending the group must come first; Windows follows the same order so that one caller works on both,
and `tests/test_processes.py` tests that order on both. A caller that waits for a program to end by itself first asks
`running()`, which never reaps.

**POSIX implementation** (`leafpeek/platform/posix.py`, for macOS and Linux):

- `start`: `subprocess.Popen(..., start_new_session=True)`, as plugins.py does today: the child leads a new session and process
  group, so the terminal's Ctrl+C reaches only LeafPeek, which then says goodbye to its plugins.
- `running`: today's `os.waitid(..., WEXITED | WNOHANG | WNOWAIT)` (plugins.py:264-275), which asks without reaping.
- `end_all`: today's `_end_group` (plugins.py:395-409): `os.killpg(pid, SIGKILL)` only while the program is unreaped, so the
  group's number cannot be another program's, and `True`. Two other cases:
  - LeafPeek reaped it itself (its own `wait` set `returncode`): nothing is signalled, and it returns `True` quietly, with no
    warning. This happens only when `end_all` is repeated after the `wait` that follows it.
  - Something else reaped it (`waitid` raises `ChildProcessError`): nothing is signalled, and it returns `False`; plugins.py then
    logs today's warning ("had already been collected by something else, so the programs it started were not ended", :404),
    which names the plugin, something the platform layer does not know.
- `ask_to_stop`: `Popen.send_signal(SIGTERM)` (which does nothing once the program is reaped).
- `StopRequests.handle`: `SIGINT` and `SIGTERM`; `ignore`: both to `SIG_IGN`.

**Windows implementation** (`leafpeek/platform/win/processes.py`, with the kernel32 declarations in a new
`leafpeek/platform/win/_jobs.py`, so that `_system.py` keeps its promise that every function there asks about a window or the
screen):

- `start`: `subprocess.Popen` with `creationflags`, then a new job object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` and
  `JOB_OBJECT_LIMIT_BREAKAWAY_OK`, and `AssignProcessToJobObject` on the program's process handle (`Popen._handle`). If
  assigning fails, the program is killed, waited for (5 s at most) and the job closed, and `start` raises `OSError` naming
  Windows' error, so a plugin that cannot be put in a job is reported as one that could not start.
  - Not stoppable (plugins): `CREATE_NO_WINDOW`. The program gets no console window and does not share LeafPeek's console, so
    Ctrl+C and Ctrl+Break pressed in LeafPeek's console, or sent to it, never reach it, which is what a session of its own gives
    on POSIX. A plugin is therefore never stopped by a console event: it is asked with `goodbye` and, failing that, ended with
    its job. Plan step 1 checks whether a console program that such a plugin starts opens a window of its own; if it does, `start`
    uses `CREATE_NEW_CONSOLE` with the new console's window hidden (`STARTUPINFO` with `SW_HIDE`) instead, which equally keeps
    LeafPeek's console events away, and the implement record says which was chosen.
  - Stoppable (host-process and browser-app in the tests, and any program LeafPeek must be able to ask): `CREATE_NEW_PROCESS_GROUP`
    and LeafPeek's own console, so that `ask_to_stop` can reach it (below).
  - The two are never combined: a program with no share in LeafPeek's console cannot be sent Ctrl+Break, so `stoppable=True`
    never adds `CREATE_NO_WINDOW` or `CREATE_NEW_CONSOLE`.
- `running`: `Popen.poll() is None`. The `Popen` holds the process handle, so its number cannot be reused while LeafPeek asks.
- `end_all`: `TerminateJobObject(job, 1)`, then the job handle is closed; always `True`. Safe to repeat and after the program
  ended (the job still ends anything the program left behind).
- `ask_to_stop`: `Popen.send_signal(CTRL_BREAK_EVENT)`.
- `StopRequests.handle`: `SIGINT` (Ctrl+C) and `SIGBREAK` (Ctrl+Break, and `CTRL_BREAK_EVENT` from another program); `ignore`:
  both to `SIG_IGN`.

**`ask_to_stop` on a child not started stoppable raises `ValueError` on every system**, so code written on a Mac cannot depend on
something Windows cannot do.

**Programs that leave their group on purpose.** On POSIX any program can start another in a new session, which the host then
does not end (the `escapes` test plugin; docs/plugins.md:134 promises this). The job allows the same on Windows
(`JOB_OBJECT_LIMIT_BREAKAWAY_OK`: a program started with `CREATE_BREAKAWAY_FROM_JOB` is outside the job), so the two systems
promise the same thing: what stays in the group ends with the plugin, and what leaves on purpose does not. Whether breakaway works
when LeafPeek itself runs inside another job (Windows Terminal and some editors put their programs in one) is checked in plan
step 1; if it does not, the `escapes` tests are skipped on Windows with that reason, and docs/plugins.md says so.

**The moment between start and assignment.** The program starts running inside `Popen`, before it is assigned to its job, and a
program it started in that moment would be outside the job. Closing that gap is possible with documented functions only: create
the program suspended (`CREATE_SUSPENDED`), assign it, then resume its first thread (`ResumeThread`). But `subprocess.Popen`
closes the first thread's handle before it returns, so this means calling `CreateProcessW` ourselves in place of `Popen`, and
redoing what `Popen` does for us: the pipes, which handles the child inherits, and quoting the command line. **Decision: accept
the gap, documented, and keep `Popen`.** Reasons: the gap runs from the moment the child starts until `AssignProcessToJobObject`
returns, which plan step 1 measures from just before `Popen` is called (expected a few milliseconds at most), while any program
needs its loader to finish before it can start another; plugins written with LeafPeek's kit are Python, which takes tens of
milliseconds to start; and a program in that gap is no worse off than one that leaves on purpose, which is allowed anyway.

**What this gives that POSIX does not**: with `KILL_ON_JOB_CLOSE`, a plugin's programs end even when LeafPeek is ended by force
(Task Manager), since Windows closes LeafPeek's handles. On POSIX they end when they notice their input has closed. The capability
says so.

**Decision: stop requests on Windows are Ctrl+Break (`CTRL_BREAK_EVENT` to a child started with `CREATE_NEW_PROCESS_GROUP`), not
a stop message on standard input.** Reasons:

- It reaches programs that read nothing on standard input (`browser-app`, `browser-share`) without giving them an input they
  must watch, and a person can send it from the keyboard (Ctrl+Break), as Ctrl+C or `kill` can be sent on a Mac.
- `host-process`'s standard input carries its binary protocol, and closing it already stops it cleanly (docs/displays.md:112);
  a second stop message there would add a message kind to the protocol and would not help a writer that is itself stuck.
- Python handles it with its own `signal.SIGBREAK`, so no Windows function is declared for it.

Its limit: the sender must share the child's console. Every sender today does (the tests, and a person or script in a console);
a program with no console that starts LeafPeek can still stop `host-process` by closing its input. Docs/displays.md says so.
Windows PowerShell 5.1 itself does not end on Ctrl+Break: it stops the running program's pipeline and enters its debugger, showing
a `[DBG]:` prompt, where typing `q` gives the window back (plan step 1, comment 2026-12-12T18:55); the program is still
sent `SIGBREAK` and stops as it should.

**Decision: no "wake the main thread" in the interface.** It was needed only because host-process's main thread blocks reading
standard input (decision 4 removes that). `browser-app` and `browser-share` already wait with `stop.wait(0.5)` and `stop.wait(1.0)`
in a loop on the main thread, during which Python runs signal handlers on Windows as well, so they need only `StopRequests`.

**How the core gets them, without asking which system it is.** `leafpeek/platform/__init__.py` gains:

- `processes() -> Processes` and `stop_requests() -> StopRequests`, each made once and kept, chosen inside the platform layer by
  `os.name == "nt"`. They are separate from `current()` because `current()` needs the capture packages (pyobjc, PyWinRT) and
  supports only macOS and Windows, while starting plugins is needed by `host-process` on a Linux server with no capture at all;
  neither imports a capture package.
- **Describing the system: one way, here, for both parts.** `system_name() -> str`: `here()` ("mac" or "windows"), or the
  system's own name in lower case ("linux"). `system_details() -> str`: the system's name, version and processor as a person
  reads them, "macOS 26.1 (arm64)" on a Mac (from `platform.mac_ver()` and `platform.machine()`), and `platform.platform(terse=True)`
  with the processor elsewhere ("Windows-11 (AMD64)"); the choice is made inside the platform layer. These are exactly the
  words that follow "on" in today's log line (host/logs.py:62-65), so part 3 builds the line on `system_details()` (with Python's
  version from `sys.version_info`, which is not system-specific) and adds no `describe()` of its own; the line is unchanged on the
  Mac. `frames/recording.py` writes `system_name()` as the header's `platform` (unchanged on every system) and `system_details()`
  as its `os`. That changes the header's `os` text from `platform.platform()`'s ("macOS-26.1-arm64-arm-64bit" on a Mac) to
  "macOS 26.1 (arm64)", and likewise on Windows: a deliberate change. Nothing in leafpeek/ or tests/ reads that field (`grep -rn '"os"' leafpeek tests`),
  and recordings already made keep theirs.

**For part 3** (written here so that part 3's spec builds on it, not decided here):

- Stopping `leafpeek run` gracefully is part 3's: it calls `stop_requests().handle(...)` in tools/run.py. This part provides the
  interface and tests it with host-process, browser-app and browser-share.
- Python runs stop handlers only on the main thread, and only between Python operations. The overlay's message loop on Windows
  must therefore return to Python at least every fraction of a second (a timer, or waiting for messages with a time limit), or
  Ctrl+C and Ctrl+Break do nothing until it does.
- `desktop.py`'s one `subprocess.Popen` (desktop.py:48) is the only start left outside the platform layer after this part; part 3
  moves it to `processes().start` (decision 2). A program the player keeps after LeafPeek ends, such as the editor started for
  "edit", must not be in a job with kill on close; if part 3 needs a start that is not tied to LeafPeek, it adds that option to
  `Processes`, with its Windows and POSIX meaning.

### 2. Never wait without a limit

- `Child.wait` has no default timeout, so every caller names one.
- `_Process.end` (plugins.py:376-393) keeps today's order: wait for the program to end by itself until `until`, asking `running()`
  (which never reaps); then `end_all()`; then `wait(ENDED_WAIT)` with `ENDED_WAIT = 5` seconds. When `end_all()` returns `False`,
  today's "already collected" warning is logged. When `wait(ENDED_WAIT)` returns `None` (killed, and still running 5 seconds
  later, so the system could not end it), a warning naming the plugin is logged once, the program is left, and the host goes on;
  `how_it_ended` then says "could not be ended: still running 5 seconds after it was ended" rather than an exit code. Before, the
  host could hang for ever here.
- `Plugins._say`'s thread joins the previous one (plugins.py:458, `previous.join()`) with a limit of `OUTPUT_WAIT + 1` seconds.
  The previous thread itself waits at most `OUTPUT_WAIT` for output, so the limit is reached only if writing to the log is stuck;
  then this thread writes its lines anyway, and only their order relative to the stuck lines is lost.
- host-process's three waits (decision 4) each have a limit: the main thread waits in steps of 0.2 s; the wait for a message being
  handled before `host.stop()` is at most 5 seconds; closing the output cannot block behind a stuck write.
- **The start rule**, a test in tests/test_os_boundary.py over leafpeek/: `subprocess.Popen` is a site anywhere outside
  `leafpeek/platform/`, so every program LeafPeek starts goes through `Child`, whose `wait` has no default; `subprocess.run`,
  `call`, `check_call` and `check_output` without `timeout=` are sites too. The rule has one allowed site, desktop.py:48, marked
  "part 3" like the entries of `ALLOWED`; part 3 removes it. Today there is no other (`grep` of leafpeek/: plugins.py:244, which
  this part moves, and desktop.py:48; desktop.py:124's `subprocess.run` has `timeout=WAIT`).
- In the tests, every wait for a program has a limit: `killed.wait()` (test_browser_share.py:205), `program.wait()`
  (test_plugins.py:649) and `subprocess.run` in test_cli.py:19 gain one, so a hang fails one test rather than the whole run.

**Deliberate changes on the Mac.** These change code that works on the Mac today, on purpose, and are reviewed as such: plugins
start through `Child` (decision 1); `_Process.end`'s last wait and `_say`'s join are bounded (above); host-process reads its input
on a thread of its own, writes its view at least every 2 seconds, and bounds its stop (decision 4); `leafpeek.cli.main` sets
standard output and error to UTF-8 (decision 7); `tools/moments.py:57` and `tools/build_templates.py:169`, which ignore a failed
`cv2.imwrite` today, raise `OSError` through `pictures.write` (decision 7); the recording header's `os` text (decision 1). The
implement record lists each, with the Mac test that covers it.

### 3. L: no console control events from the tests

- The interface's `Child.running()` answers for programs LeafPeek started (`Child.pid` is not needed for that). Tests about a
  plugin's own program use it.
- Tests about programs a test plugin started itself (known only by the number they wrote in a file, such as the `orphans`
  plugin's) need "is process N running". **That is not on the interface**: on Windows it needs a process handle from a number,
  which is `OpenProcess`, a name the rules check forbids anywhere in leafpeek/ (design section 2), and a framework function that
  asks about any process by number is exactly what the rules keep out. So it is a test helper, `alive(pid)` in a new
  `tests/system_help.py`: `os.kill(pid, 0)` on POSIX, and on Windows `tasklist /FI "PID eq <n>" /FI "IMAGENAME eq python.exe" /FO
  CSV /NH` (a Windows program, no forbidden name, no signal), true when the number is listed. Every program the tests start this
  way is Python, so filtering on the image name too means a number that Windows has already given to some other program reads as
  not running. It is used only on numbers the tests' own programs wrote.
- **Decision: the boundary rule does not scan tests/ wholesale**, because tests legitimately differ by system (skip markers,
  `tests/test_win_*.py`, the helpers below), and an allow-list of them would say nothing. Instead a narrow rule over every `.py`
  under tests/ (test plugins included), in tests/test_os_boundary.py, reads each file's syntax tree (not its text, so a comment or
  a string that mentions a name is not found) and fails when:
  - `os.kill` is used anywhere but `tests/system_help.py`;
  - the name `CTRL_C_EVENT` is used anywhere (it is never safe to send);
  - a method `send_signal` is called anywhere (tests stop a program with `Child.ask_to_stop`, or `kill`/`terminate`, which on
    Windows send no console event; `send_signal(0)` would send Ctrl+C to the console).
- The process-group tests of test_plugins.py (the spies on `os.killpg` at :535-570 and :601-659) test the POSIX implementation;
  they move to patching `leafpeek.platform.posix.os.killpg` and are skipped on Windows. Windows gets its own tests of the job
  (decision 8).

### 4. M and I: host-process reads its input on a thread of its own

**Decision:** `Process.run` (process.py:146-164) reads and handles messages on a thread of its own, and the main thread waits for
"ended" (`threading.Event.wait(0.2)` in a loop). "Ended" is set when the input closes or breaks, when a write fails because
nobody reads the output (`reader_gone`, set by the views thread or the reader), or when a stop is requested (the handler given to
`stop_requests().handle` sets `signalled` and "ended"). Exit codes are unchanged: 2 when nobody reads or a message is wrong, 130
when asked to stop, otherwise 0.

Reasons: Python runs signal handlers only on the main thread and only between operations; a main thread blocked reading a pipe
on Windows never runs them, and no POSIX signal exists there to break the read. A main thread that only waits in short steps runs
them on both systems, so neither `pthread_kill` nor any Windows equivalent is needed, and M and I have one fix.

Details that keep it correct:

- **Its own input object.** The reader thread reads through `os.fdopen(os.dup(0), "rb")`, a file object of its own over a
  duplicate of standard input's descriptor, sharing no lock with `sys.stdin`. A daemon thread still blocked reading
  `sys.stdin.buffer` at exit can stop Python's shutdown with "could not acquire lock for <stdin>"; this object is referred to only
  from the reader thread, so Python's shutdown never tries to close it.
- **A reader that has gone is noticed within 2 seconds.** **Decision: the views thread writes the view at least every
  `KEEP_ALIVE = 2` seconds, even when it has not changed**, rather than stating that a reader's going is noticed only at the next
  change. It is the same `V` message readers already handle, so the protocol gains no message kind; docs/displays.md's table says
  "whenever it changes, at most 10 times a second, and at least every 2 seconds". A failed write sets `reader_gone` and "ended".
  The test of M checks that host-process ends with 2 within 10 s while its input stays open and the view does not change.
- **No message is being handled while the host stops.** `run` sets "stopping", then waits at most 5 seconds for the message being
  handled to finish; messages read after "stopping" are dropped. If one is still being handled after 5 seconds (a plugin page
  that cannot be read, say), `run` logs a warning ("a message was still being handled after 5 seconds; stopping anyway") and
  returns; `_run` then calls `host.stop()`, and any error the reader thread meets after "stopping" is dropped. A test makes
  `handle` block (a stand-in) and checks the warning and the exit code. (`host.stop()` is `_run`'s, after `run` returns; the
  request-to-stop tests, which find the plugins' saved files, cover it. Corrected in review round 1.)
- **Closing the output cannot block.** Today `out` is a buffered writer (process.py:192) and `out.close()` (:212) waits for its
  lock, which a views write stuck on a full pipe holds for ever. `out` becomes unbuffered (`buffering=0`, with `closefd=False`
  over the duplicated descriptor, so Python's shutdown never closes it either), and `_write` writes each message whole in a loop
  under `Process`'s own lock. At the end `_run` takes that lock with a limit of 1 second: if it gets it, it closes the descriptor
  with `os.close`; if not (a write is stuck because the reader neither reads nor closes), it leaves the descriptor to the operating
  system, which closes it when the process ends and so ends the stuck write. docs/displays.md's sentence "or the process may wait
  for it forever" changes to say the process ends anyway, without its last view.
- `stop_asked` (process.py:131-135) no longer raises `KeyboardInterrupt`; `waiting` goes away.
- `_run` (process.py:190-212) calls `stop_requests().handle(process.stop_asked)` and, after `host.stop()`,
  `stop_requests().ignore()`.

`browser-app` and `browser-share` call `stop_requests().handle(stop.set)` and `ignore()` in place of their `signal.signal` loops.

Both HTTP servers (`browser_share.Share` and `host/web_page.serve`) treat a reader that has gone (`ConnectionError`: broken pipe,
reset or aborted, which Windows reports as `ConnectionResetError`) as ordinary and print nothing for it.

### 5. Test helpers and the guard

- **A, the temporary folder.** **Decision: on Windows, conftest chooses a folder outside the home folder by itself; elsewhere it
  keeps refusing.** In `pytest_configure`, before `getbasetemp()` is first called, when `os.name == "nt"` and
  `tempfile.gettempdir()` is inside the home folder, conftest uses `<system drive>\Temp\leafpeek-tests` (from `SystemDrive`,
  made if missing), sets `tempfile.tempdir` and `TMPDIR`, `TEMP` and `TMP` in its own environment, so pytest's base folder and
  every program the tests start use it. If it cannot be made, the run stops with today's message naming `TMPDIR`. A folder the
  person set outside home is used as it is. On a Mac a temporary folder inside home is the person's own setting, and stays
  refused. Reasons: the folder is the one the README's workaround already uses on the owner's PC; it is outside every protected
  folder, so the guard is unchanged; and the default case on Windows then needs nothing. pytest's `--basetemp` still overrides.
  **Cleaning it**: at the start of each run, conftest deletes everything earlier runs left in the folder it chose, except pytest's
  own `pytest-of-<user>` folder (pytest already keeps only its last three runs there), so files left by programs the tests
  started do not pile up. It deletes only in a folder it chose itself, never in one the person set.
- **E, an unwritable place.** `tests/system_help.py` gains `unwritable(path)`, a context manager that makes an existing folder or
  file unwritable and puts it back after.
  - On POSIX: `chmod` (folder read and enter only, file read only), and `pytest.skip` when the tests run as root, who may write
    anyway.
  - On Windows: an access-control entry denying the current user only the rights that writing needs, not the broad `(W)`, and
    applying to the named place only (no `(OI)(CI)`, so the entry is not passed to files already inside): for a folder
    `icacls <path> /deny *<SID>:(WD,AD)` (no new file, no new folder inside it); for a file `icacls <path> /deny *<SID>:(WD,AD)`
    (no writing, no appending). The SID comes from `whoami /user`. It is removed after with `icacls <path> /remove:d *<SID>`. A
    deny entry stops writing for administrators too, unlike `chmod` for root. Plan step 1 checks that, with the folder entry,
    reading a file inside, listing the folder and rewriting a file already inside all still work, and creating a file fails; and
    with the file entry, reading works and writing fails. A test that needs a file already inside the folder to be unwritable as
    well marks that file too.
  - Used by every test that makes a place unwritable today: test_logs.py (the four of inventory E; the two programs of their own
    get the folder made unwritable by the test before they start, not by their own `chmod`), test_market_analyzer.py:880-917,
    and the two "read-only folder" tests skipped on Windows today (test_settings.py:541, test_host_settings.py:325), which then
    run on Windows too.
- **J, the home folder.** A conftest fixture `fake_home(tmp_path, monkeypatch)` sets both `HOME` and `USERPROFILE` to
  `tmp_path / "home"` (made) and returns it. Setting both needs no branch: POSIX reads `HOME`, Windows `USERPROFILE`, each
  ignores the other. test_recording.py:30 uses it; test_logs.py:497 sets both in the program's environment. Every test that sets
  `HOME` is found by `grep -rn '"HOME"' tests` (two today).
- **The guard and `\\?\` paths.** Plan step 1 checks whether `os.path.realpath` (used by `_real` before every check) turns
  `\\?\Volume{GUID}\...` and `\\?\GLOBALROOT\Device\HarddiskVolumeN\...` spellings of a protected folder into its drive path.
  If it does, a test in test_conftest.py shows a write through each spelling refused, and nothing else changes. If it does not,
  `_plain` treats every `\\?\` or `\\.\` path other than a drive (`\\?\C:\`), `UNC`, or the null device (`\\.\nul`) as protected,
  so such writes are refused rather than let through, and the same tests show it. Either way the guard only becomes stricter.
- **N.** test_plugins.py:250 opens `os.devnull`; test_recording.py:35's folder that cannot be made becomes one under an ordinary
  file in `tmp_path`, which cannot be made on any system.

### 6. D: shown paths use the system's separator

**Decision: the system's own separator; the tests build their expectations with `Path`.** `_home_as_tilde` replaces only the home
folder's prefix inside free text (a log line, an error message): it cannot tell where a path in that text ends, so it cannot
safely turn the rest of the path's `\` into `/`, and always-`/` would give `~/LeafPeekData\debug`. A Windows path with `\` is also
what a person pastes into Explorer or PowerShell after replacing `~`. test_logs.py:88-89 already expects this
(`str(Path("~/LeafPeekData"))`). The three failing tests (test_desktop.py:211-213, test_run.py:113-114, test_logs.py:255) change
to the same form; no code in leafpeek/ changes.

### 7. F, H, G: encoding, pictures, closing before deleting

- **F. UTF-8 everywhere, written out.** **Decision: every text read or write in leafpeek/ and tests/ names `encoding="utf-8"`,
  enforced by a test; no reliance on `PYTHONUTF8` or `PYTHONIOENCODING`.** A player's Windows has no such setting, so leafpeek/
  must not need it, and a test run with it set would hide exactly those faults; tests follow the same rule so that a
  contributor's run does not depend on a setting either. The three sites in leafpeek/ (tools/info.py:59, frames/debug.py:25,
  :37) and every site in tests/ gain it.
- **Piped output.** `leafpeek.cli.main` calls `sys.stdout.reconfigure(encoding="utf-8")` and the same for `sys.stderr` first
  thing, so every `leafpeek` command writes UTF-8 to a pipe or a file on every system. Tests that start `leafpeek` and read its
  text output therefore need no `PYTHONIOENCODING`, which would hide a fault here; they decode the output as UTF-8. A test starts
  `python -m leafpeek` with a command that prints a letter outside ASCII, with its output piped and no such setting, and checks
  the text. A small Python program a test writes for itself writes UTF-8 itself if it prints such letters. (Plugins keep the
  `PYTHONUTF8=1` that plugins.py gives them, :245: that is a plugin's own process, not LeafPeek's.)
- **The encoding rule.** Written down here, before plan step 7 builds it. A test in tests/test_os_boundary.py reads the syntax tree
  of every `.py` in leafpeek/ and tests/ and finds:
  - a call of a method named `read_text` or `write_text` without `encoding=`;
  - a call of the built-in `open` (the bare name) whose mode (second positional argument, or `mode=`) is missing or a string
    constant without `b`, without `encoding=`;
  - a call of a method named `open` (`path.open(...)`) without `encoding=`, when its first positional argument or `mode=` is a
    string constant made only of the letters `r`, `w`, `x`, `a`, `t` and `+`. So `path.open("w")` is found, and
    `path.open("rb")`, `webbrowser.open("http://...")`, `Image.open(path)` and `tarfile.open(name)` are not. A method `open` with no
    argument is not found either (amended during the build, plan step 7): in this repository every such call is LeafPeek's own
    (a settings file's, a frame input's), which takes no encoding;
  - a call with `text=True` or `universal_newlines=True` without `encoding=`;
  - in tests/ only, the string `"PYTHONIOENCODING"` anywhere.

  It does not find, and its docstring says so: a mode held in a variable or built at run time; `os.fdopen`, `io.TextIOWrapper`,
  `codecs.open`; `tempfile.TemporaryFile`, `NamedTemporaryFile` and `SpooledTemporaryFile` in a text mode (`"w"`, `"w+"`);
  `gzip.open`, `bz2.open` and `lzma.open` in `"rt"` or `"wt"`. Plan step 7 greps for each of these by hand once and fixes any it
  finds.
- **H. Pictures through Python's own file calls.** A new module `leafpeek/frames/pictures.py` with `read(path, flags=IMREAD_COLOR)`
  (`np.fromfile` and `cv2.imdecode`; `None` when the file is missing, empty or not a picture, as `cv2.imread` returns) and
  `write(path, pixels)` (`cv2.imencode(".png" or the path's suffix)` and a Python write; raises `OSError` when either fails).
  Every `cv2.imread` and `cv2.imwrite` on a path in leafpeek/ (21 sites; `grep -rn "cv2.imwrite\|cv2.imread" leafpeek`) uses
  them; the callers that tested `cv2.imwrite`'s `False` (recording.py:93, tables/seen.py:144, frames/debug.py:22 and :34) catch
  `OSError` in the same place with the same handling. Two callers ignore a failed write today (tools/moments.py:57,
  tools/build_templates.py:169); they will raise `OSError` instead, a deliberate change on every system: both are developer
  commands, and a contact sheet or template that silently was not written is worse than an error. The Mac-only probe
  (platform/mac/probe.py) is changed too, so the rule has no exception. A test fails when `cv2.imread` or `cv2.imwrite` appears in
  leafpeek/ outside pictures.py. Writes now pass the guard's audit hook as ordinary file writes; conftest's `cv2.imwrite` wrapper
  stays for tests that call it.
- **G. Close before deleting.** `RecordingWriter.__init__` closes its file and re-raises when anything after opening it fails, so
  the clean-ups at clips.py:117 and :216 can remove the folder on Windows. Sweep: every `shutil.rmtree` clean-up after a failure in
  leafpeek/ (clips.py:117, :130, :166, :216) is checked to run only after every file in that folder is closed; plan step 1
  confirms the open handle is the cause.

### 8. Tests of the interfaces

`tests/test_processes.py`, run on every system against `platform.processes()` and `platform.stop_requests()` (no fakes; small
Python programs made by the test):

- a child that starts a grandchild: `end_all()` then `wait(5)` ends and reaps both (the grandchild's number from a file, checked
  with `alive`) within 2 s; this order is the one every caller uses, and is tested on both systems;
- `running()` is false once the program has ended by itself, before `wait`; `wait(0.1)` is `None` while it runs and the exit code
  after; `end_all()` after the program has ended by itself, before `wait`, still ends the grandchild;
- POSIX only: `end_all()` repeated after `wait` returns `True` and logs nothing; with the program reaped by something else (the
  test calls `os.waitpid` on it), `end_all()` returns `False`;
- a stoppable child whose program calls `stop_requests().handle(...)`, writes a file in its handler and exits 130: after
  `ask_to_stop()`, exit 130 and the file is there; `ask_to_stop()` on a child not stoppable raises `ValueError`;
- a grandchild started outside the group on purpose (a new session on POSIX, `CREATE_BREAKAWAY_FROM_JOB` on Windows; the test
  program chooses by system) is still running after `end_all()`;
- Windows only: a program that started a child through the interface, itself ended with `Popen.kill()` (`TerminateProcess`, so
  nothing of its own runs), leaves no grandchild running after 2 s (`KILL_ON_JOB_CLOSE`);
- the platform functions: `processes()` is the POSIX implementation on a Mac and the Windows one on Windows; `system_name()` is
  `here()` on both; `system_details()` on a Mac starts with "macOS " and ends with the processor in brackets.

In tests/test_plugins.py: a plugin that ignores `goodbye` and cannot be ended (a stand-in `Child` whose `wait` always returns
`None`) gives the `ENDED_WAIT` warning once, `how_it_ended` says it could not be ended, and the host goes on.

`tests/plugins/escapes/main.py` starts its program outside the group by system: `start_new_session=True` on POSIX,
`creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB` on Windows (a test plugin stands for someone else's program, which may
differ by system).

### 9. The debugger test

**Decision: the test compares which plugins have a handle, before and after, not how many handles there are.** A handle button
carries no owner, so a plugin's handles are worked out by giving `Display` that plugin's view on its own:
`has_handle(view, name)` is true when `Display([p for p in view["plugins"] if p["name"] == name]).now()` contains a `Button` with
the text `HANDLE`, beyond the toolbar's own handle, which `Display([]).now()` already draws (amended during the build: the toolbar's handle made every plugin seem to have one). `before` is the set of plugin names for which it is true. The test then asserts that `"debugger"` is in
`before` and not in the set after, and that every other plugin in `before` is still in the set after. A plugin whose first panel
arrives late (the market analyzer on Windows) may join the set after; that no longer matters. This is sturdier than waiting for
every plugin's first panel, which would tie the test to every plugin's timing. Only tests/test_debugger.py counts handles, so no
other test changes.

### 10. Captures named by the repository belong to one computer

Found during the build (plan step 1): `tests/test_capture_names.py` skips when none of the captures the repository names is in
the data folder, and otherwise reports every missing one. The Windows PC now holds one capture of its own, so the test there
reports every Mac capture as missing. **Decision: each capture the repository names belongs to the computer it was made on.**
Captures are made on the Mac unless listed in `WINDOWS_CAPTURES`, a list in tests/test_capture_names.py. It begins with
`capture-20261212-133543`, the Windows PC's shop capture, which part 4's comment names (amended during the build: the list was
first to begin empty). The test checks only the names belonging to `platform.here()`'s computer, and
skips with a reason when none of those is in the data folder. Where a capture is present, its recording header's `platform`
must agree with the list, so a wrong entry is caught. Built in plan step 6.

### Sweep

Each kind of fault was looked for across the repository, not only where a test failed: process starts and waits (`grep -rn
"subprocess\.\|\.wait()\|\.join()\|communicate(" leafpeek tests`), signals (`grep -rn "signal\.\|os\.kill" leafpeek tests`),
`chmod` and `geteuid` in tests, `HOME`, `/dev/null`, text without an encoding, `cv2.imread`/`imwrite`, and handle counting, with
the counts given above. The test rules of decisions 2, 3 and 7 keep each from coming back.

## Acceptance criteria

1. On the Windows PC, in a new PowerShell console with none of `TMPDIR`, `TEMP` or `TMP` changed from Windows' defaults,
   `.venv\Scripts\pytest` (no `--timeout`, no other option) finishes with exit code 0; the only skips are live tests
   (`LEAFPEEK_LIVE`), tests that need the owner's recordings, and tests marked Mac-only or POSIX-only, each with its reason. The
   implement record lists the counts and every skip reason.
2. On the Mac, `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` is clean.
3. `ALLOWED` in tests/test_os_boundary.py holds only the entries for desktop.py and host/logs.py, and both of its tests pass.
4. Shown on made-up source, and passing on the repository: the tests rule of decision 3 finds `os.kill` outside
   tests/system_help.py, any `CTRL_C_EVENT` and any `send_signal`, and not those words in a comment or a string; the encoding rule
   of decision 7 finds each form it lists and none of the examples it lists as not found; the picture rule finds `cv2.imwrite`
   outside pictures.py; the start rule finds `subprocess.Popen` outside leafpeek/platform/ (other than its one allowed site) and
   `subprocess.run` without `timeout=`.
5. `tests/test_processes.py` passes on both computers, with the Windows-only job test run on Windows and the POSIX-only tests on
   the Mac.
6. On Windows, host-process asked to stop with `Child.ask_to_stop()` exits 130 with the Progression Tracker's `current.json`
   saved; host-process whose output nobody reads exits 2 within 10 s while its input is open and its view does not change;
   browser-app asked to stop exits 0 with its plugins' data saved (the three tests of inventory I and the one of M, renamed for
   what they now send). The tests of the handling timeout and of the `ENDED_WAIT` warning pass on both computers.
7. On both computers, a plugin that ignores `goodbye` is ended within `PATIENCE` plus 5 seconds, and its programs too (the five
   hung tests of inventory K and the one failed).
8. On Windows, a test in test_conftest.py shows a write through `\\?\Volume{...}\` and `\\?\GLOBALROOT\...` spellings of a
   protected folder refused.
9. With `os.name == "nt"` faked and the home folder faked to contain the temporary folder, conftest's choice gives a folder
   outside the home folder; on the Mac a temporary folder inside the home folder is still refused (a test of the choosing
   function each).
10. No `cv2.imread` or `cv2.imwrite` in leafpeek/ outside frames/pictures.py, and test_keeping's non-ASCII name test passes on
    Windows.
11. Plan step 1's measurements are posted as a comment on this item before step 2 is committed.
12. docs/design.md (sections 5 and 12.5), docs/displays.md, docs/plugins.md, the README and AGENTS.md (with CLAUDE.md) say what
    the plan's documentation step lists, and the capability and taxonomy records match "Capability changes".
13. `tests/test_debugger.py` passes on Windows ten runs in a row.

## Risks

- **`Popen._handle` is private.** The Windows implementation reads the process handle `subprocess` keeps; a change in a later
  Python would break `start` loudly (the job test fails), not quietly.
- **Breakaway inside another job** may be refused when LeafPeek itself runs in a job that forbids it (plan step 1). Then the
  `escapes` tests skip on Windows and the plugin documentation says a program cannot leave its plugin's job there.
- **Ctrl+Break needs a shared console.** A stoppable child started from a program without a console cannot be asked; it can still
  be stopped by closing its input (host-process) or ended. Documented.
- **The reader thread in host-process** changes code that works on the Mac. Its tests must keep passing on the Mac at every step,
  and every new wait in it is bounded (decision 4).
- **`icacls` and `tasklist`** are programs the test helpers start on Windows; a PC where either is missing or refused would fail
  those tests with that program's message. Both are part of every Windows installation.
- **The gap before job assignment** is accepted (decision 1); if step 1 measures it at more than a few milliseconds, the review
  decides whether to start programs with `CreateProcessW` ourselves.
