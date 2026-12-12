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

## Step 4: host-process, browser-app and browser-share through `StopRequests`

- `leafpeek/host/process.py` (spec decision 4):
  - Messages are read and handled on a thread of their own (`Process.read`). The main thread waits for "ended" in steps of
    `STEP = 0.2` s.
  - "Ended" is set when the input closes or breaks, when a write fails (`reader_gone`), or by `stop_asked`, which no longer
    raises.
  - The views thread writes the view when it changes and at least every `KEEP_ALIVE = 2` seconds.
  - Stopping: "stopping" is set, then `run` waits up to `HANDLING_WAIT = 5` s for the message being handled (a lock held
    while handling; a message read after "stopping" is dropped), and logs "a message was still being handled after 5 seconds;
    stopping anyway" if that runs out. Errors the reader meets after "stopping" are dropped; an unexpected one before it is
    raised again by `run`.
  - `out` is unbuffered over a duplicated descriptor with `closefd=False`. `_write` writes each message whole, and
    `close_output` closes the descriptor only if it gets the write lock within `CLOSE_WAIT = 1` s.
  - The input is `os.fdopen(os.dup(0), "rb")`, used only by the reader thread.
  - `stop_requests().handle(process.stop_asked)` and `.ignore()` replace the signal calls. `signal` and `pthread_kill` go,
    and the module docstring says how it stops on each system. Exit codes are unchanged.
- `tools/browser_app.py` and `tools/browser_share.py`: `stop_requests().handle(stop.set)` and `ignore()`; browser-share
  now also ignores further requests once stopped.
- `tools/browser_share.py` and `host/web_page.py`: a `QuietServer` (`ThreadingHTTPServer` whose `handle_error` passes over
  `ConnectionError`) in each. It is a copy of six lines rather than a shared import, because host/web_page.py imports `Host`
  and the share should not.
- `tests/test_os_boundary.py`: the four entries of process.py, browser_app.py and browser_share.py leave `ALLOWED`, which now
  holds only desktop.py's three, host/logs.py's two and frames/recording.py's one (step 5). New: the tests rule of spec
  decision 3 (`os.kill` outside tests/system_help.py, `CTRL_C_EVENT`, any `send_signal`, read from the syntax tree), with
  made-up cases and words in a comment or a string not found.
- `tests/test_host_process.py`: host-process is started with `processes().start(..., stoppable=True)` and ended with
  `end_all`/`wait`. The SIGTERM tests became `test_a_request_to_stop_ends_it_cleanly` and
  `test_a_request_to_stop_while_stopping_does_not_cut_it_short` (`ask_to_stop()`). M's test reads views until the same one
  comes twice in a row (so the view no longer changes), closes its end of the output, and checks exit 2 within 10 s with the
  input still open. New: a request to stop while a picture is handled still saves; the view is written again when unchanged; a
  message stuck in handling is left with the warning, and `run` returns 130 within `HANDLING_WAIT` + 1 s.
- `tests/test_browser_share.py`: the app is started stoppable and asked to stop (renamed
  `..._saves_when_asked_to_stop`); `killed.wait(10)`. New: a reader that drops its connection mid-answer (closed with a reset)
  prints no traceback.
- `docs/displays.md`: the `V` row says "and at least every 2 seconds", and the "forever" sentence now says the process ends
  anyway, without its last view.

Each new or renamed test was first run against the code before this step: all eight failed there (the boundary test failed
because the entries had left `ALLOWED`). Windows, in a hidden console of their own: test_browser_share.py,
test_os_boundary.py, test_host_process.py and test_processes.py gave 46 passed, 2 skipped; test_browser_share.py and
test_host_process.py gave 27 passed in each of two more runs. `check-rules` exit 0. The whole suite, file by file, compared with
the baseline: the four tests of I and M now pass; nothing that passed before fails except the debugger race (step 9). In all:
1855 passed, 232 skipped, 13 failed, 1 error.

**Deliberate changes on the Mac so far** (spec decision 2), each with the Mac test that covers it:
- plugins start through `Child`: test_plugins.py, test_processes.py;
- `_Process.end`'s last wait and `_say`'s join are bounded: `test_a_plugin_that_cannot_be_ended_...`;
- host-process reads its input on its own thread, writes its view at least every 2 s, and bounds its stop: test_host_process.py;
- browser-share ignores stop requests once stopped: test_browser_share.py.

### Decisions on steps 2 to 4

Accepted by the Mac session (2026-12-12), recorded here as decisions:

1. `WinChild.running()` waits on the process handle `Popen` holds with no time (`_winapi.WaitForSingleObject(handle, 0)`) rather
   than calling `Popen.poll()`, so that on both systems `returncode` is set only by `wait`.
2. `test_a_plugin_the_host_could_not_finish_starting_is_ended_with_its_programs` runs on Windows too; only its `killpg` spy is
   POSIX-only.
3. N's `os.devnull` in test_plugins.py moved from step 6 to step 3.
4. `QuietServer` is copied into browser_share.py and web_page.py rather than shared, because host/web_page.py imports `Host`
   and browser-share should not.
5. browser-share ignores further stop requests once it has stopped (`stop_requests().ignore()`, as browser-app and host-process do).
6. After step 4, `ALLOWED` holds desktop.py's three entries, host/logs.py's two and frames/recording.py's one.

## Step 5: recording.py asks the platform layer

- `leafpeek/frames/recording.py`: the header's `platform` is `platform.system_name()` and its `os` is
  `platform.system_details()`; `import platform as _platform` goes. On Windows the `os` text is now "Windows-11 (AMD64)"
  rather than `platform.platform()`'s longer text (spec decision 1, a deliberate change on every system).
- `tests/test_os_boundary.py`: the frames/recording.py entry leaves `ALLOWED`, which now holds only desktop.py's three and
  host/logs.py's two entries (part 3's).
- `tests/test_recording.py`: the header's `platform` and `os` are `system_name()` and `system_details()`.

Windows: test_recording.py, test_os_boundary.py, test_clips.py and test_keeping.py give 118 passed; the 3 failures and 1 error
are J, G and H, which steps 6 and 8 fix.

## Step 6: the guard and the test helpers

- `tests/conftest.py`:
  - `_temporary_folder(home, temporary, system_drive, nt)`: Python's own folder when it is outside the home folder; on Windows,
    when it is inside, `<system drive>\Temp\leafpeek-tests`; elsewhere `None` (today's refusal).
  - `pytest_configure` uses it before pytest first asks for its base folder. When it chose another folder, it makes it, clears
    what earlier runs left there except `pytest-of-*` (`_clear_earlier_runs`), and sets `tempfile.tempdir` and `TMPDIR`,
    `TEMP` and `TMP`. If the folder cannot be made, the run stops with today's message. A folder the person set outside home
    is used as it is and never cleared.
  - New fixture `fake_home` (`HOME` and `USERPROFILE`).
  - The `\\?\` spellings: plan step 1 found that the guard already sees through them, so `_plain` is unchanged. A Windows test
    shows writes through `\\?\Volume{...}\` and `\\?\GLOBALROOT\Device\...` spellings of a protected folder refused.
- `tests/system_help.py`: `unwritable(path)`. On POSIX it uses `chmod` and is skipped for root. On Windows it adds
  `icacls /deny *<SID>:(WD,AD)` with no inheritance, removed after with `/remove:d`.
- `tests/test_conftest.py`: the choosing function with made-up Windows and Mac paths; clearing (a left file and folder go,
  `pytest-of-owner` stays); this run's folder is outside home; `fake_home`; the `\\?\` refusals (Windows only). The inner-run
  test of a temporary folder inside home is skipped on Windows ("on Windows conftest chooses a folder outside the home folder
  instead").
- `tests/test_system_help.py`: `unwritable` on a folder (no new file or folder; reading, listing and rewriting work; put
  back) and on a file (reading works; writing and appending fail; put back).
- Callers (E, J): test_logs.py's four tests use `unwritable`. For its two programs of their own, the test makes the logs folder
  before the program starts and makes it unwritable around the run, so the programs no longer `chmod`; the programs also get
  both `HOME` and `USERPROFILE`. test_market_analyzer.py (the `os.geteuid` check goes), test_settings.py and
  test_host_settings.py (the `os.name == "nt"` skips go, so both now run on Windows) also use `unwritable`.
  test_recording.py uses `fake_home`, and its folder that cannot be made is now one under an ordinary file.
- Spec decision 10 (`tests/test_capture_names.py`): `WINDOWS_CAPTURES` (empty), and `check(names, recordings, here,
  windows)` checks only this computer's names. A present capture whose header's `platform` disagrees is reported. Two new
  tests: only this computer's captures are checked; a capture listed for the wrong computer is caught.
- README.md "Development": the Windows temporary-folder instructions are replaced by one sentence.

Windows, in a console of its own with Windows' default `TEMP` and no `TMPDIR`: test_conftest, test_system_help, test_logs,
test_market_analyzer, test_recording, test_settings, test_host_settings and test_capture_names give 314 passed, 4 skipped and 2
failed. The 2 failures are test_logs' D and F tests (steps 8 and 7). The skips are test_settings' two unreadable-file tests (a
non-goal), the inner-run test above, and test_capture_names (no capture of this computer is named). E and J are fixed.

## Step 7: UTF-8 written out everywhere

- `tests/test_os_boundary.py`: the encoding rule (`encoding_sites_in`, `encoding_sites`) over leafpeek/ and tests/, with
  a made-up case for each form found and for each example not found. **One change from spec decision 7:** a method `open` with
  no argument (`path.open()`) is not found. In this repository every such call (about 50: `file.open()` on a settings file,
  `self._frames.open()` on a frame input) is LeafPeek's own method, which takes no encoding, so the form as written could not
  be met. `path.open("w")` and the other text modes are still found. lp-mac accepted this, and spec decision 7's text now says the same. The word the rule looks for in tests/ is built from parts
  in the rule itself (`IO_SETTING`), so that the rule's own file passes it.
- The search by hand for the forms the rule does not find, in leafpeek/ and tests/, found only `os.fdopen` in binary modes
  (process.py:235 and :251, test_host_process.py:269). Nothing to fix.
- `encoding="utf-8"` added at every site the rule found: 217 calls in 32 files, including tools/info.py:59 and
  frames/debug.py:25 and :37. Tests that read a `leafpeek` command's text output decode it as UTF-8.
- `leafpeek/cli.py`: `main` reconfigures `sys.stdout` and `sys.stderr` to UTF-8 after `prepare_process`, when they
  can be reconfigured.
- `tests/test_cli.py`: `timeout=60`. A new test runs `python -m leafpeek` with an unknown command named in Korean and
  accented letters, output piped and Python's own UTF-8 settings removed, and finds the name in standard error decoded as UTF-8.
  It fails without the change to `main` on Windows.

Windows, the whole suite with test_plugins, in a console of its own with no temporary-folder setting: 1878 passed, 232 skipped,
6 failed. The failures are G, H and the three D tests (step 8) and the debugger test (step 9). F, E and J now pass.

## Fixes from the Mac run of step 4

- **Deep nesting on the reader thread** (lp-mac, Mac, 3 runs out of 3):
  `test_input_that_cannot_be_answered_is_refused_and_it_goes_on` got no `E` answer to a message nested 100,000 deep.
  - **Cause:** since step 4 messages are parsed on the reader thread. On macOS a thread other than the main one has a 512 KB
    stack, and json's C parser, which recurses once a level, can run out of it before Python's recursion limit raises
    `RecursionError`.
  - **Fix:** `process.parse` counts the nesting first, outside strings, and refuses past `DEEPEST = 100` levels ("the JSON
    is nested too deeply (more than 100 levels)"). This does not depend on any thread's stack, and parsing stays on the reader
    thread. The `RecursionError` catch stays as a second guard.
  - **Tests:**
    - The limit itself: 100 levels are accepted and 101 refused, for lists and for objects, and brackets inside strings, with
      an escaped quote, are not counted. This fails without the fix.
    - A second test, a 256 KB thread stack given the 100,000-deep message in a program of its own, was removed: it passed on
      the old code on both systems (Python 3.14 on Windows, 3.12 on the Mac), so it showed nothing. lp-mac confirmed on the Mac
      that with step 4's process.py both the existing test and the limit test fail, and that with the fix they pass.
- **The Windows capture list** (spec decision 10, amended): part 4's comment names `capture-20261212-133543`, so
  `WINDOWS_CAPTURES` begins with it. On Windows the test now checks it and passes: it is there, sorted, and its header says
  windows.

## Step 8: pictures, closing before deleting, shown paths

- `leafpeek/frames/pictures.py` (new):
  - `read(path, flags=IMREAD_COLOR)` uses `np.fromfile` and `cv2.imdecode`. It gives `None` for a missing, empty or
    non-picture file, and for a folder.
  - `write(path, pixels)` uses `cv2.imencode` with the path's suffix (`.png` when there is none) and a Python write. It
    raises `OSError` when either fails, including OpenCV's own error for a suffix it has no format for.
- All 21 `cv2.imread`/`cv2.imwrite` sites in leafpeek/ use them, platform/mac/probe.py included.
  - The four callers that tested `False` (recording.py, tables/seen.py, frames/debug.py twice) already raised `OSError`
    there, so they now simply call `pictures.write`.
  - tools/moments.py and tools/build_templates.py now raise on a failed write. In both, a local variable named `pictures` was
    renamed (`small_ones`, `cut`), so that it no longer hides the module.
  - `import cv2` went from the modules that no longer use it.
- `tests/test_os_boundary.py`: the picture rule. No `cv2.imread`, `imwrite`, `imreadmulti`, `imwritemulti` or
  `imcount` in leafpeek/ outside pictures.py, with a test of the rule itself.
- `tests/test_pictures.py` (new):
  - a picture written and read back under a folder named in Korean and accented letters is equal;
  - the suffix chooses the format;
  - missing, empty, non-picture files and a folder read as `None`;
  - writes into a missing folder or with an unknown suffix raise `OSError` and leave nothing.
- G, `leafpeek/frames/recording.py`:
  - `RecordingWriter.__init__` closes its file and re-raises when anything after `open` fails.
  - The other clean-ups (clips.py:130 and :166) run after `with writer:` has ended, but `close()` left the file open when its
    flush failed (a full disk), the very case those clean-ups are for. `close()` now closes the file in a `finally`.
- D: test_desktop.py, test_run.py and test_logs.py build their expected paths with `Path`. No change in leafpeek/.

Windows, the whole suite with test_plugins, in a console of its own with no temporary-folder setting: 1891 passed, 231 skipped,
2 failed. The failures were the debugger test (step 9) and the picture rule's own test, which assumed `ast.walk`'s order (now
sorted). G, H and D pass.

## Step 9: the debugger test

- `tests/test_debugger.py`: `_handles` is replaced by `has_handle(view, name)` and `_with_handles(view)`, the set of
  plugin names with a handle. The test asserts that `"debugger"` is in the set before and not after, and that every other
  plugin in the set before is still in it after.
- **Change from spec decision 9** (spec amended): the toolbar always draws a handle of its own, so a plugin drawn on its own
  always seemed to have one, and the test failed 10 times out of 10. `has_handle` now counts the plugin's handles beyond those
  `Display([])` draws.
- Windows: `tests\test_debugger.py` ten runs in a row, each in a console of its own: 38 passed and 1 skipped every time.

## Step 10: the whole suite

**Windows, at 5b70601.** Each run was `.venv\Scripts\pytest` in a hidden console of its own. `TMPDIR` was not set, and
`TEMP`/`TMP` were Windows' own (`%LOCALAPPDATA%\Temp`, inside the home folder), so conftest chose
`C:\Temp\leafpeek-tests` itself. There was no time limit per test, and test_plugins was included.

- Run 1: 1892 passed, 231 skipped, 0 failed.
- Run 2: 1892 passed, 231 skipped, 0 failed.
- A third run, to check that two identical times (245.57 s) were real: 1892 passed, 231 skipped, 245.45 s. The time is set
  mostly by fixed waits.
- `leafpeek check-rules leafpeek\`: exit 0.

Every skip reason on Windows (the same in all three runs):

- Mac only (test_mac_overlay 7, test_mac_windows 21); `could not import 'Quartz'` (test_mac_capture_pixels); the Mac's
  command for a web address (test_settings_window_tools 1).
- Needs the game, or a window shown, with `LEAFPEEK_LIVE=1` (platform_contract 14, test_win_wgc 2); the game is not open
  (test_win_windows 1).
- Needs the project owner's recordings or captures, which are on the Mac (test_browser_recordings, test_debugger,
  test_descriptions, test_events_command, test_gains, test_inventory, test_learning, test_minimap, test_player_shop,
  test_shop_recording, test_sizes_recording, test_status_bar_recordings).
- `could not import 'PIL'` (test_investigate 1).
- The POSIX process group; Windows has job objects with their own tests (test_plugins 2, test_processes 2).
- A file without read permission cannot be made here (test_settings 2, test_host 1, test_progression_tracker 1): a non-goal.
- On Windows conftest chooses a folder outside the home folder instead (test_conftest 1).

**Deliberate changes on the Mac** (spec "Deliberate changes on the Mac"), each with the test that covers it there:

- Plugins start and end through `Child`: all of tests/test_plugins.py, and tests/test_processes.py.
- `_Process.end`'s last wait and the log thread's join are bounded:
  `test_a_plugin_that_cannot_be_ended_is_left_with_one_warning_and_the_host_goes_on`.
- host-process:
  - reads its input on a thread of its own: `test_pictures_in_views_out_and_a_clean_end`,
    `test_a_request_to_stop_while_a_picture_is_being_handled_still_saves`;
  - writes its view at least every 2 seconds: `test_the_view_is_written_again_when_it_has_not_changed`;
  - bounds its stop: `test_a_request_to_stop_ends_it_cleanly`,
    `test_a_request_to_stop_while_stopping_does_not_cut_it_short`,
    `test_a_message_still_being_handled_after_the_wait_is_left_with_a_warning`;
  - refuses JSON nested more than 100 deep before parsing it (added after the Mac run of step 4):
    `test_nesting_is_counted_outside_strings_and_refused_only_past_the_limit` and
    `test_input_that_cannot_be_answered_is_refused_and_it_goes_on`.
- `leafpeek.cli.main` writes UTF-8: `test_output_that_is_not_ascii_is_written_as_utf_8_whatever_the_system_s_encoding`.
- tools/moments.py and tools/build_templates.py raise `OSError` on a failed picture write. `pictures.write` raising is
  covered by `test_a_write_that_cannot_be_done_raises_os_error`, and test_build_templates.py's builds write through it. No
  test makes either command's write fail. This is deliberate (agreed with lp-mac): both commands only let `pictures.write`'s
  error through, and that error is tested.
- The recording header's `platform` and `os` come from the platform layer: test_recording.py's header test.
- Both HTTP servers (the plugins' page and browser-share) print nothing for a reader that goes away mid-answer
  (`ConnectionError`): `test_a_reader_that_drops_its_connection_mid_answer_prints_nothing`. Added in review round 1.
- browser-share and browser-app ignore further stop requests once they are stopping (`stops.ignore()` in `finally`), and
  browser-share stops through `StopRequests`: `test_the_share_stops_cleanly_when_asked_to_stop`. Added in review round 1.
- Standard output and error keep their error handlers when set to UTF-8, so standard error still prints text it cannot encode:
  `test_each_stream_keeps_its_error_handler_when_it_is_set_to_utf_8`. Added in review round 1.
- `Host.stop` waits at most `STOP_WAIT` (5 s) for the host's own thread: `test_stop_waits_for_a_stuck_step_only_so_long`.
  Added in review round 1.

The Mac half of this step (`.venv/bin/pytest`, check-rules, `tcw validate`) is lp-mac's.

## Step 11: Documentation Sync and the records

Written by hand. lp-mac runs `tcw validate`.

- `docs/design.md`:
  - Section 5: the `Processes`/`Child` and `StopRequests` interfaces, chosen inside the platform layer with no capture
    package. "Process group", "job object" and "console control event" are defined, with the POSIX and Windows
    implementations of each. `system_name()` and `system_details()` are the one way to describe the system.
  - Section 12.5: what is built on Windows is the job object, which also ends the plugin's programs if LeafPeek is ended. A
    program leaves only on purpose (its own session, or breakaway), and plugins never get console control events.
  - Section 14.4:
    - the whole suite runs on Windows, and there the tests choose `C:\Temp\leafpeek-tests` themselves;
    - the boundary test's rules: system calls, console events in tests, encoding, pictures, and the start rule, with
      desktop.py's one exception.
- `docs/displays.md`:
  - host-process: on Windows, Ctrl+Break to a host started in a new process group does what SIGTERM does, and a program
    without a console closes the input instead;
  - browser-share's readers: Ctrl+Break on Windows.
- `docs/plugins.md`: the job object, `TerminateJobObject`, ending when LeafPeek itself is ended, and leaving only with
  `CREATE_BREAKAWAY_FROM_JOB` (step 1 found breakaway allowed).
- `README.md`: the "Development" sentence of step 6 checked; nothing else.
- `AGENTS.md` ("Development"; CLAUDE.md is a link to it):
  - `.venv\Scripts\pytest` on Windows;
  - the tests choose their temporary folder there;
  - no test sends a console control event or uses `os.kill` (`tests/system_help.alive` instead).
- Records:
  - `host/manage-apps` and `host/process` descriptions with the wording of the spec's "Capability changes"; status
    unchanged.
  - `taxonomy/platform-layer`: part 3 had not set it yet, so it now reads the spec's sentence exactly.

## Fixes from review round 1

Each fix is listed with its test. "Fails before" means the test fails with the fix taken out (run on Windows).

1. **Wording:** AGENTS.md and design §5 and §14.4 now say what the rule enforces. No test uses `CTRL_C_EVENT`,
   `send_signal`, or `os.kill` outside system_help, and a test stops a program it started with `stoppable=True`
   through `Child.ask_to_stop`.
2. **Standard error's error handler** (cli.py): `reconfigure(encoding="utf-8", errors=stream.errors)`.
   `test_each_stream_keeps_its_error_handler_when_it_is_set_to_utf_8`: fails before.
3. **browser-share's stop:** `test_the_share_stops_cleanly_when_asked_to_stop` (`BROWSER` names a program that opens
   nothing). browser-share now puts its stop handler in place before its server answers, so a reader that sees the share can
   always stop it.
4. **One temporary folder per run** (conftest.py): each run on Windows writes in `C:\Temp\leafpeek-tests\run-*`
   (`tempfile.mkdtemp`). `_clear_old_runs` deletes only what was last changed more than `OLD_RUN` (6 hours) ago.
   Tests: `test_only_what_runs_left_long_ago_is_cleared`, `test_this_run_has_a_temporary_folder_of_its_own_on_windows`.
5. **Stop handlers take no lock:**
   - host-process's `stop_asked` only sets `signalled`, which `run`'s loop reads at each step.
   - browser-app and browser-share add to a list their loop reads.
   - base.py's `StopRequests.handle` docstring says a handler must take no lock.
   - `test_a_stop_request_takes_no_lock` (a thread holds the Event's lock; `stop_asked` must still return): fails before.
6. **Linear nesting check:** one pass over the only bytes that matter (backslash, quote, brackets), found with a
   one-character-class regex. It tracks whether it is inside a string, which byte an escape covers, and the depth.
   - `test_a_long_unclosed_string_of_escaped_quotes_is_checked_in_linear_time`: 200,000 pairs within 2 s; fails before.
   - `test_a_closed_string_is_left_by_its_quote_even_after_an_escaped_backslash` guards the escape handling.
7. **Job clean-up** (win/processes.py):
   - After a failed assignment, every clean-up step suppresses its own error, the job is closed in a `finally`, and the
     first error is raised.
   - `_jobs.terminate` raises when `TerminateJobObject` fails. `end_all` then logs the error, still closes the job,
     and returns `False`.
   - plugins.py's warning for `False` now names both causes and keeps its beginning.
   - Tests, Windows only, both failing before: `test_a_failed_assignment_raises_its_own_error_and_still_closes_the_job`
     and `test_a_job_windows_refuses_to_end_is_reported_and_still_closed`.
8. **Nesting limit documented:** docs/displays.md says an `M` or `G` message nested more than 100 deep is refused with
   `E`, and the process goes on.
9. **info.py:59:** single quotes inside the f-string, so it parses on 3.11.
10. **Step 8's file closing:**
    - `test_a_close_whose_flush_fails_still_closes_the_file` (`os.fsync` raises; the file is closed and the folder can
      be removed);
    - `test_a_header_that_cannot_be_written_closes_the_file` (`_write` raises in `__init__`).
    The fixes themselves were committed in step 8, so both pass with this round's changes taken out.
11. **The keep-alive test** (`test_it_ends_with_2_when_nobody_reads_its_output`): it reads on a thread of its own, waited for
    with a 30-second limit, so a view that never comes again fails the test rather than hang it.
12. **One QuietServer:** `leafpeek/host/quiet_server.py`, which imports neither the host nor the share; web_page.py and
    browser_share.py use it.
13. **The picture rule:**
    - It exempts only `leafpeek/frames/pictures.py`, by its whole path.
    - It resolves names through the imports as `sites_in` does, so `import cv2 as cv` and `from cv2 import imwrite` (also
      with `as`) are found, and so is the import line itself.
    - Its own test covers each form, and a name that only looks like OpenCV's.
14. **Documentation wording:**
    - design §5: only a child that is not stoppable starts with no console window.
    - plugins.md: "(on Windows, one started with `CREATE_BREAKAWAY_FROM_JOB`)".
    - the host/process capability and displays.md: "when its output is closed".
15. **Records:**
    - Spec decision 4 now says the handling-timeout test checks the warning and the exit code. `host.stop()` is
      `_run`'s, and the request-to-stop tests cover it.
    - Step 10's list of deliberate Mac changes now also lists: the quiet servers, browser-share's stop and ignoring repeat
      stops, standard error's error handler, and `Host.stop`'s limit.
16. **Host.stop's join:**
    - It is limited to `STOP_WAIT` (5 s).
    - When the limit runs out, a warning is logged ("the host's own thread was still busy 5 seconds after it was asked to
      stop; stopping anyway"). The queued display messages are left to the stuck thread rather than handled from two
      threads at once, and the plugins and the engine are still stopped.
    - `test_stop_waits_for_a_stuck_step_only_so_long`: fails before.

Windows after these fixes, the whole suite twice as in step 10: 1903 passed and 231 skipped both times (the skip reasons as in step
10), and check-rules exits 0. Each run wrote in a `run-*` folder of its own under `C:\Temp\leafpeek-tests`.

## Finishing two fixes, after review round 2

1. **Fix 5 everywhere:** the test program in `test_a_stoppable_program_asked_to_stop_runs_its_handler` (test_processes.py)
   now appends to a list in its stop handler, as LeafPeek's own programs do.
2. **Fix 16 without two threads on the plugins:**
   - `Plugins.close` first sets `closed` on every plugin.
   - `Plugins.step` returns at once when it is closed, before each plugin and after a plugin's failure, and `Running.step`
     does the same. So a step the host stopped waiting for, going on after `close`, starts no run, ends none and calls no
     run crashed.
   - `_Process.end`'s docstring says so.
   - `test_a_step_released_after_the_plugins_were_closed_starts_and_ends_nothing` (test_host.py): a step held past
     `STOP_WAIT` and released after `close` leaves every plugin's run as it was, and nothing is logged as crashed, failed
     or started. Without the change, every plugin's run is forgotten as crashed.
3. **test_browser_share.py:** `assert until(answers, 20)`. That file's `until` now returns `True`; it still raises when
   time runs out.
4. **base.py `Child.end_all`:** the docstring names the Windows case for `False` (Windows refused `TerminateJobObject`;
   the job is still closed).

Windows, the whole suite twice: 1904 passed, 230 skipped and 1 failed both times; check-rules exits 0. One skip fewer because the
game was open, so `test_win_windows`'s check of the game's window ran. The failure is
`test_a_loud_plugin_does_not_hold_up_the_host_and_its_log_keeps_its_size`.
- It fails the same way with this round's plugins.py change taken out, and it passed in every earlier run of this code
  (94bc7e5, both runs).
- The plugin writes 20 MB to standard error before it reads its input. The host turns it off as stuck when reading that takes
  more than 10 s, because the plugin's input pipe fills meanwhile.
- With the stuck limit raised, reading it took 12.7 s during these runs. Writing the log alone takes 3.6 s for 20,000 lines.
- The machine was busier than in earlier runs: the game was open, and four shells left by the tools were each using a whole
  processor.
- So the test runs close to its limit on this computer. It is not a fault of this change.

**The loud-plugin test made independent of the machine's load** (lp-mac's decision, option b):
- `test_a_loud_plugin_does_not_hold_up_the_host_and_its_log_keeps_its_size` raises `STUCK` to 300 seconds for itself
  only, with a comment saying why. It is about the log keeping its size and the host's step not being held up, and the stuck
  limit has its own tests.
- The plugin still writes 20 MB, far above the log's limit (10 KB and 2 older parts), so the cap is still proved.

Windows, the whole suite after this change: 1905 passed, 230 skipped, none failed, and check-rules exits 0. The game was open, and
the four busy shells were still running.

## Failures found during the build

- test_capture_names fails on the Windows PC, which now holds one capture the repository names (plan step 1). Decided by the
  Mac session: spec decision 10 (captures named by the repository belong to one computer), built in step 6.
