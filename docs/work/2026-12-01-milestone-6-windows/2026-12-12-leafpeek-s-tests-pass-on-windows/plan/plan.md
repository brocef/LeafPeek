# Plan: LeafPeek's tests pass on Windows

**Who does what.** The Windows session (`lp-win`) writes the code on the owner's Windows PC, on the branch `windows-tests`, one
commit per step, pushed to GitHub after each. The Mac session reviews each step's diff, runs the Mac checks on it, and commits the
TCW records. tcw is not installed on the Windows PC, so `lp-win` writes its comments and implement record by hand and `tcw
validate` is run on the Mac. **No step needs the owner**: nothing here uses the game, and the owner-only checks are in the QA plan
(comment 2026-12-12T18:26), done at the end with the owner's other QA.

**Commands on Windows** are for Windows PowerShell 5.1, as in part 1. Until step 3 lands, each Windows session sets the temporary
folder by hand (README.md:155-160); from step 3 on it must not, and step 11 checks the suite without it.

**Running the Windows suite before step 7.** `tests\test_plugins.py` hangs until step 7, so before then `lp-win` runs everything
else (`.venv\Scripts\pytest --ignore=tests\test_plugins.py`) plus the step's own tests, each pytest in a console of its own (a
console control event can end every program in one; see spec decision 3).

**After every step**: on the Mac `.venv/bin/pytest` passes and `.venv/bin/leafpeek check-rules leafpeek/` exits 0; on Windows the
step's own tests pass and no test that passed before the step fails (compared with step 1's baseline list).

## Step 1: find out what the spec leaves open (Windows; nothing committed to the repository)

Scratch scripts in `lp-win`'s own scratch folder, outside the repository, answer each question below. They start only small Python
programs of their own; none names a forbidden function.

1. **Baseline.** The suite as it fails today (`--ignore=tests\test_plugins.py`, TMPDIR set by hand), saved as the list of failing
   test ids, for later steps to compare with.
2. **The debugger test** (spec decision 11): run `tests\test_debugger.py::test_with_everything_off_the_debugger_draws_nothing_and_keeps_running`
   alone, then with its file, printing `_handles(view)` (the button texts and their owners) before the settings change and after.
   Find which handle is the extra one and why; say whether the cause is in the test, the debugger plugin, the host or the overlay
   model, and whether it is system-specific.
3. **M**: in a scratch copy of the M test, confirm that host-process's views thread gets `OSError` when the reader has closed its
   end of the pipe on Windows, and which one (spec Problem, M).
4. **G**: confirm that the capture folder left by `test_a_capture_whose_header_cannot_be_written_leaves_nothing` is left because
   `recording.jsonl` is still open (`RecordingWriter.__init__`).
5. **The job object**: a script that starts `python -c "<sleeps>"` with `CREATE_NO_WINDOW`, makes a job with
   `KILL_ON_JOB_CLOSE | BREAKAWAY_OK` and assigns `Popen._handle`, on Python 3.14. Record: the time from `Popen` returning to
   `AssignProcessToJobObject` returning (median and slowest of 100); whether the script's own process is already in a job when run
   from the console `lp-win` uses (`IsProcessInJob(GetCurrentProcess(), None, ...)`); whether a grandchild started with
   `CREATE_BREAKAWAY_FROM_JOB` is outside the job and survives `TerminateJobObject`; that a grandchild started normally ends with
   `TerminateJobObject`; and that killing the script itself (`Stop-Process`) ends the grandchild (kill on close).
6. **Ctrl+Break**: a child started with `CREATE_NEW_PROCESS_GROUP` that installs a `SIGBREAK` handler writing a file: after
   `send_signal(CTRL_BREAK_EVENT)`, the file exists and the sender's console and the sender are unaffected. And a child started
   with `CREATE_NO_WINDOW`: pressing Ctrl+C in the sender's console does not reach it (`lp-win` sends Ctrl+C to its own scratch
   console with a script that first sets itself to ignore it).
7. **The guard and `\\?\` paths**: for a folder under the home folder made for this check (and deleted after),
   `os.path.realpath` of its `\\?\Volume{GUID}\...` spelling (from `mountvol` or `GetVolumeNameForVolumeMountPointW`) and of its
   `\\?\GLOBALROOT\Device\HarddiskVolumeN\...` spelling: does each come back as the drive path? (Spec decision 5 chooses what
   step 3 does from this.)
8. **OpenBLAS** (spec decision 10): one plugin process of the test plugin `good`, started as the host starts it, with and without
   `OPENBLAS_NUM_THREADS=1`: its committed memory (`(Get-Process -Id <pid>).PrivateMemorySize64`) after `hello`.
9. **`icacls` and `tasklist`**: that `icacls <folder> /deny *<SID>:(OI)(CI)(W)` stops Python creating a file in the folder and
   `/remove:d` undoes it, run as `lp-win`'s user; and that `tasklist /FI "PID eq <n>" /FO CSV /NH` lists a running child and
   not an ended one, and how long it takes.

**Done when** the answers are posted as one comment on this item (by hand, in `comments/`), with the debugger test's cause, and the
scratch scripts and folders are deleted. If the debugger cause needs a design decision, the comment says so and the Mac session
decides it in review before step 10 (spec decision 11). If 5 shows breakaway refused, the comment says so, and step 7 skips the
`escapes` tests on Windows with that reason.

## Step 2: the boundary test's new forms (Mac or Windows)

- `tests/test_os_boundary.py`: the forms of spec decision 9, each with a case in `NEW_SITES`: constant-name `__import__`,
  `importlib.import_module` and `import_module`; star imports from `os`, `signal`, `sys`, `subprocess`, `platform`; aliases by plain
  assignment (`_Finder` records `name = <known name>` like an import); `posix`, `nt`, `curses`, `win32gui`, `win32con`,
  `win32process`, `pythoncom`, `comtypes` in `SYSTEM_MODULES`; `sysconfig.get_platform`, `sys.winver`, `time.tzset` in
  `SYSTEM_NAMES`; a comparison with `os.sep`, `os.altsep`, `os.linesep` or `os.pathsep`; the asyncio Windows and Unix names;
  `set_start_method`/`get_context` with `"fork"` or `"forkserver"`; a dictionary key in `KEYWORDS`. A case in
  `test_what_is_not_system_specific_is_not_a_site` each for `os.path.join(a, os.sep)` and `x = os.path` (not sites).
- `ALLOWED` is unchanged; the repository must show no new site.

**Done when** `pytest tests/test_os_boundary.py` passes on both computers.

## Step 3: the guard and the test helpers (Mac or Windows, then Windows)

- `tests/conftest.py`:
  - `_temporary_folder(home, temporary, system_drive, nt)`: a pure function returning the folder to use (spec decision 5, A), and
    `pytest_configure` calling it before `getbasetemp()`, setting `tempfile.tempdir` and `TMPDIR`, `TEMP`, `TMP` when it chose
    another folder, and making that folder. On a non-Windows system the existing refusal is unchanged.
  - The `\\?\` handling of spec decision 5 that step 1 item 7 chose (nothing, or `_plain` treating other `\\?\` and `\\.\` paths
    as protected, with `\\.\nul` let through).
  - The fixture `fake_home` (spec decision 5, J).
- `tests/system_help.py` (new): `alive(pid)` (spec decision 3) and `unwritable(path)` (spec decision 5, E), each with a module
  docstring saying it exists only for the tests' own programs and places.
- `tests/test_conftest.py`: `_temporary_folder` with made-up paths (Windows default inside home gives `<drive>\Temp\leafpeek-tests`;
  a folder outside home is kept; on a non-Windows system inside home gives the refusal); on Windows only, writes through the
  `\\?\Volume{...}\` and `\\?\GLOBALROOT\...` spellings of a protected folder are refused (acceptance criterion 8).
- `tests/test_system_help.py` (new): `alive` is true for a running child and false after it is waited for; `unwritable` stops
  creating a file in a folder and writing a file, and puts both back.
- Callers (E, J, N): test_logs.py:126-160 and :455-502 (the programs of their own get the folder made unwritable by the test,
  before they start), test_market_analyzer.py:880-917 (the `os.geteuid` check goes, `unwritable` skips for root),
  test_settings.py:541 and test_host_settings.py:325 (the `os.name == "nt"` skip goes; `unwritable` is used), test_recording.py:30
  (`fake_home`) and :35 (a folder under an ordinary file), test_logs.py:497 (both `HOME` and `USERPROFILE`), test_plugins.py:250
  (`os.devnull`).
- README.md "Development" (:155-160): the Windows temporary-folder instructions are replaced by one sentence saying the tests
  choose `C:\Temp\leafpeek-tests` themselves on Windows (kept here, not in step 12, so the README is never wrong between steps).

**Done when** the tests pass on the Mac, and on Windows in a new console with no temporary-folder setting: `test_conftest.py`,
`test_system_help.py`, `test_logs.py`, `test_market_analyzer.py`, `test_recording.py`, `test_settings.py`, `test_host_settings.py`
pass (inventory E and J fixed).

## Step 4: UTF-8 written out everywhere (Mac or Windows)

- `tests/test_os_boundary.py`: the encoding rule of spec decision 7 over leafpeek/ and tests/, with made-up cases for each form
  (and `read_text(encoding="utf-8")`, `open(p, "rb")`, `path.open("wb")` and `subprocess.run(..., text=True, encoding="utf-8")`
  not found).
- leafpeek/tools/info.py:59, leafpeek/frames/debug.py:25 and :37: `encoding="utf-8"`.
- Every site the rule finds in tests/ (including tests/plugins/), and `PYTHONIOENCODING=utf-8` in the environment of each test
  that starts a Python program and reads its text output (test_logs.py:497-502, test_browser_share.py:220-221, test_cli.py:19,
  test_host_process.py:209-211; the step finds any other through the rule's `text=True` form). test_cli.py:19 also gains
  `timeout=60` (spec decision 2).

**Done when** the rule passes on the repository on both computers, and on Windows
`tests\test_logs.py::test_the_game_s_window_found_and_lost_and_its_picture_s_size_are_each_one_line` passes (inventory F).

## Step 5: pictures, closing before deleting, shown paths (Mac or Windows)

- `leafpeek/frames/pictures.py` (new): `read` and `write` (spec decision 7, H).
- The 21 call sites of `grep -rn "cv2.imwrite\|cv2.imread" leafpeek` use them; recording.py:93, tables/seen.py:144 and
  frames/debug.py:22, :34 catch `OSError` where they tested `False`, with the same handling.
- `tests/test_os_boundary.py`: the picture rule (acceptance criterion 4).
- `tests/test_pictures.py` (new): a picture written and read back under a folder named with Korean and accented letters is equal;
  `read` of a missing file and of a non-picture is `None`; `write` to a folder that does not exist raises `OSError`.
- `leafpeek/frames/recording.py`: `RecordingWriter.__init__` closes its file and re-raises if anything after `open` fails (G).
  The other clean-ups (clips.py:130, :166) are read and, if any can run with a file open, closed first in the same way.
- D: tests/test_desktop.py:213, tests/test_run.py:114 and tests/test_logs.py:255 build their expected paths with `Path` (spec
  decision 6). No change in leafpeek/.

**Done when** the Mac suite passes, and on Windows test_keeping, test_clips, test_desktop, test_run, test_logs and test_pictures
pass (inventory H, G, D).

## Step 6: the two platform interfaces (Mac or Windows; then Windows) — the riskiest step's foundation

- `leafpeek/platform/base.py`: `Child`, `Processes`, `StopRequests` (spec decision 1).
- `leafpeek/platform/posix.py` (new): `PosixProcesses`, `PosixChild` (start with `start_new_session=True`; `running` with
  `waitid` and `WNOWAIT`; `end_all` with today's `_end_group` logic, returning `False` when the program was reaped by something
  else; `ask_to_stop` with `SIGTERM`), `PosixStopRequests`.
- `leafpeek/platform/win/_jobs.py` (new): kernel32's `CreateJobObjectW`, `SetInformationJobObject` (with the
  `JOBOBJECT_EXTENDED_LIMIT_INFORMATION` structure), `AssignProcessToJobObject`, `TerminateJobObject`, `CloseHandle`, declared on
  first call as `_system.py` does, plus the constants. Part 1's Windows test that every declared system function has its types
  covers this module too.
- `leafpeek/platform/win/processes.py` (new): `WinProcesses`, `WinChild`, `WinStopRequests` (spec decision 1). `ctypes` only
  inside functions; the module imports on a Mac.
- `leafpeek/platform/__init__.py`: `processes()`, `stop_requests()`, `system_name()`, `system_details()` (spec decision 1).
- `tests/test_processes.py` (new): the tests of spec decision 8, using `tests/system_help.alive`, with small programs written by
  the test into `tmp_path`.
- No caller changes yet: the boundary test's `ALLOWED` is unchanged.

**Done when** `tests/test_processes.py` passes on the Mac and on Windows (with its Windows-only job test), `check-rules` exits 0
on both, and `python -c "import leafpeek.platform.win.processes, leafpeek.platform.win._jobs"` succeeds on the Mac.

## Step 7: plugins through `Child` (Mac or Windows; then Windows) — the riskiest step

- `leafpeek/host/plugins.py`: `_Process` starts its program with `platform.processes().start(manifest.command, cwd=..., env=...,
  stdin=PIPE, stdout=PIPE, stderr=PIPE)`, with `OPENBLAS_NUM_THREADS` set to `1` unless the environment has it (spec decision 10;
  left out if step 1 item 8 showed no saving); `running` is `self._program.running()`; `end` is spec decision 2 (`end_all()`,
  then `wait(ENDED_WAIT)`, a warning if it still runs; today's "already collected" warning when `end_all()` returns `False`);
  `_end_group` goes; `how_it_ended` reads `returncode`. The imports of `os`
  for `waitid`/`killpg` and `signal` go. The module docstring of `_Process` and the comment at :242-243 say "group (on Windows, its
  job object)".
- `tests/test_os_boundary.py`: the six `host/plugins.py` entries leave `ALLOWED`; the wait rule of spec decision 2 over
  leafpeek/, with made-up cases (`subprocess.run([...])` and `p.communicate()` found; with `timeout=` not). (The tests rule of
  spec decision 3 comes in step 8, once test_browser_share.py no longer calls `send_signal`.)
- `tests/test_plugins.py`: `alive` comes from `tests/system_help.py`; the process-group tests (:535-570, :601-659) patch
  `leafpeek.platform.posix.os.killpg`, read the program as `runs[0]._program` (now a `PosixChild`), and are skipped on Windows
  with the reason "tests the POSIX process group; the job object has its own tests in test_processes.py"; the clean-up at
  :644-659 ends what is left with `Child.end_all()`. Every wait has a limit (:649).
- `tests/plugins/escapes/main.py`: leaves its group by system (spec decision 8). If step 1 found breakaway refused, the three
  `escapes` tests are skipped on Windows with that reason.
- `tests/test_debugger.py:333` (`_pid`) reads `_process._program.pid`, which `Child` still has.

**Done when** the Mac suite passes, and on Windows `tests\test_plugins.py` and `tests\test_processes.py` pass with no per-test time
limit (inventory K; L's `os.kill` is gone from test_plugins.py), and the boundary test passes on both.

## Step 8: host-process, browser-app and browser-share through `StopRequests` (Mac or Windows; then Windows)

- `leafpeek/host/process.py`: spec decision 4 (reader thread over its own descriptor, main thread waiting in steps, "stopping"
  with a 5-second wait for the message being handled, `stop_asked` setting the flag and "ended", `stop_requests().handle` and
  `.ignore()`). `signal` and `pthread_kill` go; the module docstring says how it stops on each system.
- `leafpeek/tools/browser_app.py` and `leafpeek/tools/browser_share.py`: `stop_requests().handle(stop.set)` and `ignore()`.
- `leafpeek/tools/browser_share.py` (`Share`'s server) and `leafpeek/host/web_page.py` (`serve`'s server): `handle_error` passes
  over a `ConnectionError` and keeps the default for anything else.
- `tests/test_os_boundary.py`: the six entries of host/process.py, tools/browser_app.py and tools/browser_share.py leave `ALLOWED`;
  the tests rule of spec decision 3 over every `.py` under tests/, with made-up cases (`os.kill` in a test file found, in
  `system_help.py` not; `CTRL_C_EVENT` found; `send_signal` found).
- `tests/test_host_process.py`: `Running` starts host-process with `platform.processes().start(..., stoppable=True)`; the two
  SIGTERM tests become `test_a_request_to_stop_ends_it_cleanly` and `test_a_request_to_stop_while_stopping_does_not_cut_it_short`,
  using `ask_to_stop()` (exit 130, or 0 when the input closed first, never killed by the request itself); a new test: a request to
  stop while a picture is being handled still exits 130 with `current.json` saved.
- `tests/test_browser_share.py:213-251`: the app is started stoppable and asked to stop; renamed
  `test_the_app_writes_only_in_its_own_folder_and_saves_when_asked_to_stop`; `killed.wait(10)` at :205. A new test: a reader that
  drops its connection mid-answer prints nothing on the share's standard error.

**Done when** the Mac suite passes, and on Windows test_host_process.py (all, including M's test) and test_browser_share.py pass
(inventory I and M), and the tests rule passes on the repository (L).

## Step 9: recording.py asks the platform layer (Mac or Windows)

- `leafpeek/frames/recording.py`: the header's `platform` and `os` come from `platform.system_name()` and
  `platform.system_details()`; `import platform as _platform` goes.
- `tests/test_os_boundary.py`: the `frames/recording.py` entry leaves `ALLOWED`, which then holds only desktop.py's three and
  host/logs.py's two entries.
- `tests/test_recording.py`: the header on this computer says `here()` for `platform`, as before.

**Done when** the Mac suite passes and the boundary test passes on both computers.

## Step 10: the debugger test (Mac or Windows)

The fix step 1 found (or the review decided), in the file it named, with a test that fails without it on the computer where it
failed. If the cause was a race in the test (for example `before` taken before the debugger's first drawing), the test waits for
the state it needs, with a limit, rather than sleeping.

**Done when** `tests/test_debugger.py` passes on both computers, ten runs in a row on Windows.

## Step 11: the whole suite (Windows, then Mac)

On Windows, in a new PowerShell console with no temporary-folder setting and no per-test time limit:

```powershell
.venv\Scripts\pytest
.venv\Scripts\leafpeek check-rules leafpeek\
```

Then a second run to look for tests that pass only sometimes. Any failure is fixed in the step it belongs to (as a new commit),
not here. On the Mac: `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/`, `tcw validate`.

**Done when** both Windows runs exit 0, the Mac checks pass, and the implement record lists the Windows counts and every skip
reason (acceptance criterion 1).

## Step 12: Documentation Sync and records (Mac or Windows)

AGENTS.md (and CLAUDE.md, its copy) has no Documentation Sync section; the documents follow from AGENTS.md's rule to keep
docs/design.md current and from what this change makes untrue:

- `docs/design.md`:
  - section 5: the `Processes`/`Child` and `StopRequests` interfaces, with "job object", "process group" and "console control
    event" defined; that they are chosen inside the platform layer and need no capture package; the POSIX and Windows
    implementations in a sentence each (spec decision 1);
  - section 12.5: "on Windows, milestone 6, a job object will do the same" becomes what is built, including kill on close and
    leaving on purpose (breakaway);
  - section 14.4: the tests run on Windows; the boundary test also checks tests/ for console events, and the encoding, picture and
    wait rules.
- `docs/displays.md:112` and `:126`: on Windows, Ctrl+Break (to a host started in a new process group, from the same console)
  does what SIGTERM does, and a program without a console closes the input instead.
- `docs/plugins.md:134`: on Windows the plugin's job object; ended with `TerminateJobObject`; a program leaves it only with
  `CREATE_BREAKAWAY_FROM_JOB` (or cannot, if step 1 found breakaway refused).
- `README.md`: the "Development" sentence of step 3 checked; nothing else.
- `AGENTS.md` and `CLAUDE.md`: in "Development", that on Windows the tests choose their temporary folder themselves and never send
  console events; how to run them on Windows (`.venv\Scripts\pytest`).
- Records: `tcw capabilities set` for `leafpeek.capabilities/host/manage-apps` and `.../host/process`, and `tcw taxonomy set` for
  `leafpeek.taxonomy/platform-layer`, with the wording of the spec's "Capability changes".

**Done when** `tcw validate` passes on the Mac and the Mac session has reviewed the wording.

## Verification beyond the tests

- **The platform-layer review** (design section 2): a person reads `leafpeek/platform/posix.py`, `win/processes.py` and
  `win/_jobs.py` against the rules before the branch is merged: every function called acts on a program LeafPeek started itself
  (its job, its process handle from `subprocess`), none opens or asks about another process by number, and nothing reaches the
  game. The Mac session asks for it in the review stage and does not merge without it.
- **What the tests cannot show**: that Ctrl+Break and Ctrl+C pressed by a person behave as the QA plan says (the tests send the
  event from a program, not from the keyboard), and that a plugin's programs end when LeafPeek is ended from Task Manager
  (`test_processes.py` ends a test program with `Popen.kill()`, which is the same call, but not LeafPeek itself). Both are in the
  QA plan or follow from the same call; the implement record says which.
- **Scratch work** in step 1 stays outside the repository and is deleted; nothing in it uses the game.

## Traceability

| Acceptance criterion | Steps |
|---|---|
| 1 Windows suite, no time limit, no setting | 3, 7, 8, 10, 11 |
| 2 Mac suite, check-rules, tcw validate | every step, 11, 12 |
| 3 `ALLOWED` holds only part 3's sites | 7, 8, 9 |
| 4 the rules in test_os_boundary.py | 2 (forms), 4 (encoding), 5 (pictures), 7 (waits), 8 (tests rule) |
| 5 test_processes.py | 6 |
| 6 host-process and browser-app stop on Windows | 8 |
| 7 a plugin that ignores goodbye is ended with its programs | 7 |
| 8 `\\?\` spellings refused | 1, 3 |
| 9 conftest's choice of temporary folder | 3 |
| 10 pictures | 5 |
| 11 step 1's comment | 1 |
| 12 documents and records | 3 (README), 12 |
