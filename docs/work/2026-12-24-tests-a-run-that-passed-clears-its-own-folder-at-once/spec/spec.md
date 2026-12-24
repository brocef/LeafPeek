# Spec: a run that passed clears its own folder

On Windows `tests/conftest.py` makes a folder `run-*` for each run and clears those of earlier runs after 6 hours. A full run leaves about 580 MB (measured).

## Decision

At the very end (`pytest_unconfigure`, last of all plugins, when the workers have ended) the process that made the folder deletes it, if the run's exit status is "passed" or "no tests collected". The status is read then and not earlier, since a check after the last test can still fail the run.

- **Only the folder that this process made** (`OWN_RUN`). Older runs' folders, and a temporary folder that the person set, are not touched.
- **Kept:** the folder of a run that failed, was stopped or was killed. The 6 hours stay as they are.
- What another program still holds open is left, without an error.
- Elsewhere than on Windows conftest makes no folder, so nothing changes there: pytest keeps its last three.

## Criteria

1. A run that passed leaves no folder, with and without workers, read-only files included.
2. A run with a failed test, or one that fails after its last test, keeps its folder.
3. Another run's folder beside it stays.

All three: `test_a_run_that_passed_clears_its_own_folder_and_no_other`, with real inner runs.
