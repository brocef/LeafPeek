# Plan: make the test suite fast

Follows the spec's decisions D1 to D13 and acceptance criteria 1 to 12. Each step leaves the whole suite passing, names the
files it changes, says how it is checked, and, where it is meant to save time, which measurement it must beat.

## Ground rules for every step

- **Where:** one Git worktree for the item, as the implement rule in `.tcw/tcw-config.yaml` says. Tests run there with the
  main tree's `.venv/bin/pytest` by its full path.
- **Never `pip install -e` from the worktree.** The shared `.venv`'s editable install points `leafpeek` at the main tree;
  an editable install from the worktree would point it at the worktree, so the owner's `.venv/bin/leafpeek` would run
  unmerged code, and stop working once the worktree is removed. The tests would not notice (the root conftest puts each
  tree first). Install only the pinned packages by name (step 2.1, step 9).
- **The check after each step:** the full suite passes (`-n 0` until step 4 makes the parallel run the default; after that,
  `tools/test.py`, both passes), `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` passes.
- **Quiet machine for every timing:** a measurement counts only when `pgrep -fl pytest` shows no other run at its start and
  at its end, and `uptime`'s load averages at the end (the 1-, 5- and 15-minute figures the system keeps) show no other
  load during it. A disturbed measurement is repeated or reported as disturbed, with the numbers.
- **Record CPU use with every timing** (`/usr/bin/time -l` around the run: user and system time beside the time from start
  to end). User plus system time divided by the time from start to end is how many cores the run kept busy on average. A
  miss can then be told apart: low use means the work does not spread; high use with a slow result means the machine was
  busy.
- **Measurements go in the implement round**, as a small table per step: before, after, what it had to beat.
- **No fixed sleeps in new code**, in tests, tools or product, from step 1 on; waits are events, messages or locks
  registered before the work starts, with a time limit that fails (spec D4).
- **At most two full-suite runs at once on this Mac**, counting other agents' (the owner's standing rule); a parallel run
  counts as one. From step 4 on, each run's own bound (spec D1) keeps two runs within 4 free logical processors.

## Step 1. Baseline on a quiet machine

- **Files:** none.
- **Do:** wait until no other pytest runs, then run `.venv/bin/pytest -p no:cacheprovider -q --durations=0 -rs` once in the
  worktree, under `/usr/bin/time -l`, recording `uptime` before and after.
- **Done when:** the implement round has the total, the 50 slowest tests and the time per file, as the spec has them, and
  says whether the run was quiet (criterion 1). This is the number every later step is compared with.

## Step 2. xdist installed; how it behaves checked; the guard fixed in workers

- **Files:** `pyproject.toml` (`pytest-xdist==3.9.0` and `execnet==2.1.2` in the `dev` extra; not yet in `addopts`),
  `tests/conftest.py`, `tests/test_conftest.py`.
- **Do, in this order:**
  1. Install the two pinned packages only: `.venv/bin/pip install 'pytest-xdist==3.9.0' 'execnet==2.1.2'`. Nothing else is
     installed or reinstalled. Other trees' runs are unaffected: xdist does nothing unless `-n` is given, and only this
     item's `addopts` gives it. Confirm it with `.venv/bin/pytest --co -q` in the main tree: the same tests are collected
     with the packages installed as before. If the owner's review later refuses the
     packages, `.venv/bin/pip uninstall pytest-xdist execnet` takes them out again.
  2. Check how xdist behaves, with throwaway inner runs at `-n 2`, and record each answer in the implement round:
     - **Main thread:** a test asserting `threading.current_thread() is threading.main_thread()` passes in a worker;
       `tests/test_label_window.py` and the tests that reach `signal.signal` (`leafpeek/platform/base.py:305-309`) pass
       at `-n 2`. If not, try another pinned version and say which.
     - **Order of the last messages:** a value a worker adds to `config.workeroutput` in its own `pytest_sessionfinish`
       reaches the controller's `pytest_testnodedown`.
     - **A crashed worker:** a test that ends its worker's process (`os._exit`) reaches `pytest_testnodedown` with an error;
       record whether `workeroutput` is there.
     - **Threads:** what `threading.enumerate()` lists at `pytest_sessionfinish` in the controller and in a worker.
     - **The count hook:** `pytest_xdist_auto_num_workers` with `-n auto` gives the count it returns, and returning 0 runs
       the tests in one process as `-n 0` does. Check both with `--dist worksteal` given too, as `addopts` will give it:
       xdist treats a `--dist` other than "no" with no workers as a case of its own.
     - **Temporary folders:** each worker's base folder is inside this run's `run-*` folder.
  3. Add inner runs with `-n 2` to `tests/test_conftest.py` for each case in criterion 5: a refusal in a worker fails its
     test; a thread left after a test fails that test; a thread still running after the last test, and a refusal after
     it, make the run exit 1 and print the thread's name or the path. Run them against today's conftest and record which
     fail (the spec expects the two "after the last test" cases to fail: D2).
  4. Change `pytest_sessionfinish` in `tests/conftest.py` as spec D2 says, with its four details: a worker is known by
     `hasattr(config, "workerinput")`; the controller's `pytest_testnodedown` reads `workeroutput` with a default and makes
     a crashed worker fail the run; the count of left-out timing tests travels the same way (used in step 3); and if 2.2
     found xdist or execnet threads in either list, the check passes over those threads only, by the names they carry, with
     an inner-run case showing a thread of the test's own is still caught.
- **Done when:** the new inner runs pass; every existing case in `tests/test_conftest.py` passes unchanged; the full suite
  passes with `-n 0`.

## Step 3. Timing tests marked and run apart; one command

- **Files:** `pyproject.toml` (the `timing` marker), `tests/conftest.py`, new `tools/test.py` and `tests/test_tools_test.py`,
  `tests/test_conftest.py`, the test files in spec D3's table
  (`tests/test_shop_recording.py`, `tests/test_status_bar_recordings.py`, `tests/test_status_bar.py`,
  `tests/test_minimap.py`, `tests/test_descriptions.py`, `tests/test_scrolling.py`, `tests/test_game_tables.py`,
  `tests/test_plugins.py`), and the files that 3.1 changes.
- **Do:**
  1. Search `tests/` for every `perf_counter()`, `process_time()` and `monotonic()` difference compared with a number
     (about 29 outside D3's table and `platform_contract`). Sort each by spec D3's rule: an ordering check with no clock;
     an upper bound written against its limit (under L / 2, with L raised by `monkeypatch` where needed); or a performance
     budget, which joins the table. Change each accordingly and list the sorting in the implement round.
  2. Mark each timing test with `timing`.
  3. Where a test takes one measurement, take the fastest of at least 5 after one unmeasured warm-up, keeping its limit; the
     warm-up uses a different input wherever the code being timed keeps results per input (D3). Medians of many frames stay
     medians.
  4. In `tests/conftest.py` (not in a new module: spec D2, "All of it stays inside `tests/conftest.py`"): leave `timing`
     tests out in a run with workers unless named on the command line, with the summary line (its count from the workers,
     step 2.4). In a run without workers they run with the others.
  5. `tools/test.py`, with the rules of spec D13: `sys.executable -m pytest` from its own tree, path arguments made absolute
     first; the person's arguments to the parallel pass; `-m timing -n 0` plus the path arguments only to the timing pass,
     which is skipped when the person gave `-n 0`; exit 5 counted as passing only when the other pass ran something.
  6. `tests/test_tools_test.py`: the argument handling as plain functions given argument lists (which arguments are paths,
     what each pass gets, `-n 0` skipping the timing pass, the exit code from each pair of pass results, including 5 with 0,
     0 with 5, and 5 with 5), and one run of the script on a small folder of tests in a temporary tree.
  7. Inner runs in `tests/test_conftest.py`: with `-n 2` a `timing` test is left out and the line printed, but runs when
     named; with `-n 0` it runs.
- **Done when:** `.venv/bin/pytest -m timing -n 0` runs exactly the marked tests and passes; `.venv/bin/pytest -n 2` leaves
  them out and says so; the full suite with `-n 0` still runs and passes them; `tools/test.py` runs both (criterion 6).

## Step 4. Choose the worker count; parallel by default

- **Files:** `pyproject.toml` (`addopts` gains `-n auto` and `--dist worksteal`), `tests/conftest.py`
  (`pytest_xdist_auto_num_workers`, spec D1), `tests/test_conftest.py`; test files for any test that fails only in parallel.
- **Do:**
  1. On the quiet Mac, run the suite with `--dist worksteal` and `-n` of 4, 5, 6 and 7, once each, timing each from outside
     and recording CPU use. The bound (spec D1) allows at most 7 on this Mac, so larger counts are not needed for the
     choice and are not run.
  2. Fix every test that fails only in parallel at the cause (a shared file, a port, a fixed name), never by marking it to
     run alone. Then run the failing counts again.
  3. Choose the count as D1 says: the smallest within 10% of the fastest, at most the bound. Write `worker_count` in
     `tests/conftest.py` with all of D1's rules (the bound, none on a small machine, the caps by path argument, none for live
     tests) and the hook that calls it. Add the tests of criterion 7.
  4. Run two parallel passes started together and record each one's count, time and CPU use. Then run the timing pass
     during a parallel pass and record whether it passes and each timing test's measured value beside its limit. If any
     comes within a quarter of its limit, say so in the round; it is the sign for the separate lock item (spec, "Not in
     this item").
- **Must beat:** step 1's total, by a factor of 4 or more at the chosen count. If it does not, stop and report the numbers
  and the CPU use before going on: the spec's estimate (about 115 s at 7 workers) would then be wrong, and the spec goes
  back for review.
- **Done when:** the plain `.venv/bin/pytest` runs in parallel and passes; the implement round has the table of counts,
  times and CPU use, the two-runs measurement, and the choice with its reason.

## Step 5. One OpenBLAS thread per worker

- **Files:** `conftest.py` (root).
- **Do:** when `PYTEST_XDIST_WORKER` is set and `OPENBLAS_NUM_THREADS` is not, set it to 1, before anything imports NumPy
  (spec D12). First confirm, with a print in a throwaway inner run, that the variable is set by the time the root conftest
  is loaded in a worker.
- **Must beat:** step 4's time at the chosen count (no slower, within 3%), with the controller's process group's peak
  memory lower (`/usr/bin/time -l` on the run).
- **Done when:** `tests/test_cli_openblas.py` passes; the measurement is recorded; if it is slower or saves no memory, the
  change is taken out again and the round says so.

## Step 6. Replace the fixed sleeps, one group at a time

Each sub-step changes the named files only, and is checked by: that file's tests passing 10 times in a row with `-n 0`
(a shell loop); the full parallel pass; and, for every kind B or C wait replaced, breaking the behaviour the test protects
once by hand (for example, making the settings file taken on the first look) and recording that the test then fails.

No sub-step changes product code except 6e (the browser app's `--port 0` and ready line).

**Must beat, per sub-step:** the files' summed test time from step 1, less at least half of the fixed waits removed.

### 6a. The one polling helper

- **Files:** new `tests/waiting.py`, new `tests/test_waiting.py`, `tests/conftest.py`, `tests/test_conftest.py`.
- **Do:** `tests/waiting.py` holds `until(condition, seconds, why)` (20 ms between checks, fails with `why`) and
  `held(waitable, seconds, why)` (spec D4, "Time limits as safety nets"). `tests/conftest.py` gains `MISSED`, `WaitMissed`
  (a `BaseException`, beside `OwnerDataTouched`), the check after each test that fails a test during which `MISSED` grew,
  and `MISSED` in the end-of-session check and its forwarding from workers (step 2.4).
- **Done when:** `tests/test_waiting.py` shows `until` returns as soon as the condition holds and fails with its message
  at the limit (the condition set from another thread by an Event), and shows a missed `held` on another thread passing
  through `except Exception` and adding to `MISSED`; the inner runs of criterion 4 show such a test fails, with `-n 0` and
  `-n 2`.

### 6b. Settings files (spec D5)

- **Files:** `tests/test_host_settings.py` (lines 44, 247, 303).
- **Do:** the two "nothing happens" tests lower `CHECKED` with `monkeypatch`, make their change, then make one more,
  different change, wait until the plugin reports it, and check `told`. Line 44's poll moves to an event or `until`.
- **Done when:** each takes under a second; making `check` take a change on its first look makes them fail.

### 6c. The view's keep-alive (spec D6)

- **Files:** `tests/test_host_process.py` (line 305; line 208 as below).
- **Do:** `test_the_view_is_written_again_when_it_has_not_changed` lowers `KEEP_ALIVE` with `monkeypatch` and waits for the
  second view on an Event its collector sets. For line 208 (the sweep of delays), look for an event at each stage of
  stopping to wait on instead of each delay; if none exists, keep the delays as a named exception (D4, kind D) with the
  reason.
- **Done when:** the keep-alive test takes under 0.5 s; removing the keep-alive write makes it fail.

### 6d. Plugins (kinds A to C in `test_plugins.py`, and D7)

- **Files:** `tests/test_plugins.py`, `tests/plugins/escapes/main.py`, `tests/plugins/orphans/main.py`,
  `tests/plugins/stubborn/main.py`, `tests/plugins/deaf/main.py`, `tests/plugins/forks/main.py`.
- **Do:** read what each of the six long teardowns waits for; where the test is not about a plugin that will not end, make
  the stand-in end when asked (its standard input closing); where it is, keep the wait and lower `PATIENCE` with
  `monkeypatch`. Replace the "nothing happens" windows (lines 210, 597, 607, 609, 683, 694, 696, 858) with ordering
  markers (D4, kind B): one more, different message from the plugin, waited for, after which nothing wrong can still be on
  its way. `leafpeek/host/plugins.py`'s 20 ms loop (lines 377-378) stays, named in the spec as a kept product wait.
- **Done when:** the file's teardowns of one second or more are gone, or each remaining one is named in the round with why.

### 6e. Browser tools and ports (spec D8)

- **Files:** `leafpeek/tools/browser_app.py` (the ready line gains the page's address; `--port 0` works),
  `tests/test_browser_share.py` (lines 69-72, 91, 112, 170, 206, 223-229, 249, 268, 272, 280), `tests/test_browser_check.py`
  (lines 102, 117-120).
- **Do:** start the app with `--port 0`, its output on a pipe read to its end by a thread of the test's own, and take the
  address from its ready line; wait for the share's count of waiting readers instead of 0.5 s, and post the next picture
  when a reader is waiting instead of on a `Timer` or a paced loop; keep `browser_check`'s socket bound without listening
  during its check. Read `browser_check.py:209,245` and confirm no test waits on them for long. The polls in
  `browser_app.py:43` and `browser_share.py:225` stay, named as kept product waits (a stop handler may take no lock).
  Line 170's test keeps `free_port`, with a comment saying why (spec D8). Line 280's test starts `browser-share --port 0`
  with `PYTHONUNBUFFERED=1`, reads its output on a pipe on a thread of its own, and takes the address from its first line;
  `browser_share.py` is not changed.
- **Done when:** `grep -rn "free_port" tests` finds only its definition and line 170's test (criterion 8);
  `docs/displays.md`'s example line still holds.

### 6f. Programs that keep running until ended (kind F)

- **Files:** `tests/test_processes.py`, `tests/test_system_help.py`.
- **Do:** stand-in programs block on reading standard input to its end, or wait on an Event with no limit where the test ends
  them; a program that must outlive its parent on purpose keeps a bounded wait and becomes a named exception. Kind A loops in
  the file move to events or `tests/waiting.py`. The program behind `child.wait(0.1) is None` (line 90) reads its standard
  input to the end instead of sleeping 1 s.
- **Done when:** no stand-in is left running after the file's tests (checked with `tests/system_help.alive` on the numbers the
  tests already record).

### 6g. The guard's inner runs (kind E)

- **Files:** `tests/test_conftest.py` (lines 188, 206, 221, 258, 278, 284, 314).
- **Do:** threads that must outlive a test or the session wait on an Event set by an inner hook that runs after the check
  (D4, kind E); where the check's time limit is shown, the inner run lowers it, as lines 222 and 278 already do.
- **Done when:** every inner-run case passes and still fails when the guard's check it shows is removed (once, by hand).

### 6h. The rest

- **Files:** `tests/test_logs.py`, `tests/test_win_capture.py`, `tests/test_win_wgc.py`, `tests/test_win_wgc_logic.py`,
  `tests/test_win_overlay_logic.py`, `tests/test_subscriptions.py`, `tests/test_ui_parts_host.py`,
  `tests/test_development.py`, `tests/test_desktop.py`, `tests/test_settings_window_tools.py`, `tests/test_host.py`,
  `tests/test_cli_openblas.py`, `tests/test_collecting.py`, and every file with a safety-net wait whose result is thrown
  away (spec, "Fixed waits in `tests/` that do not use `time.sleep`").
- **Do:** the `Timer` waits (`test_win_capture.py:173,187,215`, `test_win_wgc_logic.py:130`, `test_collecting.py:1173`)
  act when the fake says a call is waiting, or become named exceptions; `test_collecting.py:661` patches
  `collecting.WAITS` as line 755 already patches `time.sleep`. Each thrown-away wait gets the decision in the spec's table
  "Waits whose result is thrown away": `assert` on the test's own thread; `held` in stand-ins on other threads;
  `test_desktop.py:31` and `:208` as the table says (and the named-exception fallback if ending late makes the desktop code
  say something); `test_win_overlay_logic.py`'s calls of the overlay's own `wait` as named exceptions at the shortest limit
  that does the job; `test_win_capture.py:66` to a Condition with `wait_for`. Cleanup reaps stay as they are.
- **Done when:** the check of step 7, run by hand on `tests/`, lists only the named exceptions.

## Step 7. The check that keeps sleeps out

- **Files:** new `tests/test_no_fixed_sleeps.py`.
- **Do:** as spec D4 says: a syntax-tree check of every `.py` file under `tests/` for the four forms, strings parsed too, its
  own file passed over, an exception list with a reason per entry; cases that run the check on temporary files holding each
  form (including `from time import sleep as pause` and a sleep inside a string) and expect a failure.
- **Done when:** criterion 4 holds.

## Step 8. Split the longest tests and order the run

- **Files:** `tests/test_shop_covers.py`, `tests/test_pointer_hand.py`, `tests/test_inventory.py`, `tests/test_descriptions.py`,
  `tests/test_player_shop_capital_i.py`, possibly `tests/test_capture_names.py` and `tests/conftest.py`.
- **Do:**
  1. Split the tests in spec D9's table by slices of their cases with `pytest.mark.parametrize`, keeping every case; each
     piece about 4 s in one process.
  2. Find what `test_capture_names.py::test_every_capture_the_repository_names_is_there_and_sorted` spends its 19.5 s on;
     change it only if that is repeated work.
  3. Compare the parallel run with and without the slowest files moved to the front of the collection; keep the ordering
     only if it saves 5 s or more.
- **Must beat:** step 7's parallel time, by the difference between the longest test before and after (about 20 s expected).
- **Done when:** criterion 9 holds on a one-process run of the changed files; the counts of cases before and after match
  (`--collect-only` of the sweep's cases, written in the round).

## Step 9. Windows

- **Files:** any test that fails on Windows in parallel, fixed at its cause.
- **Do:** on the Windows PC (the peer session there, or the owner), from the worktree's branch: install the two pinned
  packages by name into that `.venv` (`.venv\Scripts\pip install pytest-xdist==3.9.0 execnet==2.1.2`), never an editable
  install from the branch's folder; then run `.venv\Scripts\python tools\test.py`. Check that each worker's temporary base
  is inside `C:\Temp\leafpeek-tests\run-*`; that `Child.ask_to_stop` (Ctrl+Break to the program's own group) does not
  reach a worker; and that the count hook gives that PC's bound (or 0 there, if it has 7 logical processors or fewer).
- **Done when:** both passes pass once (criterion 3, Windows half), and the PC's processor count and chosen count are in the
  round.

## Step 10. Final measurement

- **Files:** none.
- **Do:** on the quiet Mac, run `tools/test.py` 3 times, timing each from outside with CPU use. Then the parallel pass 5 more
  times in a row, each with a second parallel pass started beside it (from a second shell in the same worktree; each gets its
  own `run-*` folder, and each its own bounded count).
- **Must beat:** 120 s, on the median of the 3 (criterion 2); all 5 pass, and so do the 5 second runs (criterion 3, Mac half).
- **Done when:** both hold and the round has the numbers next to step 1's.

## Documentation Sync

Done as one block after step 10, with the `documentation-sync` skill.

| Entry | Fires? | What changes |
| --- | --- | --- |
| `CONTRIBUTING.md` [Development-Workflow] | Yes | "Running the tests": `tools/test.py` as the command, the parallel pass and the timing pass it runs, `-n 0` for one test or a debugger, the plain `.venv/bin/pytest` as the parallel pass alone (it leaves the timing tests out and says so), `-n 0` for one test, a debugger or a narrow `-k`/`-m` filter, that `-m timing` needs `-n 0`, how the worker count is chosen and bounded (half of the logical processors less 4, none on 7 or fewer, none with live tests), the Windows form of each; "Where tests may write": each worker keeps its own temporary folder; a line on the no-fixed-sleeps rule and `tests/waiting.py`; the `dev` extra now brings pytest-xdist. |
| `AGENTS.md` [Agent-Rules] (`CLAUDE.md` is a link to it) | Yes | The development lines: run `tools/test.py` after each change; never add a fixed sleep (events, with `tests/waiting.py` as the last resort); at most two full runs at once (each run's bound assumes no more). |
| `.tcw/tcw-config.yaml` implement rule | Yes (named in the request) | The test command becomes `tools/test.py`, by the main tree's `.venv` path from a worktree. |
| `docs/game-data.md` | Yes | Line 113: run `.venv/bin/python tools/test.py`, which includes the timing check of the tables' lookups. |
| `docs/design.md` [Design-Decision] | Yes | Section 14.4: the suite runs in parallel, timing tests in a pass of their own, the bound on workers per run, no fixed sleeps in tests; section 2's list of reviewed dependencies, if it keeps one; a dated line in the review history. |
| `docs/release-notes/upcoming/<item folder>.md` [User-Visible] | Yes, a little | `leafpeek browser-app` prints its page's address when ready, and `--port 0` lets the system choose the port. |
| `docs/displays.md` [Public-Display-API] | Check | Line 157's comment names the default address; update only if the printed line or `--port 0` should be mentioned there. |
| `README.md` [Public-CLI-API] | No | No command or option is added or removed; `--port 0` was already a valid number. |
| The live-test lines: `AGENTS.md:54` and `CONTRIBUTING.md:72` (`LEAFPEEK_LIVE=1 .venv/bin/pytest tests/platform_contract`) | Check | Still right: a live run gets no workers (spec D1). Add "(it runs in one process)" only if the surrounding text would otherwise suggest workers. |
| `docs/compatibility.md` [Compatibility] | No | Nothing about systems, window sizes or readers changes. |
| Others (`examples/`, `docs/plugins.md`, `docs/recordings.md`, `docs/items.md`, README [Public-API], [Public-Engine-API]) | No | Not touched. |

## Merging

- Before review, bring the branch up to date with `main` and run step 7's check; replace any fixed wait that other merged
  branches added meanwhile (spec D4, "Branches that add a sleep").
- It merges after any item already at review when this one reaches qa; items behind it bring themselves up to date with it.
- When it merges, the orchestrator tells every open worktree's agent about the check, `tools/test.py`, and `tests/waiting.py`.
- Each other worktree that runs tests from the shared `.venv` needs nothing installed: the packages are already there from
  step 2.1.

## Stop for the owner's review

The item goes through review as usual and then **waits at qa for the owner**, who reviews the dependency change against
design section 2 (spec, "Review before merge", and D1's notes for that review) together with the qa scenarios. It is not
merged before that review, and it is not accepted for the owner under the standing rule for non-feature items.

## Verification the tests cannot do

- **"Quiet machine" is a condition of the measurement, not something a test can check.** Each timing step records the
  checks for other runs, the load averages and CPU use, and says when a number was disturbed.
- **Windows** needs the PC (step 9).
- **That a replaced wait still protects its behaviour** is shown by breaking the behaviour once by hand (step 6); it is
  recorded in the round, not kept as a test.
- **Whether the owner's Mac stays responsive** during a parallel run at the chosen count, and during two at once, is for the
  owner to notice at qa.
- **The dependency review** is the owner's (above).
