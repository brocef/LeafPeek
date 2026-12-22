# Implement round 1

Branch `view-313`, worktree `.claude/worktrees/view-313`. There is no earlier round and no rejection to answer.

## What was done

1. **The views and pages.** `Host.page` asks with `Path.stat`. When it cannot find out, it tells the operator and raises the `OSError`, on every Python.
   - The view then says `own_page: false`, `/plugins/<name>` answers 404, and `G` gives its problem.
   - `Host.page_unread` and `Host.page_read` hold the one memory of what was told. `Process` no longer has its own.
2. **The start.** `plugins.find` reads `plugin.yaml` without asking first. A missing one is passed over; any other error is the log line it already wrote. `Host._allow_development` asks with `os.path.exists`.

## The new tests

- `tests/unopenable.py` makes the questions raise as Python 3.13 does. One test uses a real folder without permissions instead; it is skipped on Windows and for the root user.
- Seven of the eight new tests failed on the old code: six with the `PermissionError` or its closed connection, and the one with the real folder because Python 3.14 said nothing in the log.
- The eighth (views between two `G`s do not repeat the warning) passed on the old code. It was seen failing, with 3 warnings for 1, when a view that finds the page cleared the memory.

## Checks

- `test_host.py`, `test_plugins.py`, `test_web_page.py`, `test_host_process_server.py`, `test_host_process.py` and `test_hide.py`, with `-n 2` on Python 3.14.10: 856 passed. Timing tests are left out of a run with workers and were not run.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- **Not run on Python 3.13:** the 3.13.18 on this Mac has none of LeafPeek's packages. Only the bare question was asked with it: `exists`, `is_file`, `is_dir` and `stat` all raise for such a folder.
- Not run: the full suite (left to the orchestrator).

## What the spec or plan got wrong

- Nothing in the design. In `find`, the check for a folder named `core` had to move after the reading, or an empty folder of that name would have been called a plugin.
- A `core` folder whose `plugin.yaml` is wrong is now told as one that cannot be used, not as one with a taken name.

## Records

- No capability or taxonomy term. `docs/displays.md` and a release note. `docs/plugins.md` already says what the start now does.

## Left out

- The folder that holds the plugins: when a folder above it cannot be opened, 3.13 still raises at the start, and 3.14 passes it over in silence (the spec's Non-goals).
