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

- **This item was blocked by the logs item**
  (`…/2026-12-08-keep-the-core-s-and-each-plugin-s-logs-in-files-that-the-settings-window-can-open`). That item is
  now **committed** (a282a75, at qa), and this plan is planned against that commit: the line numbers and names below
  were checked against it after plan review 1. It is also blocked by the configuration item, which is committed
  (c52861a, at qa). Implement works on top of the newest commit that holds both.
- **Files the logs item also changed.** The logs item changed these files, which this item also changes (its changes
  are already in, so this item edits on top of them):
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
  `leafpeek/host/process.py`, `leafpeek/plugin.py`, `leafpeek/overlay.py` or `leafpeek/tools/overlay.py`. It does
  change `leafpeek/frames/debug.py` (step 7: the debug folder is given to `save` and `save_area`).
- **Another item that changes the same code:** the settings-window item
  (`…/2026-12-08-a-movable-settings-window-on-the-overlay-plugins-configure-start-or-stop-show-or-hide-logs-report-an-issue`)
  also changes `run.build` in `leafpeek/tools/run.py`. Whichever of the two is implemented second starts from the
  other's commit and keeps both changes; if both are being implemented at once, raise it with the orchestrator.
- **The names this plan relies on from the logs item**, checked at a282a75 (implement checks them again on the commit
  it starts from, writes what it found in the round's notes, and adjusts the step if a name differs):
  1. `Host.start` calls `logs.attach(...)` (`leafpeek/host/host.py:103`), and it is **`logs.attach`**
     (`leafpeek/host/logs.py:235-247`), not `Host.start` itself, that adds the handler for
     `<host folder>/logs/core.log` to the `leafpeek` logger and sets that logger's level to information. The deletion
     lines here are information lines, so they reach `core.log` only after `Host.start`; that is why step 8 applies
     the limits after `host.start()` (decision 4). If this changes, raise it with the orchestrator rather than
     changing the level here.
  2. The "saved" lines: in `Clips.capture`'s `write()`, `log.info("the capture %s was saved", name)` inside the outer
     `try` (`leafpeek/frames/clips.py:101-104`); in `save_picture`'s `save()`, `log.info("a debug picture was saved:
     …")` inside its `try` (`leafpeek/host/diagnostics.py:78-85`). The limit runs **after** them and **outside**
     those `try` blocks (steps 6 and 7), so `core.log` reads "saved …" and then "deleted …".
  3. How its tests read `core.log`: `tests/test_logs.py` and `tests/test_host_process.py`, for criterion 12.
  4. The core settings in `settings.yaml` end with `log_file_kb` and `log_files_kept`; this item appends its two
     after them (the file's header comment already names them).
  5. `early.hold()` and `logs.catch_uncaught()` at the top of `run.play` (`leafpeek/tools/run.py:38-39`), which step 8
     leaves where they are.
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
2. **One function changes the disk:** `_change(action: str, folder: Path, name: str, new_name: str | None = None)`,
   acting on `folder / name`, with `action` one of `"rename"` (a capture to its dot name or back, to
   `folder / new_name`), `"delete folder"` (a dot folder, with `shutil.rmtree`) and `"delete file"` (a debug `.png` or
   `.json`). Every change anywhere in `keeping.py` goes through it, so the test guard of step 2 can wrap it (the spec's
   `_remove`; renamed because it also renames). Because it is given a folder and a bare name, it can only ever act on
   something directly inside that folder. **It checks its own input** before touching anything, and raises
   `ValueError` (not an `OSError`, so the "cannot be deleted" handling of decision 3 does not swallow it; the caller's
   `except Exception` logs it with its traceback and the application stops) when any check fails:
   - `name` and `new_name` contain no `/` or `\`, and every pattern below is matched in full (`re.fullmatch`) and
     written with `[0-9]`, never `\d` (which in Python also matches digits of other scripts);
   - `"delete folder"`: `folder.name == "recordings"` and `name` matches
     `^\.capture-[0-9]{8}-[0-9]{6}(-[0-9]+)?\.deleting$`;
   - `"rename"`: `folder.name == "recordings"`, and one of `name` and `new_name` matches
     `^capture-[0-9]{8}-[0-9]{6}(-[0-9]+)?$` and the other is exactly its dot name (`.` + it + `.deleting`);
   - `"delete file"`: `folder.name == "debug"` and `name` is a debug-picture name (decision 9) ending in `.png` or
     `.json`;
   - never a symbolic link: `os.lstat(folder / name)` must show a directory (for the first two) or a regular file
     (for `"delete file"`), not a link; `folder` itself must not be a link either.
   Before a rename it also checks that the target does not exist and raises `FileExistsError` (an `OSError`) when it
   does: on macOS and Linux renaming a folder onto an existing **empty** folder would silently replace it.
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
   Accepted consequence: if 10 or more of the oldest counted entries can never be deleted (for example files another
   program holds open on Windows, or without permission), every application picks those same 10, fails on each, and
   deletes nothing; so nothing more is ever deleted until they can be, and every save logs a warning naming them. The
   folder then grows past the limit. This is accepted: it only ever keeps more than the limit, the warning says why
   in `core.log` at every save, and trying newer entries instead would let a stuck file make the limit delete newer
   files than the owner expects.
4. **When the start's limits are applied.** `run.play` calls `keeping.at_start(host.folder, …)` **after
   `host.start()` and before `overlay.run(...)`**, through a small function `run.tidy(host)` that reads the two values
   from `host.core_settings`. Reasons: the deletion lines are information lines, and the `leafpeek` logger passes
   them to `core.log` only once `Host.start` has called `logs.attach`, which adds the file's handler and sets the
   level (see "Before starting", check 1); a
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
   `True` and `False` are refused too, though Python counts them as whole numbers (`True` would be 1 and delete all
   but one): the check is `type(value) is int and value >= 1`, not `isinstance(value, int)`.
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
   - every pattern in `keeping.py` and in the guard test is written with `[0-9]`, never `\d` (in Python `\d` also
     matches digits of other scripts, such as `٣`), and matched in full;
   - rule 2: `^capture-([0-9]{8})-([0-9]{6})(?:-([2-9]|[1-9][0-9]+))?$`, and `datetime.strptime` of the date and time
     succeeds; the order key is `(datetime, N or 1)`;
   - rule 3: walking the folder without following links gives exactly the regular files `recording.jsonl` and
     `frames/000001.png` and the directory `frames`, none of them a symbolic link; anything else keeps it;
   - rule 4: `recording.read_entries` (the only way `keeping.py` reads a recording, so a spy on it sees every read)
     gives a header whose `notes` is exactly `CAPTURE_NOTE` and at least one entry of type `frame`; any
     `RecordingError`, `ValueError` (which includes a bad encoding) or `OSError` means not counted;
   - rule 5: the header (with `about.json` merged in by `read_entries`) has no non-empty `category`;
   - debug pictures (the rule as strengthened after plan review 1, spec "What counts as one debug picture"): regular
     files (checked with `is_file(follow_symlinks=False)`) directly in the folder named `<stem>.png` or `<stem>.json`
     (those endings exactly), where `<stem>` has either
     - the shape `debug.py` writes today, `^([0-9]{8})-([0-9]{6})-([0-9]{6})-(.+)$`, or
     - the older shape, `^([0-9]{8})-([0-9]{6})-(.+)$`, where the third part does not itself start with six digits
       and a `-` (so it is not a today's-shape name),
     with a real date and time, **and, for both shapes, its partner exists** (the same stem with the other ending,
     also a regular file). Files with one stem are one picture; the order key is `(datetime, microseconds or 0, the
     rest of the name)`. A lone file of either shape (its partner missing: a write that failed half-way, a picture another thread is still
     writing, or a file of the owner's that happens to have such a name) is neither counted nor deleted. A picture is
     deleted `.png` first, then `.json`: a deletion that stops half-way leaves only the small `.json`, which no longer
     has its partner and so is kept; that costs a few hundred bytes, not a picture. Checked on 2026-12-09 against the
     owner's `~/LeafPeekData/debug` (names listed only): 150 files, 75 `.png` and 75 `.json`, no other files and no
     folders; 146 have today's shape and all have their partner, 4 (2 pictures) have the older shape and also have
     their partner. So all 75 pictures there count under this rule, as they did under the looser one.
10. **Locks.** `keeping.py` has one lock for captures and one for debug pictures; `captures`, `debug_pictures` and
    `leftovers` hold theirs while they work, so within one process one thread at a time applies each limit. Two
    `leafpeek run`s on the same data folder at once are **not** prevented (no lock between processes). Plan review 1
    traced the races this allows (both choosing the same capture, one renaming it while the other checks it, both
    seeing the same leftover) and found none that deletes anything not already chosen by the rules: a rename by one
    makes the other's rename fail with an `OSError` (skipped and logged), and a deleted file makes the other's delete
    fail the same way. The spec's Risks say so.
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
    `capture-[0-9]{8}-[0-9]{6}(?:-[0-9]+)?`. It takes about a hundredth of a second today. Its logic is a function
    `named_captures(repository: Path) -> set[str]` and a function `check(names, recordings: Path) -> str | list[str]`
    (the reason to skip, or the problems), so the test of the test (criterion 14) can run both in a temporary folder.
    The test of the test builds every example name from parts, so the search does not find it.
13. **Criterion 15, now that the baseline has moved.** The spec's "before" numbers (1183 passed, 4 skipped, at
    b3b9061) are older than the code this item starts from: c52861a gives 1328 passed and 4 skipped, and the logs
    item will add more. So implement compares against a baseline it measures itself, and links it to the spec's:
    - **both runs are made in a separate git worktree**, never in the shared working tree, which holds other items'
      uncommitted tests and would change the counts. The start run uses a worktree of the start commit; the end run
      uses a worktree of the same start commit with only this item's changes added (for example its diff applied
      with `git apply`, or its commit once made), nothing else. Each run puts that worktree first on `PYTHONPATH`, as
      the spec's own count was made. **If the base commit moves** (another item commits) before this item commits,
      and implement moves onto the new base, the start run is made again on the new base and the end run compared
      with that one;
    - **at the start of implement**, before changing anything, on the owner's computer, at the commit implement
      starts from (a282a75, or later), with `LEAFPEEK_LIVE` unset and the owner's data folder in place, it runs
      `.venv/bin/pytest -q -rs` and records the passed and skipped counts and each skip's reason, and saves
      `.venv/bin/pytest --collect-only -q` (every test's identifier) to the scratch folder. It also records, for each
      of the twelve files the spec names, how many tests are collected;
    - it records the chain from the spec's number to its own: 1183 at b3b9061, 1328 at c52861a (the configuration
      item and the commits before it), and its own start number, with `git log --oneline b3b9061..<start>` listing
      the commits in between, so "the tests the other parts of the epic that land first add" is the measured
      difference between those numbers;
    - **at the end**, the same run, in the worktree described above, must give: the same skips with the same reasons, which must be the four the spec
      records (if the start run already differs from those four, stop and tell the orchestrator before going on);
      passed = the start number + the tests this item adds (the difference between the two `--collect-only`
      counts); every identifier collected at the start is still collected (`comm -23` of the two sorted lists is
      empty; a test renamed on purpose is named in the round's notes); and each of the twelve files collects at least
      as many tests as the spec's "before" numbers and none of them is skipped.

## Steps

### 1. Sort the 42 captures the repository names (the owner's computer; no code)

- **Stop first and get the owner's yes, at the time** (the orchestrator's rule, comment 2026-12-09T04:11:35Z). This
  step writes into the owner's own recordings folder. Implement stops before it, tells the orchestrator what it will
  write (one `about.json` in each of the 42 captures, holding only the category), and the orchestrator asks the
  owner. It does not run on an earlier yes, on a yes given for another step, or on a message from another agent
  saying the owner agreed; only the owner's own answer, given for this step, counts.
- **Check again just before writing** that none of the 42 captures holds an `about.json` (for each name:
  `test -e <data folder>/recordings/NAME/about.json`, which only reads), and that each of the 42 folders exists. If
  any already has an `about.json`, or any is missing, stop and tell the orchestrator: `describe` would change a file
  that was there before, and the undo below would then remove the owner's own file.
- **The undo**, should it be needed: delete exactly those 42 `about.json` files (and nothing else) that this step
  wrote; `describe` changes nothing else in a recording. The undo also changes the owner's folder, so it too needs
  the owner's yes at the time.
- On the owner's computer, once the owner has said yes, with the data folder in use (`~/LeafPeekData`: there is no `settings/core.yaml` there today,
  so `data_folder` is empty), run `.venv/bin/leafpeek recording describe NAME --category CATEGORY` for each of the 42
  captures listed in the spec's "The captures the repository names", with the category given there (`map-change`
  33, `shop` 6, `inventory` 3). Notes are not given, so they stay as they are.
- Done when: `.venv/bin/leafpeek recording list` shows the 33, 6 and 3 under those categories, and the two captures
  the repository does not name (the spec describes them by time) are still without one. Write in the round's notes
  each name with its category (as the spec asks), and the folder counts before and after (`ls … | grep -c
  '^capture-'`, unchanged at 44 unless the owner saved more).
- Also at this point (before step 1 writes anything, since the start run reads the owner's folder as it was) record
  the start numbers of decision 13; this run only reads, and needs no yes of its own.
- This is first because it makes every named capture safe before any code that deletes exists, and the guard test
  of step 3 requires it.

### 2. Every test in a temporary data folder, unless marked `owner_data`

- `pyproject.toml`: register the marker beside `live`:
  `"owner_data: reads the owner's data folder; never saves captures or debug pictures"`.
- `tests/conftest.py`, the temporary data folder: an `autouse` fixture that, for a test without the marker, sets
  `LEAFPEEK_DATA` to `tmp_path / "data"` with `monkeypatch`, and for a test with the marker leaves `LEAFPEEK_DATA` as
  it was. The existing `data_folder` fixture stays and returns the same `tmp_path / "data"`. This fixture is for
  reading: it is **not** what keeps the owner's files safe, because it can be undone — some tests unset
  `LEAFPEEK_DATA` on purpose (`tests/test_recording.py:17`), six files work out owner paths when they are imported,
  before any fixture runs (`test_inventory.py:19`, `test_events_command.py:57`, `test_browser_recordings.py:13`,
  `test_learning.py:23`, `test_shop_recording.py:14`, `test_sizes_recording.py:13`), and a thread a test started
  can outlive the test, after `monkeypatch` has put `LEAFPEEK_DATA` back.
- `tests/conftest.py`, **the guard that makes deleting the owner's files impossible from the tests**:
  - Since `keeping.py` does not exist yet, this step adds `leafpeek/frames/keeping.py` holding only `_change`
    (decision 2, with its input checks), which nothing calls yet, so the guard has something to wrap; step 4 adds the
    rest of the module.
  - A fixture with `scope="session"` and `autouse=True`, so it is in place from the first test to the last and does
    not depend on any one test's fixtures. It replaces `leafpeek.frames.keeping._change` with a wrapper that resolves
    `folder / name` (and `folder / new_name` for a rename) with `os.path.realpath`, and **refuses** any path that is
    not inside `tmp_path_factory.getbasetemp()` (also resolved): it records the attempt (the action and the path) in
    a list kept for the whole session, and raises `OwnerDataTouched`, a class defined in `conftest.py` as a subclass
    of **`BaseException`, not `Exception`**. So none of the code's own `except Exception` handlers (in `write()`,
    `save_picture`'s thread and `at_start`) and none of its `except OSError` handlers can swallow it. A path inside
    the base temporary folder is passed on to the real `_change`. The session fixture puts the real `_change` back
    after the last test.
  - An `autouse` fixture for each test that, after the test has run, fails the test (`pytest.fail`) when the list
    holds anything new since the test began, naming each refused path. It also checks that `keeping._change` is still
    the guard's wrapper, so a test that replaced it and did not put it back is caught.
  - A check when the session ends (`pytest_sessionfinish` in `conftest.py`): if the list holds anything not yet
    reported, the run fails (exit status 1) and names the paths. This catches an attempt made by a thread after its
    test had finished.
  - The refusal does not depend on `LEAFPEEK_DATA`, on the `owner_data` marker, or on when a path was worked out, so
    it covers every case above. The earlier plan's separate stub for tests marked `owner_data` is dropped: the guard
    already refuses every path in the owner's folder, for every test.
  - Tests that replace `_change` themselves (step 4, criteria 10 and 11) replace it with `monkeypatch` with a function
    that calls the one it replaced (the guard's wrapper) for any real change, so the guard stays in the way; the
    per-test check above sees that `monkeypatch` put the wrapper back.
- **Threads.** Every test that calls the real `save_picture` (or `Clips.capture`) joins the thread it starts before it
  ends, as `tests/test_clips.py:369-371` already does for `save_picture` and `finish(clips)` does for captures. Step 7
  also removes the cause: the debug folder is worked out on the calling thread, not on the picture's own thread.
- Mark the tests that read the owner's recordings with `owner_data` (on the test, or `pytestmark` on the file), in the
  twelve files the spec lists: `test_browser_recordings.py`, `test_debugger.py`, `test_descriptions.py`,
  `test_events_command.py`, `test_gains.py`, `test_inventory.py`, `test_learning.py`, `test_minimap.py`,
  `test_player_shop.py`, `test_shop_recording.py`, `test_sizes_recording.py`, `test_status_bar_recordings.py`. Check
  each test: a file-level mark when most of a file reads the owner's folder, otherwise on the test. A test that both
  reads the owner's folder and saves captures or debug pictures must not exist; if one is found, split it.
- `tests/test_conftest.py` (new): a test without the marker sees `data.data_folder()` inside `tmp_path` (criterion 15,
  first sentence); calling `keeping._change` on a path outside the base temporary folder (a folder made with
  `tempfile.mkdtemp()` outside it, named `recordings`, holding a dot folder — never the owner's folder) raises
  `OwnerDataTouched`, which `except Exception` does not catch, and leaves the folder in place; the test then removes
  its own entry from the guard's list so that it does not fail itself, and removes its `mkdtemp` folder; a path inside
  `tmp_path` is passed on to the real `_change`. Implement also checks once by hand that a test which swallows the
  refusal with `except Exception` still fails (it must, since `OwnerDataTouched` is not an `Exception`), and that a
  refusal recorded by a thread after its test ended fails the run at the session's end; it writes both results in
  the round's notes, and does not commit those two throwaway tests.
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
  is taken; leftovers do not count toward the 10), and debug pictures (`.png` then `.json`). Leftovers are listed with
  `os.scandir` and `is_dir(follow_symlinks=False)`, and only names matching the dot pattern of decision 2 are looked
  at; a symbolic link with such a name is left alone, and nothing inside a leftover is followed through a link.
  Nothing calls the module yet.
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
  - `just` is never deleted, for both kinds (criterion 4 at this level);
  - `_change`'s own checks (decision 2): each refuses with `ValueError`, changing nothing, for a name with a `/`, a
    `"delete folder"` of a name that is not a dot name or in a folder not named `recordings`, a rename that is not a
    capture name to its own dot name or back, a `"delete file"` of a name that is not a debug-picture name or in a
    folder not named `debug`, a name written with digits of another script (for example `٢٠٢٦…`), and a symbolic link
    (to a folder, and to a file) with an allowed name, whose target is left untouched;
  - the debug-picture rule of decision 9: a lone today's-shape `.png`, and a lone today's-shape `.json`, are not
    counted and not deleted; the same for a lone older-shape file, while an older-shape pair is counted; a symbolic link named like
    a picture is not counted;
  - a symbolic link named like a capture, and one named like a leftover, are neither counted nor followed.
  Every test here that replaces `_change` does so with `monkeypatch`, and its replacement calls the function it
  replaced for every real change (step 2).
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
  notes=keeping.CAPTURE_NOTE, …)`; in `write()`, the limit goes **outside** the outer `try` that writes the capture
  (`leafpeek/frames/clips.py:101-109`), so that no error the limit raises can ever reach that `try`'s handler, which
  runs `shutil.rmtree(writer.path)` on the capture just written. Either an `else:` branch of that `try`, or a
  `written = True` flag set as the `try`'s last line and checked after it; in both, the call is
  `keeping.captures(writer.path.parent, <the value>, just=name)` inside a `try`/`except Exception` of its own that
  logs the error with its traceback and leaves `told` as it is. It runs after the logs item's "saved" line and before
  `self.captured` is updated. A capture that failed to write calls nothing. The folder is `writer.path.parent`, which
  `capture` worked out on the calling thread, under the lock (`data.recording_path(name)`), so a test that changes
  `LEAFPEEK_DATA` cannot move it under the thread. The deletion runs on the capture's thread, outside `self._lock`.
- `leafpeek/tools/run.py`: `build` sets `clips.kept` (decision 5).
- `tests/test_clips.py`: criterion 1 (decision 11), criterion 4 for captures (two names in 2099, limit 1), criterion 5
  (a part cut with `cutting.cut` from a capture still reads with `recording.read_entries` and `cv2.imread` after the
  capture is deleted), criterion 9 for captures (the function's value changed: nothing deleted until the next
  capture, which uses the new value within the bound), criterion 11 (with at least 2 counted captures over the limit,
  so that there are two targets, the first deletion raises `OSError`: the next oldest is still deleted and
  `clips.captured` says `saved <name>`), and a test that an error escaping the limit (a `_change` replaced with one
  raising `RuntimeError`) leaves the new capture on disk and `clips.captured` saying `saved <name>`. `tests/test_run.py`: a `Clips` from `run.build` reads
  `screenshots_kept` from the host's core settings.
- Done when: those tests pass.

### 7. Debug pictures: the limit after each picture

- `leafpeek/frames/debug.py`: `save` and `save_area` gain a keyword argument `folder: Path | None = None` (None:
  `data.data_folder() / "debug"`, as today), and write there.
- `leafpeek/host/diagnostics.py`: `save_picture(…, kept=None)` works out the debug folder **once, on the calling
  thread**, before it starts the thread (`folder = data.data_folder() / "debug"`), and the thread uses only that:
  `debug.save(…, folder=folder)` or `debug.save_area(…, folder=folder)`, and then the limit on the same `folder`.
  Today `debug.save` works it out on the picture's own thread (`leafpeek/frames/debug.py:18-20`) and nothing joins
  that thread (`leafpeek/host/diagnostics.py:78-85`), so a test that ended first would have had `LEAFPEEK_DATA` put
  back, and the thread would have written, and with this item deleted, in `~/LeafPeekData/debug`. In `save()`, the
  limit goes **outside** the `try` that saves the picture (`diagnostics.py:79-83`): after it, only when the picture
  was saved (`path` set), `keeping.debug_pictures(folder, <the value>, just=path.stem)` in a `try`/`except Exception`
  of its own that logs "the debug picture limit could not be applied" with the traceback (not "a debug picture could
  not be saved"). The `Watcher` passes `kept` (decision 5) from `_picture` and `_messages`.
- `tests/test_clips.py` (where the debug-picture and `Watcher` tests are): criterion 6 (limit 2, three pictures, one
  with the old name; `save_picture` and its thread leave the newest two, both files of each; a lone today's-shape
  `.png` is kept and not counted, as the strengthened rule says; the "never deleted" files stay), criterion 4 for
  debug pictures, criterion 9 for debug pictures through a `Watcher` whose `settings` function changes, and a test
  that `save_picture` keeps the folder it worked out when called: `LEAFPEEK_DATA` changed to a second temporary folder
  right after the call (before the thread is let run, for example with a `debug.save` that waits on an event) does
  not move the picture or the limit there. Every test that calls the real `save_picture` joins its thread
  (step 2).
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
- `README.md`: the debug pictures sentence (line 125 at a282a75, the spec's line 113): only the newest 100 are kept unless
  the `debug_pictures_kept` setting says otherwise; and at the end of line 124's list of buttons ("save the picture on
  screen (Capture, …)"), that the newest 1000 captures without a category are kept unless `screenshots_kept` says
  otherwise.
- `docs/design.md`: one sentence each beside the debug paragraph of 8.4 (line 985, "in `~/LeafPeekData/debug`") and
  in 14.2 (line 1427, "Recordings live in a data folder …"): the two limits, oldest first by the time in the name, at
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
  record `ls <data folder>/recordings | grep -c '^capture-'` and the number of debug pictures, and print, without
  changing anything, **the list of everything `at_start` would delete**: any `.capture-….deleting` leftovers it would
  delete (expected: none), the counted captures beyond 1000 (expected: none) and the counted debug pictures beyond 100
  (the oldest, at most 10; each with both its files), from `keeping.counted_captures`, `keeping.counted_pictures` and
  a listing of the dot names. **Then stop and get the owner's yes, at the time** (the orchestrator's rule, comment
  2026-12-09T04:11:35Z): implement shows the orchestrator that list (an empty list is shown too, and still needs the
  yes, since the call can delete), and the orchestrator asks the owner. Only the owner's own answer, given for this
  step and this list, counts; not an earlier yes, nor one relayed by another agent. If the folders change before the
  call (the owner saved more), the list is made and shown again. Once the owner has said yes, call
  `keeping.at_start(<data folder>, 1000, 100)` directly and count again: the capture count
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

- None block starting implement. Two steps stop for the owner's yes, given at the time: step 1 (it writes an
  `about.json` into each of the 42 named captures in the owner's recordings folder, and changes nothing else in them)
  and step 10 (it applies the limits to the owner's folders, after showing the list of what would be deleted). The
  QA plan needs the owner at the Mac with the game open.
- For the owner to know (no answer needed): the settings' comments are shorter than the spec's table because of the
  configuration item's 200-letter limit (decision 6).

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
guard test exists (1, 3); the guard that refuses changes outside the temporary folders is in place before any code can delete (2, before 4); the deleting
code is tested on its own before anything calls it (4, before 6 to 8); the settings exist before anything reads them
(5, before 6 to 8).

## Risks

- **Deleting the owner's files by mistake during implement or from the tests.** In the test suite, the session-wide
  guard of step 2 refuses every change `_change` is asked to make outside the base temporary folder, whatever
  `LEAFPEEK_DATA` says, whichever test (marked or not) or thread asks, and whenever the path was worked out. The
  refusal is a `BaseException`, so no `except Exception` or `except OSError` in the code can swallow it; and because
  a refusal inside a thread only ends that thread, it is also recorded, and fails the test after it runs, or the
  whole run at its end when a thread outlived its test. `_change` itself refuses anything but the three kinds of
  name it exists for, directly inside a folder named `recordings` or `debug`, and never a symbolic link (decision 2).
  `save_picture` fixes its folder on the calling thread (step 7) and every test joins the threads it starts (step 2).
  Outside the tests, steps 1 and 10 touch the owner's folder only with the owner's yes given at the time, step 10
  after showing the list of what would be deleted. What is not guarded: code that deletes without going through
  `_change`; the review checks that every change on disk in `keeping.py` goes through it.
- **The logs item's names differ from what was checked** at a282a75. "Before starting" lists what to check again;
  criterion 12's test fails if the lines do not reach `core.log`.
- **A test marked too widely or too narrowly in step 2**: too narrowly makes a test skip on the owner's computer
  (caught by the skip list in decision 13); too widely leaves a test reading the owner's folder, where the guard
  refuses and fails the test if it ever makes `_change` act there.

## Changes after plan review 1

The orchestrator checked every finding of plan review 1 (NOT DONE) against the code and accepted all of them. What
changed:

- **B1, the tests could have deleted the owner's files.** (a) The earlier stub for tests marked `owner_data` raised
  an `AssertionError`, which the code's own `except Exception` handlers would have swallowed. (b) `debug.save` worked
  out its folder on the picture's own thread, which no test joined, so a thread outliving its test would have written,
  and then deleted, in `~/LeafPeekData/debug`. (c) Some unmarked tests unset `LEAFPEEK_DATA` on purpose, and six files
  work out owner paths at import time. Step 2 now adds a session-wide guard around `keeping._change` that refuses any
  path outside the base temporary folder with a `BaseException` subclass, records it, and fails the test (or the run,
  for a thread that outlived its test); the separate `owner_data` stub is dropped. Every test that calls the real
  `save_picture` joins its thread. Step 7 works out the debug folder once on the calling thread and passes it to
  `debug.save`/`save_area` (a new `folder` argument) and to the limit. Risks rewritten to match.
- **B2.** Steps 1 and 10 now stop for the owner's yes, given at the time (comment 2026-12-09T04:11:35Z); step 10 first
  shows the list of what would be deleted.
- **S1.** `_change` takes a folder and a bare name, and checks its own input: dot names only for "delete folder",
  debug-picture names only for "delete file", a capture name and its own dot name for "rename", the right folder
  name, no symbolic links (with `lstat`); leftovers are listed without following links. Every pattern uses `[0-9]`,
  not `\d` (also N3). Decision 2, decision 9, step 4's tests.
- **S2.** The limit is outside `write()`'s outer `try` (so an error can never reach the `shutil.rmtree` of the
  capture just written) and outside `save()`'s `try`. Steps 6 and 7, with a test that an escaping error leaves the
  capture.
- **S3.** Both criterion 15 runs are made in a separate worktree: the start commit, and for the end run the start
  commit plus only this item's changes; the start is measured again if the base commit moves. Decision 13.
- **S4.** Step 1 checks again that none of the 42 holds an `about.json`, and states the undo.
- **N1, debug pictures.** A `.png` or `.json` counts only when its name has one of the two shapes and its partner
  exists, for the older shape too (the orchestrator's decision after the review, since it is safer and changes
  nothing on disk). Checked on the owner's `~/LeafPeekData/debug` (names listed only): all 150 files (75
  pictures) count under the new rule, so no looser rule is needed. A lone file is now kept, so step 7's criterion 6
  test changes, and the spec with it. Decision 9.
- **N2.** Decision 10 no longer claims one process uses one data folder: two `leafpeek run`s at once are not
  prevented, and the races traced delete nothing not already chosen. The spec's Risks say so.
- Minor: line numbers brought up to date (README 125 and 124, design 14.2 at 1427, `diagnostics.py:78-85`); "Before
  starting" says the logs item is committed (a282a75) and this plan is checked against it, with the names it relies
  on confirmed there; `logs.attach`, not `Host.start` itself, sets the logger's level; decision 3 states the accepted
  case of 10 or more files that can never be deleted; step 6's criterion 11 test needs at least 2 over the limit;
  decision 5 refuses booleans; the settings-window item is added to the items that change the same code
  (`run.build`); `debug.py` is added to the files this item changes.
- The spec's own changes are in its section "Changes after plan review 1".

## Changes during implement

Found by implement round 1, where the code disproved the plan:

- **Step 2: the guard is never put back.** The plan had the session fixture put the real `_change` back after the last test.
  pytest ends session fixtures before `pytest_sessionfinish`, so a thread that outlived its test then got the real,
  unguarded function: checked by hand, such a thread deleted a folder outside the temporary folders and the run
  passed. The guard now stays in place until the process ends; the same check then refuses the change and the run
  fails with exit status 1.
- **Decision 12 / step 3: the search also leaves out `.pytest_cache`.** pytest keeps test identifiers there, and a
  parametrized test's identifier joins a capture's name to its frame (`<name>-000001`), which the search read as a
  capture name of its own.
- **Decision 1:** `counted_captures` and `counted_pictures` take no `just`: the one just written is still counted (rule
  6), so it changes nothing there. The value check of decision 5 is `keeping.current(get, name)`.
- **Step 7:** `save_picture` returns the thread it starts, so that tests can join it.
