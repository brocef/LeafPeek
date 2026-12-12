# Spec: LeafPeek's tests pass on Windows

The facts about Windows come from the item's comments: the first run (2026-12-12T16:22, groups A to K), the owner's rule that
system-specific code goes behind interfaces in `leafpeek/platform` (2026-12-12T17:00), notes from part 1's review
(2026-12-12T17:55), and the full inventory of failures (2026-12-12T18:14, "the inventory" below; its groups are named by letter).

## Capability changes

- **Changed** `leafpeek.capabilities/host/manage-apps`: the last sentence becomes "When a plugin ends, however it ends (...),
  every program it started that is still in its process group (on Windows, its job object) ends with it; on Windows they also
  end if LeafPeek itself is ended." Status stays Partial; gaps unchanged.
- **Changed** `leafpeek.capabilities/host/process`: the body gains "It stops when its input closes, or when asked to stop (SIGTERM;
  on Windows, Ctrl+Break, sent to a process started in a new process group), giving its plugins their time to save, and ends by
  itself when nobody reads its output any more." Status stays Supported.
- **Taxonomy, changed** `leafpeek.taxonomy/platform-layer`: the description becomes "The code that differs between operating
  systems (finding the window, taking pictures, permissions, hotkeys, starting and ending programs with everything they start,
  and asking a program to stop), behind interfaces." No new terms: "job object" and "process group" are defined in design
  section 5 by this change, not registered vocabulary.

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
  and the test times out after 10 s (inventory M). This is an assumption until plan step 1 confirms that the write does fail on
  Windows; it is the only path by which `reader_gone` is set.
- L. A test helper asks whether a process runs with `os.kill(pid, 0)` (tests/test_plugins.py:63-71). On Windows signal 0 is
  `CTRL_C_EVENT`, so `os.kill(pid, 0)` sends Ctrl+C to every process attached to the console, pytest and its parents included; it
  ended two runs (inventory L). Its clean-up code also uses `os.getpgid` and `signal.SIGKILL` (:655-656).

These five files are also on the boundary test's list of allowed system-specific sites (tests/test_os_boundary.py `ALLOWED`), with
`frames/recording.py`, which works out the system's name itself (recording.py:63-64) instead of asking the platform layer. Part
1's rule test (decision 9 of part 1's spec) says parts 2 and 3 empty that list; this part owns the sites in host/plugins.py,
host/process.py, tools/browser_app.py, tools/browser_share.py and frames/recording.py (11 of the 16 entries).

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

**3. Small portability faults in leafpeek/ and the tests.**

- D. Paths shown with the home folder as `~` use the system's separator (`logs.shown`, host/logs.py:45-48, and `_home_as_tilde`,
  :51-53), so on Windows they read `~\LeafPeekData\debug`; three tests expect `/` (inventory D).
- F. Text read and written without an encoding uses the system's default, cp1252 on the Windows PC: three sites in leafpeek/
  (tools/info.py:59, frames/debug.py:25 and :37) and about 200 in tests/ (by a rough `grep`); one test fails today (inventory F).
- H. `cv2.imwrite` and `cv2.imread` cannot use a path with letters outside ASCII on Windows (inventory H); leafpeek/ calls them 21
  times, 19 of them outside the Mac-only probe (platform/mac/probe.py).
- G. `RecordingWriter.__init__` opens its entries file (recording.py:53) and then writes the header (:57); when that write fails
  the file stays open, and on Windows an open file cannot be deleted, so the clean-up `shutil.rmtree(..., ignore_errors=True)`
  (frames/clips.py:117, :216) leaves the folder behind (inventory G, not yet confirmed: plan step 1).
- One debugger test fails on Windows for a reason not yet found: after every debugger setting is turned off, one panel handle too
  many is still drawn (tests/test_debugger.py:352-363).
- Not a test failure but seen in the first run (I): `browser-share` prints a traceback when a reader drops its connection, because
  Windows reports it as `ConnectionResetError` (WinError 10054).

## Goals

1. `pytest` passes on Windows with no per-test time limit and no temporary-folder setting, with the live and Mac-only tests
   skipped as on any computer without them.
2. The Mac suite keeps passing, and the test guard is not loosened anywhere.
3. Every system-specific thing this part touches is behind an interface in `leafpeek/platform/`, chosen without the core asking
   which system it runs on; the boundary test's list keeps only part 3's sites (desktop.py and host/logs.py).
4. No code in leafpeek/ waits for a program it started without a time limit.
5. No test can send a console control event to the console it runs in.

## Non-goals

- `desktop.py` (opening files and folders) and `host/logs.py` (describing the system in the log): part
  .../2026-12-12-overlay-and-leafpeek-run-on-windows, which also owns `leafpeek run` and the overlay on Windows.
- The core's own OpenBLAS threads in `leafpeek run` and `leafpeek record` (decision 10).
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
    stdin: BinaryIO | None; stdout: BinaryIO | None; stderr: BinaryIO | None   # the pipes asked for
    @property
    def returncode(self) -> int | None: ...       # its exit code, once reaped by wait()
    def running(self) -> bool: ...                # whether the program itself still runs; never reaps it
    def wait(self, timeout: float) -> int | None: ...  # reaps it; None if it still runs after `timeout` seconds. No default
    def end_all(self) -> bool: ...                # ends every program still in its group, itself too; safe to repeat.
                                                  # False only when the group could not be ended (below)
    def ask_to_stop(self) -> None: ...            # the system's polite request; only for a child started stoppable

class Processes(ABC):
    def start(self, command: Sequence[str], *, cwd=None, env=None, stdin=None, stdout=None, stderr=None,
              text: bool = False, stoppable: bool = False) -> Child: ...

class StopRequests(ABC):
    def handle(self, handler: Callable[[], None]) -> None: ...   # every way this system asks this program to stop; main thread only
    def ignore(self) -> None: ...                                 # from now on they are ignored
```

`text=True` gives text pipes in UTF-8 (decision 7, F), never the system's default encoding.

**POSIX implementation** (`leafpeek/platform/posix.py`, for macOS and Linux):

- `start`: `subprocess.Popen(..., start_new_session=True)`, as plugins.py does today: the child leads a new session and process
  group, so the terminal's Ctrl+C reaches only LeafPeek, which then says goodbye to its plugins.
- `running`: today's `os.waitid(..., WEXITED | WNOHANG | WNOWAIT)` (plugins.py:264-275), which asks without reaping.
- `end_all`: today's `_end_group` (plugins.py:395-409), unchanged: `os.killpg(pid, SIGKILL)` only while the program is unreaped,
  so the group's number cannot be another program's. When something else has already reaped it, nothing is signalled and
  `end_all` returns `False`; plugins.py then logs today's warning ("had already been collected by something else, so the programs
  it started were not ended", :404), which names the plugin, something the platform layer does not know.
- `ask_to_stop`: `Popen.send_signal(SIGTERM)` (which does nothing once the program is reaped).
- `StopRequests.handle`: `SIGINT` and `SIGTERM`; `ignore`: both to `SIG_IGN`.

**Windows implementation** (`leafpeek/platform/win/processes.py`, with the kernel32 declarations in a new
`leafpeek/platform/win/_jobs.py`, so that `_system.py` keeps its promise that every function there asks about a window or the
screen):

- `start`: `subprocess.Popen` with `creationflags`, then a new job object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` and
  `JOB_OBJECT_LIMIT_BREAKAWAY_OK`, and `AssignProcessToJobObject` on the program's process handle (`Popen._handle`). If
  assigning fails, the program is killed, waited for (5 s at most) and the job closed, and `start` raises `OSError` naming
  Windows' error, so a plugin that cannot be put in a job is reported as one that could not start.
  - Not stoppable (plugins): `CREATE_NO_WINDOW`. The program gets a console of its own with no window, so Ctrl+C and Ctrl+Break
    pressed in LeafPeek's console never reach it, which is what a session of its own gives on POSIX; the programs it starts share
    that hidden console, so none opens a window.
  - Stoppable: `CREATE_NEW_PROCESS_GROUP`, sharing LeafPeek's console, so that `ask_to_stop` can reach it (below).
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

**The moment between start and assignment.** A program runs for a moment before it is assigned to its job, and a program it
started in that moment would be outside the job. Closing that gap needs the program started suspended and then resumed, and
`subprocess` keeps no handle to the program's first thread, so resuming needs an undocumented function (`NtResumeProcess`).
**Decision: accept the gap, documented, and use only documented functions.** Reasons: the gap is the time between
`CreateProcess` returning and the next call, which plan step 1 measures (expected well under a millisecond), while any program
needs its loader to finish before it can start another; plugins written with LeafPeek's kit are Python, which takes tens of
milliseconds to start; and a program in that gap is no worse off than one that leaves on purpose, which is allowed anyway. The
platform-layer review (design section 2) prefers documented functions.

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

**Decision: no "wake the main thread" in the interface.** It was needed only because host-process's main thread blocks reading
standard input (decision 4 removes that). `browser-app` and `browser-share` already wait with `stop.wait(0.5)` and `stop.wait(1.0)`
in a loop on the main thread, during which Python runs signal handlers on Windows as well, so they need only `StopRequests`.

**How the core gets them, without asking which system it is.** `leafpeek/platform/__init__.py` gains:

- `processes() -> Processes` and `stop_requests() -> StopRequests`, each made once and kept, chosen inside the platform layer by
  `os.name == "nt"`. They are separate from `current()` because `current()` needs the capture packages (pyobjc, PyWinRT) and
  supports only macOS and Windows, while starting plugins is needed by `host-process` on a Linux server with no capture at all;
  neither imports a capture package.
- `system_name() -> str`: `here()` ("mac" or "windows"), or the system's own name in lower case ("linux"); and
  `system_details() -> str`: `platform.platform()`. `frames/recording.py` writes these in a recording's header in place of its own
  mapping (recording.py:63-64), unchanged in value on every system. Part 3 may build the log's first line on them.

### 2. Never wait for a program without a limit

- `Child.wait` has no default timeout, so every caller names one.
- `_Process.end` (plugins.py:376-393) becomes: wait for the program to end until `until` (as now), `end_all()`, then
  `wait(ENDED_WAIT)` with `ENDED_WAIT = 5` seconds. A program still running then (killed, so this means the system could not end
  it) is logged once as a warning naming the plugin and left; the host goes on. Before, the host could hang for ever here.
- A test in tests/test_os_boundary.py fails when code in leafpeek/ calls `subprocess.run`, `call`, `check_call` or `check_output`
  without `timeout=`, or `.communicate()` without a timeout. Today there is no such call (`grep` of leafpeek/: only
  desktop.py:124, with `timeout=WAIT`).
- In the tests, every wait for a program has a limit: `killed.wait()` (test_browser_share.py:205), `program.wait()`
  (test_plugins.py:649) and `subprocess.run` in test_cli.py:19 gain one, so a hang fails one test rather than the whole run.

### 3. L: no console control events from the tests

- The interface's `Child.running()` answers for programs LeafPeek started (`Child.pid` is not needed for that). Tests about a
  plugin's own program use it.
- Tests about programs a test plugin started itself (known only by the number they wrote in a file, such as the `orphans`
  plugin's) need "is process N running". **That is not on the interface**: on Windows it needs a process handle from a number,
  which is `OpenProcess`, a name the rules check forbids anywhere in leafpeek/ (design section 2), and a framework function that
  asks about any process by number is exactly what the rules keep out. So it is a test helper, `alive(pid)` in a new
  `tests/system_help.py`: `os.kill(pid, 0)` on POSIX, and on Windows `tasklist /FI "PID eq <n>" /FO CSV /NH` (a Windows program,
  no forbidden name, no signal), true when the number is listed. It is used only on numbers the tests' own programs wrote.
- **Decision: the boundary rule does not scan tests/ wholesale**, because tests legitimately differ by system (skip markers,
  `tests/test_win_*.py`, the helpers below), and an allow-list of them would say nothing. Instead a narrow rule over every `.py`
  under tests/ (test plugins included), in tests/test_os_boundary.py, fails when:
  - `os.kill` is used anywhere but `tests/system_help.py`;
  - `CTRL_C_EVENT` is named anywhere (it is never safe to send);
  - `send_signal` is called anywhere (tests stop a program with `Child.ask_to_stop`, or `kill`/`terminate`, which on Windows send
    no console event; `send_signal(0)` would send Ctrl+C to the console).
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

- The reader thread reads through a file object of its own over a duplicate of standard input's descriptor (`os.dup(0)`, opened
  unbuffered, read until each message is complete), sharing no lock with `sys.stdin`. A daemon thread still blocked reading
  `sys.stdin.buffer` at exit can stop Python's shutdown with "could not acquire lock for <stdin>"; its own object cannot.
- No message is being handled while the host stops: `run` sets "stopping", then waits for the message being handled to finish
  (at most 5 seconds) before it returns and `_run` calls `host.stop()`; messages read after "stopping" are dropped.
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
- **E, an unwritable place.** `tests/system_help.py` gains `unwritable(path)`, a context manager that makes an existing folder or
  file unwritable and puts it back after: on POSIX `chmod` (folder read and enter only, file read only) and `pytest.skip` when
  the tests run as root, who may write anyway; on Windows an access-control entry denying the current user write access
  (`icacls <path> /deny *<SID>:(OI)(CI)(W)` for a folder, `(W)` for a file, the SID from `whoami /user`), removed after with
  `icacls <path> /remove:d *<SID>`. A deny entry stops writing for administrators too, unlike `chmod` for root. Used by every test
  that makes a place unwritable today: test_logs.py (the four of inventory E; the two programs of their own get the folder made
  unwritable by the test before they start, not by their own `chmod`), test_market_analyzer.py:880-917, and the two "read-only
  folder" tests skipped on Windows today (test_settings.py:541, test_host_settings.py:325), which then run on Windows too.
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
  enforced by a test; no reliance on `PYTHONUTF8`.** A player's Windows has no such setting, so leafpeek/ must not need it, and a
  test run with it set would hide exactly those faults; tests follow the same rule so that a contributor's run does not depend on
  a setting either. The three sites in leafpeek/ (tools/info.py:59, frames/debug.py:25, :37) and every site in tests/ gain it.
  A test that starts a Python program and reads its text output gives it `PYTHONIOENCODING=utf-8` (as plugins.py already gives
  plugins `PYTHONUTF8=1`, :245) and decodes it as UTF-8. A new test in tests/test_os_boundary.py reads the syntax of every file
  in leafpeek/ and tests/ and fails on: `read_text()`/`write_text()` without an encoding; `open(...)` and `Path.open(...)` in text
  mode (a mode without `b`, or none) without one; `subprocess` calls with `text=True` or `universal_newlines=True` without one.
- **H. Pictures through Python's own file calls.** A new module `leafpeek/frames/pictures.py` with `read(path, flags=IMREAD_COLOR)`
  (`np.fromfile` and `cv2.imdecode`; `None` when the file is missing or not a picture, as `cv2.imread` returns) and `write(path,
  pixels)` (`cv2.imencode(".png" or the path's suffix)` and a Python write; raises `OSError` when either fails). Every
  `cv2.imread` and `cv2.imwrite` on a path in leafpeek/ (21 sites; `grep -rn "cv2.imwrite\|cv2.imread" leafpeek`) uses them; the
  callers that tested `cv2.imwrite`'s `False` (recording.py:93, tables/seen.py:144, frames/debug.py:22 and :34) catch `OSError`
  in the same place with the same handling. The Mac-only probe (platform/mac/probe.py) is changed too, so the rule has no
  exception. A test fails when `cv2.imread` or `cv2.imwrite` appears in leafpeek/ outside pictures.py. Writes now pass the
  guard's audit hook as ordinary file writes; conftest's `cv2.imwrite` wrapper stays for tests that call it.
- **G. Close before deleting.** `RecordingWriter.__init__` closes its file and re-raises when anything after opening it fails, so
  the clean-ups at clips.py:117 and :216 can remove the folder on Windows. Sweep: every `shutil.rmtree` clean-up after a failure in
  leafpeek/ (clips.py:117, :130, :166, :216) is checked to run only after every file in that folder is closed; plan step 1
  confirms the open handle is the cause.

### 8. Tests of the interfaces

`tests/test_processes.py`, run on every system against `platform.processes()` and `platform.stop_requests()` (no fakes; small
Python programs made by the test):

- a child that starts a grandchild: `end_all()` ends both (the grandchild's number from a file, checked with `alive`) within 2 s;
- `running()` is false once the program has ended by itself, before `wait`; `wait(0.1)` is `None` while it runs and the exit code
  after; `end_all()` after the program has ended still ends the grandchild;
- a stoppable child whose program calls `stop_requests().handle(...)`, writes a file in its handler and exits 130: after
  `ask_to_stop()`, exit 130 and the file is there; `ask_to_stop()` on a child not stoppable raises `ValueError`;
- a grandchild started outside the group on purpose (a new session on POSIX, `CREATE_BREAKAWAY_FROM_JOB` on Windows; the test
  program chooses by system) is still running after `end_all()`;
- `text=True` reads UTF-8 ("1366×768") on every system;
- Windows only: a program that started a child through the interface, itself ended with `Popen.kill()` (`TerminateProcess`, so
  nothing of its own runs), leaves no grandchild running after 2 s (`KILL_ON_JOB_CLOSE`);
- the platform functions: `processes()` is the POSIX implementation on a Mac and the Windows one on Windows; `system_name()` is
  `here()` on both.

`tests/plugins/escapes/main.py` starts its program outside the group by system: `start_new_session=True` on POSIX,
`creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB` on Windows (a test plugin stands for someone else's program, which may
differ by system).

### 9. Boundary-test forms not yet caught

**Decision: add all of them now.** This part empties most of the list, after which the test is the only thing that catches a new
site, and each form is a few lines in the syntax visitor with one case in `NEW_SITES`:

- `__import__("ctypes")`, `importlib.import_module("platform")`, `import_module(...)` after `from importlib import import_module`:
  a call with a constant module name is treated as that import;
- `from os import *`, `from signal import *` (and `sys`, `subprocess`, `platform`): a star import from one of these is a site;
- an alias by assignment (`s = signal; s.SIGTERM`): a plain assignment of a known name to another name is followed;
- `import posix`, `import nt`, and `curses`, `win32gui`, `win32con`, `win32process`, `pythoncom`, `comtypes`: added to the
  one-system modules;
- `sysconfig.get_platform()`, `sys.winver`, `time.tzset`: added to the one-system names;
- `os.sep`, `os.altsep`, `os.linesep` or `os.pathsep` compared with anything (`os.sep == "\\"`) is a site (using them is not);
- `asyncio.WindowsSelectorEventLoopPolicy`, `asyncio.WindowsProactorEventLoopPolicy`, `asyncio.windows_events`,
  `asyncio.unix_events`;
- `multiprocessing.set_start_method` or `get_context` with `"fork"` or `"forkserver"`;
- a process setting written as a dictionary key (`{"start_new_session": True}`, passed with `**`).

A name built at run time still slips past; the module docstring keeps saying so.

### 10. OPENBLAS_NUM_THREADS for plugin processes

NumPy's OpenBLAS (its library for matrix arithmetic) reserves about 31 MB per logical processor on Windows (part 1's memory
check: 492 of 595 MB in `leafpeek record` on a 16-thread PC). Every plugin imports NumPy through the plugin kit
(`leafpeek.plugin` imports `leafpeek.platform.base`, which imports NumPy), so each pays it. LeafPeek does no matrix arithmetic in
plugins. **Decision: the host starts plugins with `OPENBLAS_NUM_THREADS=1` unless the environment already sets it**, on every
system (where NumPy does not use OpenBLAS, as on a Mac, it is ignored). Plan step 1 measures a plugin's committed memory with and
without it on Windows; if it saves nothing, the line is not added and the implement record says why. The core's own process is
part 3's, since it must be set before NumPy is first imported, at the start of `leafpeek run` and `leafpeek record`.

### 11. The debugger test

Its cause is not known, so the plan's first Windows step finds it before anything is built (with the handles listed before and
after, and the test run alone and in its file). A fault in the debugger plugin, the host or the test that is not system-specific is
fixed in plan step 10; one that needs a design decision is posted as a comment and decided in review, not by the owner.

### Sweep

Each kind of fault was looked for across the repository, not only where a test failed: process starts and waits (`grep -rn
"subprocess\.\|\.wait()\|communicate(" leafpeek tests`), signals (`grep -rn "signal\.\|os\.kill" leafpeek tests`), `chmod` and
`geteuid` in tests, `HOME`, `/dev/null`, text without an encoding, and `cv2.imread`/`imwrite`, with the counts given above. The
test rules of decisions 2, 3, 7 and 9 keep each from coming back.

## Acceptance criteria

1. On the Windows PC, in a new PowerShell console with none of `TMPDIR`, `TEMP` or `TMP` changed from Windows' defaults,
   `.venv\Scripts\pytest` (no `--timeout`, no other option) finishes with exit code 0; the only skips are live tests
   (`LEAFPEEK_LIVE`), tests that need the owner's recordings, and tests marked Mac-only or POSIX-only, each with its reason. The
   implement record lists the counts and every skip reason.
2. On the Mac, `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` is clean.
3. `ALLOWED` in tests/test_os_boundary.py holds only the entries for desktop.py and host/logs.py, and both of its tests pass.
4. Every form of decision 9 is a case in `NEW_SITES` and is found; the tests rule of decision 3 finds `os.kill` outside
   tests/system_help.py, any `CTRL_C_EVENT`, and any `send_signal`, shown on made-up source; the encoding rule of decision 7 finds
   each form it names, shown on made-up source; the picture rule finds `cv2.imwrite` outside pictures.py; the wait rule finds
   `subprocess.run` without `timeout=`. Each passes on the repository.
5. `tests/test_processes.py` passes on both computers, with the Windows-only job test run on Windows.
6. On Windows, host-process asked to stop with `Child.ask_to_stop()` exits 130 with the Progression Tracker's `current.json`
   saved; host-process whose output nobody reads exits 2 within 10 s while its input is open; browser-app asked to stop exits 0
   with its plugins' data saved (the three tests of inventory I and the one of M, renamed for what they now send).
7. On both computers, a plugin that ignores `goodbye` is ended within `PATIENCE` plus 5 seconds, and its programs too (the five
   hung tests of inventory K and the one failed).
8. On Windows, a test in test_conftest.py shows a write through `\\?\Volume{...}\` and `\\?\GLOBALROOT\...` spellings of a
   protected folder refused.
9. With `os.name == "nt"` faked and the home folder faked to contain the temporary folder, conftest's choice gives a folder
   outside the home folder; on the Mac a temporary folder inside the home folder is still refused (a test of the choosing
   function each).
10. No `cv2.imread` or `cv2.imwrite` in leafpeek/ outside frames/pictures.py, and test_keeping's non-ASCII name test passes on
    Windows.
11. Plan step 1's measurements and the debugger test's cause are posted as a comment on this item before any later step.
12. docs/design.md (sections 5 and 12.5), docs/displays.md, docs/plugins.md, the README and AGENTS.md (with CLAUDE.md) say what
    the plan's documentation step lists, and the capability and taxonomy records match "Capability changes".

## Risks

- **`Popen._handle` is private.** The Windows implementation reads the process handle `subprocess` keeps; a change in a later
  Python would break `start` loudly (the job test fails), not quietly.
- **Breakaway inside another job** may be refused when LeafPeek itself runs in a job that forbids it (plan step 1). Then the
  `escapes` tests skip on Windows and the plugin documentation says a program cannot leave its plugin's job there.
- **Ctrl+Break needs a shared console.** A stoppable child started from a program without a console cannot be asked; it can still
  be stopped by closing its input (host-process) or ended. Documented.
- **The reader thread in host-process** changes code that works on the Mac. Its eight tests must keep passing on the Mac at every
  step, and the five-second wait before `host.stop()` bounds the one new wait.
- **`icacls` and `tasklist`** are programs the test helpers start on Windows; a PC where either is missing or refused would fail
  those tests with that program's message. Both are part of every Windows installation.
- **The debugger test's cause may lie in something larger** than this part. Then it is decided in review (decision 11); the
  part's "done" waits for it.
- **The gap before job assignment** is accepted (decision 1); if step 1 measures it at more than a millisecond, the review
  decides whether to revisit.
