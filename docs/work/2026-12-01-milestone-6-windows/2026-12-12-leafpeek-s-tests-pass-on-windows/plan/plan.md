# Plan: LeafPeek's tests pass on Windows

**Who does what.** The Windows session (`lp-win`) writes the code on the owner's Windows PC, on the branch `windows-tests`, one
commit per step, pushed to GitHub after each. The Mac session reviews each step's diff, runs the Mac checks on it, and commits the
TCW records. tcw is not installed on the Windows PC, so `lp-win` writes its comments and implement record by hand and `tcw
validate` is run on the Mac. **No step needs the owner**: nothing here uses the game, and the owner-only checks are in the QA plan
(the newest comment that starts "QA plan"), done at the end with the owner's other QA.

**Order.** The process and stop steps come first (steps 2, 3 and 4, after step 1's checks). **Part 3
(.../2026-12-12-overlay-and-leafpeek-run-on-windows) waits only on them**: once step 4 is reviewed and merged, part 3 can build on
`processes()`, `stop_requests()`, `system_name()` and `system_details()`, while this part goes on with steps 5 to 11, none of
which part 3 needs. Each step is committed and reviewed on its own.

**Commands on Windows** are for Windows PowerShell 5.1, as in part 1. Until step 6 lands, each Windows session sets the temporary
folder by hand (README.md:155-160); from step 6 on it must not, and step 10 checks the suite without it.

**Running the Windows suite before step 3.** `tests\test_plugins.py` hangs until step 3, and its `alive` helper sends Ctrl+C to
the console, so before then `lp-win` runs everything else (`.venv\Scripts\pytest --ignore=tests\test_plugins.py`) plus the step's
own tests, each pytest in a console of its own (spec decision 3).

**After every step**: on the Mac `.venv/bin/pytest` passes and `.venv/bin/leafpeek check-rules leafpeek/` exits 0; on Windows the
step's own tests pass and no test that passed before the step fails (compared with step 1's baseline list).

## Step 1: find out what the spec leaves open (Windows; nothing committed to the repository)

Scratch scripts in `lp-win`'s own scratch folder, outside the repository, answer each question below. They start only small Python
programs of their own; none names a forbidden function, and none asks about a process LeafPeek's scripts did not start.

1. **Baseline.** The suite as it fails today (`--ignore=tests\test_plugins.py`, TMPDIR set by hand), saved as the list of failing
   test ids, for later steps to compare with.
2. **M, a write to a reader that has gone**: in a scratch copy of the M test, confirm that host-process's views thread gets
   `OSError` when the reader has closed its end of the pipe on Windows, and which one (spec Problem, M).
3. **A write stuck on a full pipe** (spec decision 4, "Closing the output cannot block"): a script whose daemon thread writes to
   an unbuffered pipe (`buffering=0`, `closefd=False`) that its parent neither reads nor closes, until the write blocks; the main
   thread then returns without closing the descriptor. Record that the script exits within a second, and its exit code.
4. **G**: confirm that the capture folder left by `test_a_capture_whose_header_cannot_be_written_leaves_nothing` is left because
   `recording.jsonl` is still open (`RecordingWriter.__init__`).
5. **The job object**: a script that starts `python -c "<sleeps>"` with `CREATE_NO_WINDOW`, makes a job with
   `KILL_ON_JOB_CLOSE | BREAKAWAY_OK` and assigns `Popen._handle`, on Python 3.14. Record:
   - the gap, from just before `Popen` is called to `AssignProcessToJobObject` returning (median and slowest of 100), since the
     child starts running inside `Popen` (spec decision 1);
   - whether the script's own process is already in a job when run from the console `lp-win` uses
     (`IsProcessInJob(GetCurrentProcess(), None, ...)`);
   - whether a grandchild started with `CREATE_BREAKAWAY_FROM_JOB` is outside the job and survives `TerminateJobObject`;
   - that a grandchild started normally ends with `TerminateJobObject`;
   - that killing the script itself (`Stop-Process`) ends the grandchild (kill on close);
   - whether a console program that the `CREATE_NO_WINDOW` child starts (`python -c "<sleeps>"`, started with no flags) opens a
     console window of its own (spec decision 1: if it does, step 2 uses `CREATE_NEW_CONSOLE` with a hidden window instead).
6. **Ctrl+Break**:
   - a child started with `CREATE_NEW_PROCESS_GROUP` that installs a `SIGBREAK` handler writing a file: after
     `send_signal(CTRL_BREAK_EVENT)`, the file exists and the sender and its console are unaffected;
   - a child started with `CREATE_NO_WINDOW`: a Ctrl+C or Ctrl+Break sent to the sender's whole console
     (`GenerateConsoleCtrlEvent(..., 0)`, as a key press does, from a script that first sets itself to ignore both, in a scratch
     console of its own) does not reach it;
   - **what PowerShell 5.1 does** when Ctrl+Break is sent to its whole console while a Python program runs in it: whether the
     Python program gets `SIGBREAK`, and whether the PowerShell window stays open and usable afterwards. The QA plan's Ctrl+Break
     checks rely on this; if PowerShell itself ends, the comment says so and the QA plan is corrected before QA.
7. **The guard and `\\?\` paths**: for a folder under the home folder made for this check (and deleted after),
   `os.path.realpath` of its `\\?\Volume{GUID}\...` spelling (from `mountvol` or `GetVolumeNameForVolumeMountPointW`) and of its
   `\\?\GLOBALROOT\Device\HarddiskVolumeN\...` spelling: does each come back as the drive path? (Spec decision 5 chooses what
   step 6 does from this.)
8. **`icacls` and `tasklist`**, run as `lp-win`'s user:
   - with `icacls <folder> /deny *<SID>:(WD,AD)`: creating a file in the folder fails; reading a file already inside, listing the
     folder, and rewriting a file already inside all still work; `/remove:d` undoes it;
   - with `icacls <file> /deny *<SID>:(WD,AD)`: reading the file works, writing it fails;
   - `tasklist /FI "PID eq <n>" /FI "IMAGENAME eq python.exe" /FO CSV /NH` lists a running Python child and not an ended one, and
     how long it takes.

**Done when** the answers are posted as one comment on this item (by hand, in `comments/`), and the scratch scripts and folders
are deleted. If item 5 shows breakaway refused, the comment says so, and step 3 skips the `escapes` tests on Windows with that
reason. If item 5 measures the gap at more than a few milliseconds, or item 3 shows the script does not exit, the Mac session
decides in review before step 2 (spec Risks).

## Step 2: the two platform interfaces (Mac or Windows; then Windows)

- `leafpeek/platform/base.py`: `Child`, `Processes` (no `text` argument: binary pipes only), `StopRequests` (spec decision 1).
- `leafpeek/platform/posix.py` (new): `PosixProcesses`, `PosixChild` (start with `start_new_session=True`; `running` with
  `waitid` and `WNOWAIT`; `end_all` with today's `_end_group` logic, returning `True` quietly when LeafPeek's own `wait` reaped it
  and `False` when something else did; `ask_to_stop` with `SIGTERM`), `PosixStopRequests`.
- `leafpeek/platform/win/_jobs.py` (new): kernel32's `CreateJobObjectW`, `SetInformationJobObject` (with the
  `JOBOBJECT_EXTENDED_LIMIT_INFORMATION` structure), `AssignProcessToJobObject`, `TerminateJobObject`, `CloseHandle`, declared on
  first call as `_system.py` does, plus the constants. Part 1's Windows test that every declared system function has its types
  covers this module too.
- `leafpeek/platform/win/processes.py` (new): `WinProcesses`, `WinChild`, `WinStopRequests` (spec decision 1): not stoppable with
  `CREATE_NO_WINDOW` (or `CREATE_NEW_CONSOLE` with a hidden window, if step 1 item 5 found a grandchild opens a window);
  stoppable with `CREATE_NEW_PROCESS_GROUP` only; the two never combined. `ctypes` only inside functions; the module imports on a
  Mac.
- `leafpeek/platform/__init__.py`: `processes()`, `stop_requests()`, `system_name()`, `system_details()` (spec decision 1).
- `tests/system_help.py` (new): `alive(pid)` (spec decision 3, with the image-name filter on Windows), with a module docstring
  saying it exists only for the tests' own programs.
- `tests/test_system_help.py` (new): `alive` is true for a running child and false after it is waited for.
- `tests/test_processes.py` (new): the tests of spec decision 8, using `alive`, with small programs written by the test into
  `tmp_path`; `end_all()` before `wait()` on both systems, and the POSIX-only cases of `end_all` after LeafPeek's own `wait` and
  after another reaper.
- No caller changes yet: the boundary test's `ALLOWED` is unchanged.

**Done when** `tests/test_processes.py` and `tests/test_system_help.py` pass on the Mac and on Windows (with the Windows-only job
test), `check-rules` exits 0 on both, and `python -c "import leafpeek.platform.win.processes, leafpeek.platform.win._jobs"`
succeeds on the Mac.

## Step 3: plugins through `Child` (Mac or Windows; then Windows) — the riskiest step

- `leafpeek/host/plugins.py`: `_Process` starts its program with `platform.processes().start(manifest.command, cwd=..., env=...,
  stdin=PIPE, stdout=PIPE, stderr=PIPE)`; `running` is `self._program.running()`; `end` is spec decision 2 (poll `running()`
  until `until`, `end_all()`, then `wait(ENDED_WAIT)`; today's "already collected" warning when `end_all()` returns `False`; the
  `ENDED_WAIT` warning when `wait` returns `None`); `_end_group` goes; `how_it_ended` reads `returncode`, or says it could not be
  ended. `Plugins._say`'s `previous.join()` (:458) gets the limit `OUTPUT_WAIT + 1`. The imports of `os` for `waitid`/`killpg`
  and `signal` go. The docstring of `_Process.end` and the comment at :242-243 say "group (on Windows, its job object)".
- `tests/test_os_boundary.py`: the six `host/plugins.py` entries leave `ALLOWED`; the start rule of spec decision 2 over
  leafpeek/, with desktop.py:48 as its one allowed site (marked "part 3"), and made-up cases (`subprocess.Popen(...)` in a
  made-up core file found, in a made-up `leafpeek/platform/` file not; `subprocess.run([...])` found; with `timeout=` not).
- `tests/test_plugins.py`: `alive` comes from `tests/system_help.py`; the process-group tests (:535-570, :601-659) patch
  `leafpeek.platform.posix.os.killpg`, read the program as `runs[0]._program` (now a `PosixChild`), and are skipped on Windows
  with the reason "tests the POSIX process group; the job object has its own tests in test_processes.py"; the clean-up at
  :644-659 ends what is left with `Child.end_all()`. Every wait has a limit (:649). New: the `ENDED_WAIT` warning test of spec
  decision 8.
- `tests/plugins/escapes/main.py`: leaves its group by system (spec decision 8). If step 1 found breakaway refused, the three
  `escapes` tests are skipped on Windows with that reason.
- `tests/test_debugger.py:333` (`_pid`) reads `_process._program.pid`, which `Child` still has.

**Done when** the Mac suite passes, and on Windows `tests\test_plugins.py` and `tests\test_processes.py` pass with no per-test time
limit (inventory K; L's `os.kill` is gone from test_plugins.py), and the boundary test passes on both.

## Step 4: host-process, browser-app and browser-share through `StopRequests` (Mac or Windows; then Windows)

- `leafpeek/host/process.py`: spec decision 4: the reader thread over `os.fdopen(os.dup(0), "rb")`; the main thread waiting in
  steps of 0.2 s; the views thread writing at least every `KEEP_ALIVE = 2` seconds; "stopping" with a 5-second wait for the
  message being handled and its warning when that runs out; `out` unbuffered with `closefd=False`, closed by `os.close` only when
  `Process`'s lock is had within 1 second; `stop_asked` setting the flag and "ended"; `stop_requests().handle` and `.ignore()`.
  `signal` and `pthread_kill` go; the module docstring says how it stops on each system.
- `leafpeek/tools/browser_app.py` and `leafpeek/tools/browser_share.py`: `stop_requests().handle(stop.set)` and `ignore()`.
- `leafpeek/tools/browser_share.py` (`Share`'s server) and `leafpeek/host/web_page.py` (`serve`'s server): `handle_error` passes
  over a `ConnectionError` and keeps the default for anything else.
- `tests/test_os_boundary.py`: the four entries of host/process.py (two), tools/browser_app.py and tools/browser_share.py leave
  `ALLOWED`; the tests rule of spec decision 3 over every `.py` under tests/, read as a syntax tree, with made-up cases (`os.kill`
  in a test file found, in `system_help.py` not; `CTRL_C_EVENT` found; `send_signal` found; each word in a comment or a string
  not found).
- `tests/test_host_process.py`: `Running` starts host-process with `platform.processes().start(..., stoppable=True)`; the two
  SIGTERM tests become `test_a_request_to_stop_ends_it_cleanly` and `test_a_request_to_stop_while_stopping_does_not_cut_it_short`,
  using `ask_to_stop()` (exit 130, or 0 when the input closed first, never killed by the request itself); M's test checks exit 2
  within 10 s with the input open and the view unchanged. New tests: a request to stop while a picture is being handled still
  exits 130 with `current.json` saved; the handling timeout (a stand-in `handle` that blocks) logs its warning, and `host.stop()`
  runs; the view is written again within 3 seconds when it has not changed.
- `tests/test_browser_share.py:213-251`: the app is started stoppable and asked to stop; renamed
  `test_the_app_writes_only_in_its_own_folder_and_saves_when_asked_to_stop`; `killed.wait(10)` at :205. A new test: a reader that
  drops its connection mid-answer prints nothing on the share's standard error.
- `docs/displays.md`: the `V` row says "and at least every 2 seconds", and the sentence "or the process may wait for it forever"
  says the process ends anyway, without its last view (kept with this step so the protocol's description is never wrong).

**Done when** the Mac suite passes, and on Windows test_host_process.py (all, including M's test) and test_browser_share.py pass
(inventory I and M), and the tests rule passes on the repository (L). **Part 3 may start building on steps 2 to 4 from here.**

## Step 5: recording.py asks the platform layer (Mac or Windows)

- `leafpeek/frames/recording.py`: the header's `platform` and `os` come from `platform.system_name()` and
  `platform.system_details()`; `import platform as _platform` goes.
- `tests/test_os_boundary.py`: the `frames/recording.py` entry leaves `ALLOWED`, which then holds only desktop.py's three and
  host/logs.py's two entries.
- `tests/test_recording.py`: the header on this computer says `here()` for `platform` as before, and `system_details()` for `os`.

**Done when** the Mac suite passes and the boundary test passes on both computers.

## Step 6: the guard and the test helpers (Mac or Windows, then Windows)

- `tests/conftest.py`:
  - `_temporary_folder(home, temporary, system_drive, nt)`: a pure function returning the folder to use (spec decision 5, A), and
    `pytest_configure` calling it before `getbasetemp()`, setting `tempfile.tempdir` and `TMPDIR`, `TEMP`, `TMP` when it chose
    another folder, making that folder, and deleting what earlier runs left in it other than `pytest-of-<user>`. On a non-Windows
    system the existing refusal is unchanged.
  - The `\\?\` handling of spec decision 5 that step 1 item 7 chose (nothing, or `_plain` treating other `\\?\` and `\\.\` paths
    as protected, with `\\.\nul` let through).
  - The fixture `fake_home` (spec decision 5, J).
- `tests/system_help.py`: `unwritable(path)` (spec decision 5, E: `(WD,AD)` with no inheritance on Windows).
- `tests/test_conftest.py`: `_temporary_folder` with made-up paths (Windows default inside home gives `<drive>\Temp\leafpeek-tests`;
  a folder outside home is kept; on a non-Windows system inside home gives the refusal); the clean-up deletes a left file but not
  `pytest-of-<user>`, and nothing in a folder the person set; on Windows only, writes through the `\\?\Volume{...}\` and
  `\\?\GLOBALROOT\...` spellings of a protected folder are refused (acceptance criterion 8).
- `tests/test_system_help.py`: `unwritable` stops creating a file in a folder and writing a file, leaves reading a file inside
  the folder and listing it possible, and puts both back.
- Callers (E, J, N): test_logs.py:126-160 and :455-502 (the programs of their own get the folder made unwritable by the test,
  before they start), test_market_analyzer.py:880-917 (the `os.geteuid` check goes, `unwritable` skips for root),
  test_settings.py:541 and test_host_settings.py:325 (the `os.name == "nt"` skip goes; `unwritable` is used), test_recording.py:30
  (`fake_home`) and :35 (a folder under an ordinary file), test_logs.py:497 (both `HOME` and `USERPROFILE`), test_plugins.py:250
  (`os.devnull`).
- README.md "Development" (:155-160): the Windows temporary-folder instructions are replaced by one sentence saying the tests
  choose `C:\Temp\leafpeek-tests` themselves on Windows (kept here, not in step 11, so the README is never wrong between steps).

**Done when** the tests pass on the Mac, and on Windows in a new console with no temporary-folder setting: `test_conftest.py`,
`test_system_help.py`, `test_logs.py`, `test_market_analyzer.py`, `test_recording.py`, `test_settings.py`, `test_host_settings.py`
pass (inventory E and J fixed).

## Step 7: UTF-8 written out everywhere (Mac or Windows)

- `tests/test_os_boundary.py`: the encoding rule exactly as spec decision 7 writes it, over leafpeek/ and tests/, with made-up
  cases for each form found and each example not found (`read_text(encoding="utf-8")`, `open(p, "rb")`, `path.open("wb")`,
  `webbrowser.open("http://...")`, `Image.open(path)`, `subprocess.run(..., text=True, encoding="utf-8")`), and its docstring
  listing what it does not find.
- A one-time `grep` for the forms the rule does not find (`os.fdopen`, `io.TextIOWrapper`, `codecs.open`, `tempfile.*` in a text
  mode, `gzip`/`bz2`/`lzma.open` in a text mode) in leafpeek/ and tests/; each one found is fixed and listed in the implement
  record.
- `leafpeek/cli.py`: `main` reconfigures `sys.stdout` and `sys.stderr` to UTF-8 first thing (spec decision 7).
- leafpeek/tools/info.py:59, leafpeek/frames/debug.py:25 and :37: `encoding="utf-8"`.
- Every site the rule finds in tests/ (including tests/plugins/). No `PYTHONIOENCODING` anywhere; tests that read a `leafpeek`
  command's text output decode it as UTF-8 (test_logs.py:497-502, test_browser_share.py:220-221, test_cli.py:19,
  test_host_process.py:209-211, and any other the rule's `text=True` form finds). test_cli.py:19 also gains `timeout=60` (spec
  decision 2).
- `tests/test_cli.py`: a new test starts `python -m leafpeek` with a command that prints a letter outside ASCII, output piped, no
  encoding setting, and checks the text decoded as UTF-8.

**Done when** the rule passes on the repository on both computers, and on Windows
`tests\test_logs.py::test_the_game_s_window_found_and_lost_and_its_picture_s_size_are_each_one_line` and the new test_cli test
pass (inventory F).

## Step 8: pictures, closing before deleting, shown paths (Mac or Windows)

- `leafpeek/frames/pictures.py` (new): `read` and `write` (spec decision 7, H).
- The 21 call sites of `grep -rn "cv2.imwrite\|cv2.imread" leafpeek` use them; recording.py:93, tables/seen.py:144 and
  frames/debug.py:22, :34 catch `OSError` where they tested `False`, with the same handling; tools/moments.py:57 and
  tools/build_templates.py:169 now raise on a failed write (the deliberate change of spec decision 7).
- `tests/test_os_boundary.py`: the picture rule (acceptance criterion 4).
- `tests/test_pictures.py` (new): a picture written and read back under a folder named with Korean and accented letters is equal;
  `read` of a missing file, of an empty file and of a non-picture is `None`; `write` to a folder that does not exist raises
  `OSError`.
- `leafpeek/frames/recording.py`: `RecordingWriter.__init__` closes its file and re-raises if anything after `open` fails (G).
  The other clean-ups (clips.py:130, :166) are read and, if any can run with a file open, closed first in the same way.
- D: tests/test_desktop.py:213, tests/test_run.py:114 and tests/test_logs.py:255 build their expected paths with `Path` (spec
  decision 6). No change in leafpeek/.

**Done when** the Mac suite passes, and on Windows test_keeping, test_clips, test_desktop, test_run, test_logs and test_pictures
pass (inventory H, G, D).

## Step 9: the debugger test (Mac or Windows)

- `tests/test_debugger.py`: `_handles` is replaced by `has_handle(view, name)` and the set of plugin names with a handle (spec
  decision 9); `test_with_everything_off_the_debugger_draws_nothing_and_keeps_running` asserts that `"debugger"` is in the set
  before and not after, and that every other plugin in the set before is still in it after.

**Done when** `tests/test_debugger.py` passes on the Mac, and on Windows ten runs in a row (acceptance criterion 13).

## Step 10: the whole suite (Windows, then Mac)

On Windows, in a new PowerShell console with no temporary-folder setting and no per-test time limit:

```powershell
.venv\Scripts\pytest
.venv\Scripts\leafpeek check-rules leafpeek\
```

Then a second run to look for tests that pass only sometimes. Any failure is fixed in the step it belongs to (as a new commit),
not here. On the Mac: `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/`, `tcw validate`.

**Done when** both Windows runs exit 0, the Mac checks pass, and the implement record lists the Windows counts, every skip
reason, and the deliberate Mac changes of spec decision 2 with the test that covers each (acceptance criterion 1).

## Step 11: Documentation Sync and records (Mac or Windows)

AGENTS.md (and CLAUDE.md, its copy) has no Documentation Sync section; the documents follow from AGENTS.md's rule to keep
docs/design.md current and from what this change makes untrue:

- `docs/design.md`:
  - section 5: the `Processes`/`Child` and `StopRequests` interfaces, with "job object", "process group" and "console control
    event" defined; that they are chosen inside the platform layer and need no capture package; the POSIX and Windows
    implementations in a sentence each; `system_name()` and `system_details()` as the one way to describe the system (spec
    decision 1);
  - section 12.5: "on Windows, milestone 6, a job object will do the same" becomes what is built, including kill on close,
    leaving on purpose (breakaway), and that plugins never get console events;
  - section 14.4: the tests run on Windows; the boundary test also checks tests/ for console events, and the encoding, picture and
    start rules.
- `docs/displays.md:112` and `:126`: on Windows, Ctrl+Break (to a host started in a new process group, from the same console)
  does what SIGTERM does, and a program without a console closes the input instead. (The `V` row and the "forever" sentence were
  changed in step 4.)
- `docs/plugins.md:134`: on Windows the plugin's job object; ended with `TerminateJobObject`; a program leaves it only with
  `CREATE_BREAKAWAY_FROM_JOB` (or cannot, if step 1 found breakaway refused).
- `README.md`: the "Development" sentence of step 6 checked; nothing else.
- `AGENTS.md` and `CLAUDE.md`: in "Development", that on Windows the tests choose their temporary folder themselves and never send
  console events; how to run them on Windows (`.venv\Scripts\pytest`).
- Records: `tcw capabilities set` for `leafpeek.capabilities/host/manage-apps` and `.../host/process`, with the wording of the
  spec's "Capability changes". For `leafpeek.taxonomy/platform-layer`: if part 3 has not yet set it, `tcw taxonomy set` with the
  spec's sentence exactly; if it has, check that it reads exactly that sentence.

**Done when** `tcw validate` passes on the Mac and the Mac session has reviewed the wording.

## Verification beyond the tests

- **The platform-layer review** (design section 2): a person reads `leafpeek/platform/posix.py`, `win/processes.py` and
  `win/_jobs.py` against the rules before the branch is merged: every function called acts on a program LeafPeek started itself
  (its job, its process handle from `subprocess`), none opens or asks about another process by number, and nothing reaches the
  game. The Mac session asks for it in the review of step 2 and does not merge without it.
- **What the tests cannot show**: that Ctrl+Break and Ctrl+C pressed by a person behave as the QA plan says (the tests send the
  event from a program, not from the keyboard; step 1 item 6 sends it to a whole console as a key press does), and that a
  plugin's programs end when host-process is ended from Task Manager (`test_processes.py` ends a test program with `Popen.kill()`,
  which is the same call, but not LeafPeek itself). Both are in the QA plan.
- **Scratch work** in step 1 stays outside the repository and is deleted; nothing in it uses the game.

## Traceability

| Acceptance criterion | Steps |
|---|---|
| 1 Windows suite, no time limit, no setting | 3, 4, 6, 9, 10 |
| 2 Mac suite, check-rules, tcw validate | every step, 10, 11 |
| 3 `ALLOWED` holds only part 3's sites | 3, 4, 5 |
| 4 the rules in test_os_boundary.py | 3 (start), 4 (tests), 7 (encoding), 8 (pictures) |
| 5 test_processes.py | 2 |
| 6 host-process and browser-app stop on Windows; timeout and warning tests | 3, 4 |
| 7 a plugin that ignores goodbye is ended with its programs | 3 |
| 8 `\\?\` spellings refused | 1, 6 |
| 9 conftest's choice of temporary folder | 6 |
| 10 pictures | 8 |
| 11 step 1's comment | 1 |
| 12 documents and records | 4 (displays.md), 6 (README), 11 |
| 13 the debugger test, ten runs | 9 |
