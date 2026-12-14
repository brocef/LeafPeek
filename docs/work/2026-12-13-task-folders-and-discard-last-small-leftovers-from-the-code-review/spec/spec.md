# Spec: task folders and Discard Last, small leftovers from the code review

Written 2026-12-14 with the owner away; decisions were made here and are marked as such. Line numbers are of `origin/main`
at 7f0ed00.

This item lands **before** leafpeek.work/2026-12-13-development-plugin-stop-waiting-for-an-answer-that-never-comes-a-time-limit-for-capture-start-recording-and
(the time-limit item). The only file both change is `leafpeek/devtools/development/tasks.py`: this item changes the one
statement in `Panel.__init__` that counts the leftover folders (:168-173) and the import line (:18); the time-limit item
changes the waiting states (`capturing`, `recording`, `discarding`, `tick`, `answered`) and does not touch those lines. Both
add tests to `tests/test_development.py` in separate places. Both also edit `docs/design.md` 12.5, in different paragraphs:
this item the Discard Last paragraph, the time-limit item one sentence after the Report menu's paragraph. The time-limit item starts its implementation from `main` after
this one is merged.

## Capability changes

None. Each fix makes the existing capability `leafpeek.capabilities/tools/development-tasks` true in a case where it was not
(the command's header, its counts, the events file's `complete` line); its description already promises what this delivers
and needs no new words. No taxonomy term changes. `capabilities.yaml` declares nothing.

## Problem

Checked against the code on 2026-12-14; nothing since 8e3e15f touched these files, and every leftover is still there.

1. **Header.** `leafpeek/tools/info.py:140-143` takes the branch from `git rev-parse --abbrev-ref HEAD`. Run 2026-12-14 with
   git 2.54: on a detached HEAD it prints `HEAD`, so the header reads `branch HEAD`; in a checkout with no commits it fails
   (exit 128, "ambiguous argument 'HEAD'"), so `known` (:141) is false and the header reads `(not a git checkout)` although
   `--show-toplevel` succeeded. `git symbolic-ref --short -q HEAD` prints the branch in a checkout with no commits (`main`)
   and fails (exit 1) on a detached HEAD.
2. **Counts by the folder's spelling.** `task_folders` (`leafpeek/host/collecting.py:135`) calls `count(results, p.name)`,
   which looks in `results / p.name` for folders named `<p.name>-<n>` whose notes are `task <p.name>` (:61-71, :51-58). The
   collector writes task `b`'s results as `b-1` with notes `task b` in `results / "b"` (:340-350), which on a disk that
   ignores case may be an existing folder spelled `B`. Run 2026-12-14 on the Mac: a folder `B/` holding a generated
   recording `b-1` with notes `task b`, beside `b.yaml`, gave `TaskFolder(name="B", counted=0, has_task_file=True)` while
   `count(results, "b")` gave 1.
3. **The panel's start counts everything.** `Panel.__init__` (`leafpeek/devtools/development/tasks.py:168-173`) needs only
   the number of folders with no task file, but calls `task_folders(results, folder, sizes=False)`, which still runs `count`
   for every folder (:135), opening the `recording.jsonl` of every result in the data folder (`_counts`, :51-58).
4. **Traceback.** `task_folders` lists the task files folder with no handling (:130) and catches only `FileNotFoundError`
   when listing `results` (:131-134); `_task_folders` in info.py (:136) catches nothing. Run 2026-12-14: with the results
   folder's permissions removed, `task_folders` raised `PermissionError`, which reaches the user as a traceback. A task
   folder inside it that cannot be read is already handled (`count` and `_folders_in` catch `OSError`; `_free` gives None):
   listed with `0 counted` and `size unknown`.
5. **False `complete`.** `_discard` lowers `_counted[task]` before the move (:436-438) so that a result saved during the
   move still writes `complete` (`_note`, :236). If the move then fails, `_counted` is put back (:454), but a result saved
   during the move has already written a `complete` (`_note` saw `_counted` below the amount) although the count never went
   below the amount. The collector does not stop a capture or recording of the task while its discard runs: `ask` checks
   nothing about discards (:337-350), and `_discard` refuses only when the very result asked for is still being written
   (:430). The panel hides Capture and Start Recording while it shows `Discarding…` (tasks.py:229-232), so only a run of the
   plugin started after the discard was asked for can send one.

## Goals

- The header names the branch, or says the HEAD is detached, for every git checkout, and says `(not a git checkout)` only
  when `--show-toplevel` fails.
- A folder's `counted` in `task-folders` equals what the panel counts for the task whose results the collector writes there.
- The panel's start opens no result's `recording.jsonl` to count leftovers.
- `leafpeek recording task-folders` never shows a traceback for a folder it cannot list.
- No `complete` line is written unless the task's count really went from below its amount to the amount or more.

## Non-goals

- The panel's waiting states and the sixth leftover (`capturing` holding one task): in the time-limit item.
- A mark for a single unreadable task folder in the listing.
- Any change to the plugin protocol or the fields of `tasks/events.jsonl` lines.

## Design

### Decision 1: the header (info.py)

`top = _git(task_files, "rev-parse", "--show-toplevel")`. When `top` is None the header is `(not a git checkout)`, as now.
Otherwise `branch = _git(task_files, "symbolic-ref", "--short", "-q", "HEAD")`; when that is None (a detached HEAD),
`commit = _git(task_files, "rev-parse", "--short", "HEAD")`. The header is then one of:

- `(checkout <top>, branch <branch>)`, also in a checkout with no commits;
- `(checkout <top>, detached at <commit>)`;
- `(checkout <top>, branch unknown)` when both fail (not expected; kept so that no case prints a traceback or `None`).

The branches of leftover folders (`_branches_with`) are looked up whenever `top` is known (now: only when the branch was
known too, :145). `--show-toplevel`, `symbolic-ref` and `rev-parse --short` behave the same in Git for Windows.

### Decision 2: count under the task id the collector would use (collecting.py)

A new `_count_in(folder: Path, task: str) -> int` holds `count`'s body for an explicit folder; `count(results, task)`
becomes `_count_in(results / task, task)` (and still 0 when `results` is None). `task_folders` counts each folder `p` with
`_count_in(p, p.name.lower())`: task ids are lowercase (`TASK`, :30), so the only task whose results the collector can
write into a folder spelled `B` is `b`. For a folder whose name is already lowercase nothing changes. A folder that is not
a task id at all (`My Stuff`) is counted as now, under its lowered name, and is still marked `not made by LeafPeek`.

### Decision 3: the panel asks only for names (collecting.py, tasks.py)

A new `without_task_file(results: Path, task_files: Path) -> list[str]` in collecting.py: the names of the folders directly in
`results` with no task file, in name order, matched as `task_folders` matches (the same helper, `_task_file_names`, now
used by both: the casefolded names of the files directly in `task_files`). It lists folders and opens no file in them.
`task_folders` sets `has_task_file` through the same helper. `Panel.__init__` counts `len(without_task_file(results,
folder))`, inside the same `try … except OSError` as now; the `sizes` parameter of `task_folders` stays (the command uses
its default).

### Decision 4: a message, not a traceback (collecting.py, info.py)

`task_folders` and `without_task_file` keep raising `OSError` when `task_files` or `results` cannot be listed (still `[]`
for a `results` that does not exist); their docstrings say so. `_task_folders` in info.py catches `OSError` around
`task_folders` and prints to standard error one line,
`Cannot read <path>: <reason>` (`<path>` the error's `filename`, else the results folder; `<reason>` its `strerror`, else
its type's name), and returns 1. Exit codes then are 0 (listed), 1 (could not read), 2 (no task files folder, as now).
The panel already catches `OSError` there and shows no leftover row.

### Decision 5: no result of a task is started or saved while it is being discarded (collecting.py)

Decided 2026-12-14, replacing the earlier item's spec decision 2 ("lowered before the move"). The race exists only because a
result of the task can be saved while its discard's move runs. Instead of guessing the move's outcome, the collector makes
the two exclusive, per task:

- A capture or recording leaves `_writing` inside `_note`'s locked block, the same block that counts its task's results
  and writes its result line (now `tell` removes it under the lock, :311-313, and `_note` takes the lock again, :227-233;
  decided 2026-12-14 after the spec review). So a discard cannot pass its checks between a result leaving `_writing` and
  that result's line being written, and "no result of the task can be saved during the move" holds for the line too.
- The collector keeps `_discarding_task: str | None`, the task whose discard is between its checks and its answer. It is set
  under `_lock` in `_discard`, in the same block that passes the checks, and cleared under `_lock` when `_discard` ends
  (in a `finally`, so a failure clears it too).
- `ask`, for `capture` and `record`, checks under `_lock`, in the same block that adds the result to `_writing`, that the
  task is not `_discarding_task`; if it is, the request is refused with `a discard of <task> is being done; try again when
  it ends`, nothing is made, and `.last` is not written (the check comes before `_keep`). As every refusal of a valid
  request, it writes a `result` line with `status` `refused`.
- `_discard` refuses when **any** result of the task is in `_writing`, not only the one asked for: the text stays
  `<name> is still being written; discard it once it is saved` when it is the one asked for, and is otherwise `a result of
  <task> is still being written; discard once it is saved`. This check moves before the "only the newest" check (:428-429),
  since a result being written usually has its folder already and would otherwise be reported as the newest instead.
- The early lowering of `_counted` (:436-438) and its putting back on failure (:454) are removed: no result of the task
  can be saved during the move, so `_counted` is set once, to the count after a successful move (:459-461, as now), and is
  unchanged when the move fails.

A capture or recording of **another** task during a discard is not affected. docs/recordings.md's sentence "A result saved
while a discard is being done can write its result and complete lines before the discard's line, whose `count` is then read
after them." is replaced by one saying such a request is refused.

Why not keep the early lowering and only take back a wrong `complete`: the events file is only ever appended to, and an
agent may already have acted on the line.

### Decision 6: Windows

Nothing here is specific to one system. The unreadable-folder tests raise `PermissionError` by replacing `Path.iterdir` for
one path, since `chmod` does not remove read access on Windows. The header tests use a real git checkout (skipped without
git), as the existing ones do; Git for Windows prints the same. The case test uses `B/` beside `b.yaml`, as the existing
test does, since both disks ignore case. **Checks that wait for a Windows session**: the three test files
(`tests/test_task_folders.py`, `tests/test_collecting.py`, `tests/test_development.py`) run there with
`.venv\Scripts\pytest`; nothing else.

### Sweep

Repository-wide: `--abbrev-ref` is used only in info.py:140. `count(results, <folder name>)` with a folder's own spelling
is only in `task_folders` (:135); every other caller passes a task id (collecting.py:228-480, tasks.py:165, :269). Folder
listings that catch only `FileNotFoundError`: collecting.py:133 alone (:586 catches it around removing a failed report's
folder, which is not a listing). Every other place that saves a result for a task goes through `ask`, so decision 5 covers both
captures and recordings.

## Acceptance criteria

1. In a git checkout on a detached HEAD, `leafpeek recording task-folders --task-files <it>/tasks` prints line 2 as
   `Task files from <path> (checkout <top>, detached at <7+ hex digits>)`; in a checkout with no commits on `main`, line 2
   ends `(checkout <top>, branch main)`; on a branch as now; outside a checkout, or with no git program,
   `(not a git checkout)` as now (the existing test).
2. With `b.yaml` in the task files and a folder `B/` holding a counted result `b-1` (notes `task b`), `task_folders` gives
   `counted == 1` for `B`, and the command's line for `B` shows `1 counted`.
3. `without_task_file` gives the names of exactly the folders `task_folders` marks `has_task_file=False`, in the same order,
   for a folder mixing both kinds and a case difference; and with `collecting._counts` replaced by one that fails the test
   when called, a `Panel` built over a results folder whose two leftover folders each hold a result (and whose listed tasks
   have none, so the panel's own per-task counts call nothing) succeeds and shows `Results with no task file: 2 folders`.
4. With listing the results folder made to raise `PermissionError`, the command exits 1 and prints exactly one line to
   standard error starting `Cannot read `, and no traceback; the same for the task files folder.
5. While a discard of task `t` is held in its move, a `capture` of `t` is answered `refused` with text containing
   `a discard of t is being done`, writes one `result` line with `status` `refused`, creates no folder and leaves `.last`
   unchanged; a capture of task `u` at the same time is saved.
6. While a capture of task `t` is being written (asked for, not yet answered), a discard of an older result of `t` is
   refused with `a result of t is still being written`.
7. A discard whose move fails writes no `complete` line, and the events file holds exactly one `complete` for the task
   (the one written when it first reached its amount); `_counted[t]` is unchanged by the failed discard. The existing test
   `test_a_failed_move_puts_the_count_back` already checks this and passes on the old code too, so it is renamed to say the
   new behaviour (`test_a_failed_move_leaves_the_count_and_writes_no_complete`) rather than duplicated; and a result leaves
   `_writing` in the same locked block that writes its line (decision 5).
8. The test `test_a_result_saved_during_a_discard_still_writes_complete` is replaced by criterion 5's test;
   `test_a_slow_move_does_not_hold_the_lock` captures only task `u` during the held move and still shows that the request
   returns while the move is held.
9. docs/recordings.md no longer says a result can be saved while a discard is being done; it says such a request is
   refused. Step 3 of "Collection tasks" says the command prints a message and exits 1 when a folder cannot be read.
10. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass; every new Python file (none
    expected) begins with `from __future__ import annotations`.

## Risks

- **A capture refused during a discard** surprises a developer who restarted the plugin mid-discard: rare (decision 5),
  and the refusal says why and to try again; a discard lasts well under 2 seconds.
- **Lowercasing a folder's name** for counting gives a hand-made folder like `MyStuff` a count of results named
  `mystuff-<n>`; such a folder is marked `not made by LeafPeek` and none is expected.
- **The panel's start still lists two folders** (the results folder and the task files): unchanged cost, and small.
