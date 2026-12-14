# Plan: task folders and Discard Last, small leftovers from the code review

Written 2026-12-14 with the spec. Four steps of code and tests, then the documents, then the checks. `.venv/bin/pytest`
passes after every step. Every file a test writes is in `tmp_path`; the conftest gives each test its own data folder, and no
test reads or writes `~/LeafPeekData`. No new Python file is expected; any that is added begins with
`from __future__ import annotations`. Nothing here is specific to one system, so nothing goes in `leafpeek/platform/`.

**Order with the other item.** This item lands first. leafpeek.work/2026-12-13-development-plugin-stop-waiting-for-an-answer-that-never-comes-a-time-limit-for-capture-start-recording-and
is recorded as blocked by it (`blocked-by`) and starts from `main` after this is merged. In
`leafpeek/devtools/development/tasks.py` this item changes only the import line (:18) and the leftover count in
`Panel.__init__` (:168-173); in `docs/recordings.md` only "Collection tasks" step 3 and "Watching for results". The other
item changes neither. Both items also edit `docs/design.md` 12.5, in different paragraphs: this item the Discard Last
paragraph (step 4), the other item one sentence after the Report menu's paragraph.

No child items.

## Step 1: count under the task id, and leftover names without counting (collecting.py, tasks.py)

`leafpeek/host/collecting.py`:

- `_count_in(folder: Path, task: str) -> int`: the body of `count` (:61-71) for an explicit folder: folders in `folder` that
  fullmatch `re.escape(task) + r"-[0-9]+"` and `_counts(...)`; 0 when `folder` cannot be listed. `count(results, task)`
  returns 0 for `results is None`, else `_count_in(results / task, task)`.
- `_task_file_names(task_files: Path) -> set[str]`: `{p.name.casefold() for p in task_files.iterdir() if p.is_file()}`
  (now inline at :130). Raises `OSError` as before.
- `_folders(results: Path) -> list[Path]`: the folders directly in `results`, sorted by name; `[]` on `FileNotFoundError`,
  other `OSError` raised (now inline at :131-134).
- `task_folders`: uses both helpers; `counted=_count_in(p, p.name.lower())` (spec decision 2). Docstring: raises `OSError`
  when `task_files`, or `results` when it exists, cannot be listed.
- `without_task_file(results: Path, task_files: Path) -> list[str]`: `[p.name for p in _folders(results) if (p.name +
  ".yaml").casefold() not in _task_file_names(task_files)]` (the names read once). Same errors.

`leafpeek/devtools/development/tasks.py`: the import (:18) takes `without_task_file` in place of `task_folders`; :171 becomes
`self.leftovers = len(without_task_file(results, folder))`, in the same `try … except OSError`.

Tests:

- `tests/test_task_folders.py`: `test_a_folder_spelled_differently_is_counted_under_its_task` (a `B/` holding a counted
  `b-1` with notes `task b`, beside `b.yaml`: `counted == 1`; criterion 2, function half);
  `test_without_task_file_names_the_folders_task_folders_marks` (folders `a/`, `B/`, `old/`, `My Stuff/` with `a.yaml` and
  `b.yaml`: `["My Stuff", "old"]`, equal to the `has_task_file=False` names of `task_folders`; criterion 3, first half).
- `tests/test_development.py`: `test_the_panel_s_start_opens_no_result_to_count_leftovers` (two leftover folders each with
  a result, the listed task with none; `monkeypatch.setattr(collecting, "_counts", <a function that calls pytest.fail>)`;
  the panel's rows include `Results with no task file: 2 folders`; criterion 3, second half). The existing
  `test_the_panel_counts_result_folders_with_no_task_file` (:663) still passes.

Done when the new tests and the whole suite pass.

## Step 2: the header and the message (info.py)

`leafpeek/tools/info.py`, `_task_folders` (:127-162):

- Wrap `found = task_folders(results, task_files)` in `try … except OSError as error:` printing to `sys.stderr` exactly
  `Cannot read {error.filename or results}: {error.strerror or type(error).__name__}` and returning 1 (spec decision 4).
- Replace :140-145: `top = _git(task_files, "rev-parse", "--show-toplevel")`; when `top` is not None, `branch = _git(...,
  "symbolic-ref", "--short", "-q", "HEAD")`, and when that is None, `commit = _git(..., "rev-parse", "--short", "HEAD")`.
  The text in brackets is `checkout {Path(top)}, branch {branch}`, `checkout {Path(top)}, detached at {commit}`, or
  `checkout {Path(top)}, branch unknown`; `(not a git checkout)` when `top` is None. `elsewhere` is looked up when
  `top is not None and left`.

Tests in `tests/test_task_folders.py` (the `repository` fixture and `git` helper exist, :87-128; skipped without git):

- `test_the_header_on_a_detached_head_names_the_commit` (`git checkout --detach` in the fixture's checkout; line 2 ends
  `detached at <h>)` with `<h>` matching `[0-9a-f]{7,}`; criterion 1).
- `test_the_header_in_a_checkout_with_no_commits_names_its_branch` (`git init -q -b main` in a new folder with
  `tasks/a.yaml`, never committed; line 2 ends `(checkout <folder>, branch main)`; criterion 1). `Path(top)` is compared
  with `Path(...).resolve()` of the folder, as the existing header test does.
- `test_a_results_folder_that_cannot_be_read_gives_one_line` and `..._task_files_folder_...`: `monkeypatch` `Path.iterdir`
  with a wrapper that raises `PermissionError(13, "Permission denied", str(path))` for that one path and calls the real one
  otherwise; exit code 1, `capsys` standard error is one line starting `Cannot read `, and does not contain `Traceback`
  (criterion 4). No `chmod`, so it runs the same on Windows.
- `test_the_command_counts_a_folder_spelled_differently` (criterion 2, command half): the line for `B` shows `1 counted`.

Existing tests in that file pass unchanged (`test_the_command_without_git_says_not_a_checkout` still sees `(not a git
checkout)`).

## Step 3: a task is not collected for while it is discarded (collecting.py)

`leafpeek/host/collecting.py`, `TaskCollector` (spec decision 5):

- `__init__` (:180-188): `self._discarding_task: str | None = None  # the task whose discard is between its checks and its
  answer`.
- `ask` (:340-350): after `name = self.next_name(task)`, the block `with self._lock: self._writing.add(written)` becomes:
  under `_lock`, if `self._discarding_task == task`, set `refused_now = f"a discard of {task} is being done; try again when
  it ends"`; otherwise add `written` to `_writing`. Outside the lock, when `refused_now`: set `written = None` and `name =
  ""`, and `return tell("refused", refused_now)` before `_keep` is called, so no folder is made and `.last` is not written.
  `tell` writes the refused result line, as for every refusal of a valid request.
- `tell` and `_note` (:303-317, :223-240): `_note` gains a parameter `written: tuple[str, str] | None` and, first thing in
  its locked block, removes it from `_writing`; `tell` no longer takes the lock to remove it, and passes `written` to `_note`
  when the status is `saved`, `failed` or `refused` (a request with `written` set is always valid and not `stop`, so `_note`
  is always called for it). The existing direct calls of `_note` in `tests/test_collecting.py` pass `None`. Spec decision 5,
  first point.
- `_discard` (:412-468): in the checks under `_lock` (:424-438), after the name and `is not there` checks and **before**
  `only the newest` (:428-429): if `(task, asked) in self._writing`, the existing text; elif `any(t == task for t, _ in
  self._writing)`, `a result of {task} is still being written; discard once it is saved`. Remove the old :430-431 branch.
  In the `else` branch, replace the lowering (:435-438) with `self._discarding_task = task`. Remove the putting back on a
  failed move (:453-454). Wrap everything after the checks' block in `try … finally:` that clears `self._discarding_task`
  under `_lock` when it is `task` (so a refusal, a failure and a success all clear it). The success branch (:459-461) still
  sets `_counted[task] = after`.
- Update the comments that cite "spec decision 2" (lowered before the move) to say a task is not collected for while its
  discard runs.

Tests in `tests/test_collecting.py` (fixtures `held_move` :839, `two` :824, `discard` :815, `hold_frames`, `events` :228):

- Replace `test_a_result_saved_during_a_discard_still_writes_complete` (:1033) with
  `test_a_capture_of_a_task_being_discarded_is_refused`: `two`, `discard(wait=False)` held; `ask` a capture of `t` → answer
  `refused` with `a discard of t is being done`; no `t-3` folder; `.last` holds `2`; the last `result` line has `status`
  `refused`; a capture of `u` at the same time is `saved`; after `held_move.set()` and the join, a capture of `t` is
  `saved` (criterion 5).
- `test_a_discard_is_refused_while_any_result_of_its_task_is_written`: `two`, `hold_frames`, ask a capture of `t` (t-3
  being written), discard `t-2` → refused with `a result of t is still being written` (criterion 6).
- `test_a_failed_move_puts_the_count_back` (:1045) already checks criterion 7 (and passes on today's code too), so no new
  test is added for it; it is renamed `test_a_failed_move_leaves_the_count_and_writes_no_complete`, and its docstring says
  the count is never lowered, rather than put back.
- `test_a_result_leaves_writing_in_the_block_that_writes_its_line`: a capture of `t` saved; with `_line` replaced by one that
  records whether `("t", "t-3")` is still in `_writing` when the `result` line is written, it is not, and the lock is held
  (`collector._lock.locked()`) at that moment (decision 5, first point).
- `test_a_slow_move_does_not_hold_the_lock` (:1056): the capture during the held move asks for task `u` only (criterion 8).
- `test_a_result_still_being_written_cannot_be_discarded` (:942) still passes (its text is unchanged).

## Step 4: the documents (Documentation Sync)

The project declares no `work.documentation` (`tcw work docs`), and AGENTS.md and CLAUDE.md have no Documentation Sync
section; the standing rules that fire are "keep docs/design.md up to date when a decision changes" and "keep the taxonomy
and capabilities up to date" (no change to either here; spec, "Capability changes").

- `docs/recordings.md`, "Collection tasks", step 5 "The lines": replace "A result saved while a discard is being done can
  write its result and complete lines before the discard's line, whose `count` is then read after them." with "A capture or
  recording of a task asked for while a discard of that task is being done is refused, and a discard is refused while a
  result of its task is still being written." (criterion 9).
- `docs/recordings.md`, "Collection tasks", step 3: after "It changes nothing.", add "When a folder it must list cannot be
  read, it says which in one line and exits 1." (criterion 9).
- `docs/design.md` 12.5, the Discard Last paragraph: after "as for a report," add that a capture or recording of the task
  is refused while its discard is done, so the count a `complete` line reports is never one a failed move made false.

Done when `grep -n "is being done" docs/recordings.md docs/design.md` and `grep -n "exits 1" docs/recordings.md` find them.

## Step 5: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (0 errors) (criterion 10).

## Verification beyond the tests

- **QA plan scenarios 1 to 5** (the item's QA plan comment), by the owner at the end with the other QA; only scenario 5 needs the game open (the panel is drawn on the game's window),
  and none records or captures.
- **Windows** (spec decision 6), by the Windows session: `.venv\Scripts\pytest tests/test_task_folders.py
  tests/test_collecting.py tests/test_development.py`. Nothing else waits for Windows: no step touches capture, the overlay
  or file locks.

## Traceability

| Criterion | Step |
|---|---|
| 1 header | 2 |
| 2 counted under the task id | 1 (function), 2 (command) |
| 3 leftovers without counting | 1 |
| 4 one-line message | 2 |
| 5, 6, 7, 8 discard and collect exclusive | 3 |
| 9 documents | 4 |
| 10 checks | 5 |
