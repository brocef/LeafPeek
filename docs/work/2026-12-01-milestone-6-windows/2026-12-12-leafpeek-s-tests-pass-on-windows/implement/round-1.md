# Implement round 1

Done on the Windows PC by the Windows session, on branch `windows-tests-pass` from main at 773bc69, following the plan's steps in
order. Each step adds its section here when it is pushed.

## Step 1: the Windows checks

The answers are in the comment of 2026-12-12T18:55:51Z on this item (acceptance criterion 11). In short:

- Baseline without test_plugins.py: 1749 passed, 228 skipped, 16 failed, 1 error, nothing hung; the failing ids are listed there.
  New since the inventory: test_capture_names fails on a PC holding one of the captures the repository names (a decision for
  the Mac session). test_debugger passed this time (the race of decision 9).
- The gap before a program joins its job: median 1.54 ms, slowest 3.39 ms. Accepted as decision 1 expects.
- `CREATE_NO_WINDOW` opens no console window for a plugin's own console programs, so it is the flag used.
- Breakaway works, even from inside the job Claude Code's shell runs in. Kill on close ends a grandchild 2 s after its
  "LeafPeek" is killed.
- Ctrl+Break reaches a `CREATE_NEW_PROCESS_GROUP` child (exit 130), and no console event reaches a `CREATE_NO_WINDOW` child.
  PowerShell 5.1 enters its debugger (`[DBG]` prompt) on Ctrl+Break rather than ending. Decided by the Mac session: the QA plan
  is amended (comment 2026-12-12T19:15, check 3 expects the `[DBG]:` prompt and `q`) and the spec's note on Ctrl+Break says so.
- A write to a reader that has gone is `OSError` EINVAL on Windows. A daemon thread stuck on a full pipe does not keep the
  program from exiting (0.005 s, exit 0).
- G is confirmed: the failed writer's open file keeps the folder.
- The guard already sees through `\\?\Volume{...}\` and `\\?\GLOBALROOT\...` (realpath gives `\\?\C:\...`, which `_plain` reads),
  so step 6 adds only tests.
- `icacls ... /deny *<SID>:(WD,AD)` behaves as decision 5 needs for a folder and for a file. `tasklist` answers in about 50 ms.

The scratch scripts and folders are deleted.

## Step 2: the two platform interfaces

- `leafpeek/platform/base.py`: `Child`, `Processes`, `StopRequests` as spec decision 1 writes them (binary pipes only, no
  default timeout on `wait`).
- `leafpeek/platform/posix.py`: `PosixProcesses` (`start_new_session=True`), `PosixChild` (`running` with `waitid` and
  `WNOWAIT`; `end_all` with today's `_end_group` logic, `True` quietly after LeafPeek's own `wait` and `False` after another
  reaper; `ask_to_stop` with SIGTERM), `PosixStopRequests` (SIGINT, SIGTERM).
- `leafpeek/platform/win/_jobs.py`: kernel32's job functions, declared on first call; the job is made with kill on close and
  breakaway allowed.
- `leafpeek/platform/win/processes.py`: `WinProcesses` makes the job first, then `Popen` (`CREATE_NO_WINDOW`, or
  `CREATE_NEW_PROCESS_GROUP` when stoppable, never both), then assigns `Popen._handle`; if assigning fails the program is
  killed, waited for (5 s at most), its pipes and the job closed, and the error raised. `WinChild.running` waits on the process
  handle with no time (`_winapi.WaitForSingleObject(handle, 0)`) rather than `Popen.poll()`, because `poll` fills in
  `returncode`: so on both systems `returncode` is set only by `wait`, which the test of a program that ended by itself checks.
  `end_all` terminates and closes the job (later calls do nothing). `ask_to_stop` sends `CTRL_BREAK_EVENT`.
  `WinStopRequests` handles SIGINT and SIGBREAK.
- `leafpeek/platform/__init__.py`: `processes()`, `stop_requests()` (made once, chosen by `os.name`),
  `system_name()`, `system_details()` (the same words as today's log line: "Windows-11 (AMD64)" here).
- `tests/system_help.py` (`alive`), `tests/test_system_help.py`, `tests/test_processes.py` (spec decision 8), and part 1's
  declaration test in tests/test_win_windows.py now covers `_jobs.kernel32()` too.
- No caller changes; `ALLOWED` unchanged.

Windows: test_processes.py, test_system_help.py, test_win_windows.py, test_os_boundary.py: 24 passed, 3 skipped (the two
POSIX-only tests and the live one), three runs in a row; `check-rules` exit 0. Not checked here: the Mac run and importing
`leafpeek.platform.win.processes` and `_jobs` on the Mac (both import only `ctypes`, `wintypes`, `signal` and
`subprocess` at module level).

## Failures found during the build

- test_capture_names fails on the Windows PC, which now holds one capture the repository names (plan step 1). Decided by the
  Mac session: spec decision 10 (captures named by the repository belong to one computer), built in step 6.
