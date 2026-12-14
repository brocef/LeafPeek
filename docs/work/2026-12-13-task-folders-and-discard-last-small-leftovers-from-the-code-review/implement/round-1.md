# Implement round 1: task folders and Discard Last, small leftovers

Built 2026-12-14 on branch `build-dev`, from the plan as revised after the spec review (comment of 2026-12-14T17:28:46Z).
Every new test was run red before the code that makes it pass.

## What was done, step by step

1. **Count under the task id; leftover names without counting** (plan step 1). `leafpeek/host/collecting.py`: `_count_in`
   (the body of `count` for an explicit folder), `_task_file_names`, `_folders`, and `without_task_file`; `task_folders`
   counts each folder under its name in lowercase. `leafpeek/devtools/development/tasks.py`: the panel's start counts
   `len(without_task_file(...))` and opens no result. Tests: `test_a_folder_spelled_differently_is_counted_under_its_task`
   and `test_without_task_file_names_the_folders_task_folders_marks` (tests/test_task_folders.py),
   `test_the_panel_s_start_opens_no_result_to_count_leftovers` (tests/test_development.py, with `collecting._counts` made to
   fail the test when called). The case test was confirmed red by putting back the folder's own spelling.
2. **The header and the message** (plan step 2). `leafpeek/tools/info.py`: a new `_checkout` gives the header's bracket:
   `branch <name>` from `git symbolic-ref --short -q HEAD` (also in a checkout with no commits), `detached at <commit>` from
   `git rev-parse --short HEAD`, `branch unknown` if both fail, `not a git checkout` when `--show-toplevel` fails. The
   branches of leftover folders are looked up whenever the folder is in a checkout. `task_folders` raising `OSError` gives
   one line `Cannot read <path>: <reason>` on standard error and exit code 1. Tests: the detached and no-commit headers (a
   real git checkout), an unreadable results folder and an unreadable task files folder (parametrized; `Path.iterdir`
   replaced for one path, no `chmod`), and the command's count for `B/`.
3. **No result of a task is started or saved while it is discarded** (plan step 3, spec decision 5).
   `TaskCollector._discarding_task` is set under the lock in the same block that passes the discard's checks; `ask` refuses a
   capture or recording of that task (`a discard of <task> is being done; try again when it ends`) before `_keep`, so
   nothing is made and `.last` is unchanged, and the refusal writes its `result` line. `_discard` refuses while any result
   of the task is being written, checked before "only the newest". The early lowering of `_counted` and its putting back are
   gone. A result now leaves `_writing` inside `_note`'s locked block, with its line (decision A1). Tests:
   `test_a_capture_of_a_task_being_discarded_is_refused` (replaces `test_a_result_saved_during_a_discard_still_writes_complete`),
   `test_a_discard_is_refused_while_any_result_of_its_task_is_written`, `test_a_result_leaves_writing_in_the_block_that_writes_its_line`
   (a lock that counts how often it is taken shows the removal and the line in one hold; red on the old code, where `tell`
   and `_note` each took the lock), the rename `test_a_failed_move_puts_the_count_back` →
   `test_a_failed_move_leaves_the_count_and_writes_no_complete` (decision A2), and `test_a_slow_move_does_not_hold_the_lock`
   now asks only for task `u`.
4. **Documents** (plan step 4). docs/recordings.md: step 3 says the command says which folder it cannot read and exits 1;
   the lines' paragraph says a capture or recording during its task's discard is refused, and a discard while a result of
   its task is written. docs/design.md 12.5, the Discard Last paragraph: the same, with why.
5. **Checks** (plan step 5): below.

## Autonomous decisions

- **The discard clears `_discarding_task` before it answers**, not only in the `finally` the plan named: on a successful move
  in the same locked block that writes the discard's line, and on a failed move just before the failed answer. With the
  clearing only in `finally`, which runs after the answer, a Capture pressed the moment `discarded` is shown could be
  refused. The `finally` stays, for anything unexpected.
- **The test for A1** checks that the result leaves `_writing` in the same hold of the lock as its line, with a counting lock
  and a set that records each removal. The first version (is it out of `_writing`, and is the lock held, when the line is
  written) passed on the old code too, so it proved nothing and was replaced.
- **`_checkout` returns whether the folder is a checkout** as well as the text, so `git rev-parse --show-toplevel` runs once.
- **The two unreadable-folder tests are one parametrized test** (`test_a_folder_that_cannot_be_read_gives_one_line`).
- **The test helper `result` in tests/test_task_folders.py takes `notes`**, to make a result in `B/` with the notes `task b`.

## What the plan or spec got wrong

- The plan put the clearing of `_discarding_task` only in a `finally` after the answer (above).
- The plan's first test for "a result leaves `_writing` in `_note`'s block" would not have gone red on the old code (above).
- The command's count for `B/` (criterion 2, command half) passed when its test was written, because step 1 had already
  changed `task_folders`; the function's test was the one seen red.

## Records changed

None: `capabilities.yaml` declares nothing (spec, "Capability changes"); no taxonomy change. docs/design.md and
docs/recordings.md as in step 4.

## Rejections answered

None: this is the first round.

## Test results (run just now, 2026-12-14)

Full suite (`PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`, from the worktree): 2909 passed,
46 skipped, in 14 minutes (the machine was shared). `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
`tcw validate`: 0 errors, 0 warnings.

## Waiting for a Windows session

`.venv\Scripts\pytest tests/test_task_folders.py tests/test_collecting.py tests/test_development.py` on Windows (spec
decision 6). Not run here; nothing in this change is specific to one system.
