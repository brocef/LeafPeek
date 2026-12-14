# Plan: on Windows, a detached program outlives the program that started it

## Step 1: the tests (they fail now)

- **Change** `tests/test_processes.py`: the outlives test repeats its scenario 10 times (one opener and one editor per
  round, released at the end of each), asserting the control ended and the editor lives in every round. Windows only,
  like the test it replaces; on POSIX it stays as it is.
- **Add** a Windows-only test that monkeypatches `subprocess.Popen` in `leafpeek.platform.win.processes` to record
  `creationflags`. It starts a detached program and checks that `DETACHED_PROCESS` is among the flags. It then makes the
  first call raise `OSError(winerror=5)` and checks the fallback's flags too.
- **Add** a test that a detached child's printed line reaches the pipe it was given (criterion 3).
- Done when the new tests fail on main (the repeated test fails in at least one round in a run) for the reason expected.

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
