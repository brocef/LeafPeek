# Spec: the test guard covers writing, joins every thread a test starts, and fails the run for a late thread

This item also carries what is left of item
`2026-12-09-tests-never-write-debug-pictures-into-the-owner-s-data-folder-join-the-picture-saving-thread` (called
"item A" below). See the request's "Added 2026-12-09" section.

## Capability changes

None. This changes the tests' own safety checks, and one line of where an automatic recording works out its folder
(no change a player can see: in the real program the data folder does not change while it runs). `capabilities.yaml`
declares nothing.

## Problem

The tests must never change the owner's files in `~/LeafPeekData` (CLAUDE.md; design section 14.5). Today:

1. **The guard only covers deleting through one function.** `tests/conftest.py:52-71` replaces
   `leafpeek.frames.keeping._change` for the whole session and refuses any path outside pytest's base temporary
   folder. Nothing guards writing. `debug.save` and `debug.save_area` write with `cv2.imwrite` and `Path.write_text`
   (`leafpeek/frames/debug.py:17-39`), recordings are written by `RecordingWriter`, and the market analyzer opens
   SQLite files; none of these pass through `_change`.
2. **A late thread does not fail the run.** `pytest_sessionfinish` (`tests/conftest.py:86-91`) checks the refusals made
   so far, but a non-daemon thread still running then can be refused afterwards, while Python shuts down, and the run
   exits 0 (screenshot-limit item, review round 1, finding A).
3. **A refusal is reported against the wrong test.** `_nothing_refused` (`tests/conftest.py:74-83`) fails whichever
   test is running when a refusal is noticed, so a thread left over from an earlier test fails a later one.
4. **One thread still looks the data folder up itself.** `Clips.save` starts the writer thread
   (`leafpeek/frames/clips.py:63-76`), and the thread works out the recording's folder with
   `data.recording_path(name)` (`leafpeek/frames/clips.py:136`). If a test ends first, monkeypatch puts
   `LEAFPEEK_DATA` back as it was before the test (unset, for example, in `tests/test_recording.py:17`), and the
   recording goes to the owner's folder. This is the defect item A reported for debug pictures, in another place.

### What item A asked for, and what is already done (checked in the code)

- *Work out the debug folder on the calling thread*: done. `save_picture` works it out before starting its thread
  (`leafpeek/host/diagnostics.py:79`) and passes it in (line 84); `tests/test_clips.py:583-605`
  (`test_a_debug_picture_keeps_the_folder_it_was_asked_in`) shows it.
- *Every test that triggers `save_picture` joins the thread*: done by hand. `save_picture` returns its thread
  (`diagnostics.py:94-96`). The four tests that call the real function join it (`tests/test_clips.py:368-372`, 533,
  549, 562-573, 600-603); the other two tests that use `Watcher` replace `save_picture` (lines 312, 348). Nothing
  makes a future test do the same; item 2 of the Design does.
- *A session-wide guard that fails any test that writes under the real data folder*: not done (problem 1).
- A sweep for the same defect elsewhere: `grep -rn "data_folder()\|leafpeek_folder()\|recording_path(\|recordings_folder()" leafpeek`
  finds only `clips.py:136` running on a thread; every other call is on the calling thread or in a command-line tool
  that does not start a saving thread (problem 4).

### What a full run does today (measured 2026-12-09, at 5b0a06e)

A record-only pytest plugin (an audit hook plus a per-test thread check; not committed) ran the whole suite: 1598
passed, 4 skipped, 364 seconds. It found:
- no non-daemon thread still running after any test ended, and none at the end of the session;
- no file written, folder made, or file deleted anywhere in the home folder outside the repository;
- nothing in `~/LeafPeekData` newer than the start of the run.

It also showed that `cv2.imwrite` writes without raising Python's "open" audit event (it is C++ code), so an audit
hook alone does not see a debug picture's `.png`.

## Goals

1. Any attempt by a test, or a thread it started, to write, make a folder, rename, or delete in a protected place is
   refused before anything changes, and fails a test or the run. The protected places are:
   - the owner's LeafPeek folder (`LEAFPEEK_DATA` as it was when the session started, or `~/LeafPeekData`), and the data
     folder its `settings/core.yaml` names, if any;
   - the whole home folder, except the repository checkout, pytest's base temporary folder, and `__pycache__`
     folders (Python's compiled files).
2. Every non-daemon thread a test starts is joined when that test ends, so its refusals fail that test, not a later one.
3. At the end of the session, every remaining non-daemon thread is joined, with a time limit, before the last check:
   a late refusal, or a thread still running after the limit, makes the run exit non-zero.
4. The automatic recording's writer thread no longer looks up the data folder itself.
5. The existing guard on `keeping._change` (any path outside the base temporary folder is refused) stays exactly as it
   is, with its tests.

## Non-goals

- Programs that tests start as subprocesses. A guard in this process cannot reach them; each one today is given a
  temporary `LEAFPEEK_DATA` (screenshot-limit review round 1). A note, not a change.
- Daemon threads acting while Python shuts down, after `pytest_sessionfinish`. They are still refused (the guard stays
  in place until the process ends), but the exit status is already decided. Python stops them without waiting.
- Writes by C code other than `cv2.imwrite` and SQLite (for example, a future library that writes files in C). The
  guard covers what LeafPeek uses today; the sweep in the plan lists them.
- A file removed through `os.unlink(name, dir_fd=...)` with a relative name. `shutil.rmtree` works this way, and the
  guard refuses it at its own "shutil.rmtree" event, which carries the whole path. A relative name with a folder
  handle cannot be resolved to a path, so it is let through.
- Writes through a folder handle: `os.open(name, flags, dir_fd=...)`. The "open" audit event does not carry the folder
  handle, so the name cannot be placed. Nothing in LeafPeek or its tests writes this way. (Added after review 1.)
- Changes through a file already open: `os.fchmod`, `os.fchown`, `os.futimes` (and `os.utime`, `os.chmod` or
  `os.chown` given an open file instead of a path). These name no path. (Added after review 1.)
- Reading. Tests marked `owner_data` read the owner's recordings; reading stays allowed everywhere.
- Changing the screenshot or debug-picture limits, or `keeping._change`.

## Design

1. **The write guard** (tests/conftest.py, set up once by the existing session fixture `_guard`, never taken down):
   - At session start, before any test changes the environment, it records the protected folders as real paths
     (symbolic links resolved): `OWNER` = the LeafPeek folder from `leafpeek.frames.data.leafpeek_folder()`, plus
     `Path.home() / "LeafPeekData"`, plus the folder `data_folder` names in `OWNER/settings/core.yaml`. That file is
     read with `leafpeek.host.settings.read_values`; `data.data_folder()` is **not** called, because it makes the
     folder and keeps the answer for the whole process (`leafpeek/frames/data.py:34-48`). `HOME` = the real home
     folder. `ALLOWED` = the repository (the folder above `tests/`) and pytest's base temporary folder.
   - A path is refused when it is inside an `OWNER` folder (or a folder a test adds to `OWNER` for its own check), or
     when it is inside `HOME` and not inside an `ALLOWED` folder and has no `__pycache__` part.
   - One function, `refused(path) -> bool`, makes that decision. Tests call it directly.
   - `sys.addaudithook` checks these Python audit events: "open" with a mode that writes (`w`, `a`, `x` or `+`), or with
     `os.open` flags that write or create; "os.mkdir"; "os.rename" (both paths; `os.replace` raises the same event);
     "os.remove" (also raised by `os.unlink`); "os.rmdir"; "os.truncate"; "os.symlink" and "os.link" (the new path);
     "os.chmod"; "os.utime"; "shutil.rmtree"; "sqlite3.connect". A refused path is added to `REFUSED` and
     `OwnerDataTouched` is raised. That is a `BaseException`, so the code's own `except Exception` and
     `except OSError` handlers do not swallow it (checked: a hook that raises a `BaseException` stops `Path.mkdir`,
     `open` and `sqlite3.connect` before anything is made).
   - `cv2.imwrite` is replaced, for the session, by a function that runs the same check on its path first. All of
     LeafPeek calls it as `cv2.imwrite`, so the replacement is seen everywhere.
2. **Join at the end of each test.** `_nothing_refused` notes the threads alive before the test. After the test (it is
   torn down after the test's own fixtures), it joins each new non-daemon thread, sharing a time limit of
   `TEST_THREAD_WAIT = 5` seconds. Then, in this order, it fails the test if a thread is still running ("the thread
   <name> was still running 5 seconds after its test ended"), if the guard refused anything, or if `_change` was
   replaced.
3. **Join at the end of the session.** `pytest_sessionfinish` first joins every non-daemon thread other than the one it
   runs on, sharing a limit of `SESSION_THREAD_WAIT = 10` seconds. It then sets `session.exitstatus = 1`, and prints why,
   if a thread is still running or a refusal has not yet been reported.
4. **The recording's folder.** `Clips.save` works out `data.recording_path(self.saving)` under its lock, on the
   calling thread, and passes the path to `_write`, which no longer calls `data`.
5. Both time limits are module constants in conftest.py, so the tests of the guard can shorten them in a pytest run of
   their own.

## Acceptance criteria

All named tests are new unless marked. "Inner run" means a pytest run in a subprocess, through pytest's `pytester`
fixture (`runpytest_subprocess`), whose conftest.py is a copy of `tests/conftest.py`. Every folder an inner run is
asked to touch is made by the outer test with `tempfile.mkdtemp()`, outside every home folder and outside the inner
run's base temporary folder; the outer test checks it afterwards and removes it.

1. `tests/test_conftest.py::test_the_guard_s_protected_places`: `refused()` is true for
   `Path.home() / "LeafPeekData" / "debug" / "x.png"`, for `Path.home() / "Documents" / "x.txt"`, and for a file in the
   owner's LeafPeek folder as recorded at session start; it is false for a file in the repository, in the base
   temporary folder, and in a `__pycache__` folder under the home folder. Nothing is written.
2. `tests/test_conftest.py::test_the_guard_refuses_writing_in_a_protected_folder`, one case each for: `open(..., "w")`,
   `Path.write_text`, `Path.mkdir`, `os.open` with `O_CREAT | O_WRONLY`, `cv2.imwrite`, `os.remove`, `os.rename`,
   `shutil.rmtree`, `sqlite3.connect`. The folder (from `tempfile.mkdtemp()`, holding one file and one subfolder) is
   added to the protected list for the test. Each case raises `OwnerDataTouched` past an `except Exception`, adds one
   entry to `REFUSED` naming the path, and leaves the folder's listing and the file's bytes unchanged.
3. `tests/test_conftest.py::test_the_guard_lets_tests_read_a_protected_folder`: `open(..., "r")`, `os.listdir`,
   `Path.exists` and `cv2.imread` on the same kind of folder refuse nothing.
4. `tests/test_conftest.py::test_a_debug_picture_saved_on_a_thread_into_a_protected_folder_is_refused`:
   `diagnostics.save_picture` asked to save into a protected folder (made as in 2, with `LEAFPEEK_DATA` pointing at
   it) writes no file there, and its thread's refusal is in `REFUSED`.
5. `tests/test_conftest.py::test_a_thread_s_refusal_fails_its_own_test`: an inner run with two tests. `test_one` starts
   a non-daemon thread that waits 0.3 seconds and then asks `keeping._change` to delete in the outer test's folder;
   `test_two` waits 1 second and passes. The inner run exits non-zero, its report names `test_one` for the error and
   not `test_two`, and nothing in the folder was deleted.
6. `tests/test_conftest.py::test_a_thread_still_running_after_its_test_fails_that_test`: an inner run whose conftest
   sets `TEST_THREAD_WAIT` to 0.2 seconds; its only test starts a non-daemon thread that waits 2 seconds. The inner run
   exits non-zero and the report says the thread (by its name) was still running.
7. `tests/test_conftest.py::test_a_late_thread_fails_the_run`: an inner run whose test asks for a session fixture; the
   fixture's teardown (after the last test) starts a non-daemon thread that waits 0.3 seconds and then (a) asks
   `keeping._change` to delete in the outer test's folder and (b) opens a file for writing in a folder the inner test
   file added to the protected list. All inner tests pass, the inner run exits with status 1, its output names both
   refusals, and nothing in either folder changed. **This is the test that shows a late thread after the last test
   making the run exit non-zero.**
8. `tests/test_conftest.py::test_a_thread_still_running_at_the_end_fails_the_run`: as 7, but the thread waits 3
   seconds and the inner conftest sets `SESSION_THREAD_WAIT` to 0.3 seconds. Exit status 1, and the output names the
   thread.
9. `tests/test_conftest.py::test_a_clean_inner_run_exits_0`: an inner run whose test starts a thread that finishes at
   once, and whose session fixture starts one that finishes within 0.3 seconds. Exit status 0. (So that a guard that
   fails every run cannot pass 5-8.)
10. `tests/test_clips.py::test_an_automatic_recording_keeps_the_folder_it_was_asked_in`: `clips.save("x")` is called
    while `LEAFPEEK_DATA` is folder one; the writer is held (by replacing `RecordingWriter` in `leafpeek.frames.clips`
    with one that waits for an event) while `LEAFPEEK_DATA` changes to folder two; once released and finished, the
    recording is in folder one's `recordings/` and folder two has no `recordings/` folder. Fails before the change to
    `clips.py`.
11. The existing tests in `tests/test_conftest.py` (`test_an_unmarked_test_has_a_temporary_data_folder`,
    `test_the_guard_refuses_a_change_outside_the_temporary_folders`,
    `test_the_guard_passes_a_change_inside_the_temporary_folders_on`, `test_the_guard_is_in_place`) and in
    `tests/test_clips.py` pass unchanged.
12. The whole suite passes with the same 4 skips, no test identifier lost (collected count before and after compared),
    and takes no more than 10% longer than before the change (364 seconds on 2026-12-09).
13. After the whole suite, `find ~/LeafPeekData -newer <a file touched just before the run>` prints nothing.
14. `.venv/bin/leafpeek check-rules leafpeek/` exits 0 and `tcw validate` is clean.

## Risks

- **The hook refuses something harmless and breaks a test or an import.** A library could write a cache in the home
  folder, or Python a compiled file outside `__pycache__`. The measured run found no such write, and `__pycache__` is
  allowed. If one appears, it fails loudly (a refusal is never silent), and the plan names what to do.
- **The hook slows the suite.** It runs on every audited event, but resolves paths only for writing events. Criterion
  12 bounds it.
- **A thread joined at the end of each test waits for something that never finishes.** None does today (measured). A
  thread that does costs that test 5 seconds and fails it, which is the intended signal.
- **The inner runs.** They start Python with `cv2` and `numpy`, a few seconds each; five of them add perhaps 15
  seconds. They need `leafpeek` importable in the subprocess, done as `tests/test_logs.py:484-485` does.
- **The owner's settings file names a data folder that does not exist.** The guard protects the path anyway; it does
  not make it.

## Changes after plan review 1

Plan review 1 (comment of 2026-12-09T16:56:12Z) asked for twelve edits. They change this spec as follows; where a
section above says otherwise, this section wins.

1. **Daemon threads.** Measured again before building (2026-12-09, at efff7c4, a record-only plugin, whole suite):
   no non-daemon thread outlived its test. New daemon threads were still alive after 11 tests; all ended within 3
   seconds except one, the `leafpeek engine` thread of `tests/test_engine.py::test_stop_returns_soon_while_a_capture_is_waiting`,
   which sleeps 30 seconds on purpose. That test now releases its thread when it ends. So Goal 2 and Design 2 cover
   **every** new thread, daemon or not, and Goal 3 and Design 3 join **every** remaining thread, daemon or not. The
   Non-goal about daemon threads after `pytest_sessionfinish` now covers only a daemon thread started after that
   point (none is).
2. **Criterion 10** no longer holds `RecordingWriter` (the folder is worked out before it is called, so that test
   could not fail on the old code). It replaces `leafpeek.frames.clips.data.recording_path` with a wrapper that notes
   the thread that called it, and asserts every call was made on the test's own thread; it also checks the recording
   is in folder one. It fails on the old code.
3. **The write guard is in place before collection**: it is set up in `pytest_configure`, not in the session fixture
   `_guard` (which still replaces `keeping._change`, as before). `tests/test_browser_recordings.py` no longer calls
   `data.data_folder()` when it is imported (that made the data folder and fixed the process's answer); it uses the
   same no-making lookup as the guard.
4. **Folder handles.** A remove, rmdir, unlink, mkdir or similar event is let through unchecked only when its folder
   handle (`dir_fd`) is 0 or more and its path is relative. A relative path with `dir_fd` -1 or None is resolved
   against the current folder and checked.
5. `_nothing_refused` collects the threads still running, the new refusals and a replaced `_change` first, moves
   `_reported` forward, and then fails the test once, with one message naming all of them.
6. Events: "os.link" checks both paths; "os.symlink" checks only the new path; "os.chown", "os.chflags" and
   "os.lchflags" are added.
7. The `data_folder` value in the owner's `settings/core.yaml` is protected only when `chosen_data_folder` would use
   it (a non-empty string that starts with `~` or is a whole path), without making the folder.
8. `pytest_sessionfinish` sets the exit status to 1 only when it is 0, so it never hides another status.
9. At the start of the session, the run ends with a clear message if Python's temporary folder
   (`tempfile.gettempdir()`) is inside the home folder. It is never allowed.
10. Inner runs use `pytester.runpytest_subprocess` only. pytester gives each inner run a home folder of its own
    (`HOME` set to its temporary folder), so the inner guard's "home folder" is that folder.
11. AGENTS.md says what the guard covers: writes made by the test process itself, through Python or `cv2.imwrite`;
    not programs it starts, not other C code, not SQLite's `ATTACH`.
12. `Clips.save` works out the recording's folder before it sets `self._queue`, so a failure there leaves nothing
    half-started.

## Changes after review 1

Review 1 (`review/round-1.md`, rejected) and the orchestrator's decisions there change this spec as follows; where a
section above says otherwise, this section wins.

1. **Symbolic links (finding A).** A change made to a name itself is checked where the name is: the folder holding it
   is resolved, the last part is not. This covers `os.remove`, `os.rmdir`, both paths of `os.rename`, the new path of
   `os.symlink` and of `os.link`, and `os.lchflags`. So removing or renaming a symbolic link in a protected folder is
   refused even when the link points elsewhere. Changes that reach through a link to the file it points to are checked
   at that file, as before: `open` for writing, `cv2.imwrite`, `sqlite3.connect`, `os.mkdir`, `os.truncate`,
   `os.chflags` and the existing path of `os.link`. `os.chmod`, `os.chown` and `os.utime` serve `lchmod`, `lchown` and
   `follow_symlinks=False` as well, and their audit events do not say which, so both places are checked; so is
   `shutil.rmtree`'s. The refusal names the path that was refused. Criterion 2's test gains two cases: a symbolic link
   in the protected folder, pointing to a file in a `tempfile.mkdtemp()` folder, removed, and renamed out of the folder.
2. **Threads that threading did not start (finding B).** A thread started outside Python's threading module (by
   `_thread.start_new_thread`, or by C code such as a screen-capture callback) gets a stand-in `threading._DummyThread`
   when it calls `threading.current_thread()`, and such a stand-in cannot be joined. Both join loops pass over them. A
   new test (`test_a_thread_started_outside_threading_does_not_break_the_checks`) starts one during a test and one after
   the last test, in an inner run, which must pass with exit status 0.
3. **Not checked (finding E):** writes through a folder handle and changes through an already-open file, named in the
   Non-goals and in AGENTS.md.
4. **Criterion 12, restated (finding C).** The whole suite passes with the same 4 skips and no test identifier lost, and
   takes no more than 10% longer than before the change, plus the time of the new tests themselves. The waits for
   threads that used to run on after their tests ended are expected and are recorded, not counted. The before and after
   times are measured back to back, alternating three times each (before, after, before, after, before, after) with
   no other test suite running, and the medians compared. The 364 seconds above no longer applies.
