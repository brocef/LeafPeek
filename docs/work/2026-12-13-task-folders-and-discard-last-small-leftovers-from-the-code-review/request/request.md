Leftovers from the code review of the Development plugin's task-folders listing and Discard Last (item 2026-12-10-development-plugin-list-task-result-folders-..., implement round 2). None loses data; each is a wording or display gap, or a rare case.

- `leafpeek recording task-folders` header: on a detached HEAD it says "branch HEAD"; in a checkout with no commits it says "(not a git checkout)".
- `task_folders` counts a folder's results with the folder's own spelling, so a hand-made `B/` holding task `b`'s results is listed with 0 counted on a disk that ignores case.
- The panel's start runs `task_folders(..., sizes=False)`, which still counts every folder's results (reading each recording.jsonl); it needs only whether each has a task file. Large leftovers slow the plugin's start.
- A results folder that cannot be read gives a traceback from `task-folders` instead of a message (only FileNotFoundError is handled).
- A capture of the same task saved while a discard's move runs, when the move then fails, writes a `complete` line although the count never went below the amount. Needs a capture sent while the panel shows "Discarding…", which only a restarted plugin run can do.
- Panel `capturing` holds one task at a time: capture task A with no countdown, capture B, come back to A while A is still being written, and Discard Last shows on A (the collector still refuses or handles it safely). No test checks that Discard Last is hidden during a capture with no countdown.
