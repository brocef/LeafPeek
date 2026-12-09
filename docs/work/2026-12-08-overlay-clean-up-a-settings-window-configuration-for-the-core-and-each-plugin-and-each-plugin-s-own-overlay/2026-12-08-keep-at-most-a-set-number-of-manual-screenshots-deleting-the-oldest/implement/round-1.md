# Implement round 1

First round. It answers no rejection. It follows the orchestrator's rule of comment 2026-12-09T04:11:35Z: steps 1 and
10, which act on the owner's data folder, each ran only after the owner's yes, given at the time and relayed by the
orchestrator, and step 10 only after the list of what it would delete was shown (it was empty).

## Names taken from the configuration and logs items

Checked against the committed code (892e505 at the start, 8520494 at the end). All match the plan's "Before starting":
`logs.attach` (`leafpeek/host/logs.py:235`) adds the `core.log` handler and sets the `leafpeek` logger to information,
called from `Host.start` (`leafpeek/host/host.py:103`); `host.folder` is the data folder and `host.core_settings` the
core's current values; `settings.core_setting(name)`; `settings.yaml` ended with `log_file_kb` and `log_files_kept`; the
"saved" lines in `Clips.capture`'s `write()` and in `save_picture`'s `save()`; `early.hold()` and
`logs.catch_uncaught()` at the top of `run.play`. No difference found.

## Steps

The orchestrator asked for steps 2 onward first, with the guard first of all, and step 1 when the owner had answered.
The order was: the criterion 15 start run, the step 1 pre-checks (read-only) and the request for the yes, then steps 2
to 9, then step 1, the criterion 15 end run, and step 10.

### 1. The 42 captures sorted (the owner's computer)

- Pre-checks, run when asking and again just before writing, both read-only: all 42 folders existed, none held an
  `about.json`; the recordings folder held 44 `capture-…` folders, each holding exactly `recording.jsonl` and
  `frames/000001.png`, and no `.capture-…` folder; the repository search found exactly 47 names, the 42 plus the five on
  the guard test's list.
- After the owner's yes: `.venv/bin/leafpeek recording describe NAME --category CATEGORY` for each, with
  `LEAFPEEK_DATA` unset (data folder `~/LeafPeekData`). All 42 calls succeeded.
- `map-change`: capture-20261207-102234, capture-20261207-102237, capture-20261207-102238, capture-20261207-102249,
  capture-20261207-102256, capture-20261207-102303, capture-20261207-102304, capture-20261207-102305,
  capture-20261207-102610, capture-20261207-102719, capture-20261207-102722, capture-20261207-102724,
  capture-20261207-102854, capture-20261207-102942, capture-20261207-102945, capture-20261207-103151,
  capture-20261207-113546, capture-20261207-113550, capture-20261207-113556, capture-20261207-113558,
  capture-20261207-113608, capture-20261207-113610, capture-20261207-113621, capture-20261207-113624,
  capture-20261207-113633, capture-20261207-113634, capture-20261207-113924, capture-20261207-113927,
  capture-20261207-114016, capture-20261207-114409, capture-20261207-114412, capture-20261208-095459,
  capture-20261208-095502.
- `shop`: capture-20261208-123000, capture-20261208-123008, capture-20261208-123013, capture-20261208-123018,
  capture-20261208-132223, capture-20261208-132232.
- `inventory`: capture-20261208-110214, capture-20261208-110218, capture-20261208-122122.
- Checked afterwards: each `about.json` holds exactly `{"category": "<its category>"}` (42 of 42); a listing of
  `~/LeafPeekData` three levels deep differs from the one made before anything ran only by these 42 files; a search
  for anything newer than the pre-check found only them and their 42 folders (a folder's time changes when a file is
  added). `leafpeek recording list` shows 33, 6 and 3 under those categories, and the two captures the repository does
  not name still without one. Capture folders: 44 before, 44 after.

### 2. Every test in a temporary data folder, and the guard

- `pyproject.toml`: the `owner_data` marker.
- `leafpeek/frames/keeping.py` first held only `_change` with its own checks (decision 2), so the guard had something
  to wrap before any code that deletes existed.
- `tests/conftest.py`: `_temporary_data_folder` (autouse) points `LEAFPEEK_DATA` at `tmp_path / "data"` unless the
  test is marked `owner_data`; `data_folder` stays. `_guard` (session, autouse) replaces `keeping._change` with a
  wrapper that resolves every path with `os.path.realpath` and refuses any outside pytest's base temporary folder,
  records it in `REFUSED` and raises `OwnerDataTouched(BaseException)`. `_nothing_refused` (autouse) fails a test
  after which something new was refused, or which left `_change` replaced. `pytest_sessionfinish` fails the run for a
  refusal no test was failed for.
- Marked `owner_data` (each test checked by running the twelve files with the temporary folder and no marks: 30 failed
  and 114 skipped, all in the tests marked below, and the import-time readers looked at by hand): whole files
  `test_browser_recordings.py`, `test_player_shop.py`, `test_shop_recording.py`, `test_sizes_recording.py`,
  `test_status_bar_recordings.py`; single tests in `test_minimap.py` (2), `test_gains.py` (2), `test_debugger.py`
  (1), `test_descriptions.py` (3), `test_inventory.py` (2), `test_learning.py` (1), `test_events_command.py` (1). No
  marked test saves a capture or a debug picture.
- `tests/test_conftest.py`: an unmarked test's data folder is in `tmp_path`; the guard refuses a change in a
  `tempfile.mkdtemp()` folder outside the base temporary folder with an error `except Exception` does not catch, and
  leaves the folder; a change inside `tmp_path` goes through; the guard is in place.
- Checked by hand with two throwaway tests (not kept): a test that swallows the refusal with `except Exception`, and
  even with `except BaseException`, still fails (an error after the test). A thread that tries a change after its
  test ended: with the plan's design (the real `_change` put back when the session fixture ends) the thread got the
  real function and **deleted** its folder (outside the base temporary folder, made by the throwaway test), and the run
  passed, because pytest ends session fixtures before `pytest_sessionfinish`. Fixed by never putting the real function
  back; then the same check was refused and the run ended with exit status 1 and the path named. See departures.
- A full run right after this step: 1452 passed, 4 skipped, nothing refused; the owner's folder listing unchanged.

### 3. The guard test

`tests/test_capture_names.py`: `EXAMPLES` (the five), `named_captures`, `check`, the guard test (marked `owner_data`)
and the test of the test (the search, all present and sorted, one unsorted, one missing with the others there, an
empty recordings folder giving the reason to skip). Before step 1 the guard test failed on this computer, listing the
42 as not sorted, as it should; after step 1 it passes, not skipped. Its first run also found two names that are not
in any file of the repository, from `.pytest_cache` (see departures).

### 4. `keeping.py`

All of decisions 1 to 3 and 8 to 10: the rules of what counts (names checked before anything is read; only
`recording.read_entries` reads a recording), ordering, the bound of 10, the one just written, deleting through
`.capture-….deleting` with the check again and the rename back, leftovers, debug pictures by name and partner (`.png`
first), the log lines, the two locks, `at_start`, `default`, `current` (decision 5's check) and `CAPTURE_NOTE`.
`tests/test_keeping.py` (45 tests) covers criteria 2, 3, 4, 6, 8, 10, 11 and 12 at this level and `_change`'s own
checks. The tests first failed at collection (the functions did not exist). Then each rule was broken in turn to see
its tests go red: the bound, the one just written, the Capture note, the check again after the rename, the frame entry,
the partner rule, and the leftover rule. The frame-entry break stayed green at first, because the only case without a
frame entry also had no picture (rule 3 caught it); a case with the picture written and no frame entry was added, which
goes red.

### 5. The two settings

`leafpeek/host/settings.yaml`: `screenshots_kept` and `debug_pictures_kept` after the logs item's two, with decision 6's
descriptions (193 and 181 letters). `tests/test_host_settings.py`: the new-`core.yaml` test lists them; a new test for
criterion 13 (the comments, `0` and `100001`, `0` and `10001` each replaced by the default with the problem reported, a
host that is not local has neither). `tests/test_settings.py`: the core's declarations list them, with their limits
(this test also lists every core setting; the plan named it only as "possibly").

### 6. Captures

`leafpeek/frames/clips.py`: `Clips(…, kept=…)` and `Clips.kept`; `notes=keeping.CAPTURE_NOTE` with a comment; the
limit in an `else:` of the `try` that writes the capture, in a `try`/`except Exception` of its own, on
`writer.path.parent`, with `just=name`. `leafpeek/tools/run.py`: `build` sets `clips.kept` from `host.core_settings`.
Tests in `tests/test_clips.py` (criteria 1, 4, 5, 9, 11, an error escaping the limit, a failed capture deleting
nothing, the default) and `tests/test_run.py` (`build` reads `screenshots_kept`), each seen failing first.

### 7. Debug pictures

`leafpeek/frames/debug.py`: `save` and `save_area` take `folder`. `leafpeek/host/diagnostics.py`: `save_picture(…,
kept=None)` works out the folder on the calling thread, applies the limit outside the saving `try`, only when the
picture was saved, and returns its thread; the `Watcher` passes `kept=self._kept`, read from its `settings` function.
Tests in `tests/test_clips.py`: criterion 6, criterion 4 for pictures, criterion 9 through a `Watcher`, and the folder
kept when `LEAFPEEK_DATA` changes before the thread runs; the two existing stubs of `save_picture` take `kept`.

### 8. At start

`leafpeek/tools/run.py`: `tidy(host)`; `play` calls it after `host.start()` and before `overlay.run`, inside the `try`
whose `finally` stops the host. `tests/test_run.py`: `tidy` with both limits and a leftover, criterion 8 at start (25
of each, limits 5: 15 left, then 5), `play` with a fake overlay that sees the limits already applied (criterion 7), and
criterion 12 (one line in `<data folder>/logs/core.log` naming both captures, none for a second application that
deletes nothing).

### 9. Documents and records

- `docs/recordings.md`: the Capture paragraph and "Debug pictures", as the plan says.
- `docs/capabilities/tools/overlay/description.md`: the two sentences (no change to status or gaps; no taxonomy change).
- `README.md` (the end of line 124's Capture part; the debug sentence of line 125) and `docs/design.md` (8.4's debug
  paragraph; 14.2's "Recordings live in a data folder"): applied by this round after the orchestrator said no one
  else was editing them.
- The project declares no Documentation Sync entries (`tcw work docs`; neither agent guide has the section).
- The plan and spec each gained a section "Changes during implement" (below).

### 10. Final checks on the owner's computer

- **Criterion 15.** The base commit moved from 892e505 to 8520494 (the deal labels item) during this round, so both
  runs were made again there. Each run in a worktree of its own, with that worktree first on `PYTHONPATH`,
  `LEAFPEEK_LIVE` unset, `.venv/bin/pytest -q -rs`; the end worktree held the base commit plus only this item's patch
  (29 files):

  | Base | Start | End | Added (collected) | Lost |
  |---|---|---|---|---|
  | 892e505 | 1388 passed, 4 skipped (1392 collected) | 1461 passed, 4 skipped (1465) | 73 | none |
  | 8520494 | 1448 passed, 4 skipped (1452) | 1521 passed, 4 skipped (1525) | 73 | none |

  The four skips at every run are the spec's four (`test_mac_capture.py:29`, `:42`, `:52`, `test_investigate.py:82`).
  The chain from the spec's number: 1183 at b3b9061, 1328 at c52861a (the plan's figure), 1388 at 892e505 (11 commits
  after b3b9061), 1448 at 8520494; so the other parts of the epic added 205 tests before this item's 73. "Lost" is
  `comm -23` of the sorted `--collect-only` lists. The twelve files collect, at the start and at the end on 8520494:
  browser_recordings 15, debugger 36, descriptions 20, events_command 4, gains 27, inventory 24, learning 16, minimap 71,
  player_shop 64, shop_recording 4, sizes_recording 9, status_bar_recordings 14, each at least the spec's number (the
  debugger's 36 against 16: the Debugger item added tests) and none skipped. The guard test ran and passed.
  One end run at 892e505 stopped at 63% with no summary and no error in its output; the cause was not found, and the
  same tree run again passed in full.
- **Criterion 16.** The list of what `at_start` would delete, made read-only before asking and again just before the
  call: no `.capture-….deleting` leftovers; 2 counted captures (limit 1000); 75 counted debug pictures (limit 100);
  so nothing. After the owner's yes, `keeping.at_start(~/LeafPeekData, 1000, 100)` was called once, with
  `logging.basicConfig(level=logging.INFO)`: it logged nothing. Afterwards: 44 `capture-…` folders (as before), 150
  debug files (as before), the 42 `about.json` still there, no dot folder, and the three-level listing identical to the
  one made just before the call. No debug picture was deleted (75, fewer than 100).

## Test results (run just now)

- `.venv/bin/pytest -q -rs` in the shared working tree: 1596 passed, 4 skipped (the four), **1 failed**:
  `tests/test_host_settings.py::test_a_hidden_plugin_still_gets_states_and_clicks`. It comes from the settings-window
  item's uncommitted work now in the same tree (the overlay's buttons), not from this item: the same test passes in the
  worktree holding 8520494 plus only this item's changes, and this item's files in the shared tree are identical to
  that patch (checked file by file).
- In that worktree (8520494 plus this item only): 1521 passed, 4 skipped, none failed.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

1. **The guard was put back too early** (plan step 2). Putting the real `_change` back when the session fixture ends
   leaves a gap: pytest ends session fixtures before `pytest_sessionfinish`, so a thread that outlived its test gets
   the real function. Shown by hand (a throwaway folder outside the temporary folders was deleted and the run passed).
   The guard now stays in place until the process ends. Plan, "Changes during implement".
2. **The guard test's search must leave out `.pytest_cache`** (spec "The guard test", plan decision 12). pytest keeps
   test identifiers there, and `test_player_shop.py`'s parametrized identifiers join a capture's name and its frame
   into a name with a `-000001` number, which the search took for two missing captures. Spec and plan, "Changes during
   implement".
3. Smaller differences from decision 1: `counted_captures` and `counted_pictures` take no `just` (the one just written
   is counted anyway, rule 6); the value check is `keeping.current`; `save_picture` returns its thread (step 7).
4. `tests/test_settings.py` lists every core setting and needed the two new ones (the plan said "possibly").
5. Criteria 1 and 8 were tested as the plan's decision 11 says (three deleted in criterion 1; 10, 10, then 1).

## Records changed

- `docs/capabilities/tools/overlay/description.md` (the change `capabilities.yaml` declares). No taxonomy change.
- `plan/plan.md` and `spec/spec.md`: "Changes during implement".

## Files

New: `leafpeek/frames/keeping.py`, `tests/test_keeping.py`, `tests/test_capture_names.py`, `tests/test_conftest.py`.
Changed: `pyproject.toml`, `tests/conftest.py`, `leafpeek/frames/clips.py`, `leafpeek/frames/debug.py`,
`leafpeek/host/diagnostics.py`, `leafpeek/tools/run.py`, `leafpeek/host/settings.yaml`, `tests/test_clips.py`,
`tests/test_run.py`, `tests/test_host_settings.py`, `tests/test_settings.py`, the twelve marked test files,
`docs/recordings.md`, `README.md`, `docs/design.md`, `docs/capabilities/tools/overlay/description.md`.
