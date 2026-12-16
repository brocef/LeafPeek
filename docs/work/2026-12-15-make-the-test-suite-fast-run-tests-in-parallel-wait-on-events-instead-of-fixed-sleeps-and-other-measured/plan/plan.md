# Plan: make the test suite fast

Follows the spec's decisions D1 to D12 and acceptance criteria 1 to 10. Each step leaves the whole suite passing, names the
files it changes, says how it is checked, and, where it is meant to save time, which measurement it must beat.

## Ground rules for every step

- **Where:** one Git worktree for the item, as the implement rule in `.tcw/tcw-config.yaml` says. Tests run there with the
  main tree's `.venv/bin/pytest` by its full path.
- **The check after each step:** the full suite passes (`-n 0` until step 4 makes the parallel run the default; after that,
  the parallel pass and the timing pass), `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` passes.
- **Quiet machine for every timing:** a measurement counts only when `pgrep -fl pytest` shows no other run before it, and a
  check every 20 s during it finds none. A disturbed measurement is repeated or reported as disturbed, with the numbers.
- **Measurements go in the implement round**, as a small table per step: before, after, what it had to beat.
- **No fixed sleeps in new code**, in tests or product, from step 1 on; waits are events or messages registered before the
  work starts, with a time limit that fails (spec D4).
- **At most two full-suite runs at once on this Mac**, counting other agents' (the owner's standing rule); a parallel run
  counts as one.

## Step 1. Baseline on a quiet machine

- **Files:** none.
- **Do:** wait until no other pytest runs, then run `.venv/bin/pytest -p no:cacheprovider -q --durations=0 -rs` once in the
  worktree, recording `uptime` before and after and checking for other runs every 20 s.
- **Done when:** the implement round has the total, the 50 slowest tests and the time per file, as the spec has them, and
  says whether the run was quiet (criterion 1). This is the number every later step is compared with.

## Step 2. xdist installed; the guard proven and fixed in workers

- **Files:** `pyproject.toml` (`pytest-xdist` pinned in the `dev` extra; not yet in `addopts`), `tests/conftest.py`,
  `tests/test_conftest.py`.
- **Do, in this order:**
  1. Install the pinned `pytest-xdist` into `.venv` (`.venv/bin/pip install -e '.[mac,dev]'`).
  2. Add inner runs with `-n 2` to `tests/test_conftest.py` for each case in criterion 5: a refusal in a worker fails its
     test; a thread left after a test fails that test; a thread still running after the last test, and a refusal after
     it, make the run exit 1 and print the thread's name or the path. Run them against today's conftest and record which
     fail (the spec expects the two "after the last test" cases to fail: D2).
  3. Check the two assumptions in D2 with a throwaway inner run: what `threading.enumerate()` lists in the controller
     at `pytest_sessionfinish`, and whether a value a worker adds to `config.workeroutput` in its own
     `pytest_sessionfinish` reaches the controller's `pytest_testnodedown`. Record both answers in the implement round.
  4. Change `pytest_sessionfinish` in `tests/conftest.py`: in a worker (`hasattr(config, "workerinput")`), also put what it
     found into `config.workeroutput`; in the controller, add `pytest_testnodedown`, which collects each worker's findings,
     and let the controller's `pytest_sessionfinish` print them and set the exit status to 1, as a single-process run does
     now. If step 3 found execnet threads in the controller's list, pass over those threads only, by the names they carry,
     and add an inner-run case showing a thread of the test's own is still caught.
- **Done when:** the new inner runs pass; every existing case in `tests/test_conftest.py` passes unchanged; the full suite
  passes with `-n 0`.

## Step 3. Timing tests marked and run apart

- **Files:** `pyproject.toml` (the `timing` marker), `tests/conftest.py` (leave `timing` tests out when the run has
  workers; one summary line with the count and the command), the test files in spec D3's table: `tests/test_shop_recording.py`,
  `tests/test_status_bar_recordings.py`, `tests/test_status_bar.py`, `tests/test_minimap.py`, `tests/test_descriptions.py`,
  `tests/test_scrolling.py`, `tests/test_game_tables.py`, `tests/test_plugins.py`, and any other file the search below finds.
- **Do:**
  1. Search `tests/` for every `perf_counter()`, `process_time()` and `monotonic()` difference compared with a number, and
     add any timing test the spec's table missed.
  2. Mark each with `timing`.
  3. Where a test takes one measurement, take the fastest of at least 5 after one unmeasured warm-up, keeping its limit
     (D3). Medians of many frames stay medians.
  4. Add a case to `tests/test_conftest.py`: an inner run with `-n 2` leaves out a `timing` test and prints the line; with
     `-n 0` it runs it.
- **Done when:** `.venv/bin/pytest -m timing -n 0` runs exactly the marked tests and passes; `.venv/bin/pytest -n 2` leaves
  them out and says so; the full suite with `-n 0` still runs and passes them (criterion 6).

## Step 4. Choose the worker count; parallel by default

- **Files:** `pyproject.toml` (`addopts` gains `-n <count>` and `--dist worksteal`); test files for any test that fails
  only in parallel.
- **Do:**
  1. On the quiet Mac, run the suite with `--dist worksteal` and `-n` of 4, 6, 8, 12 and 18, once each, timing each from
     outside.
  2. Fix every test that fails only in parallel at the cause (a shared file, a port, a fixed name), never by marking it to
     run alone. Then run the failing counts again.
  3. Choose the count as D1 says: the smallest within 10% of the fastest, at most the logical processors less 4 (14 on
     this Mac). Put it in `addopts`.
- **Must beat:** step 1's total, by a factor of 4 or more at the chosen count. If it does not, stop and report the numbers
  before going on: the spec's estimate (about 110 s at 8 workers) would then be wrong, and the spec goes back for review.
- **Done when:** the plain `.venv/bin/pytest` runs in parallel and passes; the implement round has the table of counts and
  times, and the choice with its reason.

## Step 5. One OpenBLAS thread per worker

- **Files:** `conftest.py` (root).
- **Do:** when `PYTEST_XDIST_WORKER` is set and `OPENBLAS_NUM_THREADS` is not, set it to 1, before anything imports NumPy
  (D12). First confirm, with a print in a throwaway inner run, that the variable is set by the time the root conftest is
  loaded in a worker.
- **Must beat:** step 4's time at the chosen count (no slower, within 3%), with the controller's process group's peak
  memory lower (`/usr/bin/time -l` on the run).
- **Done when:** `tests/test_cli_openblas.py` passes; the measurement is recorded; if it is slower or saves no memory, the
  change is taken out again and the round says so.

## Step 6. Replace the fixed sleeps, one group at a time

Each sub-step changes the named files only, and is checked by: that file's tests passing 10 times in a row with `-n 0`
(a shell loop); the full parallel pass; and, for every kind B or C wait replaced, breaking the behaviour the test protects
once by hand (for example, making the settings file taken on the first look) and recording that the test then fails.

**Must beat, per sub-step:** the files' summed test time from step 1, less at least half of the fixed waits removed.

### 6a. The one polling helper

- **Files:** new `tests/waiting.py` (`until(condition, seconds, why)`, 20 ms between checks, fails with `why`).
- **Done when:** a test of the helper itself (in `tests/test_waiting.py`) shows it returns as soon as the condition holds and
  fails with its message at the limit, using a condition set from another thread by an Event.

### 6b. Settings files (D5)

- **Files:** `leafpeek/host/settings.py` (a count of completed looks, raised after the read at line 447), `leafpeek/host/host.py`
  (a way for a test to wait until a file's count passes a number: a Condition notified when it rises),
  `tests/test_host_settings.py` (lines 44, 247, 303).
- **Done when:** the two "nothing happens" tests lower `CHECKED` with `monkeypatch`, wait for two more looks, and take under
  a second each; making `check` take a change on its first look makes them fail.

### 6c. The view's keep-alive (D6)

- **Files:** `leafpeek/host/process.py` (`Process` takes a `clock`, default `time.monotonic`), `tests/test_host_process.py`
  (line 305; line 208 as below).
- **Do:** `test_the_view_is_written_again_when_it_has_not_changed` moves its clock past `KEEP_ALIVE` and waits for the second
  view on an Event its collector sets. For line 208 (the sweep of delays), look for an event at each stage of stopping to
  wait on instead of each delay; if none exists, keep the delays as a named exception (D4, kind D) with the reason.
- **Done when:** the keep-alive test takes under 0.5 s; removing the keep-alive write makes it fail.

### 6d. Plugins (kinds A to C in `test_plugins.py`, D7, and the 20 ms loop)

- **Files:** `tests/test_plugins.py`, `tests/plugins/escapes/main.py`, `tests/plugins/orphans/main.py`,
  `tests/plugins/stubborn/main.py`, `tests/plugins/deaf/main.py`, `tests/plugins/forks/main.py`, `leafpeek/host/plugins.py`
  (lines 377-378: wait on the run's end through an Event, not a 20 ms loop).
- **Do:** read what each of the six long teardowns waits for; where the test is not about a plugin that will not end, make
  the stand-in end when asked (its standard input closing); where it is, keep the wait and lower `PATIENCE` with
  `monkeypatch`. Replace the "nothing happens" windows (lines 210, 597, 607, 609, 683, 694, 696, 858) with waits for the
  host's own sign that it has read the plugin's output (a count of lines or messages read), adding that count where none
  exists.
- **Done when:** the file's teardowns of one second or more are gone, or each remaining one is named in the round with why.

### 6e. Browser tools and ports (D8)

- **Files:** `leafpeek/tools/browser_app.py` (the ready line gains the page's address; `--port 0` works), `tests/test_browser_share.py`
  (lines 69-72, 91, 206, 249, 268, 272), `tests/test_browser_check.py` (lines 117-120), and, after reading them,
  `leafpeek/tools/browser_share.py`, `leafpeek/tools/browser_check.py` where a test waits on one of their fixed sleeps.
- **Do:** start the app with `--port 0` and read its address from its first line; wait for the share's count of waiting
  readers instead of 0.5 s; keep `browser_check`'s socket bound without listening during its check.
- **Done when:** `grep -rn "def free_port" tests` finds nothing (criterion 7); `docs/displays.md`'s example line still holds.

### 6f. Programs that keep running until ended (kind F)

- **Files:** `tests/test_processes.py`, `tests/test_system_help.py`.
- **Do:** stand-in programs block on reading standard input to its end, or wait on an Event with no limit where the test ends
  them; a program that must outlive its parent on purpose keeps a bounded wait and becomes a named exception. Kind A loops in
  the file move to events or `tests/waiting.py`.
- **Done when:** no stand-in is left running after the file's tests (checked with `tests/system_help.alive` on the numbers the
  tests already record).

### 6g. The guard's inner runs (kind E)

- **Files:** `tests/test_conftest.py` (lines 188, 206, 221, 258, 278, 284, 314).
- **Do:** threads that must outlive a test or the session wait on an Event set by an inner hook that runs after the check
  (D4, kind E); where the check's time limit is shown, the inner run lowers it, as lines 222 and 278 already do.
- **Done when:** every inner-run case passes and still fails when the guard's check it shows is removed (once, by hand).

### 6h. The rest

- **Files:** `tests/test_logs.py`, `tests/test_win_capture.py`, `tests/test_win_wgc.py`, `tests/test_subscriptions.py`,
  `tests/test_ui_parts_host.py`, `tests/test_development.py`, `tests/test_desktop.py`, `tests/test_settings_window_tools.py`,
  `tests/test_host.py`, `tests/test_cli_openblas.py`, and any product file a wait there depends on.
- **Done when:** `grep -rn "time\.sleep" tests --include=*.py` lists only `tests/waiting.py`, the live tests, and the named
  exceptions from 6c, 6d and 6f.

## Step 7. The check that keeps sleeps out

- **Files:** new `tests/test_no_fixed_sleeps.py`.
- **Do:** as D4 says: a text scan of every `.py` file under `tests/` for `time.sleep(`, `asyncio.sleep(`,
  `from time import sleep`, and `Event().wait(` followed by a number; an exception list with a reason per entry; a case
  that runs the scan on a temporary file holding `time.sleep(1)` and expects a failure.
- **Done when:** criterion 4 holds.

## Step 8. Split the longest tests and order the run

- **Files:** `tests/test_shop_covers.py`, `tests/test_pointer_hand.py`, `tests/test_inventory.py`, `tests/test_descriptions.py`,
  `tests/test_player_shop_capital_i.py`, possibly `tests/test_capture_names.py` and `tests/conftest.py`.
- **Do:**
  1. Split the tests in D9's table by slices of their cases with `pytest.mark.parametrize`, keeping every case; each piece
     about 4 s in one process.
  2. Find what `test_capture_names.py::test_every_capture_the_repository_names_is_there_and_sorted` spends its 19.5 s on;
     change it only if that is repeated work.
  3. Compare the parallel run with and without the slowest files moved to the front of the collection; keep the ordering
     only if it saves 5 s or more.
- **Must beat:** step 7's parallel time, by the difference between the longest test before and after (about 20 s expected).
- **Done when:** criterion 8 holds on a one-process run of the changed files; the counts of cases before and after match
  (`--collect-only` of the sweep's cases, written in the round).

## Step 9. Windows

- **Files:** any test that fails on Windows in parallel, fixed at its cause.
- **Do:** on the Windows PC (the peer session there, or the owner), from the worktree's branch: set up `.venv` with the `dev`
  extra, then run `.venv\Scripts\pytest` and `.venv\Scripts\pytest -m timing -n 0`. Check that each worker's temporary base is
  inside `C:\Temp\leafpeek-tests\run-*` and that `Child.ask_to_stop` (Ctrl+Break to the program's own group) does not reach a
  worker.
- **Done when:** both pass once (criterion 3, Windows half).

## Step 10. Final measurement

- **Files:** none.
- **Do:** on the quiet Mac, run the parallel pass followed by the timing pass 3 times, timing each pair from outside; then the
  parallel pass 5 more times in a row.
- **Must beat:** 120 s, on the median of the 3 (criterion 2); all 5 pass (criterion 3, Mac half).
- **Done when:** both hold and the round has the numbers next to step 1's.

## Documentation Sync

Done as one block after step 10, with the `documentation-sync` skill.

| Entry | Fires? | What changes |
| --- | --- | --- |
| `CONTRIBUTING.md` [Development-Workflow] | Yes | "Running the tests": the parallel command, the timing pass, `-n 0` for one test or a debugger, how to choose another `-n`, the Windows form of each; "Where tests may write": each worker keeps its own temporary folder; a line on the no-fixed-sleeps rule and `tests/waiting.py`. |
| `AGENTS.md` [Agent-Rules] | Yes | The development lines: run both passes after each change; never add a fixed sleep (events, with `tests/waiting.py` as the last resort); at most two full runs at once. |
| `.tcw/tcw-config.yaml` implement rule | Yes (named in the request) | The test command becomes both passes, by the main tree's `.venv` path from a worktree. |
| `docs/design.md` [Design-Decision] | Yes | Section 14.4: the suite runs in parallel, timing tests in a pass of their own, no fixed sleeps in tests; a dated line in the review history if a review changes it. |
| `docs/release-notes/upcoming/<item folder>.md` [User-Visible] | Yes, a little | `leafpeek browser-app` prints its page's address when ready. |
| `docs/displays.md` [Public-Display-API] | Check | Line 157's comment names the default address; update only if the printed line or `--port 0` should be mentioned there. |
| `README.md` [Public-CLI-API] | No | No command or option is added or removed; `--port 0` was already a valid number. |
| `docs/compatibility.md` [Compatibility] | No | Nothing about systems, window sizes or readers changes. |
| Others (`examples/`, `docs/plugins.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, README [Public-API], [Public-Engine-API]) | No | Not touched. |

## Verification the tests cannot do

- **"Quiet machine" is a condition of the measurement, not something a test can check.** Each timing step records the
  checks for other runs and the load average, and says when a number was disturbed.
- **Windows** needs the PC (step 9).
- **That a replaced wait still protects its behaviour** is shown by breaking the behaviour once by hand (step 6); it is
  recorded in the round, not kept as a test.
- **Whether the owner's Mac stays responsive** during a parallel run at the chosen count is for the owner to notice at qa.
