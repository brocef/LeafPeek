# Implement round 1

Worked on top of commit efff7c4. This round answers plan review 1, the comment of 2026-12-09T16:56:12Z: all twelve
edits it asked for were made first, and recorded under "Changes after plan review 1" at the end of `spec/spec.md` and
of `plan/plan.md`, before any code was changed.

Every whole-suite run below was made in the foreground, after touching a marker file in the scratch folder
(`/private/tmp/claude-501/s/838861347434/scratchpad/marker-N`). After each one, `find ~/LeafPeekData -newer <marker>`
printed nothing, and after the last one `find ~/LeafPeekData -newer marker-0` (the marker touched before the first run)
also printed nothing. Nothing in this round wrote, renamed or deleted anything in `~/LeafPeekData` or in the home folder
outside the repository. All runs used `-p no:cacheprovider`, so pytest did not write its cache folder either.

## Before step 1: the baseline

- `.venv/bin/pytest --collect-only -q` (saved as `before.txt` in the scratch folder): 1619 tests collected.
- Whole suite: **1615 passed, 4 skipped, 287.2 seconds** (the spec's 364 seconds was an older, slower measurement; the
  10% bound below is taken against 287.2).

## Plan review edit 1: the daemon-thread measurement, and the decision

A record-only pytest plugin (`threadprobe.py` in the scratch folder; not committed) ran the whole suite: after each test,
including its teardown, it listed the threads the test had started that were still alive, daemon or not, joined them
with a shared 5-second limit, and noted which were still alive after that. Result (1615 passed, 4 skipped, 298.7 s):

- No non-daemon thread was alive after any test, and no thread at all was alive at the end of the session.
- New daemon threads were alive after 11 tests: `leafpeek-shared-input` and HTTP request threads in
  `tests/test_browser_share.py` (3 tests, ended within 2.0 s), `leafpeek plugin good` / `leafpeek plugin escapes` in
  `tests/test_plugins.py` (6 tests, ended within 3.0 s), and `Thread-140 (read)` in
  `tests/test_settings_window_tools.py` (ended at once). All of these ended within 5 seconds.
- One did not: the `leafpeek engine` thread of
  `tests/test_engine.py::test_stop_returns_soon_while_a_capture_is_waiting`, still alive after 5 seconds. The test's
  frame input sleeps 30 seconds on purpose (it shows that `stop()` returns while a capture waits), and the thread just
  sat out those 30 seconds after the test ended.

Decision: that test now waits on a `threading.Event` instead of `time.sleep(30)` and sets it in a `finally` when it
ends, so its thread ends with it (what it checks is unchanged). With that, every daemon thread ends within 5 seconds, so
**the checks join daemon threads as well**: after each test, every new thread, daemon or not, is joined; after the last
test, every remaining thread, daemon or not. A refusal on any thread therefore fails a test or the run. Recorded in the
spec (its edit 1).

## What was done

### Step 1: join each test's threads when it ends; the inner-run helper

- `pyproject.toml`: `addopts = ["-p", "pytester"]`.
- `tests/test_conftest.py`: the helper `_inner` (inner conftest.py = this conftest.py plus `settings`; the tests as
  `test_inner.py`; `PYTHONPATH` with the repository; `pytester.runpytest_subprocess(timeout=60)` only), the fixture
  `target` (a `tempfile.mkdtemp()` folder holding a dot capture folder, named by `GUARD_TARGET`, removed after), and
  the tests `test_a_thread_s_refusal_fails_its_own_test` (criterion 5) and
  `test_a_thread_still_running_after_its_test_fails_that_test` (criterion 6).
- Run on the old conftest.py first: both failed as they should. The first's inner run reported
  `ERROR test_inner.py::test_two` (the refusal blamed on the wrong test); the second's inner run passed, not noticing
  the slow thread.
- `tests/conftest.py`: `TEST_THREAD_WAIT = 5`. `_nothing_refused` notes the threads alive before the test; after it,
  joins every new thread (daemon included, edit 1) under one shared deadline, then gathers the threads still running,
  the new refusals and a replaced `_change`, moves `_reported` forward, and fails once with one message naming all of
  them (edit 5).
- `tests/test_engine.py`: the change described under edit 1.
- Both tests then passed (`tests/test_conftest.py tests/test_engine.py`: 21 passed).

### Step 2: join the remaining threads at the end of the session

- `tests/test_conftest.py`: `test_a_late_thread_fails_the_run` (criterion 7, part a at this point),
  `test_a_thread_still_running_at_the_end_fails_the_run` (criterion 8) and `test_a_clean_inner_run_exits_0`
  (criterion 9), sharing a helper `_late` that writes an inner test file whose session fixture starts a thread in its
  teardown, after the last test.
- Run on the old `pytest_sessionfinish`: the first two failed (the inner runs exited 0), the third passed. **This is the
  plan's Verification 5, the by-hand check**: with the old `pytest_sessionfinish`, `test_a_late_thread_fails_the_run`
  fails.
- `tests/conftest.py`: `SESSION_THREAD_WAIT = 10`. `pytest_sessionfinish` joins every thread other than its own,
  daemon included, under one shared deadline; prints the threads still running and the refusals not yet reported; sets
  `session.exitstatus = 1` only when it was 0 (edit 8).
- Whole suite after steps 1 and 2: **1620 passed, 4 skipped, 297.0 s**; no test failed for a thread still running.

### Step 3: the write guard

- Tests first, in `tests/test_conftest.py`: the fixture `protected` (a `tempfile.mkdtemp()` folder with `a.txt` and
  `sub/`, added to `conftest.EXTRA` for the test; its refusals taken back from `REFUSED` and the folder removed after it
  leaves `EXTRA`); `test_the_guard_s_protected_places` (criterion 1); `test_the_guard_refuses_writing_in_a_protected_folder`,
  nine cases (criterion 2; it compares a recursive listing, not only the top one); `test_the_guard_lets_tests_read_a_protected_folder`
  (criterion 3); `test_a_debug_picture_saved_on_a_thread_into_a_protected_folder_is_refused` (criterion 4);
  `test_a_late_thread_fails_the_run` extended with part b (a second folder, `GUARD_WRITE_TARGET`, protected by the
  inner test file, and the late thread opening `late.txt` in it for writing); `test_the_guard_is_in_place` extended with
  `assert getattr(cv2.imwrite, "guard", False)`; and `test_a_temporary_folder_inside_the_home_folder_ends_the_run`
  (edit 9; it sets `TMPDIR` inside pytester's folder, which is the inner run's home folder).
- Run before the guard existed: 4 failed and 11 errors (no `refused`, `OWNER` or `EXTRA`; the late run exited 0; the
  temporary-folder run did not stop).
- `tests/conftest.py`:
  - `OWNER`, `EXTRA`, `HOME`, `ALLOWED`; `owner_data_folder(leafpeek)` (the core settings' `data_folder` by
    `chosen_data_folder`'s rules, without making it or keeping the answer; edit 7); `refused(path)`; `_refuse`.
  - An audit hook (`_audit`) over "open" (a mode with `w`, `a`, `x` or `+`, or write/create flags), "sqlite3.connect"
    (not `""` or `":memory:"`; a `file:` address's path), and "os.mkdir", "os.rename" (both paths), "os.remove",
    "os.rmdir", "os.truncate", "os.symlink" (the new path only), "os.link" (both paths), "os.chmod", "os.chown",
    "os.chflags", "os.lchflags", "os.utime", "shutil.rmtree" (edit 6). A path is let through unchecked only when its
    folder handle is an int of 0 or more and the path is relative (edit 4). The argument places were checked first by
    running each call under a printing hook (os.remove's `dir_fd` is -1, as the review said).
  - `pytest_configure` (`trylast`, once): ends the run with a usage error if `tempfile.gettempdir()` is inside the home
    folder (edit 9); records `OWNER` (`data.leafpeek_folder()`, `~/LeafPeekData`, `owner_data_folder`), `HOME`, and
    `ALLOWED` (the repository and pytest's base temporary folder); adds the hook; replaces `cv2.imwrite` with a checking
    function marked `.guard = True`. This is before collection (edit 3). Neither is ever taken down.
  - Module docstring and `_guard`'s docstring say what is guarded.
- `tests/test_browser_recordings.py`: `CHROME` uses `owner_data_folder(data.leafpeek_folder())` instead of
  `data.data_folder()`, so importing the file makes no folder and fixes no answer (edit 3).
- The debug-picture test's thread ends with its refusal, which pytest shows as a warning; the test is marked
  `filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")`, as the plan allowed.
- `tests/test_conftest.py` then: 22 passed.
- Whole suite: **1633 passed, 4 skipped, 306.6 s**. **Nothing harmless was refused, so no folder was added to
  `ALLOWED`.**

### Step 4: the automatic recording works out its folder on the calling thread

- `tests/test_clips.py`: `test_an_automatic_recording_keeps_the_folder_it_was_asked_in` (criterion 10, as changed by
  edit 2): wraps `data.recording_path` as `leafpeek.frames.clips` sees it to note the calling thread, calls
  `clips.save("x")`, changes `LEAFPEEK_DATA`, ends the recording, and asserts every call was on the test's own thread,
  the recording is in the first folder's `recordings/`, and the second folder has none.
- Run on the old `clips.py`: failed, the call was made on the `leafpeek clip` thread.
- `leafpeek/frames/clips.py`: `save` works out `path = data.recording_path(name)` before it sets `self.saving` and
  `self._queue` (edit 12) and passes `path` to `_write(self, path, what, waiting)`, which uses `path.name` in its log
  lines and in `self.failed` (same text as before) and no longer calls `data`.
- `tests/test_clips.py tests/test_recording.py`: 52 passed.

### Step 5: Documentation Sync

`tcw work docs`: the project declares no documentation entries, and AGENTS.md (CLAUDE.md is a symbolic link to it) has
no Documentation Sync section, so no entry fires. Documents this change made out of date, updated:
- `tests/conftest.py`: module docstring, `_guard`, `_nothing_refused`, `pytest_sessionfinish`, `pytest_configure`.
- `tests/test_conftest.py`: module docstring.
- `pyproject.toml`: the `owner_data` marker now reads "reads the owner's data folder; the guard refuses any write to it".
- `AGENTS.md`, "Development": one bullet saying what the guard refuses, that a refusal is a defect to fix and not a check
  to loosen, and (edit 11) that it covers only the test process's own writes through Python or `cv2.imwrite`: not
  programs a test starts, not other C code, not SQLite's `ATTACH`.
- `docs/design.md`: no change (`grep -n "conftest\|owner_data" docs/design.md` prints nothing).
- Taxonomy and capabilities: no change; `capabilities.yaml` declares nothing.

## Results (commands run just now, after the last change)

- `.venv/bin/pytest --collect-only -q`: 1638 collected. Compared with `before.txt`: no test identifier lost, 19 added
  (the 18 the plan listed plus the edit-9 test): `test_clips.py::test_an_automatic_recording_keeps_the_folder_it_was_asked_in`;
  in `test_conftest.py`: `test_a_clean_inner_run_exits_0`,
  `test_a_debug_picture_saved_on_a_thread_into_a_protected_folder_is_refused`, `test_a_late_thread_fails_the_run`,
  `test_a_temporary_folder_inside_the_home_folder_ends_the_run`, `test_a_thread_s_refusal_fails_its_own_test`,
  `test_a_thread_still_running_after_its_test_fails_that_test`, `test_a_thread_still_running_at_the_end_fails_the_run`,
  `test_the_guard_lets_tests_read_a_protected_folder`, `test_the_guard_s_protected_places`, and
  `test_the_guard_refuses_writing_in_a_protected_folder` for `cv2.imwrite`, `open for writing`, `os.open`, `os.remove`,
  `os.rename`, `Path.mkdir`, `Path.write_text`, `shutil.rmtree`, `sqlite3.connect`.
- `.venv/bin/pytest -q`: **1634 passed, 4 skipped in 303.4 s** (the same 4 skips). Against the 287.2 s baseline that
  is 5.7% longer, inside the 10% bound (criterion 12).
- `find ~/LeafPeekData -newer <marker>`: nothing (criterion 13).
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved (criterion 14).

## Folders allowed

None. The write guard refused nothing in the whole suite apart from what its own tests asked for.

## What the plan or spec got wrong, and departures

- The spec's baseline time (364 s) was older and slower than today's run (287 s); the bound is taken against today's.
- The plan joined only non-daemon threads; the measurement (edit 1) showed one test leaving a daemon thread for 30
  seconds, so that test was changed and daemon threads are now joined too. `tests/test_engine.py` was changed for this
  (a test with a leftover thread, which the brief allowed).
- The plan set up the write guard in the session fixture `_guard`; it is in `pytest_configure` (edit 3). `_guard`
  still replaces `keeping._change`, unchanged.
- The plan's criterion-10 test held `RecordingWriter`, which could not fail on the old code (the folder was worked out
  in the argument list before the replaced `RecordingWriter` was called); replaced as edit 2 said.
- One test more than the plan listed (`test_a_temporary_folder_inside_the_home_folder_ends_the_run`, for edit 9): 19
  new collected items, not 18.
- `ALLOWED`'s base temporary folder is read from pytest's private `config._tmp_path_factory`, since `pytest_configure`
  runs before any fixture; `trylast` makes sure it exists by then. If pytest renames it, the guard fails at start, loudly.
- The `protected` fixture compares a recursive listing (the plan said the folder's listing), so that a change inside
  `sub/` is seen too.
- In inner runs, the copied conftest.py takes the folder above pytester's folder as "the repository", which contains
  the inner home folder; so in inner runs the home-folder rule allows everything, and the inner tests rely on `EXTRA`
  and the `_change` guard instead. This does not weaken the outer run.

## Records changed

- `spec/spec.md` and `plan/plan.md`: "Changes after plan review 1" added.
- No taxonomy or capability records (none declared).
