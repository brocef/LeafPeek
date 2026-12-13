# Plan: list task result folders whose task file is gone, and let a wrong result be discarded

Five steps of code and tests, then the documents, then the checks. `.venv/bin/pytest` passes after every step. Every file a
test writes is in `tmp_path`; the conftest already gives each test a temporary data folder (`LEAFPEEK_DATA`), and no test
reads or writes `~/LeafPeekData`. The repository's own `tasks/` is only read. Windows is not needed on this Mac: a locked
folder is faked by patching the collector's one move function to raise `PermissionError`.

No child items. No new blockers: the item's blocker (the Development plugin item) is completed.

## Step 1: `newest` and `task_folders` in collecting.py

`leafpeek/host/collecting.py`, beside `count` (:48):

- `DISCARDED = "discarded"`: in a task's results folder, the folder discarded results are moved into.
- `def newest(results: Path | None, task: str) -> str | None`: the name of the folder directly in `results / task` that
  fullmatches `re.escape(task) + r"-([0-9]+)"` with the highest number, compared as an int; `None` when there is none,
  when `results` is `None`, or when the folder cannot be listed (`OSError`). Only folders (`is_dir()`), so a file named
  `t-11` is not a result. It does not read the recordings.
- `@dataclass(frozen=True) class TaskFolder`: `name: str`, `path: Path`, `counted: int`, `discarded: int`, `size: int | None`,
  `has_task_file: bool`.
- `def task_folders(results: Path, task_files: Path, sizes: bool = True) -> list[TaskFolder]`: for each folder directly in
  `results` (files such as `events.jsonl` skipped), in name order: `counted` is `count(results, name)`; `discarded` the number
  of folders in `name/discarded/` (0 when there is none); `has_task_file` is `name + ".yaml" in files`, where `files` is the
  set of names of the files directly in `task_files`, from one listing of it (an exact comparison: not `is_file`, which
  ignores case on macOS and Windows); `size` is, when `sizes`, the sum of `os.stat(...).st_size` of every file under the
  folder found with `os.walk(path)` (which does not follow symbolic links to folders; a symbolic link to a file is counted
  with `os.lstat`, so its target is not), or `None` when any `OSError` comes up; when not `sizes`, `None` with nothing walked.
  Returns `[]` when `results` does not exist. It raises `FileNotFoundError` when `task_files` does not exist, which the
  callers check first.

Tests, a new `tests/test_task_folders.py` (it starts with `from __future__ import annotations`, as tests/test_shop_covers.py
does, so that it runs on the Python the Windows session uses):

- `test_newest_is_the_highest_numbered_result_folder`: folders `t-2`, `t-10`, `t-9`, `discarded/`, `t-x`, a file `t-11` and a
  file `.last` give `"t-10"`; an empty folder, a missing one and `results=None` give `None` (spec criterion 1).
- `test_task_folders_marks_those_whose_task_file_is_gone`: task files `a.yaml` and `b.yaml` (`b.yaml` with a wrong field),
  result folders `a/` (two counted results, one in `discarded/`), `c/`, `A/` and a file `events.jsonl`: the list is `A`, `a`,
  `c` with `has_task_file` False, True, False; `a` has `counted` 2 and `discarded` 1 (spec criterion 10's matching rules).
- `test_task_folders_adds_the_sizes_of_every_file`: files of 1,000 and 2,345 bytes in `c/` and `c/x/` give `size` 3,345; with
  `sizes=False`, `size` is `None` and `os.walk` is not called (patched to raise).
- `test_task_folders_with_no_results_folder_is_empty`.

Done when: these pass; nothing else changed.

## Step 2: the collector discards the newest result

`leafpeek/host/collecting.py`, `TaskCollector`:

- `KINDS` (:31) becomes `("capture", "record", "stop", "report", "discard")`.
- `__init__` (:69): `self._writing: set[tuple[str, str]] = set()`, the (task, name) of each capture or recording asked for
  and not yet answered `saved` or `failed`; read and changed only under `_lock`.
- `ask` (:195):
  - after `name = self.next_name(task)`, add `(task, name)` to `_writing` under `_lock`, before `_keep`.
  - in its `tell`, under `_lock`, remove `(task, name)` from `_writing` when `status` is `saved`, `failed` or `refused`;
    also in the `if refused:` branch and in the `except` branch, before `name` is cleared. (A refused request never got a
    result, so nothing is left in the set.)
  - its `tell`, for `kind == "discard"` (a discard refused by the existing checks, for its `amount`), writes the line with
    `_discard_line(task, "refused", message.get("name"), text, amount)` instead of `_note`, and answers with `name` the
    request's `name` when it is text, else `""`. The existing checks then refuse a discard exactly as they refuse a capture: only `stop` is exempt
    from `amount`, and `seconds` is checked only for `record`, so no condition changes. A bad task id or kind still writes no
    line (`valid` is False then).
  - after the `seconds` check: `if kind == "discard": return self._discard(task, message.get("name"), amount, answer)`.
- `def _discard(self, task, asked, amount, answer) -> None`. Never raises (as `ask`: an unexpected exception is logged and
  answered `failed`). Its own `say(status, text)` answers `{"type": "collected", "task": task, "kind": "discard", "status":
  status, "name": asked if isinstance(asked, str) else "", "text": text}`.
  - Under `_lock`: `_counted.setdefault(task, count(self.folder, task))`; then spec decision 2's checks 2 to 6 in order, using
    `newest(self.folder, task)` for check 4 and `(task, asked) in self._writing` for check 5. A failed check leaves the lock,
    then `_discard_line(task, "refused", asked, text, amount)` and `say("refused", text)`.
  - Outside the lock: `(self.folder / task / DISCARDED).mkdir(exist_ok=True)`, then `self._move(source, target)`, tried again
    after each of `WAITS` on `OSError`, as `_write_report` (:337-345) does. On a last failure: the warning logged, then
    `_discard_line(task, "failed", asked, text, amount)` and `say("failed", text)` with the spec's text, `f"{asked} could not
    be moved: {error}. Something may have it open (a viewer, or a recording tool); close it and try again"`.
  - On success: `log.info`; then under `_lock`: `after = count(self.folder, task)`, `_counted[task] = after`, `text =
    f"discarded {asked}: {after} of {amount} now"`, and the line written directly with `_line` (which is called under the
    lock), with `folder` the target's path and `count` `after`. Then, outside the lock, `say("discarded", text)`. So the
    line's `count`, `_counted` and the text agree, and the line is on disk before the answer, as for results.
- `@staticmethod def _move(source: Path, target: Path) -> None: os.rename(source, target)`: the one place a result is
  moved, which tests patch.
- `def _discard_line(self, task, status, name, text, amount) -> None`: for `refused` and `failed`, whose `folder` is always
  `""`. Under `_lock`: cuts `text` to `LONGEST_TEXT` as `_note` does, and writes `{"event": "discard", "task", "status",
  "name": name if isinstance(name, str) else "", "folder": "", "text", "count": count(self.folder, task), "amount"}` with
  `_line`. Never raises. The success path cuts its text the same way (a shared one-line helper is fine).

Tests, in `tests/test_collecting.py` (with a helper `discard(collector, task="t", name=..., amount=2)` beside `ask`):

- `test_discarding_the_newest_result_moves_it_and_writes_one_line`: two captures of `t` (amount 2), discard `t-2`: the folder
  is at `tasks/t/discarded/t-2` with the same files and sizes, `tasks/t/t-2` is gone, the answer is exactly the spec's,
  `events.jsonl` gained exactly one line with exactly the fields of spec decision 7 and `folder` the new path, `count` is 1,
  and a third capture is named `t-3` (criterion 2).
- `test_a_discard_is_refused_and_moves_nothing` parametrized over the spec's criterion 3 cases (`../x`, `t-2/..`, `u-1`, `t-`,
  `t-5` missing, `t-1` not the newest, `discarded/t-2` already there, `amount` 0): each answers `refused` with its text, the
  folders are unchanged, one `refused` line is written (with `amount` `null` for the `amount` case). A bad task id
  (`../t`) and a bad kind write no line (criterion 3).
- `test_a_result_still_being_written_cannot_be_discarded`: with `hold_frames` (:477), a capture of `t` is asked and held;
  discarding its name is refused with `t-1 is still being written; discard it once it is saved`; after the hold is released
  and the capture saved, the same discard succeeds (criterion 3).
- `test_a_move_refused_for_a_moment_is_tried_again`: `TaskCollector._move` patched to raise `PermissionError` twice, then
  move: answered `discarded`; `time.sleep` patched to record the waits, which are `WAITS[:2]` (criterion 4).
- `test_a_move_that_keeps_failing_leaves_the_result_counted`: `_move` always raises: answered `failed` with the spec's text,
  `tasks/t/t-2` still there and counted, one `failed` line with `folder` `""` (criterion 4).
- `test_reaching_the_amount_again_after_a_discard_writes_complete_again`: amount 2, captures `t-1`, `t-2` (one `complete`),
  discard `t-2`, capture `t-3`: two `complete` lines in all. Then a new `TaskCollector` over the same folder, a discard of
  `t-3` and a capture `t-4` writes one more; but a new collector over a folder already at 2 whose first request is a capture
  writes none (criterion 5).
- `test_a_slow_move_does_not_hold_the_lock`: `_move` patched to wait on an event; a discard of `t-1` asked on a thread; a
  capture of task `u` asked meanwhile is answered `saved` within 2 seconds; then the event is set (criterion 6), shaped like
  `test_a_slow_report_does_not_hold_the_lock` (:614).
- The existing `test_an_unknown_kind_is_refused` (:120) checks only that `kind` is in the text, so it needs no change.

Done when: these pass with every test in tests/test_collecting.py, tests/test_plugins.py and tests/test_development.py.

## Step 3: `leafpeek recording task-folders`

`leafpeek/tools/info.py`:

- `_add_arguments` (:63): `folders = actions.add_parser("task-folders", help="list the collection tasks' results folders in
  the data folder with their sizes, and those whose task file is gone")`, with `folders.add_argument("--task-files",
  type=Path, default=None, help="the repository's tasks folder (default: the one beside this leafpeek package)")`.
- `_run` (:82): `if args.action == "task-folders": return _task_folders(args.task_files)`, before the `path = ...` line.
- `def _task_folders(task_files: Path | None) -> int`: `task_files = task_files or Path(leafpeek.__file__).resolve().parents[1]
  / "tasks"` (the folder `leafpeek run` uses, leafpeek/tools/run.py:34); `results = data.data_folder() / "tasks"`. Imports
  `task_folders` from `leafpeek.host.collecting` inside the function. When `task_files` is not a folder: the spec's error to
  standard error, return 2. When the list is empty: `No task results in {results}.`, return 0. Otherwise print, exactly:
  - `Task results in {results} (task files from {task_files})`
  - for each folder: `f"  {f.name:<20} {f.counted:>3} counted  {disc:<12} {size:>8}"` plus `"  no task file"` when it has
    none, where `disc` is `f"{f.discarded} discarded"` or `""`, and `size` is `_size(f.size)`.
  - the last line: `Every folder has a task file.`, or for `n` leftovers `f"{n} folder{'' if n == 1 else 's'} {'has' if n == 1
    else 'have'} no task file ({total}). Delete {'it' if n == 1 else 'them'} as docs/recordings.md, \"Collection tasks\", step 3
    says, once {'it is' if n == 1 else 'they are'} not needed."`, `total` being `_size` of the leftovers' sum, or `size unknown`
    when any of theirs is `None`.
  - return 0.
- `def _size(size: int | None) -> str`: `size unknown` for `None`; `f"{size / 1e6:.0f} MB"` below 1e9 bytes;
  `f"{size / 1e9:.1f} GB"` from there.

Tests, in `tests/test_task_folders.py`, through `cli.main(["recording", "task-folders", "--task-files", str(files)])` and
`capsys`, with the data folder the conftest's temporary one:

- `test_the_command_lists_each_folder_with_its_size_and_marks_leftovers`: task file `a.yaml`, result folders `a/` and `old/`
  with files of known sizes: the output is exactly the expected lines (header, two folder lines, the last line naming `1
  folder has no task file`) and the exit code is 0 (criterion 11).
- `test_the_command_changes_nothing`: the `(path, st_mtime_ns, st_size)` of everything under the data folder and the
  task-files folder is the same before and after (criterion 11).
- `test_the_command_without_task_files_exits_two`: a missing `--task-files` gives exit 2, the error on standard error and
  nothing on standard output; `test_the_command_with_no_results_says_so`: `No task results in ...` (criterion 11).
- `test_every_folder_with_a_task_file_says_so`: the last line is `Every folder has a task file.`.
- `test_sizes_are_in_megabytes_below_a_gigabyte`: `_size(None)`, `_size(12_400_000)` `12 MB`, `_size(2_140_000_000)` `2.1 GB`.

Done when: these pass, and `.venv/bin/leafpeek recording --help` lists `task-folders`.

## Step 4: the panel's Discard Last and leftover row

`leafpeek/devtools/development/tasks.py`:

- imports `newest` and `task_folders` from `leafpeek.host.collecting` (:15), and `read_entries` from
  `leafpeek.frames.recording`.
- `def about_result(path: Path) -> str`: from `read_entries(path)`: the frames counted and the last entry's `t`; `(1 picture)`
  or `(0 pictures)` for 0 or 1 frames, else `f"({_clock(t)}, {n} pictures)"` (`_clock`, :117); `(cannot be read)` on any
  exception.
- `Panel.__init__`: `self.last = {t.id: newest(results, t.id) for t in self.tasks}`; `self.confirming: tuple[str, str] | None =
  None` (the result's name and `about_result`), `self.discarding: str | None = None`; `self.leftovers` is the number of
  `task_folders(results, folder, sizes=False)` without a task file when `results` is not `None` and the tasks folder is
  there, else 0 (an `OSError` gives 0).
- `busy` (:169) also when `confirming` or `discarding` is set, so Previous and Next are hidden (:188) and `previous`/`next`
  do nothing.
- `rows` (:173):
  - `leftover = [Row(f"Results with no task file: {n} folder{'' if n == 1 else 's'} in the data folder (leafpeek recording
    task-folders lists them)")]` when `self.leftovers`, else `[]`; placed after `*not_shown` in the full panel, and after the
    first row in the two "No collection tasks" returns (:182, :184).
  - after the `self.recording == task.id` branch and the `self.menu.busy` branch, in this order: when `self.discarding`:
    `Row(f"Discarding {self.discarding}…")`; when `self.confirming`: `Row(f"Discard {name} {about}?", Button("Yes, Discard",
    self.discard), Button("Keep", self.keep))`. Then the existing branches, where the `Start Recording` row and the `Capture`
    row gain `Button("Discard Last", self.ask_discard)` when `self.last.get(task.id)`; the countdown row does not.
- `def ask_discard(self)`: when not busy, not `self.menu.busy` and the task has a newest result: `self.confirming = (name,
  about_result(self.results / task.id / name))`.
- `def keep(self)`: `self.confirming = None`.
- `def discard(self)`: when confirming: `self.discarding, self.confirming = name, None`, then `self.send({"type": "collect",
  "kind": "discard", "task": self.task.id, "name": name, "amount": self.task.amount})`.
- `answered` (:243): for `kind == "discard"`: `self.discarding = None`; the answer is shown as for the others (red for
  `refused` or `failed`); when `task in self.counts`, `self.counts[task]` and `self.last[task]` are read again. Its existing
  recount for `saved`/`failed` (:258-259) also refreshes `self.last[task]`.

Tests, in `tests/test_development.py`:

- `test_discard_last_is_offered_only_when_there_is_a_result_and_nothing_under_way`: no button with no result, with
  `results=None`, during a capture's countdown, during a recording, during a report's countdown and saving, while
  confirming and while discarding; present beside `Capture` and beside `Start Recording` otherwise (criterion 7).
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
- `test_the_panel_counts_result_folders_with_no_task_file`: the spec's criterion 10 cases, including `A/` against `a.yaml`,
  a wrong `b.yaml`, `events.jsonl`, the row under `No collection tasks.`, and no row when there is none or the panel has no
  results folder (criterion 10).
- Existing tests that write result folders for tasks with no task file (`test_progress_counts_only_finished_results_of_that_task`,
  :147, writes `u/`; check the others listed by `grep -n "result(" tests/test_development.py`) and then compare whole rows
  get the leftover row in their expected rows, or their extra folder is made outside the results folder when the folder is
  not what they test. No existing assertion is loosened.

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
    `tasks/<id>/discarded/` and never deletes, and the leftover row.
  - step 2, "Using the results": discarded results are in `tasks/<id>/discarded/`, are never counted, and their numbers are
    not used again; how to move one back by hand (spec decision 6); "the panel counts a result once it has at least one
    picture" gains "unless it is discarded".
  - step 3, "Finishing": after deleting `tasks/<id>/` (discarded results with it), run `.venv/bin/leafpeek recording
    task-folders` (on Windows `.venv\Scripts\leafpeek recording task-folders`) and check that the task is no longer listed; a
    folder listed with `no task file` that is not this agent's own: check git (another branch, or not yet pulled) before
    deleting it.
  - step 5, "Watching for results": the bullet "The lines" gains the discard line's fields (spec decision 7); "On each line"
    gains `discard` (spec decision 7's handling); the sentence on `complete` being written once becomes the spec's.
  - "How it works inside": `collect` gains `kind` `discard` with `task`, `name` and `amount`; `collected`'s `status` gains
    `discarded`.
- `docs/design.md`:
  - 12.5, the Development plugin paragraph: `collect`'s kinds gain `discard` (`task`, `name`, `amount`; the host moves the
    task's newest result into `tasks/<task>/discarded/`, never deletes, and adds a `discard` line), `collected`'s statuses gain
    `discarded`; "(decided 2026-12-13)" with the reason of spec decision 2 in one sentence; and that a minimum length was not
    built (decision 1).
  - the data folder paragraph ("What the Development plugin collects", near :1667): discarded results are in
    `tasks/<task>/discarded/` and are never counted; `leafpeek recording task-folders` lists the task folders with their
    sizes and marks those whose task file is gone.
  - section 13 or wherever `leafpeek recording`'s actions are listed (`grep -n "recording moments\|recording cut"
    docs/design.md`): add `task-folders` beside them, if they are listed.

Done when: `grep -n "discard" docs/recordings.md docs/design.md` and `grep -n "task-folders" docs/recordings.md docs/design.md`
find each place above (criterion 12).

## Step 7: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (clean) (criterion 13).

## Verification beyond the tests

- **The panel on the game** (QA plan scenarios 1 to 4), by the owner at the Mac at the end, with the other QA.
- **Windows** (criterion 14), by the Windows session: run tests/test_collecting.py, tests/test_development.py and
  tests/test_task_folders.py there; then one real discard through `leafpeek run` with `LEAFPEEK_DEVELOPMENT=1`: the folder is
  in `tasks\<id>\discarded\`, and the new line of `tasks\events.jsonl` ends in `\r\n` (for example `python -c "print(open(r'<path>',
  'rb').read().splitlines(True)[-1][-2:])"`). A real lock (the folder open in Explorer's preview, or a picture open in Photos)
  should give the `failed` answer after about 1.5 seconds; a test cannot make a real Windows lock on the Mac, so this is checked
  there by hand if convenient, and otherwise left to the patched test.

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
| 14 | Verification |
