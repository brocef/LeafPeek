# Implement, round 1

Branch `host-no-threads`, worktree `.claude/worktrees/host-no-threads`. Not merged. Not yet run: the full suite, and anything on the Windows PC. Both are the orchestrator's, before the merge.

## What was done

0. **The documents first** (5168762a): the spec and the plan corrected after their review, which is in `spec/review-round-1.md`.
1. **The plugin library** (56b06db6): `run()` can hand the plugin over, `finish()` is its end by itself, and repeated errors are counted for each plugin.
2. **Damaged files** (2e0584b0): moved aside also where there is no `os.link`.
3. **The engine** (8bef9069): `PushInput.poll()` and `Engine._take()` handle one waiting picture without a wait. The engine's own loop uses the same code.
4. **The bridge** (9f28454c): `Plugins` can be given another kind of run. A plugin turned off just before LeafPeek ends is still ended, which the prototype had lost.
5. **`SamePython`** (88dc9343, b1dd34b4): a plugin in the host's own Python: loading and ending, then messages, drawings, prints and logging.
6. **One set of tests for both ways** (8e42aed1): 28 tests are marked as needing a program, each with its reason, and a test holds that list.
7. **`DrivenHost`** (6365979e): `start`, `step`, `stop`.
8. **The same drawings** (f34b63ca): 50 made-up steps, compared after each.
9. **Guides, design decision, records and release note** (fa4a322b).

## Tests

- **Seen failing first,** or, where a new test passed at once, the code was broken to see the test fail. One break did not fail but hung: a log that cannot be written while a plugin's output is the standard
  error. Its test runs in a program of its own with a limit of 20 seconds.
- **The files of this change:** all of `test_plugins.py`, `test_host*.py`, `test_settings.py` and `test_logs.py`, with ten others: 1,079 passed, 2 skipped. Their timing tests, in one process: 20 passed.
- **Existing tests:** in all of them two lines changed, both in the fixture `start` of `tests/test_plugins.py`. The rest is added.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors. Nothing changed under `leafpeek/platform/` or in the dependencies; `pyproject.toml` got the mark's line.

## By hand (criterion 9)

- **Pyodide 314.0.8 under Node** (Python 3.14.2, NumPy 2.4.6, OpenCV 4.11.0, `TZ=America/New_York`): the walk of criterion 1 passed in 0.3 s. `Thread.start`, `Thread.join`, `Condition.wait` and `time.sleep`
  were made to raise and be counted: 0 calls. `os.link` does not exist there.
  - All four damaged files were kept beside new ones: the list of seen items, the core's settings, the Tracker's session and the Analyzer's database.
  - The log's times are New York's (`-0500`), and a summer date gives `-0400`.
- **The owner's kept pictures:** all 86 recordings, 7,028 pictures, 7,257 steps, a shop open in 1,393 of them. Drawings or problems that differ: 0. Recordings whose files differ at the end: 0. Steps that left a
  `-journal` or `-wal` file: 0. The data folder was only read.

## What the plan or the spec got wrong

- **`time.sleep` cannot be replaced from outside** in the settings files, which keep it under a name of their own. The test means of criterion 1 therefore listens to what Python itself reports (an audit hook). The
  plan now says so.
- **Two more test files** than planned, `tests/driven_walk.py` and `tests/both_ways.py`, so that the checks by hand run the same code as the tests. In the plan now.
- **Logging goes a little further than the spec:** what a plugin adds to Python's root logger is taken off after every call, not only at its end. Otherwise it would take the lines of LeafPeek and the other plugins between two calls.
- **A plugin's file that never calls `run()`** counts as stopped with exit code 0, and says why in the log.

## Good to know for the review

- A notice about a picture that could not be read stays until pictures were lost and came back, as it does today with `Host`.
- The comparison of criterion 2 does not notice lost prints, since the three plugins print nothing. `tests/test_same_python.py` holds those.
- A wait inside C code cannot be noticed by any of the tests. Two queues are read on this path. `PushInput._one` uses `get_nowait()`. `Host._handle_messages` calls `get()` only after `empty()` said no, and
  nothing else takes from that queue, so it does not wait.

## Records

New `apps/drive-host` (Partial: no page uses it yet). `host/isolation` has a new gap: a plugin in the host's own Python that never returns stops the host too. No taxonomy term changed.
