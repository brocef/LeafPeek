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

## Step 3: plugins through `Child`

- `leafpeek/host/plugins.py`: `_Process` starts its program with `platform.processes().start(...)`; `running` is
  `Child.running()`; `end` waits for it to end by itself until `until`, then `end_all()` (today's "already collected"
  warning when it returns `False`), then `wait(ENDED_WAIT)` with `ENDED_WAIT = 5.0`. When that returns `None`, a warning
  naming the plugin is logged once and `how_it_ended()` says "could not be ended: still running 5 seconds after it was ended".
  `_end_group` and the imports of `signal` and `waitid`/`killpg` go. `_say`'s `previous.join` has the limit
  `OUTPUT_WAIT + 1`.
- `tests/test_os_boundary.py`: the six host/plugins.py entries leave `ALLOWED`. New: the start rule (`subprocess.Popen`
  outside leafpeek/platform/, and `subprocess.run`/`call`/`check_call`/`check_output` without `timeout=`), with
  desktop.py's one `Popen` as its only allowed site (part 3), and made-up cases. Nothing else in leafpeek/ was found.
- `tests/test_plugins.py`: `alive` comes from tests/system_help.py, so the file no longer sends Ctrl+C on Windows (L). The two
  process-group tests patch `leafpeek.platform.posix.os.killpg` and are skipped on Windows with the plan's reason.
  `test_a_plugin_the_host_could_not_finish_starting_is_ended_with_its_programs` is **not** skipped on Windows, unlike the plan
  says: only its `killpg` spy and that assertion are POSIX-only, so the rest (the run and its programs are ended) is checked on
  Windows too. Its clean-up ends what is left with `Child.end_all()` and `wait(5)`; the `os.getpgid`/`os.kill` loop
  goes. `/dev/null` is now `os.devnull` (N, moved here from step 6 so that the file passes at this step). New:
  `test_a_plugin_that_cannot_be_ended_is_left_with_one_warning_and_the_host_goes_on` (a stand-in `Child` whose `wait`
  always returns `None`, with `ENDED_WAIT` lowered to 0.5 s).
- `tests/plugins/escapes/main.py`: leaves its group by system (`CREATE_BREAKAWAY_FROM_JOB` on Windows).

Windows: test_plugins.py, test_processes.py and test_os_boundary.py in a hidden console of their own, with no time limit per
test: 101 passed, 4 skipped. The five tests that hung before (K) pass. The whole suite file by file, compared with the baseline:
no test that passed before fails except
`test_debugger::test_with_everything_off_the_debugger_draws_nothing_and_keeps_running` (the race of decision 9, step 9), and
test_plugins.py now runs in full (it was left out of the baseline): 82 files, 1845 passed, 232 skipped, 17 failed, 1 error.

## Failures found during the build

- test_capture_names fails on the Windows PC, which now holds one capture the repository names (plan step 1). Decided by the
  Mac session: spec decision 10 (captures named by the repository belong to one computer), built in step 6.
