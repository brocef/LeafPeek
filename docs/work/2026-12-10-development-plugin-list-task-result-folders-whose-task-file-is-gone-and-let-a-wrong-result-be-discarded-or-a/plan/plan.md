# Plan: list task result folders whose task file is gone, and let a wrong result be discarded

Revised 2026-12-13 with the spec, after spec review round 1 (see the item's comment of that date).

Five steps of code and tests, then the documents, then the checks. `.venv/bin/pytest` passes after every step. Every file a
test writes is in `tmp_path`; the conftest already gives each test a temporary data folder (`LEAFPEEK_DATA`), and no test
reads or writes `~/LeafPeekData`. The repository's own `tasks/` is only read. On the Mac a locked folder is faked by patching
the collector's one move function; one test, run only on Windows, uses a real lock (step 2).

The Mac's disk ignores case, so no test makes both `a/` and `A/` in one folder: the case test uses `B/` beside `b.yaml`.

No child items. No new blockers: the item's blocker (the Development plugin item) is completed.

## Step 1: `newest`, `next_name` and `task_folders` in collecting.py

`leafpeek/host/collecting.py`, beside `count` (:48):

- `DISCARDED = "discarded"`: in a task's results folder, the folder discarded results are moved into.
- `def newest(results: Path | None, task: str) -> str | None`: the name of the folder directly in `results / task` that
  fullmatches `re.escape(task) + r"-([0-9]+)"` with the highest number, compared as an int; `None` when there is none,
  when `results` is `None`, or when the folder cannot be listed (`OSError`). Only folders (`is_dir()`), so a file named
  `t-11` is not a result. It does not read the recordings.
- `next_name` (:140-148): the numbers are taken from the folder and also from `folder / DISCARDED` (an `OSError` listing
  either gives none from it), so a discarded result's number is not given again when `.last` is missing or unreadable.
- `@dataclass(frozen=True) class TaskFolder`: `name: str`, `path: Path`, `counted: int`, `discarded: int`, `size: int | None`,
  `has_task_file: bool`, `made_by_leafpeek: bool`.
- `def task_folders(results: Path, task_files: Path, sizes: bool = True) -> list[TaskFolder]`: for each folder directly in
  `results` (files such as `events.jsonl` skipped), in name order:
  - `counted` is `count(results, name)`; `discarded` the number of folders in `name/discarded/` (0 when there is none);
  - `has_task_file` is `(name + ".yaml").casefold() in files`, where `files` is the set of the casefolded names of the files
    directly in `task_files`, from one listing of it (spec decision 5: the disks ignore case, so `B/` is task `b`'s folder);
  - `made_by_leafpeek` is `TASK.fullmatch(name) is not None` (exact, so `B` is False);
  - `size`, when `sizes`: the sum of `st.st_size` for every file under the folder found with `os.walk(path)` whose
    `os.lstat` has `st_nlink == 1` and is not a symbolic link, as `cutting.listing` counts (leafpeek/frames/cutting.py:85), so
    pictures hard-linked into a cut part are not counted; `None` when any `OSError` comes up. When not `sizes`, `None` with
    nothing walked.
  Returns `[]` when `results` does not exist. It raises `FileNotFoundError` when `task_files` does not exist, which the
  callers check first.

Tests, a new `tests/test_task_folders.py` (it starts with `from __future__ import annotations`, as tests/test_shop_covers.py
does, so that it runs on the Python the Windows session uses):

- `test_newest_is_the_highest_numbered_result_folder`: folders `t-2`, `t-10`, `t-9`, `discarded/`, `t-x`, a file `t-11` and a
  file `.last` give `"t-10"`; an empty folder, a missing one and `results=None` give `None` (spec criterion 1).
- in tests/test_collecting.py, `test_a_discarded_result_s_number_is_not_given_again_without_last`: `.last` missing, `t-3` in
  the folder, `t-7` in `discarded/`: `next_name("t") == "t-8"`; the same with `.last` holding `x` (criterion 1). It fails
  before the `next_name` change.
- `test_task_folders_matches_task_files_without_regard_to_case`: task files `a.yaml` and `b.yaml` (`b.yaml` with a wrong
  field), result folders `a/` (two counted results, one result in `discarded/`), `B/`, `c/`, `d e/` and a file
  `events.jsonl`: the list is `B`, `a`, `c`, `d e`, with `has_task_file` True, True, False, False and `made_by_leafpeek`
  False, True, True, False; `a` has `counted` 2 and `discarded` 1 (criterion 10).
- `test_task_folders_counts_the_space_deleting_would_free`: files of 1,000 and 2,345 bytes in `c/` and `c/x/`, and a file of
  500 bytes hard-linked (`os.link`) to a file outside `c/`: `size` 3,345; with `sizes=False`, `size` is `None` and `os.walk`
  is not called (patched to raise) (criterion 11).
- `test_task_folders_with_no_results_folder_is_empty`.

Done when: these pass, with every test in tests/test_collecting.py.

## Step 2: the collector discards the newest result, on its own thread

`leafpeek/host/collecting.py`, `TaskCollector`:

- `KINDS` (:31) becomes `("capture", "record", "stop", "report", "discard")`.
- `__init__` (:69): `self._writing: set[tuple[str, str]] = set()`, the (task, name) of each capture or recording asked for and
  not yet answered; and `self._discarding: threading.Thread | None = None`, the discard running, at most one. Both read and
  changed only under `_lock`.
- `ask` (:195):
  - after `name = self.next_name(task)`, add `(task, name)` to `_writing` under `_lock`, before `_keep`.
  - in its `tell`, under `_lock`, remove `(task, name)` from `_writing` when `status` is `saved`, `failed` or `refused`;
    also in the `if refused:` branch and in the `except` branch, before `name` is cleared.
  - its `tell`, for `kind == "discard"` (a discard refused by the existing checks, for its `amount`), writes the line with
    `_discard_line(task, "refused", message.get("name"), text, amount)` instead of `_note`, and answers with `name` the
    request's `name` when it is text, else `""`. The existing checks then refuse a discard exactly as they refuse a capture:
    only `stop` is exempt from `amount`, and `seconds` is checked only for `record`, so no condition changes. A bad task id or
    kind still writes no line (`valid` is False then).
  - after the `seconds` check: `if kind == "discard": return self._start_discard(task, message.get("name"), amount, answer)`.
- `def _start_discard(self, task, asked, amount, answer) -> None`, on the reading thread, quick: under `_lock`, when
  `_discarding` is alive, refuse (`_discard_line` after the lock, then the answer) with `a discard is still being done`;
  otherwise start `self._discarding = threading.Thread(target=self._discard, args=(task, asked, amount, answer), name="leafpeek
  discard", daemon=True)` under the lock, as `_save_miss` starts `_saving` (:309-315); a thread that cannot start is answered
  `failed` with `the discard could not be started: <class name>` and its line.
- `def _discard(self, task, asked, amount, answer) -> None`, on that thread. Never raises: the whole body is in a `try`
  whose `except Exception` logs the trace and does `say("failed", f"{asked} could not be moved: {type(error).__name__}")`
  with its line. Its own `say(status, text, folder=None)` writes the line (below) and then answers `{"type": "collected",
  "task": task, "kind": "discard", "status": status, "name": asked if isinstance(asked, str) else "", "text": text}`; an
  exception from `answer` is logged, as `_save_miss`'s `tell` does (:268-275).
  - Under `_lock`: `before = _counted.setdefault(task, count(self.folder, task))`; then spec decision 2's checks 3 to 7 in
    order, using `newest(self.folder, task)` for check 5 and `(task, asked) in self._writing` for check 6. A failed check leaves
    the lock, then `say("refused", text)`.
  - Still under `_lock`, the checks passed: `self._counted[task] = count(self.folder, task) - (1 if counts(source) else 0)`,
    where `counts(source)` is `count`'s test for one folder (factor it out of `count`, :58-65, as `_counts(folder, task)`, and
    have `count` use it).
  - Outside the lock: `(self.folder / task / DISCARDED).mkdir(exist_ok=True)` and `self._move(source, target)`, the move
    tried again after each of `WAITS` on `PermissionError` only, as `_write_report` (:337-345) does. Both are in one `try`.
  - On an exception there: under `_lock`, `self._counted[task] = count(self.folder, task)`; then `say("failed", _why(asked,
    task, error))`, the error logged at warning (with its trace for a non-`OSError`).
  - On success: `log.info`; then under `_lock`: `after = count(self.folder, task)`, `_counted[task] = after`, `text =
    f"discarded {asked}: {after} of {amount} now"`, and the line written directly with `_line` (called under the lock), with
    `folder` the target's path and `count` `after`. Then, outside the lock, the answer. So the line's `count`, `_counted` and
    the text agree, and the line is on disk before the answer, as for results.
- `def _why(asked, task, error) -> str`: the spec's table (decision 2), by the error's class: `PermissionError`,
  `FileNotFoundError`, `FileExistsError` or `NotADirectoryError`, another `OSError` (`error.strerror or
  type(error).__name__`, plus ` (Windows error <n>)` when `getattr(error, "winerror", None)`), anything else (class name).
  Never `str(error)`, which holds both whole paths on Windows.
- `@staticmethod def _move(source: Path, target: Path) -> None: os.rename(source, target)`: the one place a result is moved,
  which tests patch.
- `def _discard_line(self, task, status, name, text, amount) -> None`: for `refused` and `failed`, whose `folder` is always
  `""`. Under `_lock`: cuts `text` to `LONGEST_TEXT` as `_note` does, and writes `{"event": "discard", "task", "status",
  "name": name if isinstance(name, str) else "", "folder": "", "text", "count": count(self.folder, task), "amount"}` with
  `_line`. Never raises. The success path cuts its text the same way (a shared one-line helper is fine).
- `join` (:254): also joins `_discarding`, if started, within the same `timeout` (the time left after the report's join).
  Its docstring says so.

Tests, in `tests/test_collecting.py` (with a helper `discard(collector, task="t", name=..., amount=2)` beside `ask`, which asks,
then joins `collector._discarding` and returns the answers; and a fixture `held_move` patching `TaskCollector._move` to wait on
an event before moving):

- `test_discarding_the_newest_result_moves_it_and_writes_one_line`: two captures of `t` (amount 2), discard `t-2`: the folder
  is at `tasks/t/discarded/t-2` with the same files and sizes, `tasks/t/t-2` is gone, the answer is exactly the spec's,
  `events.jsonl` gained exactly one line with exactly the fields of spec decision 7 and `folder` the new path, `count` is 1,
  and a third capture is named `t-3` (criterion 2).
- `test_a_discard_is_answered_from_its_own_thread`: with `held_move`, `collector.ask(...)` returns with no answer yet; the
  answer comes after the event is set (criterion 2, 6).
- `test_a_discard_is_refused_and_moves_nothing` parametrized over the spec's criterion 3 cases (`../x`, `t-2/..`, `u-1`, `t-`,
  `t-5` missing, `t-1` not the newest, `discarded/t-2` already there, `amount` 0): each answers `refused` with its text, the
  folders are unchanged, one `refused` line is written (with `amount` `null` for the `amount` case). A bad task id
  (`../t`) and a bad kind write no line (criterion 3).
- `test_a_second_discard_while_one_runs_is_refused`: with `held_move`, a second discard is answered `refused` `a discard is
  still being done` at once, with its line (criterion 3).
- `test_a_result_still_being_written_cannot_be_discarded`: with `hold_frames` (:477), a capture of `t` is asked and held;
  discarding its name is refused with `t-1 is still being written; discard it once it is saved`; after the hold is released
  and the capture saved, the same discard succeeds (criterion 3).
- `test_a_move_refused_for_a_moment_is_tried_again`: `_move` patched to raise `PermissionError` twice, then move: answered
  `discarded`; `time.sleep` patched to record the waits, which are `WAITS[:2]` (criterion 4).
- `test_a_move_that_keeps_failing_leaves_the_result_counted`: `_move` always raises `PermissionError`: answered `failed`
  with the table's text, `tasks/t/t-2` still there and counted, one `failed` line with `folder` `""` (criterion 4).
- `test_each_failure_is_worded_for_its_case`, parametrized: `_move` raising `FileNotFoundError(2, "x", "/a/very/long/path" *
  20, None, "/b" * 200)`; a file named `discarded` made in `tasks/t/` (the real `mkdir` fails); an `OSError` with `winerror`
  32 (made with `OSError(13, "The process cannot access the file", None, 32)` on Windows, and on the Mac a subclass setting
  `winerror = 32`); a `RuntimeError("boom")`. Each answer is `failed` with the table's text, holds no `/a/` or `/b`, is at
  most 300 letters, and writes one `failed` line (criterion 4).
- `test_reaching_the_amount_again_after_a_discard_writes_complete_again`: amount 2, captures `t-1`, `t-2` (one `complete`),
  discard `t-2`, capture `t-3`: two `complete` lines in all. A new collector over a folder already at 2 whose first request
  is a capture writes none (criterion 5).
- `test_a_result_saved_during_a_discard_still_writes_complete`: amount 2, captures `t-1`, `t-2`; with `held_move`, discard
  `t-2`; a capture `t-3` is saved while it is held; the event is set: the file has a `complete` line for `t-3` (two in all),
  and the discard's line has `count` 2. It fails if `_counted` is lowered only after the move (criterion 5).
- `test_a_failed_move_puts_the_count_back`: with `_move` raising, `_counted["t"]` after the failure equals `count` (2), and
  the next capture writes no `complete` (criterion 5).
- `test_a_slow_move_does_not_hold_the_lock`: with `held_move`, a capture of task `u` asked meanwhile is answered `saved`
  within 2 seconds; then the event is set (criterion 6), shaped like `test_a_slow_report_does_not_hold_the_lock` (:614).
- `test_join_waits_for_a_discard`: with `held_move` released from a timer after 0.2 s, `collector.join(5)` returns with the
  discard's thread ended (criterion 6).
- `test_a_held_file_stops_the_move_on_windows`, marked `pytest.mark.skipif(sys.platform != "win32", reason="a real Windows
  lock")`: a capture `t-1` saved; `open(result / "recording.jsonl")` held; a discard answers `failed` with the
  `PermissionError` text after its waits, and `count` is still 1; the file closed, a second discard answers `discarded`
  (criterion 14). Python's `open` on Windows does not share deletion, so the folder cannot be renamed while it is held.
- The existing `test_an_unknown_kind_is_refused` (:120) checks only that `kind` is in the text, so it needs no change.

Done when: these pass (the Windows one skipped on the Mac) with every test in tests/test_collecting.py, tests/test_plugins.py,
tests/test_host.py and tests/test_development.py.

## Step 3: `leafpeek recording task-folders`

`leafpeek/tools/info.py`:

- `_add_arguments` (:63): `folders = actions.add_parser("task-folders", help="list the collection tasks' results folders in
  the data folder, with the space each uses, and those with no task file in this checkout")`, with
  `folders.add_argument("--task-files", type=Path, default=None, help="the repository's tasks folder (default: the one beside
  this leafpeek package)")`.
- `COMMAND` (:107): its help becomes `work with recordings (info, list, moments, cut, describe, task-folders)`.
- `_run` (:82): `if args.action == "task-folders": return _task_folders(args.task_files)`, before the `path = ...` line.
- `GIT = "git"`: the program run, which a test changes to a name that does not exist.
- `def _git(folder: Path, *words: str) -> str | None`: `subprocess.run([GIT, "-C", str(folder), *words], capture_output=True,
  text=True, encoding="utf-8", timeout=10)`; its standard output stripped when it exits 0, else `None`; `None` on `OSError`
  (no git) or `subprocess.TimeoutExpired`.
- `def _branches_with(folder: Path) -> dict[str, list[str]]`: the casefolded `tasks/<name>.yaml` paths of each branch, from
  `_git(folder, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes")` then `_git(folder, "ls-tree",
  "--name-only", <branch>, "--", "tasks/")` per branch (skipping `origin/HEAD`-style symbolic names that end in `/HEAD`),
  turned into a map from casefolded task name to the branches that have it. Empty when git gives nothing.
- `def _task_folders(task_files: Path | None) -> int`: `task_files = task_files or Path(leafpeek.__file__).resolve().parents[1]
  / "tasks"` (the folder `leafpeek run` uses, leafpeek/tools/run.py:34); `results = data.data_folder() / "tasks"`. Imports
  `task_folders` from `leafpeek.host.collecting` inside the function. When `task_files` is not a folder: the spec's error to
  standard error, return 2. When the list is empty: `No task results in {results}.`, return 0. Otherwise print, exactly:
  - `Task results in {results}`
  - `Task files from {task_files} (checkout {top}, branch {branch})` with `top` from `_git(task_files, "rev-parse",
    "--show-toplevel")` and `branch` from `_git(task_files, "rev-parse", "--abbrev-ref", "HEAD")`, or `Task files from
    {task_files} (not a git checkout)` when either is `None`. Branches are asked only when the checkout is known and some
    folder has no task file.
  - for each folder: `f"  {f.name:<20} {f.counted:>3} counted  {disc:<11} {_size(f.size):>8}"`, where `disc` is
    `f"{f.discarded} discarded"` or `""`, followed by the marks joined with `"; "` after two spaces, when any: `no task file
    in this checkout`, then `on branch <b>` for each branch naming it (`on branches <b1>, <b2>` for more than one), then
    `not made by LeafPeek` when `not f.made_by_leafpeek`.
  - the last line: `Every folder has a task file in this checkout.`, or for `n` leftovers `f"{n} folder{'' if n == 1 else
    's'} {'has' if n == 1 else 'have'} no task file in this checkout ({total}). Check the branches named, then delete as
    docs/recordings.md, \"Collection tasks\", step 3 says, once not needed."`, `total` being `_size` of the leftovers' sum, or
    `size unknown` when any of theirs is `None`.
  - return 0.
- `def _size(size: int | None) -> str`: `size unknown` for `None`; `f"{size / 1e6:.0f} MB"` below 1e9 bytes;
  `f"{size / 1e9:.1f} GB"` from there.

Tests, in `tests/test_task_folders.py`, through `cli.main(["recording", "task-folders", "--task-files", str(files)])` and
`capsys`, with the data folder the conftest's temporary one. A fixture `repository(tmp_path)` makes a git repository in
`tmp_path / "repo"` with `git -c user.name=t -c user.email=t@example.com` commits: `tasks/a.yaml` on `main`, and a branch
`other` that adds `tasks/old.yaml`; it skips the test when `shutil.which("git")` is `None`.

- `test_the_command_lists_each_folder_with_its_size_and_marks`: result folders `a/` and `old/` and `Old-Stuff/` with files of
  known sizes: the output is exactly the expected lines, including the header's checkout and branch `main`, `old` marked `no
  task file in this checkout; on branch other`, `Old-Stuff` marked `no task file in this checkout; not made by LeafPeek`, and
  the last line naming `2 folders have no task file in this checkout`; exit code 0 (criterion 11).
- `test_the_command_without_git_says_not_a_checkout`: `info.GIT` set to a name that does not exist: the header ends `(not a
  git checkout)` and no branch is named (criterion 11).
- `test_the_command_changes_nothing`: the `(path, st_mtime_ns, st_size)` of everything under the data folder and under the
  task-files folder is the same before and after (criterion 11).
- `test_the_command_without_task_files_exits_two`: a missing `--task-files` gives exit 2, the error on standard error and
  nothing on standard output; `test_the_command_with_no_results_says_so`: `No task results in ...` (criterion 11).
- `test_every_folder_with_a_task_file_says_so`: the last line is `Every folder has a task file in this checkout.`.
- `test_sizes_are_in_megabytes_below_a_gigabyte`: `_size(None)`, `_size(12_400_000)` `12 MB`, `_size(2_140_000_000)` `2.1 GB`.
- `test_the_recording_command_names_task_folders_in_its_help`: `leafpeek --help` output names `task-folders` (criterion 11).

Done when: these pass.

## Step 4: the panel's Discard Last and leftover row

`leafpeek/devtools/development/tasks.py`:

- imports `newest` and `task_folders` from `leafpeek.host.collecting` (:15), and `read_entries` from
  `leafpeek.frames.recording`.
- `def about_result(path: Path) -> str`: from `read_entries(path)`: the frames counted and the last entry's `t`; `(1 picture)`
  or `(0 pictures)` for 0 or 1 frames, else `f"({_clock(t)}, {n} pictures)"` (`_clock`, :117); `(cannot be read)` on any
  exception.
- `Panel.__init__`: `self.last = {t.id: newest(results, t.id) for t in self.tasks}`; `self.capturing: str | None = None` (the
  task whose capture was sent and not yet answered); `self.confirming: tuple[str, str] | None = None` (the result's name and
  `about_result`); `self.discarding: str | None = None`; `self.leftovers` is the number of `task_folders(results, folder,
  sizes=False)` without a task file when `results` is not `None` and the tasks folder is there, else 0 (an `OSError` gives
  0). A comment says it is worked out once, at the plugin's start.
- `capture` and `tick` (:224-241): where they send a `capture`, set `self.capturing = self.task.id`. `answered`: a `capture`
  answer (`saved`, `failed` or `refused`) clears it.
- `busy` (:169) also when `confirming` or `discarding` is set, so Previous and Next are hidden (:188) and `previous`/`next`
  do nothing. (`capturing` is not part of `busy`, so Previous and Next behave as today during a capture's writing.)
- `rows` (:173):
  - `leftover = [Row(f"Results with no task file: {n} folder{'' if n == 1 else 's'} in the data folder (leafpeek recording
    task-folders lists them)")]` when `self.leftovers`, else `[]`; placed after `*not_shown` in the full panel, and after the
    first row in the two "No collection tasks" returns (:182, :184).
  - after the `self.recording == task.id` branch and the `self.menu.busy` branch, in this order: when `self.discarding`:
    `Row(f"Discarding {self.discarding}…")`; when `self.confirming`: `Row(f"Discard {name} {about}?", Button("Yes, Discard",
    self.discard), Button("Keep", self.keep))`. Then the existing branches, where the `Start Recording` row and the `Capture`
    row gain `Button("Discard Last", self.ask_discard)` when `self.last.get(task.id)` and `self.capturing != task.id`; the
    countdown row does not.
- `def ask_discard(self)`: when not busy, not `self.menu.busy`, no capture of this task being written, and the task has a
  newest result: `self.confirming = (name, about_result(self.results / task.id / name))`.
- `def keep(self)`: `self.confirming = None`.
- `def discard(self)`: when confirming: `self.discarding, self.confirming = name, None`, then `self.send({"type": "collect",
  "kind": "discard", "task": self.task.id, "name": name, "amount": self.task.amount})`.
- `answered` (:243): for `kind == "discard"`: `self.discarding = None`; the answer is shown as for the others (red for
  `refused` or `failed`); when `task in self.counts`, `self.counts[task]` and `self.last[task]` are read again. Its existing
  recount for `saved`/`failed` (:258-259) also refreshes `self.last[task]`.

Tests, in `tests/test_development.py`:

- `test_discard_last_is_offered_only_when_there_is_a_result_and_nothing_under_way`: no button with no result, with
  `results=None`, during a capture's countdown, after a capture is sent and before its answer, during a recording, during a
  report's countdown and saving, while confirming and while discarding; present beside `Capture` and beside `Start
  Recording` otherwise, and back after the capture's `saved` answer (criterion 7).
- `test_discard_last_asks_first_and_keep_sends_nothing`: rows show exactly `Discard a-1 (1 picture)? Yes, Discard Keep`;
  `Keep` gives back `Capture Discard Last` and nothing was sent (criterion 8).
- `test_a_recording_s_length_and_pictures_are_shown_before_discarding`: a result of 4 frames at 0 to 3 seconds shows
  `(0:03, 4 pictures)`; a folder with a broken `recording.jsonl` shows `(cannot be read)` (criterion 8).
- `test_yes_discard_sends_the_request_and_waits_for_the_answer`: the exact message sent; `Discarding a-1…` with no button;
  then a `collected` `discarded` with the result moved into `discarded/` in `tmp_path` recounts (`0 of 5`), shows the text,
  and a `refused` one is red (criterion 8).
- `test_previous_and_next_are_hidden_while_confirming_or_discarding` (criterion 9).
- `test_no_button_text_is_used_twice_in_any_state_of_the_panel` (:391) gains the confirming and discarding states
  (criterion 9).
- `test_the_panel_counts_result_folders_with_no_task_file`: task files `a.yaml`, `b.yaml` (wrong); result folders `a/`, `B/`,
  `c/`, `d e/`, file `events.jsonl`: the row says `2 folders`; with only `a/` there is no row; the row appears under `No
  collection tasks.` (a folder with no task files); no row without a results folder (criterion 10).
- Existing tests whose expected button lists now gain `Discard Last`, since their task has a result when the rows are read:
  `test_a_collected_task_is_green_and_keeps_its_button` (:272: `["Report", "Start Recording", "Discard Last"]`) and
  `test_start_recording_asks_and_the_panel_shows_the_time_and_stop` (:317, its last assertion at :333: `["Report",
  "Previous", "Next", "Start Recording", "Discard Last"]`). Any other test that compares whole rows or buttons after writing a
  result is found by running the file, and gets `Discard Last` (or the leftover row, for a test that writes a folder with no
  task file, such as `test_progress_counts_only_finished_results_of_that_task`, :147, which writes `u/`, if it reads rows)
  in its expected value. No existing assertion is loosened.

Done when: tests/test_development.py passes, including the real plugin process test (:552), whose temporary results folder
holds no folder.

## Step 5: the capability record

`docs/capabilities/tools/development-tasks/description.md`: insert the spec's two sentences before its last sentence. Done
when `tcw validate` is clean.

## Step 6: Documentation Sync

The project declares no `work.documentation` (`tcw work docs`), and CLAUDE.md and AGENTS.md have no Documentation Sync section.
The standing rules that fire are "keep docs/design.md up to date when a decision changes" and "keep the taxonomy and
capabilities up to date" (step 5; no taxonomy change). So:

- `docs/recordings.md`, "Collection tasks":
  - the opening paragraph: the panel's `Discard Last`, its confirmation, that it moves the newest result into
    `tasks/<id>/discarded/` and never deletes; and the leftover row, worked out when the plugin starts.
  - step 2, "Using the results": discarded results are in `tasks/<id>/discarded/`, are never counted, and their numbers are
    not used again; how to move one back by hand (spec decision 6); "the panel counts a result once it has at least one
    picture" gains "unless it is discarded". Discard's limit for an `amount: 1` task (spec decision 1), in one sentence.
  - step 3, "Finishing": after deleting `tasks/<id>/` (discarded results with it), run `.venv/bin/leafpeek recording
    task-folders --task-files <this checkout>/tasks` (on Windows `.venv\Scripts\leafpeek ...`; `.venv` is the main
    checkout's, so a worktree names its own `tasks/`) and check that the task is no longer listed; a folder listed with `no
    task file in this checkout` that is not this agent's own: check the branches it names, and any not yet pulled, before
    deleting it; a folder `not made by LeafPeek` was made by hand: ask before deleting it.
  - step 5, "Watching for results": the bullet "The lines" gains the discard line's fields (spec decision 7); "On each line"
    gains `discard` and the catching-up rule (spec decision 7); the sentence on `complete` being written once becomes the
    spec's.
  - "How it works inside": `collect` gains `kind` `discard` with `task`, `name` and `amount`, done on a thread of its own;
    `collected`'s `status` gains `discarded`.
- `docs/design.md`:
  - 12.5, the Development plugin paragraph: `collect`'s kinds gain `discard` (`task`, `name`, `amount`; the host moves the
    task's newest result into `tasks/<task>/discarded/` on a thread of its own, never deletes, and adds a `discard` line),
    `collected`'s statuses gain `discarded`; "(decided 2026-12-13)" with the reason of spec decision 2 in one sentence
    (including the reading thread's sleep); and that a minimum length was not built (decision 1).
  - the data folder paragraph ("What the Development plugin collects", near :1667): discarded results are in
    `tasks/<task>/discarded/`, are never counted, and their numbers are never given again; `leafpeek recording task-folders`
    lists the task folders with the space each uses and marks those with no task file in the checkout it reads.
  - wherever `leafpeek recording`'s actions are listed (`grep -n "recording moments\|recording cut" docs/design.md`): add
    `task-folders` beside them, if they are listed.

Done when: `grep -n "discard" docs/recordings.md docs/design.md` and `grep -n "task-folders" docs/recordings.md docs/design.md`
find each place above (criterion 12).

## Step 7: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (clean) (criterion 13).

## Verification beyond the tests

- **The panel on the game** (QA plan scenarios 1 to 4), by the owner at the Mac at the end, with the other QA.
- **Windows** (criterion 14), by the Windows session: run tests/test_collecting.py (where the Windows-only lock test runs),
  tests/test_development.py and tests/test_task_folders.py there. Then one real discard through `leafpeek run` with
  `LEAFPEEK_DEVELOPMENT=1`, which needs the game running on Windows: the folder is in `tasks\<id>\discarded\`, and the new
  line of `tasks\events.jsonl` ends in `\r\n` (for example `python -c "print(open(r'<path>',
  'rb').read().splitlines(True)[-1][-2:])"`). If the game cannot be run there, the lock test stands in for the move, and the CRLF
  line end is left to the next real run there; the review says so.

## Traceability

| Spec criterion | Step |
|---|---|
| 1 | 1 |
| 2, 3, 4, 5, 6 | 2 |
| 7, 8, 9 | 4 |
| 10 | 1, 4 |
| 11 | 1, 3 |
| 12 | 5, 6 |
| 13 | 7 |
| 14 | 2 (the Windows-only test), Verification |
