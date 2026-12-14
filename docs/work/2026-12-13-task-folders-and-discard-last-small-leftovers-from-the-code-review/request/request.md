# Task folders and Discard Last: small leftovers from the code review

Written 2026-12-14 from the evidence, with the owner away: the items below were filed by the code review of the task-folders
listing and Discard Last (leafpeek.work/2026-12-10-development-plugin-list-task-result-folders-whose-task-file-is-gone-and-let-a-wrong-result-be-discarded-or-a,
implement round 2). Each was checked against the code on `origin/main` at 7f0ed00 before this request was written; nothing
has touched `leafpeek/host/collecting.py`, `leafpeek/tools/info.py` or `leafpeek/devtools/development/` since 8e3e15f, the
commit that filed them. Assumptions are marked **(assumption)**.

## What and why

Five small gaps in `leafpeek recording task-folders`, in the panel's start, and in the collector's discard. None loses data;
each is a wrong or missing message, a slow start, or a wrong line in `tasks/events.jsonl` in a rare case. They are fixed
together because each is a few lines and they share their files and tests.

1. **The command's header names a branch wrongly.** On a detached HEAD it says `branch HEAD`; in a checkout with no commits
   yet it says `(not a git checkout)` although the folder is a checkout. Checked 2026-12-14 with git 2.54: `git rev-parse
   --abbrev-ref HEAD` prints `HEAD` when detached, and fails in a checkout with no commits, while `--show-toplevel` works
   there (`leafpeek/tools/info.py`, `_task_folders`).
2. **A folder spelled differently from its task is listed with 0 counted.** `task_folders` counts a folder's results by the
   folder's own name, so a hand-made `B/` holding task `b`'s results (named `b-1`, notes `task b`) is listed as `0 counted`
   while the panel, which reads `tasks/b` (the same folder on a disk that ignores case), counts 1. Checked 2026-12-14 on the
   Mac with a generated recording: `task_folders` gave `B 0`, `count(results, "b")` gave 1.
3. **The panel's start reads every result.** The panel only needs to know which folders have no task file, but it calls
   `task_folders(..., sizes=False)`, which still counts every folder's results and so opens every result's `recording.jsonl`.
   Many old results slow the plugin's start **(assumption: noticeable only with hundreds of results; not measured)**.
4. **An unreadable results folder gives a traceback.** When the data folder's `tasks/` itself, or the task files folder,
   cannot be listed (a permissions error), `leafpeek recording task-folders` stops with a Python traceback. Only
   `FileNotFoundError` is handled. Checked 2026-12-14: with `tasks/` set to no permissions, `task_folders` raised
   `PermissionError`. (A single task folder that cannot be read is already handled: it is listed as `0 counted` with
   `size unknown`.)
5. **A false `complete` line after a failed discard.** The collector lowers its remembered count before a discard's move, so
   that a result saved during the move still writes its `complete`. When the move then fails, that `complete` was wrong: the
   count never went below the amount. Reaching it needs a capture or recording of the same task asked for while the panel
   shows `Discarding…`, which the panel's own buttons do not offer, so only a restarted run of the plugin can send it.

The review's sixth leftover (the panel's `capturing` holds one task at a time, and no test checks that Discard Last is hidden
during a capture with no countdown) is **moved** to
leafpeek.work/2026-12-13-development-plugin-stop-waiting-for-an-answer-that-never-comes-a-time-limit-for-capture-start-recording-and,
which reworks the same waiting states in the panel (decided 2026-12-14, to avoid two items changing the same lines of
`Panel`). Nothing on the list was already fixed.

## Product changes

For the developer (the Development plugin and `leafpeek recording task-folders` exist only in a copy of the repository):

- `leafpeek recording task-folders` names the branch correctly on a detached HEAD and in a checkout with no commits, and
  never says `(not a git checkout)` for a checkout.
- It counts a folder's results under the task id the collector would write there, so the count matches the panel's.
- It prints a one-line message and exits with an error code, not a traceback, when a folder it must list cannot be read.
- The panel starts without reading every result in the data folder.
- `tasks/events.jsonl` never gets a `complete` line that a failed discard made false. A capture or recording asked for while
  a discard of the same task is being done is refused with a reason, as other refusals are.

## Out of scope

- The panel's waiting states and their time limits, and the sixth leftover (moved, above).
- Marking a single unreadable task folder in the listing (it already lists as `0 counted`, `size unknown`).
- Anything that deletes or moves results: the command still changes nothing.

## Constraints

- Works the same on the Mac and on Windows (both disks ignore case; Git for Windows prints the same as git on the Mac).
- No change to the plugin protocol's messages or to the fields of `tasks/events.jsonl` lines.
- Tests never write in `~/LeafPeekData`.

## References

- leafpeek.work/2026-12-10-development-plugin-list-task-result-folders-whose-task-file-is-gone-and-let-a-wrong-result-be-discarded-or-a:
  the item whose code review found these; its spec's decision 2 chose lowering the count before the move.
- `leafpeek/tools/info.py` `_task_folders`, `leafpeek/host/collecting.py` `task_folders`, `count`, `ask`, `_discard`, and
  `leafpeek/devtools/development/tasks.py` `Panel.__init__`: the code involved.
- docs/recordings.md, "Collection tasks", step 3 and "Watching for results": what the command and the events file promise.
- Reference material: asked; none provided (the owner is away).

The review's list, as filed 2026-12-13:

- `leafpeek recording task-folders` header: on a detached HEAD it says "branch HEAD"; in a checkout with no commits it says "(not a git checkout)".
- `task_folders` counts a folder's results with the folder's own spelling, so a hand-made `B/` holding task `b`'s results is listed with 0 counted on a disk that ignores case.
- The panel's start runs `task_folders(..., sizes=False)`, which still counts every folder's results (reading each recording.jsonl); it needs only whether each has a task file. Large leftovers slow the plugin's start.
- A results folder that cannot be read gives a traceback from `task-folders` instead of a message (only FileNotFoundError is handled).
- A capture of the same task saved while a discard's move runs, when the move then fails, writes a `complete` line although the count never went below the amount. Needs a capture sent while the panel shows "Discarding…", which only a restarted plugin run can do.
- Panel `capturing` holds one task at a time: capture task A with no countdown, capture B, come back to A while A is still being written, and Discard Last shows on A (the collector still refuses or handles it safely). No test checks that Discard Last is hidden during a capture with no countdown.
