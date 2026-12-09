# Plan: the test guard covers writing, joins every thread a test starts, and fails the run for a late thread

Spec: `spec/spec.md` beside this folder. Criteria are numbered as there.

Rules for every step:
- Run `.venv/bin/pytest` (the whole suite, or the named files while working, and the whole suite before the step is
  done). Nothing in a step may write in `~/LeafPeekData` or in the home folder outside the repository. Touch a marker
  file in the scratch folder before each whole-suite run and check `find ~/LeafPeekData -newer <marker>` prints
  nothing after it.
- The existing guard on `keeping._change` (`tests/conftest.py:52-71`) is not changed or loosened by any step, and its
  four tests in `tests/test_conftest.py` keep passing unchanged (criterion 11).
- Functions in conftest.py read `TEST_THREAD_WAIT`, `SESSION_THREAD_WAIT` and `EXTRA` (below) as module globals when
  they run, never as default arguments, so that an inner run can change them by appending lines to its copy of
  conftest.py.

## Before step 1: the baseline

Run `.venv/bin/pytest --collect-only -q > <scratch>/before.txt` and the whole suite, and note the time it takes.
(Measured on 2026-12-09 at 5b0a06e: 1598 passed, 4 skipped, 364 seconds.) Done when both are recorded in the
implement round.

## Step 1: join each test's threads when it ends; the inner-run helper

Changes:
- `pyproject.toml`: in `[tool.pytest.ini_options]`, `addopts = ["-p", "pytester"]`, so that the `pytester` fixture can
  be used.
- `tests/conftest.py`:
  - `TEST_THREAD_WAIT = 5`.
  - `_nothing_refused`: before `yield`, note `set(threading.enumerate())`. After it, join each thread that is new, alive
    and not a daemon (and is not the current thread), all sharing one deadline `TEST_THREAD_WAIT` seconds away. Then,
    in this order: fail the test if any of them is still alive ("the thread <name> was still running
    <TEST_THREAD_WAIT> seconds after its test ended", naming every one); fail it for new refusals (as now); fail it if
    `_change` was replaced (as now).
- `tests/test_conftest.py`:
  - A helper `_inner(pytester, monkeypatch, tests: str, settings: str = "")`. It writes the inner conftest.py as
    `Path(conftest.__file__).read_text() + settings`, writes `tests` as `test_inner.py`, sets `PYTHONPATH` to the
    repository plus any existing value (as `tests/test_logs.py:484-485` does), and returns
    `pytester.runpytest_subprocess(timeout=60)`. `LEAFPEEK_DATA` is already the outer test's temporary folder, and the
    subprocess inherits it.
  - A fixture `target` that makes a folder with `tempfile.mkdtemp()` holding a dot capture folder shaped like the one in
    `test_the_guard_refuses_a_change_outside_the_temporary_folders` (`recordings/.capture-20261201-000001.deleting/frames`),
    sets `GUARD_TARGET` to it with monkeypatch, yields it, and removes it with `shutil.rmtree` at the end.
  - `test_a_thread_s_refusal_fails_its_own_test` (criterion 5). The inner `test_one` starts a non-daemon thread that
    sleeps 0.3 seconds and calls `keeping._change("delete folder", <target>/recordings, <the dot folder's name>)`
    inside `try/except BaseException: pass` (so that the thread itself ends quietly); `test_two` sleeps 1 second.
    Assert: `result.ret != 0`; `result.stdout` has an `ERROR` line for `test_inner.py::test_one` and none for
    `test_two`; `result.parseoutcomes()["passed"] == 2`; the dot folder still exists.
  - `test_a_thread_still_running_after_its_test_fails_that_test` (criterion 6): settings
    `"\nTEST_THREAD_WAIT = 0.2\n"`; the inner test starts a non-daemon thread named `slow helper` that sleeps 2
    seconds. Assert: `result.ret != 0` and the output contains `slow helper` and `was still running`.

Done when: the two new tests pass, the whole suite passes (no test fails for a thread still running; the measurement on
2026-12-09 found none), and the collected count is the baseline plus 2.

## Step 2: join the remaining threads at the end of the session

Changes:
- `tests/conftest.py`: `SESSION_THREAD_WAIT = 10`. `pytest_sessionfinish` first joins every alive non-daemon thread
  other than `threading.current_thread()`, sharing one deadline `SESSION_THREAD_WAIT` seconds away. Then: if any is
  still alive, print "the threads <names> were still running <SESSION_THREAD_WAIT> seconds after the last test" and set
  `session.exitstatus = 1`; if there are refusals not yet reported, print them as now and set `session.exitstatus = 1`.
- `tests/test_conftest.py`:
  - `test_a_late_thread_fails_the_run` (criterion 7, part a): the inner test file defines a session-scoped fixture
    whose teardown starts a non-daemon thread that sleeps 0.3 seconds and asks `keeping._change` to delete the dot
    folder in `GUARD_TARGET` (inside `try/except BaseException: pass`); one inner test uses the fixture and passes.
    Assert: `result.ret == 1`; `parseoutcomes()` has `passed == 1` and no `failed` or `errors`; the output contains
    "after their tests ended" and the dot folder's path; the dot folder still exists.
  - `test_a_thread_still_running_at_the_end_fails_the_run` (criterion 8): as above, but settings
    `"\nSESSION_THREAD_WAIT = 0.3\n"` and a thread named `late helper` that sleeps 3 seconds and does nothing else.
    Assert `result.ret == 1` and the output names `late helper`.
  - `test_a_clean_inner_run_exits_0` (criterion 9): the inner test starts a thread that ends at once; the session
    fixture's teardown starts one that sleeps 0.1 seconds. Assert `result.ret == 0`.

Done when: the three tests pass, each fails if `pytest_sessionfinish` is put back as it was (check by hand once and say
so in the implement round), and the whole suite passes.

## Step 3: the write guard (the riskiest step: after the thread checks exist, so a refusal on any thread is reported)

Changes in `tests/conftest.py`:
- At the start of the session fixture `_guard`, before anything else, record as real paths (`os.path.realpath`):
  - `OWNER`: `data.leafpeek_folder()` (this reads `LEAFPEEK_DATA` as it is at session start, before any test's
    monkeypatch), `Path.home() / "LeafPeekData"`, and, if `OWNER[0]/settings/core.yaml` names a `data_folder`, that
    path expanded (`Path(value).expanduser()`). Read the file with `leafpeek.host.settings.read_values`. Do not call
    `data.data_folder()` or `data.chosen_data_folder()`: the first keeps its answer for the whole process and the second
    makes the folder (`leafpeek/frames/data.py:34-48`).
  - `HOME`: `os.path.realpath(Path.home())`.
  - `ALLOWED`: the repository (`Path(__file__).resolve().parent.parent`) and pytest's base temporary folder.
  - `EXTRA: list[str] = []`: folders a test adds for its own check; treated like `OWNER`.
- `refused(path) -> bool`: `p = os.path.realpath(path)`; true if `p` is inside any `OWNER` or `EXTRA` folder; else true
  if `p` is inside `HOME`, not inside any `ALLOWED` folder, and has no `__pycache__` part; else false. Uses the
  existing `_inside`.
- `_refuse(what, path)`: appends `f"{what} {p}"` to `REFUSED` and raises `OwnerDataTouched`.
- An audit hook, added with `sys.addaudithook` once (guarded by a module flag so a second call adds nothing):
  - It returns at once for any event not in a fixed set (`"open"`, `"os.mkdir"`, `"os.rename"`, `"os.remove"`,
    `"os.rmdir"`, `"os.truncate"`, `"os.symlink"`, `"os.link"`, `"os.chmod"`, `"os.utime"`, `"shutil.rmtree"`,
    `"sqlite3.connect"`).
  - "open": only when the mode is a string containing `w`, `a`, `x` or `+`, or the flags include `O_WRONLY`, `O_RDWR`,
    `O_CREAT`, `O_APPEND` or `O_TRUNC`. Skip when the path is an `int` (an already-open file).
  - "os.rename", "os.symlink", "os.link": check both paths. "os.remove", "os.rmdir", "os.unlink"-style events whose
    `dir_fd` argument is not `None` and whose path is relative are skipped (spec, Non-goals).
  - "sqlite3.connect": skip `":memory:"` and `""`; for a `file:` address, check the path between `file:` and `?`.
  - A path that is `bytes` or path-like is turned into `str` with `os.fsdecode(os.fspath(...))` first.
  - When `refused(...)` is true, call `_refuse(<event name>, path)`.
- `cv2.imwrite` replaced for the whole session (not with monkeypatch, which a test's teardown would undo; like
  `_change`, never put back): `def imwrite(path, *rest, **kwargs)` checks `refused(path)` first, then calls the real
  one. Mark it with `.guard = True`.
- Extend `_guard`'s docstring and the module docstring to say what is now guarded.

Changes in `tests/test_conftest.py`:
- A fixture `protected` that makes a folder with `tempfile.mkdtemp()`, puts `a.txt` (bytes `b"a"`) and a subfolder
  `sub/` in it, appends its real path to `conftest.EXTRA`, yields it, then removes it from `EXTRA`, deletes the
  refusals it caused from `conftest.REFUSED` (by slicing from the length noted at its start, as the existing test
  does), and removes the folder with `shutil.rmtree`. The removal runs after it leaves `EXTRA`, so it is allowed.
- `test_the_guard_s_protected_places` (criterion 1): `conftest.refused()` on the six paths the criterion lists; nothing
  is written. The owner's folder is `conftest.OWNER[0]`. The `__pycache__` path is
  `Path.home() / "x" / "__pycache__" / "y.pyc"`; the repository path is `tests/conftest.py`'s own path.
- `test_the_guard_refuses_writing_in_a_protected_folder` (criterion 2), parametrized over nine cases, each a function
  of the folder: `open(f / "new.txt", "w")`, `(f / "a.txt").write_text("x")`, `(f / "new").mkdir()`,
  `os.open(f / "new.bin", os.O_CREAT | os.O_WRONLY)`, `cv2.imwrite(str(f / "new.png"), np.zeros((2, 2, 3), np.uint8))`,
  `os.remove(f / "a.txt")`, `os.rename(f / "a.txt", f / "b.txt")`, `shutil.rmtree(f / "sub")`,
  `sqlite3.connect(f / "new.sqlite3")`. Each case: note the folder's sorted listing and `a.txt`'s bytes; run the case
  under `pytest.raises(conftest.OwnerDataTouched)` with an inner `try/except Exception` that records being caught (as
  the existing refusal test does); assert it was not caught, the listing and bytes are the same, and exactly one new
  entry in `REFUSED`, containing the folder's path.
- `test_the_guard_lets_tests_read_a_protected_folder` (criterion 3): `open(f / "a.txt").read()`, `os.listdir(f)`,
  `(f / "a.txt").exists()`, `cv2.imread(str(f / "a.txt"))` (returns None; it is not a picture); `REFUSED` does not grow.
- `test_a_debug_picture_saved_on_a_thread_into_a_protected_folder_is_refused` (criterion 4): set `LEAFPEEK_DATA` to
  the protected folder; `diagnostics.save_picture(seen, {"exp_text": "covered"}).join(5)` with a frame from
  `make_frame()`. Assert no `debug` folder exists in it and a new entry in `REFUSED` contains the folder's path. (The
  thread ends with the refusal; pytest may show a warning for an exception on a thread. If the project's settings turn
  warnings into errors, mark the test with `@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")`.)
- Extend `test_a_late_thread_fails_the_run` (criterion 7, part b): the inner test file appends a second
  `tempfile.mkdtemp()` folder, passed in `GUARD_WRITE_TARGET`, to `conftest.EXTRA` at import, and the late thread also
  tries `open(<it>/late.txt, "w")`. Assert additionally that the output names that path and `late.txt` does not exist.
- Extend `test_the_guard_is_in_place` with `assert getattr(cv2.imwrite, "guard", False)`. (This changes an existing
  test by adding an assertion only; its name and its first check stay.)

Done when: these tests pass; the whole suite passes, and no other test is refused anything. **If a test or an import is
refused a write that is harmless** (a library cache, for example), stop: list each refused path in the implement
round, and add only that exact folder to `ALLOWED`, with a comment saying why, if it is outside `~/LeafPeekData` and
outside the owner's data folder. Never widen `ALLOWED` to the home folder or to `~/LeafPeekData`. Also check the run
time against the baseline (criterion 12, at most 10% longer).

## Step 4: the automatic recording works out its folder on the calling thread

Changes:
- `leafpeek/frames/clips.py`: in `save`, under the lock, work out `path = data.recording_path(self.saving)` and pass
  `path` to the thread instead of the name; `_write(self, path, what, waiting)` uses `RecordingWriter(path, ...)` and
  `path.name` in its log lines and in `self.failed`, which keep saying the same text as now.
- `tests/test_clips.py`: `test_an_automatic_recording_keeps_the_folder_it_was_asked_in` (criterion 10). Use the
  `clips` fixture; `clips.run(1)`; replace `leafpeek.frames.clips.RecordingWriter` with monkeypatch by a function that
  waits on a `threading.Event` (5 seconds at most) and then returns the real `RecordingWriter(*args, **kwargs)`; call
  `clips.save("x")`; set `LEAFPEEK_DATA` to `tmp_path / "two"` with monkeypatch; set the event; end the recording by
  calling `clips._finish()` under `clips._lock` and join `clips._writer` (5 seconds). Assert there is a folder named
  `clips.saving`'s old value (keep it before finishing) in `tmp_path / "recordings"` and `tmp_path / "two"` has no
  `recordings` folder.

Done when: the new test fails on the code before the change to clips.py (run it once first and say so in the implement
round) and passes after; the whole suite passes.

## Step 5: Documentation Sync

The project declares no documentation entries (`tcw work docs`), and AGENTS.md and CLAUDE.md have no Documentation
Sync section, so no trigger fires. Documents this change makes out of date, updated in this one block:
- `tests/conftest.py`: the module docstring and the docstrings of `_guard`, `_nothing_refused` and
  `pytest_sessionfinish` say what is guarded (deleting through `_change` outside the base temporary folder; any write
  in the owner's folders and the home folder outside the repository) and when threads are joined.
- `tests/test_conftest.py`: the module docstring says the same in one sentence.
- `pyproject.toml`: the `owner_data` marker's text becomes "reads the owner's data folder; the guard refuses any write
  to it".
- `AGENTS.md`, section "Development": one bullet: "tests/conftest.py refuses any write or deletion in the owner's data
  folder, and in the home folder outside the repository, and fails a test whose threads are still running 5 seconds
  after it ends. A refusal is a defect to fix, not a check to loosen." (CLAUDE.md is a symbolic link to AGENTS.md, so
  only AGENTS.md is edited.)
- `docs/design.md`: no change. It does not describe the test guard (`grep -n "conftest\|owner_data" docs/design.md`
  finds nothing).
- Taxonomy and capabilities: no change (`capabilities.yaml` declares none).

Done when: the edits are made and `tcw validate` is clean.

## Verification (what the tests cannot check by themselves)

1. Whole suite, after touching a marker in the scratch folder: passes with the same 4 skips; `--collect-only -q`
   compared with `before.txt` loses no test identifier and adds exactly 18 collected items: 10 new test functions, one
   of which (criterion 2) is parametrized nine ways (criterion 12). List them in the implement round.
2. `find ~/LeafPeekData -newer <marker>` prints nothing (criterion 13).
3. Run time at most 10% above the baseline (criterion 12).
4. `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` is clean (criterion 14).
5. By hand, once: put the old `pytest_sessionfinish` back in a scratch copy and confirm `test_a_late_thread_fails_the_run`
   fails; then restore. Say so in the implement round.

## Open questions, with the answer this plan takes

1. *Protect the whole home folder, or only the owner's folders?* The whole home folder except the repository, the base
   temporary folder and `__pycache__`. The 2026-12-09 measurement found no test writing anywhere in the home folder
   outside the repository, and the brief forbids writing there.
2. *Time limits?* 5 seconds per test, 10 seconds at the end of the session. No thread outlives its test today, so these
   cost nothing in a passing run.
3. *Fix `clips.py:136` here, though it is program code?* Yes: it is the same defect item A reported, the request asked
   for a sweep, and the change is a few lines with a test that fails first.
4. *Refuse `sqlite3.connect` in protected folders, even to read?* Yes. SQLite may write a journal even when only reading,
   and no test opens a database in the owner's folders (the whole-suite run in step 3 confirms it).
5. *Item A?* Its remainder is in this item. Close A once this item reaches completed (a comment on A says so).

## Changes after plan review 1

The twelve edits of plan review 1 (comment of 2026-12-09T16:56:12Z), as this plan now takes them. The spec's section of
the same name gives the reasons; where a step above says otherwise, this section wins.

1. Before step 1, after the baseline: the record-only thread measurement (`threadprobe` in the scratch folder) over the
   whole suite, counting new daemon threads still alive after each test and whether they end within 5 seconds. Result:
   only `tests/test_engine.py::test_stop_returns_soon_while_a_capture_is_waiting` left one past 5 seconds; that test
   now lets its thread end when it ends. Steps 1 and 2 therefore join daemon threads as well.
2. Step 4's test wraps `data.recording_path` (as `leafpeek.frames.clips` sees it) to note the calling thread, and is run
   once on the old `clips.py` to show it fails.
3. Step 3: the audit hook, `cv2.imwrite`'s replacement and the protected folders are set up in a `pytest_configure`
   hook (`trylast`, so pytest's own temporary-folder plugin is ready), once. `tests/test_browser_recordings.py:15`
   uses `conftest.owner_data_folder()`, which reads the setting without making anything.
4. Step 3: `dir_fd` is skipped only when it is an int of 0 or more and the path is relative.
5. Step 1: `_nothing_refused` gathers everything, moves `_reported` forward, then calls `pytest.fail` once.
6. Step 3: "os.link" both paths, "os.symlink" the new path only; add "os.chown", "os.chflags", "os.lchflags".
7. Step 3: `owner_data_folder` applies `chosen_data_folder`'s rules except the `mkdir`.
8. Step 2: `session.exitstatus = 1` only when it is 0.
9. Step 3: `pytest_configure` ends the run (`pytest.exit`, usage error) if `tempfile.gettempdir()` is inside the home
   folder. One more inner-run test shows it:
   `test_a_temporary_folder_inside_the_home_folder_ends_the_run` (so the whole suite gains 19 items, not 18).
10. Every inner run uses `runpytest_subprocess`; pytester sets `HOME` to its own folder for it.
11. Step 5's AGENTS.md bullet says the guard covers the test process's own writes (Python-level and `cv2.imwrite`),
    not programs it starts, other C code or SQLite `ATTACH`.
12. Step 4: `Clips.save` works out the path before it sets `self._queue`.

## Changes after review 1

Review 1 (`review/round-1.md`, rejected) and the orchestrator's decisions there, as implement round 2 takes them. The
spec's section of the same name gives the reasons; where a step above says otherwise, this section wins.

1. Step 3 (finding A): each audit event's path is checked through a link at its end (open, `cv2.imwrite`,
   `sqlite3.connect`, `os.mkdir`, `os.truncate`, `os.chflags`, the existing path of `os.link`), at the name itself
   (`os.remove`, `os.rmdir`, both paths of `os.rename`, the new path of `os.symlink` and `os.link`, `os.lchflags`),
   or both (`os.chmod`, `os.chown`, `os.utime`, whose events do not say whether the link is followed, and
   `shutil.rmtree`). "The name itself" means the folder holding it is resolved and the last part is not. `_refuse`
   is given the path that was refused. The `protected` fixture gains `link`, a symbolic link to a file in a second
   `tempfile.mkdtemp()` folder, and criterion 2's test gains "os.remove of a link to elsewhere" and "os.rename of a
   link to elsewhere" (renamed out of the protected folder, so only the old name can refuse it). Both fail first.
2. Steps 1 and 2 (finding B): both join loops pass over `threading._DummyThread`. New inner-run test
   `test_a_thread_started_outside_threading_does_not_break_the_checks`, failing first.
3. Step 5 (finding E): the Non-goals and the AGENTS.md bullet name writes through a folder handle and changes through
   an already-open file.
4. Verification (criterion 12, restated): HEAD (efff7c4, in a git worktree in the scratch folder, run with `PYTHONPATH`
   set to it and `leafpeek.__file__` checked) and the working tree, run back to back, alternating three times each,
   with nothing else running; the medians compared, against 10% plus the new tests' own time, measured alone.
