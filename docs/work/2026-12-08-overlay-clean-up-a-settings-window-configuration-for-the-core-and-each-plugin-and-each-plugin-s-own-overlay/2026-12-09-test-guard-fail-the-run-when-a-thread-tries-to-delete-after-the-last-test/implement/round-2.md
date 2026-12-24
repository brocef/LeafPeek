# Implement round 2

Answers review round 1 (`review/round-1.md`, rejected), with its "Orchestrator's decisions for implement round 2".
Built on round 1's uncommitted work, on top of commit efff7c4. Both "Changes after review 1" sections (end of
`spec/spec.md` and `plan/plan.md`) were written with this round.

Every experiment outside the test suite used `tempfile.mkdtemp()` folders or the scratch folder
`/private/tmp/claude-501/s/838861347434/scratchpad/r2`. Whole-suite runs used the real home folder (so that the guard
protects the real one) and `-p no:cacheprovider`.

## Finding A: removing or renaming a symbolic link in a protected folder

Tests first (`tests/test_conftest.py`):
- The `protected` fixture now also holds `link`, a symbolic link to `target.txt` in a second `tempfile.mkdtemp()`
  folder that nothing protects; both folders are removed after the test. `_state` also compares where `link` points
  and what it reads. The read test's listing now includes `link`.
- Criterion 2's parametrized test gains three cases: "os.remove of a link to elsewhere", "os.rename of a link to
  elsewhere" (renamed out of the protected folder, into the target's folder, so that only the old name can refuse it;
  a first version renamed it inside the folder and passed on the old code because the new name refused it), and
  "os.lchmod of a link to elsewhere" (`os.chmod(..., follow_symlinks=False)`), for lchmod as the brief asked.
- Shown red on round 1's rule: a scratch plugin (`oldlinks.py`) set every event back to "check through the link",
  and all three cases failed with "DID NOT RAISE OwnerDataTouched". Before the fix, the plain run also failed the
  remove and rename cases.

Which audit events carry what (checked under a printing audit hook on this Python, 3.14.10): `os.lchmod` and
`os.chmod(follow_symlinks=False)` raise "os.chmod" (path, mode, dir_fd); `os.lchown` raises "os.chown" (path, uid,
gid, dir_fd); `os.utime(follow_symlinks=False)` raises "os.utime". None of them says whether the link is followed.

The fix (`tests/conftest.py`):
- `_protected(real)` holds the old rule; `_real(path, itself)` resolves the whole path, or, with `itself`, only the
  folder holding it (`os.path.join(os.path.realpath(folder), name)`; a trailing separator is dropped first, and a last
  part of "", "." or ".." falls back to the whole path). `refused(path, itself=False)` keeps its old meaning.
- Each `_CHANGES` entry says how its path is checked: through the link (`os.mkdir`, `os.truncate`, `os.chflags`, the
  existing path of `os.link`; and, read by hand, `open`, `sqlite3.connect`, `cv2.imwrite`), the name itself
  (`os.remove`, `os.rmdir`, both paths of `os.rename`, the new path of `os.symlink` and `os.link`, `os.lchflags`), or
  both (`os.chmod`, `os.chown`, `os.utime`, since their events serve lchmod, lchown and `follow_symlinks=False` too;
  and `shutil.rmtree`).
- `_refuse(what, real)` is given the form that was refused, so its message and `REFUSED` name the link, not its
  target. The parametrized test's `str(protected) in conftest.REFUSED[-1]` checks this for the link cases, since the
  target is outside the protected folder.

## Finding B: threads that threading did not start

- Test first: `test_a_thread_started_outside_threading_does_not_break_the_checks`, an inner run whose test starts a
  thread with `_thread.start_new_thread` that calls `threading.current_thread()` and then runs 0.5 s more, and whose
  session fixture does the same after the last test. Asserts exit status 0 and `{"passed": 1}`.
- Red before the fix: the inner run printed `test_inner.py .E` (an error in the test's teardown) and
  `pytest_sessionfinish` crashed with `RuntimeError: cannot join a dummy thread`.
- Fix: `_dummy(thread)` (`isinstance(thread, threading._DummyThread)`), skipped in the join loops of
  `_nothing_refused` and `pytest_sessionfinish`. A dummy thread cannot be joined and is not reported as still running.
  On this Python a dummy thread leaves `threading.enumerate()` once its thread ends.

## Finding E: named limits

- Spec Non-goals: two new bullets, writes through a folder handle (`os.open` with `dir_fd`) and changes through a file
  already open (`os.fchmod`, `os.fchown`, `os.futimes`, and `chmod`/`chown`/`utime` given an open file).
- `AGENTS.md`'s guard bullet names both. `tests/conftest.py`'s module docstring names both, and says links are checked
  where they are and dummy threads are passed over.

## Criterion 12, restated and measured

Restated in the spec's "Changes after review 1", item 4.

Conditions: the brief asked for nothing else running. That could not be had: the owner's machine was in use. During
runs 1 to 3 a game unrelated to LeafPeek (another game) used about 165% CPU; it had closed by run 4, and from 14:02
MapleStory was running, with a live `leafpeek run` started at 14:03:01 by another Claude session. No other test suite
was running at any point. HEAD was run from a detached git worktree at efff7c4 in the scratch folder, with
`PYTHONPATH` set to it (`leafpeek.__file__` printed the worktree's `leafpeek/__init__.py`), using the repository's
`.venv`. The worktree has been removed (`git worktree list` shows only the repository).

| Run | Code | Time (s) | Machine |
|-----|------|----------|---------|
| 1 | HEAD | 559.49 | another game running |
| 2 | this change | 587.13 | another game running |
| 3 | HEAD | 542.76 | another game running |
| 4 | this change | 309.85 | another game closed during the run; game and live LeafPeek started |
| 5 | HEAD | 290.75 | game and live LeafPeek |
| 6 | this change | 314.01 | game and live LeafPeek |
| 7 (extra) | HEAD | 287.53 | game and live LeafPeek |
| 8 (extra) | this change | 306.32 | game and live LeafPeek |

- Medians of runs 1 to 6, as asked: HEAD 542.76 s, this change 314.01 s. **These cannot be compared**: the load
  changed between run 3 and run 4, so the medians come from different conditions.
- Because of that, one extra pair (runs 7 and 8) was run under the same conditions as runs 5 and 6. Under those
  conditions (runs 4 to 8): HEAD median 289.14 s (runs 5 and 7), this change median 309.85 s (runs 4, 6 and 8), +20.7 s,
  7.2%. Pairs run back to back: run 1/2 +4.9%, run 5/6 +8.0%, run 7/8 +6.5%.
- The new tests alone (the 23 test identifiers added, run three times by themselves): 8.14, 8.17, 8.10 s, median
  8.14 s.
- Bound: 10% of 289.14 s is 28.9 s, plus 8.1 s for the new tests: 37.0 s. Measured: 20.7 s. **Met.**
- Waits for threads that used to outlive their tests (recorded, not counted): the four files where they happen
  (`tests/test_browser_share.py`, `tests/test_plugins.py`, `tests/test_settings_window_tools.py`,
  `tests/test_engine.py`) took 51.43 and 50.07 s on HEAD and 63.97 and 62.15 s with this change, about 12.3 s more.
  The largest are the teardowns of `test_plugins.py::test_a_run_turned_off_is_silenced_once_its_output_had_its_time`
  (3.01 s) and `test_plugins.py::test_a_closed_plugin_log_is_not_opened_again` (2.52 s). New tests (8.1 s) plus these
  waits (12.3 s) account for the whole 20.7 s.
- Also seen: an earlier whole run of this change, before the timing runs and with another game running, took 599.09 s (1638
  passed, 4 skipped).

## The owner's data folder

`find ~/LeafPeekData -newer <marker>` printed nothing after the first whole run (marker-1) and after runs 1, 2 and 3.
**After runs 4 to 8 it printed files**, all written by the live `leafpeek run` (process 59363, started 14:03:01 from
another Claude session's shell, not by anything in this round): `logs/core.log` and the plugin logs, debug pictures
(`debug/20261209-14…-status_bar`, `-gain_unread`, `-minimap`, `.png` and `.json`), `items/*.png` and
`items/seen.json`, `settings/core.yaml` and the plugin settings, `overlay.json`, `plugin-data/…/scans.sqlite3` and
`plugin-data/progression_tracker/sessions.jsonl`. `logs/core.log` begins "LeafPeek 0.0.1 started … settings in
~/LeafPeekData/settings" at 14:03:01 and holds only that run's lines. Every whole run in those windows passed, and the
guard fails a test for any write there, so none of these came from the tests. The lists are in the scratch folder
(`find-old3.txt`, `find-new3.txt`, `find-old4.txt`, `find-new4.txt`). Note: the live run created
`~/LeafPeekData/settings` and its files (their creation time is 14:03:01).

## Results (commands run just now, after the last change)

- `.venv/bin/pytest -q -p no:cacheprovider` (runs 4, 6 and 8 above, on the final code): **1638 passed, 4 skipped**
  each time, the same 4 skips. No code changed after the first whole run.
- Collected identifiers, HEAD against this change: 1619 and 1642; none lost, 23 added (round 1's 19, the three link
  cases, and the dummy-thread test).
- `tests/test_conftest.py`: 26 passed.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong, and departures

- The spec named lchown and lchmod as events acting on the name; there are no such events. They arrive as "os.chown"
  and "os.chmod", the same as chown and chmod, so those two (and "os.utime") are checked at both places, which refuses
  a chmod through a link in a protected folder that points elsewhere. That is stricter than needed, and harmless.
- Beyond the brief's list: the destination of `os.rename` is checked at the name too (replacing a link in a protected
  folder changes that folder); `os.lchflags` at the name; `shutil.rmtree` at both places.
- The brief's six-run timing could not be compared by medians because the machine's load changed in the middle; an
  extra pair was run, and the bound was judged on the runs under the same load. Nothing else was "not running": a game
  and a live LeafPeek ran throughout runs 4 to 8, which affects both sides alike.
- A stray traceback from `socketserver` (a request thread in `tests/test_browser_share.py` writing to a client that had
  gone) appears now and then; it appeared once on HEAD (run 1) and once with this change in a short run, and fails
  nothing. Not caused by this change; not followed up.
- Finding D (a thread from a module fixture's teardown blamed on the next test) and F (letter case of the home folder)
  stay as named limits, as review 1 decided.

## Records changed

- `spec/spec.md`: two Non-goals bullets; "Changes after review 1".
- `plan/plan.md`: "Changes after review 1".
- `AGENTS.md`: the guard bullet names the two unchecked ways of writing.
- No taxonomy or capability records (none declared). Documentation Sync: the project declares no entries.
