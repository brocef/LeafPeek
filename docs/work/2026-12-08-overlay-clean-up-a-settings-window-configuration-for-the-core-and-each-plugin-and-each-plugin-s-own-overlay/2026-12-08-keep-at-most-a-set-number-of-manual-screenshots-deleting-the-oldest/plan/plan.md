# Plan: keep at most a set number of captures and debug pictures, deleting the oldest

Follows the spec beside this folder (`spec/spec.md`, with "Changes after spec review 1", "Changes after spec review 2"
and "Test counts before this change"), the newest QA plan comment (2026-12-09T00:25:19Z) and the comment of
2026-12-09T01:41:29Z (the `Watcher` already reads the core's settings on every step). Criterion numbers below are the
spec's acceptance criteria; "rule N" is the spec's numbered list under "What counts as one screenshot".

**A note for everyone writing in this item, the repository or its tests:** the guard test (step 3) finds every
`capture-` name with a date and time written anywhere in the repository. Do not write out a whole capture name in a
document, comment, test or log example unless it is one of the 42 the spec lists or one of the five on the guard
test's list. Tests build their example names from parts (step 4).

## Before starting

- **This item is blocked by the logs item**
  (`…/2026-12-08-keep-the-core-s-and-each-plugin-s-logs-in-files-that-the-settings-window-can-open`), which another
  agent is implementing now. Implement starts only once the logs item is **committed**, and works on top of that
  commit. It is also blocked by the configuration item, which is committed (c52861a, at qa); this plan is written
  against that commit's code.
- **Files both items change.** The logs item's plan changes these files, which this item also changes; none of them
  is touched here until the logs item is committed:
  - `leafpeek/host/settings.yaml` (logs step 2 adds `log_file_kb` and `log_files_kept`; step 5 here adds two more);
  - `leafpeek/frames/clips.py` (logs step 9 adds a line for each capture saved, inside `Clips.capture`'s `write()`;
    step 6 here adds the limit in the same function);
  - `leafpeek/host/diagnostics.py` (logs step 9 adds a line for each debug picture saved and each failure, inside
    `save_picture`; step 7 here adds the limit in the same function and a `kept` argument);
  - `leafpeek/tools/run.py` (logs step 4 calls `catch_uncaught()` beside `early.hold()` in `play`; steps 6 and 8
    here change `build` and `play`);
  - `tests/test_host_settings.py` (its test of a new `core.yaml`, line 81, lists every core setting; logs step 2
    adds two, step 5 here two more), and possibly `tests/test_settings.py` and `tests/test_run.py`, where the logs
    item may add tests;
  - `README.md` and `docs/design.md` (the logs item adds where the logs are, and changes design 12.5; this item
    changes the debug sentence of the README and design 8.4 and 14.2 — different paragraphs).
  This item does not change `leafpeek/host/host.py`, `leafpeek/host/logs.py`, `leafpeek/host/plugins.py`,
  `leafpeek/host/process.py`, `leafpeek/plugin.py`, `leafpeek/overlay.py` or `leafpeek/tools/overlay.py`.
- **Check, once the logs item is committed, the names this plan relies on from it** (write what was found in the
  implement round's notes, and adjust the step if a name differs):
  1. `Host.start` adds the handler for `<host folder>/logs/core.log` to the `leafpeek` logger **and sets that logger's
     level to information** (the logs plan's decision 3). The deletion lines here are information lines, so they
     reach `core.log` only after `Host.start`; that is why step 8 applies the limits after `host.start()` (decision
     4). If the logs item does not set the level, raise it with the orchestrator rather than changing the level here.
  2. Where its new lines sit in `Clips.capture`'s `write()` and in `save_picture`'s `save()`: the limit goes **after**
     its "saved" line, so `core.log` reads "saved …" and then "deleted …".
  3. How its tests read `core.log` (a helper, or a host made with `local=True` and started), for criterion 12.
  4. The order of the core settings it added to `settings.yaml`; this item appends its two after them.
  5. `early.hold()` and `catch_uncaught()` in `run.play`, which step 8 leaves where they are.
- After every step: `.venv/bin/pytest` passes, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Decisions this plan makes

1. **Where the code goes.** One new module, `leafpeek/frames/keeping.py`, holds all of it: which folders and files are
   counted, their order, the bound of 10, deleting through a dot name, leftovers, the log lines, and the one function
   that changes anything on disk. It is in `leafpeek.frames` beside `clips.py` and `debug.py`, and does not import
   `leafpeek.host` at load time (as `data.py` does not), so `leafpeek.frames` stays loadable without the host. Its
   public functions:
   - `captures(folder: Path, kept: int, just: str | None = None) -> list[str]` — applies the capture limit to the
     recordings folder `folder`; `just` is the name of the capture just written; returns the names deleted;
   - `debug_pictures(folder: Path, kept: int, just: str | None = None) -> list[str]` — the same for the debug folder;
     `just` is the stem (name without `.png` or `.json`) of the picture just written;
   - `leftovers(folder: Path) -> None` — handles `.capture-….deleting` folders in the recordings folder;
   - `at_start(data: Path, captures_kept: int, pictures_kept: int) -> None` — `leftovers`, then `captures`, then
     `debug_pictures`, on `data / "recordings"` and `data / "debug"`; any error other than the ones each function
     handles is logged with its traceback and not raised (Goal 6);
   - `counted_captures(folder, just=None)` and `counted_pictures(folder, just=None)` — what is counted, oldest first
     (used by the functions above, by tests, and to see before criterion 16 what would go);
   - `default(name) -> int` — the declared default of `screenshots_kept` or `debug_pictures_kept`, read from
     `leafpeek.host.settings.core_setting(name).default` with the import inside the function (as `data.py` does), so
     the defaults are written only in `settings.yaml`;
   - `CAPTURE_NOTE = "saved with the overlay's Capture button"`, with the code comment the spec asks for (changing it
     stops captures saved before the change from being counted, so they are kept for ever). `clips.py` uses this
     constant instead of its own copy of the text, so the two cannot drift apart; `clips.py:90` gets a short comment
     pointing at it. (The spec puts the comment at `clips.py:90`; moving the text into one constant keeps the spec's
     intent and removes the second copy.)
   - `BOUND = 10`.
2. **One function changes the disk:** `_change(action: str, path: Path, to: Path | None = None)`, with `action` one of
   `"rename"` (a capture to its dot name or back), `"delete folder"` (a dot folder, with `shutil.rmtree`) and
   `"delete file"` (a debug `.png` or `.json`). Every change anywhere in `keeping.py` goes through it, so the test
   fixture of step 2 can replace it (the spec's `_remove`; renamed because it also renames). Before a rename it checks
   that the target does not exist and raises `FileExistsError` (an `OSError`) when it does: on macOS and Linux
   renaming a folder onto an existing **empty** folder would silently replace it.
3. **How many go, and what "the next oldest" means.** In one application: `over = counted − kept`; the targets are
   the oldest `min(over, 10)` counted entries; the one just written is never deleted and **is not replaced** by a
   newer one; each target is tried, and one that fails (an `OSError`) does not stop the rest and is not replaced
   either. So at most 10 deletions are ever tried in one application, a folder of files that cannot be deleted
   costs at most 10 attempts per save, and the "left for later" count is simply `counted − kept` after the
   application. This is what the criteria and the QA plan need:
   - criterion 4: limit 1, two captures named in 2099 and the new one (3 counted, over 2): the targets are the new
     capture (older by name) and the earlier 2099 one; the new one is skipped, so only the earlier 2099 one goes and
     the later one stays, as the criterion says (the folder is one over the limit until the next application);
   - criterion 11: with two targets and the first made to fail, the second ("the next oldest") is still deleted;
   - the QA plan's counts (steps 2 to 6) all come out as it states (checked against each step).
4. **When the start's limits are applied.** `run.play` calls `keeping.at_start(host.folder, …)` **after
   `host.start()` and before `overlay.run(...)`**, through a small function `run.tidy(host)` that reads the two values
   from `host.core_settings`. Reasons: the deletion lines are information lines, and the `leafpeek` logger passes
   them to `core.log` only once `Host.start` has opened it and set the level (see "Before starting", check 1); a
   line logged before then would be dropped, not held by `early`. Nothing can save a capture or a debug picture
   before `overlay.run` starts: captures come from the overlay's button, and debug pictures from `Watcher.step`,
   which only the overlay's loop calls. So this is "before the overlay's loop starts" (spec, "When deleting
   happens") and "before the first picture is taken" in the sense criterion 7 means (before the first capture or
   debug picture is saved); the engine may already be taking pictures of the game, which saves nothing.
5. **How the current value reaches the code.** `Clips` gains a keyword argument and attribute
   `kept: Callable[[], int]` (default: `lambda: keeping.default("screenshots_kept")`); `run.build` sets
   `clips.kept = lambda: host.core_settings.get("screenshots_kept", keeping.default("screenshots_kept"))` after making
   the host (the `Clips` is made before the host in `play`, so it cannot be given at construction there).
   `save_picture` gains a keyword argument `kept: Callable[[], int] | None` (None: the default); the `Watcher` passes
   `lambda: self._settings().get("debug_pictures_kept", keeping.default("debug_pictures_kept"))`, the same
   `settings` function the configuration item already reads every step. Each application calls the function once.
   A function that raises, or returns something that is not a whole number of at least 1, gives the default (the
   configuration item already refuses values outside the limits; this only guards against a mistake in a caller).
   `core_settings` is safe to read from the capture and picture threads (it says so: a change gives a new mapping).
6. **The two settings' descriptions are shorter than the spec's table.** The configuration item limits a
   description to one line of at most 200 letters (`leafpeek/host/settings.py:26` and `:127`; a longer one is left
   out with a problem reported). The table's texts are about 420 and 350 letters. The plan uses these, which keep
   every point QA step 1 checks (oldest deleted, at most 10 at a time, how to keep one, synced folders); what is
   dropped (renamed captures and captures holding more are kept too) is said in `docs/recordings.md` (step 9):
   - `screenshots_kept` (193 letters): "Capture-button pictures without a category to keep; past that, the oldest are
     deleted, at most 10 at a time. Give one a category to keep it. In a synced data folder, deletions reach every
     copy."
   - `debug_pictures_kept` (181 letters): "Debug pictures to keep; past that, the oldest are deleted, at most 10 at a
     time. Move one into a folder inside debug to keep it. In a synced data folder, deletions reach every copy."
   Raising the 200-letter limit for the core alone was the other choice; it was not taken, because the limit keeps
   the file's comments readable and the same rule for core and plugins is simpler. Criterion 13's "as in the table"
   is checked against these texts.
7. **The configuration item's table row** for `debug_pictures_kept` ("a proposal", limits left to this part) is not
   edited: that item is past its spec stage and committed, its row hands the limits to this part, and this item's
   spec settles them (100, from 1 to 10000). `settings.yaml`'s header comment already names both settings.
8. **The log lines** (all through `logging.getLogger("leafpeek")`). No path is written, only names: the started line
   of the logs item already says where the data folder is, and a capture or debug picture name holds only a time and
   what failed (an area name, `item`, `item_not_in_table` or `gain_unread`, the key of `failed`, `debug.py:20`), never
   read text, which the logs item's rule for what a log may keep allows.
   - information, one per application that deleted something: `kept 1000 captures; deleted the oldest: a, b` or
     `kept 100 debug pictures; deleted the oldest: x, y`, followed by `; 10 deleted, 5 more over the limit are left
     for later` when the bound stopped it short (where 1000, 100, a, b, x, y stand for the value and the names);
   - warning, one per application with failures: `could not delete the oldest captures: <name> (<error>), …`
     (or `debug pictures`);
   - warning: a capture renamed to its dot name and found to be sorted, whose rename back failed: names the dot
     folder and says it is left as it is and kept;
   - information or warning at start for each leftover: deleted (information), renamed back (information), or left
     because its name is taken (warning).
   An application that deletes nothing and fails nothing writes nothing.
9. **What exactly counts** (spec rules 1 to 6, made exact for the code):
   - rule 1: entries of `os.scandir(folder)` that are directories and not symbolic links
     (`is_dir(follow_symlinks=False)`), whose name does not start with `.`;
   - rule 2: `^capture-(\d{8})-(\d{6})(?:-([2-9]|[1-9]\d+))?$`, and `datetime.strptime` of the date and time
     succeeds; the order key is `(datetime, N or 1)`;
   - rule 3: walking the folder without following links gives exactly the regular files `recording.jsonl` and
     `frames/000001.png` and the directory `frames`, none of them a symbolic link; anything else keeps it;
   - rule 4: `recording.read_entries` (the only way `keeping.py` reads a recording, so a spy on it sees every read)
     gives a header whose `notes` is exactly `CAPTURE_NOTE` and at least one entry of type `frame`; any
     `RecordingError`, `ValueError` (which includes a bad encoding) or `OSError` means not counted;
   - rule 5: the header (with `about.json` merged in by `read_entries`) has no non-empty `category`;
   - debug pictures: regular files directly in the folder named `<stem>.png` or `<stem>.json` (those endings exactly),
     with `<stem>` matching `^(\d{8})-(\d{6})(?:-(\d{6}))?-(.+)$` and a real date and time; files with one stem are
     one picture; the order key is `(datetime, microseconds or 0, the rest of the name)`; a picture is deleted `.png`
     first, then `.json`.
10. **Locks.** `keeping.py` has one lock for captures and one for debug pictures; `captures`, `debug_pictures` and
    `leftovers` hold theirs while they work. One process uses one data folder, so a lock per kind is enough.
11. **Criterion 1 and criterion 8 as tested.** Two clauses of the spec's criteria do not add up under its own rules,
    and the tests follow the rules:
    - criterion 1: with the limit 3, five captures and a new one, six are counted and three go, so the three oldest
      are deleted (not "the two oldest"); the test asserts that exactly the newest three by name remain, the new one
      among them, which is the criterion's main statement;
    - criterion 8: with the limit 5 and 25 captures, applying the limit directly deletes 10 (the line says 10 more
      are left), then 10 more (no "left" part), and then 5 remain, at the limit; a `Clips.capture()` after that
      counts 6 and deletes 1 (not "the last 5"). The same for debug pictures with `debug_pictures`, and for
      `at_start` with both folders at once (10 of each).
    The orchestrator may prefer to correct the spec's two sentences; the code does not change either way.
12. **The guard test's search** walks the repository folder (`Path(__file__).parents[1]`) with `os.walk`, leaving out
    any folder named `.git`, `.venv` or `__pycache__`, reads each file as bytes and finds
    `capture-\d{8}-\d{6}(?:-\d+)?`. It takes about a hundredth of a second today. Its logic is a function
    `named_captures(repository: Path) -> set[str]` and a function `check(names, recordings: Path) -> str | list[str]`
    (the reason to skip, or the problems), so the test of the test (criterion 14) can run both in a temporary folder.
    The test of the test builds every example name from parts, so the search does not find it.
13. **Criterion 15, now that the baseline has moved.** The spec's "before" numbers (1183 passed, 4 skipped, at
    b3b9061) are older than the code this item starts from: c52861a gives 1328 passed and 4 skipped, and the logs
    item will add more. So implement compares against a baseline it measures itself, and links it to the spec's:
    - **at the start of implement**, before changing anything, on the owner's computer, at the commit implement
      starts from (the logs item's commit, or later), with `LEAFPEEK_LIVE` unset and the owner's data folder in
      place, it runs `.venv/bin/pytest -q -rs` and records the passed and skipped counts and each skip's reason, and
      saves `.venv/bin/pytest --collect-only -q` (every test's identifier) to the scratch folder. If other agents have
      uncommitted changes in the working tree then, it runs both in a separate git worktree of that commit with the
      worktree first on `PYTHONPATH`, as the spec's own count was made. It also records, for each of the twelve
      files the spec names, how many tests are collected;
    - it records the chain from the spec's number to its own: 1183 at b3b9061, 1328 at c52861a (the configuration
      item and the commits before it), and its own start number, with `git log --oneline b3b9061..<start>` listing
      the commits in between, so "the tests the other parts of the epic that land first add" is the measured
      difference between those numbers;
    - **at the end**, the same run must give: the same skips with the same reasons, which must be the four the spec
      records (if the start run already differs from those four, stop and tell the orchestrator before going on);
      passed = the start number + the tests this item adds (the difference between the two `--collect-only`
      counts); every identifier collected at the start is still collected (`comm -23` of the two sorted lists is
      empty; a test renamed on purpose is named in the round's notes); and each of the twelve files collects at least
      as many tests as the spec's "before" numbers and none of them is skipped.

## Steps

### 1. Sort the 42 captures the repository names (the owner's computer; no code)

- On the owner's computer, with the data folder in use (`~/LeafPeekData`: there is no `settings/core.yaml` there today,
  so `data_folder` is empty), run `.venv/bin/leafpeek recording describe NAME --category CATEGORY` for each of the 42
  captures listed in the spec's "The captures the repository names", with the category given there (`map-change`
  33, `shop` 6, `inventory` 3). Notes are not given, so they stay as they are.
- Done when: `.venv/bin/leafpeek recording list` shows the 33, 6 and 3 under those categories, and the two captures
  the repository does not name (the spec describes them by time) are still without one. Write in the round's notes
  each name with its category (as the spec asks), and the folder counts before and after (`ls … | grep -c
  '^capture-'`, unchanged at 44 unless the owner saved more).
- Also at this point record the start numbers of decision 13.
- This is first because it makes every named capture safe before any code that deletes exists, and the guard test
  of step 3 requires it.

### 2. Every test in a temporary data folder, unless marked `owner_data`

- `pyproject.toml`: register the marker beside `live`:
  `"owner_data: reads the owner's data folder; never saves captures or debug pictures"`.
- `tests/conftest.py`: an `autouse` fixture that, for a test without the marker, sets `LEAFPEEK_DATA` to
  `tmp_path / "data"` with `monkeypatch`; and, for a test with the marker, leaves `LEAFPEEK_DATA` as it was and
  replaces `leafpeek.frames.keeping._change` with a function that raises an error that is not an `OSError` (for
  example `AssertionError("a test marked owner_data tried to change <path>")`). Since `keeping.py` does not exist yet,
  this step adds `leafpeek/frames/keeping.py` holding only `_change` (decision 2), which nothing calls yet, so the
  fixture has something to replace; step 4 adds the rest of the module. The existing `data_folder` fixture stays and returns the same
  `tmp_path / "data"`.
- Mark the tests that read the owner's recordings with `owner_data` (on the test, or `pytestmark` on the file), in the
  twelve files the spec lists: `test_browser_recordings.py`, `test_debugger.py`, `test_descriptions.py`,
  `test_events_command.py`, `test_gains.py`, `test_inventory.py`, `test_learning.py`, `test_minimap.py`,
  `test_player_shop.py`, `test_shop_recording.py`, `test_sizes_recording.py`, `test_status_bar_recordings.py`. Check
  each test: a file-level mark when most of a file reads the owner's folder, otherwise on the test. A test that both
  reads the owner's folder and saves captures or debug pictures must not exist; if one is found, split it.
- `tests/test_conftest.py` (new), or in an existing test file: a test without the marker sees
  `data.data_folder()` inside `tmp_path` (criterion 15, first sentence); a test with the marker has `_change`
  replaced, and calling it fails with an error that is not an `OSError`.
- Done when: `.venv/bin/pytest -q -rs` gives the start numbers of decision 13 plus the tests this step adds, with the
  same skips; each of the twelve files collects as many tests as at the start and none is skipped.

### 3. The guard test

- `tests/test_capture_names.py` (new): `EXAMPLES` = the five names on the spec's list; `named_captures` and `check`
  (decision 12); the guard test itself, marked `owner_data`, which reads `data.recordings_folder()` (the owner's) and
  skips with the reason "none of the captures the repository names is in this computer's recordings" when none
  exists, otherwise asserts that every name exists and has a category (read with `recording.read_entries`, as
  `leafpeek recording list` reads it). The failure message lists each name and what is wrong with it (missing, or
  not sorted).
- The test of the test (not marked): in a temporary repository folder and recordings folder, with names built from
  parts: all present and sorted passes; one unsorted fails; one missing with the others present fails; an empty
  recordings folder skips (criterion 14).
- Done when: on the owner's computer the guard test passes (not skipped); the test of the test passes.

### 4. `leafpeek/frames/keeping.py`, on its own

- `leafpeek/frames/keeping.py`: everything in decisions 1 to 3 and 8 to 10, including the three steps of "How a
  capture is deleted" (rename to `.capture-….deleting`; check rules 3 to 5 again on the renamed folder and rename back
  when it fails them, leaving it and logging when the rename back fails; otherwise delete it), leftovers at start (the
  spec's rule: rename back only with evidence it was meant to be kept, otherwise delete; leave and log when the name
  is taken; leftovers do not count toward the 10), and debug pictures (`.png` then `.json`). Nothing calls it yet.
- `tests/test_keeping.py` (new), all in the temporary data folder, with captures made by a small helper that writes
  them with `RecordingWriter` and `CAPTURE_NOTE` (names built from parts) and debug pictures made with tiny files:
  - criterion 2 (same second, `-10` newer than `-9`);
  - criterion 3 (every "never deleted" case, through `captures` directly; sorted ones not counted; a spy on
    `leafpeek.frames.keeping.recording.read_entries` shows no read in a folder whose name fails rule 2);
  - criterion 6's counting half (an old-style name, a lone `.png`, `debug/keep/x.png`, `debug/notes.txt`,
    `debug/renamed.png` never deleted);
  - criterion 8 for `captures` and `debug_pictures` directly (decision 11);
  - criterion 10 (a) by replacing `_change` with one that records what is on disk at each call, (b) by a `_change`
    that writes an `about.json` with a category into the dot folder right after the rename, and one that then also
    makes the rename back fail, (c) every leftover case at `leftovers`;
  - criterion 11 at this level (the first of two targets raises `OSError`: the second is deleted, one warning line
    names the failure);
  - criterion 12's line format through `caplog` (two names in one line; nothing logged when nothing is deleted);
  - `just` is never deleted, for both kinds (criterion 4 at this level).
- Done when: those tests pass. This is the riskiest code (it deletes), so it lands and is tested here before anything
  calls it.

### 5. The two settings

- `leafpeek/host/settings.yaml`: after the logs item's two settings, `screenshots_kept` (integer, 1000, minimum 1,
  maximum 100000, local) and `debug_pictures_kept` (integer, 100, minimum 1, maximum 10000, local), with the
  descriptions of decision 6; neither has `restart`.
- `tests/test_host_settings.py`: the new-`core.yaml` test (line 81) lists them; a new test: a local host's
  `core.yaml` holds `screenshots_kept: 1000` and `debug_pictures_kept: 100`, each under its comment, which holds the
  description and "default: 1000" (or 100); `0` and `100001` for `screenshots_kept`, and `0` and `10001` for
  `debug_pictures_kept`, are each replaced by the default with the problem reported (criterion 13); a host that is
  not local has neither. `keeping.default` gives 1000 and 100.
- Done when: those tests pass, and the configuration item's and logs item's settings tests still pass.

### 6. Captures: the limit after each capture

- `leafpeek/frames/clips.py`: `Clips(…, kept=…)` and the `kept` attribute (decision 5); `RecordingWriter(…,
  notes=keeping.CAPTURE_NOTE, …)`; in `write()`, after `told = f"saved {name}"` and after the logs item's "saved"
  line, `keeping.captures(writer.path.parent, <the value>, just=name)` inside its own `try`/`except Exception` that
  logs the error with its traceback and leaves `told` as it is. A capture that failed to write calls nothing. The
  deletion runs on the capture's thread, outside `self._lock`.
- `leafpeek/tools/run.py`: `build` sets `clips.kept` (decision 5).
- `tests/test_clips.py`: criterion 1 (decision 11), criterion 4 for captures (two names in 2099, limit 1), criterion 5
  (a part cut with `cutting.cut` from a capture still reads with `recording.read_entries` and `cv2.imread` after the
  capture is deleted), criterion 9 for captures (the function's value changed: nothing deleted until the next
  capture, which uses the new value within the bound), criterion 11 (one deletion raises `OSError`: the next oldest is
  still deleted and `clips.captured` says `saved <name>`). `tests/test_run.py`: a `Clips` from `run.build` reads
  `screenshots_kept` from the host's core settings.
- Done when: those tests pass.

### 7. Debug pictures: the limit after each picture

- `leafpeek/host/diagnostics.py`: `save_picture(…, kept=None)`; in `save()`, after the picture is written and after the
  logs item's line for it, `keeping.debug_pictures(path.parent, <the value>, just=path.stem)` in its own `try` (an
  error there is logged as a failure of the limit, not as "a debug picture could not be saved"). The `Watcher` passes
  `kept` (decision 5) from `_picture` and `_messages`.
- `tests/test_clips.py` (where the debug-picture and `Watcher` tests are): criterion 6 (limit 2, three pictures, one
  with the old name; `save_picture` and its thread leave the newest two, both files of each; a lone `.png` goes
  alone; the "never deleted" files stay), criterion 4 for debug pictures, criterion 9 for debug pictures through a
  `Watcher` whose `settings` function changes.
- Done when: those tests pass.

### 8. At start

- `leafpeek/tools/run.py`: `tidy(host)` calls `keeping.at_start(host.folder, <screenshots_kept>, <debug_pictures_kept>)`
  from `host.core_settings` (with `keeping.default` for a missing one); `play` calls it after `host.start()` and
  before `overlay.run(...)`, inside the `try` that already stops the host in `finally` (decision 4).
- `tests/test_run.py`: criterion 7 — a host from `run.build` over a temporary LeafPeek folder whose data folder holds
  captures and debug pictures over limits set in `core.yaml`: `run.tidy(host)` applies both; and `play` with
  `run.LocalCapture` replaced by `PushInput` and `run.Overlay` replaced by a fake whose `run` records what is in the
  two folders when it is called and then returns, shows the limits were applied before the loop. Criterion 8 for the
  start (25 of each, limits 5: 10 of each deleted). Criterion 10 (c) through `at_start` (a leftover handled before the
  limit, and not counted). Criterion 12: a host made with `local=True` and started (as the logs item's tests do),
  `tidy` deleting two captures, then `host.stop()`: `<data folder>/logs/core.log` holds one line naming both; with
  nothing over the limit, no such line.
- Done when: those tests pass.

### 9. Documents and records (one block, at the end)

The project declares no Documentation Sync entries: `tcw work docs` says so, and neither `AGENTS.md` nor `CLAUDE.md`
(the same text) has the section. The documents below are those the spec's "Documents" section names.

- `docs/recordings.md`: in the Capture paragraph (line 9): LeafPeek keeps at most `screenshots_kept` (1000) captures
  without a category and deletes the oldest, at most 10 at a time; only those are counted, so give a category to the
  ones to keep, and do so before any test, code or work item names one (the guard test checks it); a renamed capture,
  or one holding anything besides its picture, is kept too; captures marked `to-remove` are not counted and are still
  deleted by hand (step 6); captures copied in from another computer should be sorted there first, or given a
  category as soon as they are copied in. In "Debug pictures" (line 49): at most `debug_pictures_kept` (100) are kept,
  the oldest deleted at most 10 at a time, and moving one into a folder inside `debug` keeps it. Each deletion is
  named in `logs/core.log`.
- `README.md`: the debug pictures sentence (line 123 today, the spec's line 113): only the newest 100 are kept unless
  the `debug_pictures_kept` setting says otherwise; and at the end of line 122's list of buttons ("save the picture on
  screen (Capture, …)"), that the newest 1000 captures without a category are kept unless `screenshots_kept` says
  otherwise.
- `docs/design.md`: one sentence each beside the debug paragraph of 8.4 (line 985, "in `~/LeafPeekData/debug`") and
  in 14.2 (line 1425, "Recordings live in a data folder …"): the two limits, oldest first by the time in the name, at
  most 10 at a time, and what is never deleted (sorted, renamed, or holding more; other recordings).
- `docs/capabilities/tools/overlay/description.md`: the two sentences of the spec's "Capability changes" (the Capture
  button keeps at most `screenshots_kept` captures without a category, 1000 unless changed, deleting the oldest; and
  `leafpeek run` keeps at most `debug_pictures_kept` debug pictures, 100 unless changed, deleting the oldest). No
  change to its status or gaps. No taxonomy change.
- `tcw validate`.
- Done when: `tcw validate` passes.

### 10. Final checks on the owner's computer

- Criterion 15: the end run of decision 13, compared as it says; write all the numbers in the round's notes.
- Criterion 16: `leafpeek recording list` shows the 42 under their categories. Then, with `leafpeek run` not running,
  record `ls <data folder>/recordings | grep -c '^capture-'` and the number of debug pictures, print
  `keeping.counted_pictures(<data folder>/debug)` length and, if over 100, the names that would go (the oldest beyond
  100, at most 10), then call `keeping.at_start(<data folder>, 1000, 100)` directly and count again: the capture count
  is unchanged; no debug picture is deleted while there are 100 or fewer; otherwise exactly the names printed went,
  each named in the log (with no host running, the lines go to standard error: run it with
  `logging.basicConfig(level=logging.INFO)`). Report which. (On 2026-12-08 there were 75 debug pictures, about 15 more
  a day.)
- `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` (criterion 17).

## Verification (what the tests cannot check)

- The QA plan comment of 2026-12-09T00:25:19Z, on the owner's Mac with the game: the first start deletes nothing that
  matters; one capture deleted per click past the limit; renamed captures and captures holding more are kept; a
  lowered value deletes nothing until the next click, then 10, then the rest; debug pictures at start, and at most 10
  at a start; everything put back from the copy made in step 0 of that plan. Step 1 of that plan checks the comments
  of decision 6.
- The Mac's Finder writing `.DS_Store` into a capture folder (which keeps that capture for ever, by rule 3) is seen
  only in real use; the spec accepts it (Risks).
- Windows (a file held open by another program cannot be deleted or renamed): covered only by making `_change` fail
  in the tests; a real check waits for a Windows computer.
- A synced data folder (iCloud Drive, Dropbox, OneDrive): not tested; the settings' comments warn of it.

## Questions that need the owner or the running game

- None block implement. The QA plan needs the owner at the Mac with the game open.
- For the owner to know (no answer needed): the settings' comments are shorter than the spec's table because of the
  configuration item's 200-letter limit (decision 6); and step 1 writes an `about.json` into each of the 42 named
  captures in the owner's recordings folder (it changes nothing else in them).

## Self-review against the spec

Every criterion has a step:

| Criterion | Step(s) |
|---|---|
| 1 capture limit after a capture | 6 (decision 11) |
| 2 same second | 4 |
| 3 never deleted, name checked before reading | 4 |
| 4 the one just written, names in the future | 4, 6, 7 (decision 3) |
| 5 a cut part survives | 6 |
| 6 debug pictures | 4, 7 |
| 7 at start | 8 (decision 4) |
| 8 at most 10 at a time | 4, 8 (decision 11) |
| 9 changing the setting deletes nothing by itself | 6, 7 (decision 5) |
| 10 deleting through a dot name, leftovers | 4, 8 |
| 11 a file that cannot be deleted | 4, 6 (decision 3) |
| 12 log in `core.log` | 4, 8 (decision 8; "Before starting", checks 1 and 3) |
| 13 settings | 5 (decision 6) |
| 14 guard test and its own test | 3 (decision 12) |
| 15 tests stay out of the owner's folder; counts | 2, 10 (decision 13) |
| 16 the owner's folders after implement | 1, 10 |
| 17 tests, check-rules, validate | every step, 9, 10 |

Every step traces back to a criterion or to the spec's "Documents" section (step 9). Goals 1 to 7 are covered by
criteria 1 to 16 as the spec maps them; Goal 6 also by `at_start` and both call sites never raising (decisions 1 and
5, steps 6 to 8). Names used throughout: `keeping.captures`, `keeping.debug_pictures`, `keeping.leftovers`,
`keeping.at_start`, `keeping._change`, `keeping.CAPTURE_NOTE`, `Clips.kept`, `save_picture(kept=…)`, `run.tidy`,
the `owner_data` marker. The order keeps the tests passing after each step: the owner's captures are sorted before the
guard test exists (1, 3); every test is in a temporary folder before any code can delete (2, before 4); the deleting
code is tested on its own before anything calls it (4, before 6 to 8); the settings exist before anything reads them
(5, before 6 to 8).

## Risks

- **Deleting the owner's files by mistake during implement.** Guarded by step 2 coming before any deleting code, by the
  `owner_data` fixture making `_change` fail loudly, and by step 10 printing what would go before it calls `at_start`
  on the owner's folder.
- **The logs item's names differ from its plan** (the logger level especially). "Before starting" lists what to check;
  criterion 12's test fails if the lines do not reach `core.log`.
- **A test marked too widely or too narrowly in step 2**: too narrowly makes a test skip on the owner's computer
  (caught by the skip list in decision 13); too widely leaves a test in the owner's folder, where `_change` now fails
  loudly if it ever saves a capture or debug picture.
