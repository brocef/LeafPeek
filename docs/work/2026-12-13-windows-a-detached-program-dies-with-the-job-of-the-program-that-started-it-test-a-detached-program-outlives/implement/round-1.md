# Implement round 1

## What was done

1. **Tests first.**
   - The flags test (`test_on_windows_a_detached_start_refused_by_an_outer_job_is_tried_once_more_inside_it`) now expects
     `DETACHED_PROCESS` in both starts, and `CREATE_NO_WINDOW` in neither. It records every attempt with the existing
     `Refusal(5)` helper. This is the deterministic guard.
   - The outlives test runs its scenario in `_outlives_round`: 10 rounds on Windows and 1 on POSIX, each in a folder of its
     own with fresh files. In each round the editor must stay alive at every check over 1 s after the job ends.
   - Both tests failed before the fix: the flags test with no `DETACHED_PROCESS`, the outlives test at `alive(editor)`.
2. **The fix** (`leafpeek/platform/win/processes.py`):
   - `DETACHED_PROCESS = 0x00000008`, added to both of `_detached`'s starts.
   - The docstring now says why, and that the console host ending with the job is the suspected way.
3. **Records.** `docs/design.md` section 5: a detached program on Windows also starts without a console.

## Test results (run just now, worktree C:\Temp\lp-detached, commit 95ce224)

- `tests/test_processes.py` and `tests/test_desktop.py`, three runs in a row: 40 passed, 2 skipped each time. The outlives
  test ran 10 rounds in each run.
- Whole suite on Windows: 2390 passed, 249 skipped, 0 failed. The outlives test, which failed most runs before, passed.

## What the plan or spec got wrong

- Plan step 1 asked for a new test that a detached child's output reaches its pipe. One already exists,
  `test_on_windows_a_command_as_one_string_is_given_to_the_program_as_written` (detached, stdout as a pipe, its line read
  back), so criterion 4 is met by it and no test was added.
- The bounded wait on `alive` (tasklist's own 30 s timeout) is unchanged: every call in the 1 s check is quick on this PC,
  and the round's other waits were already bounded.

## Records changed

`docs/design.md` (section 5). No capability changes: an editor outliving LeafPeek was already promised.

## Autonomous decisions

- The plan was reviewed by Codex for the Mac session (rejected, then accepted at b89de68 after the wording and test
  changes). The flag change itself was agreed by both sessions.
- No new pipe test, as above.
