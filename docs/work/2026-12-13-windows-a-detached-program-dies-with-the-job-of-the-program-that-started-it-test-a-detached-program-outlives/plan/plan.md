# Plan: on Windows, a detached program outlives the program that started it

## Step 1: the tests

- **Change** the flags test in `tests/test_processes.py` (357-380): it records every `subprocess.Popen` attempt, with the
  existing `Refusal(5)` helper for the refused breakaway, and expects
  `CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS`, then `CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS`,
  and never `CREATE_NO_WINDOW`. It fails on main: the deterministic guard.
- **Change** the outlives test (285-310): on Windows, 10 rounds, each with fresh ready and release files and its own opener.
  Each wait is bounded (the ready file, the control's end, and `alive`, whose tasklist can take long, under a time limit).
  The editor must be alive at every check over 1 s after the job ends. Every round's editor is released at the end of the
  round, and also in a `finally`. On POSIX it runs as one round, as today.
- **Add** a test that a detached child's printed line reaches the pipe it was given (criterion 4).
- Done when the flags test fails on main for the reason expected; the stress test should fail on main in most runs.

## Step 2: the fix

- **Change** `leafpeek/platform/win/processes.py`:
  - add `DETACHED_PROCESS = 0x00000008` with a comment on why;
  - add it to both `subprocess.Popen` calls in `_detached`;
  - say in `_detached`'s docstring and the module docstring that a detached program has no console, so it does not die
    with the starter's console host.
- Done when the tests from step 1 pass, the test is run three times in a row, and the whole suite passes on Windows.

## Documentation Sync

- `docs/design.md` section 5: a detached program on Windows also leaves the starter's console.
- No capability changes: what the player can do is unchanged, and an editor outliving LeafPeek was already promised.
- `tcw validate`; `leafpeek check-rules leafpeek/`.

## Verification

- The whole suite on Windows, run twice, with the outlives test passing both times.
- The Mac's whole suite (POSIX is unchanged).
