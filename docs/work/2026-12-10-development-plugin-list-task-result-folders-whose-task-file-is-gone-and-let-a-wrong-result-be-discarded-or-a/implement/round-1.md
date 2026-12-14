# Implement round 1

Answers no rejection: this is the first round. It follows the plan as revised after spec review round 1 (comment
2026-12-14T00:01:03Z), whose points are all in the spec and plan that this round carried out.

## What was done, step by step, with the failing tests first

1. **`newest`, `task_folders`, `next_name`** (leafpeek/host/collecting.py; commit 13ecb58). `count`'s test of one folder is
   factored out as `_counts`; `_numbered` lists `<task>-<n>`; `newest` gives the highest-numbered result folder; `TaskFolder` and
   `task_folders` list the folders in the data folder's `tasks/` with counted and discarded results, the space deleting each
   would free (files with one link only, as `cutting.listing`), `has_task_file` compared without regard to case, and
   `made_by_leafpeek`; `next_name` also looks in `discarded/`. Before the code: tests/test_task_folders.py failed to import
   (`ImportError: newest`), and `test_a_discarded_result_s_number_is_not_given_again_without_last` failed in both cases
   (`.last` missing, `.last` holding `x`). After: 180 passed (test_task_folders, test_collecting, test_development).
2. **The collector's `discard`** (collecting.py; commit 6d3f7f8). `KINDS` gains `discard`; `_writing` holds the results being
   written; `_start_discard` (on the reading thread: one at a time) starts `_discard` on its own thread, which checks the name,
   that it is there, the newest, not being written and not already in `discarded/`; lowers `_counted[task]` under the lock
   before the move; moves with `_move` (retried on `PermissionError` after each of `WAITS`); on failure puts `_counted` back to
   the count and answers with `_why`'s text for the case (no paths); on success writes the line under the lock, then answers.
   `join` waits for a discard too. Before the code: 21 of the new tests failed and 5 errored (discard was an unknown kind;
   `_discarding` did not exist). After: 115 passed, 1 skipped (the Windows-only lock test). Then, broken on purpose: without
   lowering `_counted` before the move, `test_a_result_saved_during_a_discard_still_writes_complete` fails; without putting it
   back after a failed move, `test_a_failed_move_puts_the_count_back` fails. Restored: 358 passed, 1 skipped (test_collecting,
   test_plugins, test_host, test_development, test_task_folders).
3. **`leafpeek recording task-folders`** (leafpeek/tools/info.py; commit 182235c). `GIT`, `_git`, `_branches_with`, `_size`,
   `_task_folders`; the command's help names `task-folders`. Before the code: 8 of the new command tests failed. First run
   after it: 2 failed, which showed two mistakes in the plan (below). After: 12 passed. A read-only run from this checkout
   against the real data folder printed `No task results in /Users/brian/LeafPeekData/tasks.` and exited 0.
4. **The panel** (leafpeek/devtools/development/tasks.py; commit c5d541f). `about_result`; `Panel.last`, `leftovers` (worked
   out once, at the plugin's start), `capturing`, `confirming`, `discarding`; `busy` includes confirming and discarding;
   `Discard Last` beside Capture or Start Recording; the confirmation row; `Discarding <name>…`; the leftover row; a discard's
   answer recounts the count and the newest result. Before the code: 7 failed (six new tests and the extended
   button-uniqueness test). `test_a_late_discard_answer_changes_no_state` passed already, since a discard answer only showed
   its text before; it stays as a guard. After the code exactly the two existing tests the plan named failed on their button
   lists and were given `Discard Last`; no other existing test changed. After: 96 passed (test_development, test_tasks).
5. **The capability** (docs/capabilities/tools/development-tasks/description.md; commit 00a6ead): the spec's two sentences.
6. **Documents** (commit e35306c): docs/recordings.md, "Collection tasks" (Discard Last and the leftover row; discarded results,
   bringing one back, Discard's limit for `amount: 1` tasks; step 3 runs `task-folders` with this checkout's `tasks/`; the
   discard line; `discard` under "On each line"; catching up; `complete` written again after a discard; "How it works
   inside"), and docs/design.md 12.5 (the decision and its reasons, the events file sentence) and the data folder paragraph.
7. **Checks**, run just now (below).

## Test results, run just now

- `PYTHONPATH=$PWD /Users/brian/Projects/LeafPeek/.venv/bin/python -m pytest -q -p no:cacheprovider tests`:
  **2561 passed, 46 skipped in 402.49s** (run on the code of step 4 with the documents of step 6; steps 5 and 6 change no code).
- `PYTHONPATH=$PWD /Users/brian/Projects/LeafPeek/.venv/bin/leafpeek check-rules leafpeek/`: `No forbidden names found.`, exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **`git ls-tree <branch> -- tasks/` run with `-C <tasks folder>`** takes the path relative to that folder and finds nothing.
  The code uses `-- ./`, which is the same folder on each branch. Plan step 3 named the wrong path.
- **`%(refname:short)`** turns `refs/remotes/origin/HEAD` into `origin`, which the plan's "skip names ending in `/HEAD`" would
  miss, listing `origin` as a branch. The code reads the full refname, skips those ending in `/HEAD`, and shortens the rest.
- **The help test**: the plan said to find `task-folders` in `leafpeek --help`; argparse wraps the help, so the test joins the
  output's words and looks for `describe, task-folders)`.
- **`next_name`** in the plan used only folders; the old code counted any name `<task>-<n>`, folder or file. The code keeps
  that for `next_name` (a file of that name would block the folder anyway) and uses folders only for `newest`.
- **Spec decision 2's checks** say the name check runs before the "already running" refusal; in the code the "already running"
  refusal is on the reading thread (check 2) and the name check on the discard's thread (check 3), as the spec's numbering
  says; nothing differs, noted only because the plan's step 2 text lists them in one place.
- **`test_a_late_discard_answer_changes_no_state`** could not fail before the change (see step 4); kept as a guard.

## Records changed

- Capability `leafpeek.capabilities/tools/development-tasks` (description), as `capabilities.yaml` declares. No taxonomy change.

## For the Windows session (criterion 14)

On the Windows PC, in a checkout of the branch `orphan-results`:

1. `.venv\Scripts\python -m pytest -q -p no:cacheprovider tests\test_collecting.py tests\test_development.py tests\test_task_folders.py`.
   `test_a_held_file_stops_the_move_on_windows` runs only there: it holds `recording.jsonl` of a result open with `open()`,
   expects `failed` with "something has a file in it open" and the result still counted, then, closed, `discarded`.
2. With the game running on Windows: `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run`, take one result for a task
   (a temporary task file is fine), press Discard Last and Yes, Discard: the result is in
   `%USERPROFILE%\LeafPeekData\tasks\<id>\discarded\`, and the last line of `tasks\events.jsonl` is a `discard` line ending in
   `\r\n` (`python -c "print(open(r'<path>', 'rb').read().splitlines(True)[-1][-2:])"` prints `b'\r\n'`).
3. `.venv\Scripts\leafpeek recording task-folders --task-files <checkout>\tasks` lists that task's folder with `1 discarded`.
