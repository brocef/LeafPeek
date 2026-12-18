# Implement round 1

Branch `test-speed`, worktree `.claude/worktrees/test-speed` on the Windows PC. Merging into main is left to whoever moves
the item on.

The code, tests and Windows checks were done on the Windows PC. Every number the plan asks for from the quiet Mac is left
as **MAC NUMBER: step N**, for the Mac to measure and fill in: steps 1, 4, 5, 6 (each sub-step), 8 and 10. The Windows
times below are given for comparison only; the Windows PC is slower than the Mac on most files and was not kept quiet.

## What was done, step by step

### Step 1. Baseline

MAC NUMBER: step 1 (total, the 50 slowest tests and the time per file on the quiet Mac, with `uptime` before and after).

### Step 2. xdist, and the guard in workers

pytest-xdist 3.9.0 and execnet 2.1.2 are pinned in the `dev` extra. A worker's findings after its last test, and a worker
that crashed, fail the run through the controller. Inner runs with two workers in `tests/test_conftest.py` show each case
(criterion 5).

### Step 3. Timing tests and one command

The `timing` marker is on 16 tests, each now timed as the fastest of five after a warm-up. Other elapsed-time checks were
sorted (an ordering, or under half the limit). A run with workers leaves the timing tests out and its last line says how
many, with the command for them. `tools/test.py` runs both passes (spec D13).

### Step 4. Worker count

`tests/conftest.py`'s `worker_count` answers pytest-xdist's `-n auto` with spec D1's rules, and `addopts` runs every plain
pytest with `-n auto --dist worksteal`. `CHOSEN` is `None` until the Mac measures it, so only the bound applies.
MAC NUMBER: step 4 (the chosen count).

### Step 5. One OpenBLAS thread per worker

The root conftest sets `OPENBLAS_NUM_THREADS=1` in a worker when it is unset. A probe in a throwaway run showed
`PYTEST_XDIST_WORKER` set and NumPy not yet imported when the root conftest loads in gw0 and gw1, and the variable unset in
the controller. `test_cli_openblas.py` and `test_conftest.py` pass with workers. MAC NUMBER: step 5 (time against step 4,
and peak memory with `/usr/bin/time -l`). Keep it only if it is no slower.

### Step 6. Fixed sleeps replaced

#### 6a. The one polling helper

`tests/waiting.py`: `until` (polls every 20 ms) and `held` (an Event or a Thread). The conftest has `WaitMissed`, `MISSED`,
and checks after each test and at the end; the forwarding from workers reuses the guard's list. `test_waiting.py` has 5
cases; the inner run in `test_conftest.py` runs with `-n 0` and `-n 2`, and both fail with the per-test check removed.

#### 6b. Settings files (spec D5)

- Windows: the file took 34.9 s before (two tests at 10 to 11 s, which on Windows included 2.5 s sleeps and slow polls),
  14.5 s after; the two tests 0.90 s and 1.61 s. 10 runs in a row with `-n 0`: 33 passed each time.
- `taken(host, tmp_path, owner)` polls `host._files[owner]._known` against the bytes on disk (Windows writes `\r\n`).
  Nothing signals that two looks agreed.
- The crashes test: after both saves are taken in, a `text_size` message is the marker. Messages are handled at the start
  of the next step, after the step that took the files in has acted on them.
- **Decision.** The plan's break ("check takes a change on its first look") fails neither test, before or after: a save
  with the same values changes no value either way. The break that fits what they protect, `_changes` reporting every value
  on any save, fails both. The crashes test stays at 1.6 s (its plugins crash twice), over the plan's "under a second".
- MAC NUMBER: step 6b (summed time against step 1).

#### 6c. The view's keep-alive (spec D6)

- The keep-alive test lowers `KEEP_ALIVE` to 0.2, and `_Collected(views=2)` sets `enough`: 0.41 s on Windows (was 3 s of
  sleep). Removing the keep-alive write makes it fail, at its 10 s limit. The file 10 times with `-n 0`: 16 passed each
  time.
- The stop-request sweep keeps its delays as a named exception: nothing outside the program signals each stage of
  stopping. 0.77 s.
- MAC NUMBER: step 6c.

#### 6d. Plugins (kinds A to C, and D7)

- Windows: `test_plugins.py` 44.4 s before, 26.5 s after (`-n 0`). 10 runs in a row: 97 passed, 2 skipped each.
- The plan's line numbers are from an older file; the work followed the sleeps in the file as it is now.
- Long teardowns gone: three escapes tests (2.9, 2.4 and 1.9 s: the reader waited for the outside program's 5 s), and
  flood's 2.0 s (it never ended when asked; it now ends on goodbye or at the end of its input). The stubborn test lowers
  `PATIENCE` to 0.3 s (it is about `ENDED_WAIT`).
- Escapes: the outside program counts its lines in `written` and ends on a `stop` file. The markers are `wrote_more`
  (3 more lines after the event), then `stop_outside`, which waits for the run's `output_ended`: after that, nothing of the
  run can reach the log. The orphans crash test waits on the crashed run's `output_ended` instead of 0.5 s. The
  turned-off test lowers `OUTPUT_WAIT` and polls `run._quiet` (set under the same lock the reader writes under). The
  closed-log test polls `_log.stream is None`.
- Breaking `silence()` fails the outside-group and turned-off tests. Breaking the collect refusal (asking any plugin's
  collect) fails the collect test.
- The collector stand-in writes a third line, of a type the host ignores, after its two requests (`lines_read >= 3` shows
  both were handled), and `after_asking` on its next state (an answer would have reached it first).
- Named exceptions, timing tests whose pacing is part of what they measure: misbehaving plugins (0.02 s between
  publishes), the loud plugin (0.1 s between steps), forks crash (0.02 s). The stand-ins escapes, orphans, stubborn, deaf
  and forks keep their bounded sleeps (kind F).
- Kept as they are: runs-well 1.44 s (the restart delay), traceback 1.24 s (50 clicks).
- MAC NUMBER: step 6d.

#### 6e. Browser tools and ports (spec D8)

- **Decision: no product change.** `browser-app --port 0` already works (0 passes `ports.out_of_range`), and
  `web_page.start` already prints "The plugins are at http://127.0.0.1:<port>"; the flushed ready line after it carries it
  out of the buffer. The spec thought the line had to gain the address. `docs/displays.md`'s example still holds, and so no
  release note is written (the plan's [User-Visible] row described a change that was not needed).
- The share counts no waiting readers, and `browser_share.py` was not to change: the tests wrap the instance's `after`
  (`readers`), where each question waits; entering it is the sign. The app test puts a picture on each question (as the
  page does) instead of a paced loop; the 1 s after the click became a wait for the view to show "Pause" (the plugin took
  the click).
- The browser-share test uses `--port 0`, `PYTHONUNBUFFERED=1`, and output on a pipe read on a thread; it takes the
  address from "Open http://". That line is printed after the stop handler is in place and the share answers, so the poll
  for an answer went.
- `WAIT` is lowered (monkeypatch) where it is not what is tested: the old picture, the killed reader (its 2 s teardown),
  the check from a share. The reader-waits test lowers `WAIT` to 0.5 and checks the 204 after it.
- The check's no-share and ignores-port tests keep their socket bound, not listening, during the check. Both still take
  2 s on Windows, which retries a refused connection for about 2 s; the Mac should be quick.
- `grep -rn free_port tests` finds its definition and the restarts test only (criterion 8).
- `browser_check.py`'s waits (the `latest` timeout, the 1 s after a share restart): no test reaches the restart branch.
- Breaking the share's wake-up (no notify on put) fails the reader-waits test.
- Windows: the two files 38.2 s before, 34 s after (`-n 0`); 10 runs in a row, 50 passed each. The refused-origin cases
  (`[origin]`, `[host]`, 2 s each) are that item's.
- MAC NUMBER: step 6e.

#### 6f. Programs that keep running until ended (kind F)

- Windows: `test_processes.py` and `test_system_help.py` 21.9 s before, 16.6 s after with `-n 0`, 6.1 s with `-n 4`.
  10 runs in a row: 30 passed, 2 skipped each.
- The stand-ins wait with `threading.Event().wait()` (`HOLDS`) and are ended by their group's end, which every test's
  `finally` brings about. Not by reading a shared standard input: on Windows a program reading a pipe holds up every other
  program using the same pipe, even one only starting (seen: the force-end test's parent never ran its first line).
- The wait test's program reads its own standard input to its end (one program, its own pipe): 1.06 s to 0.1 s.
- The detached test's 10 Windows rounds are parametrized into tests of their own (1.4 s each), so workers run them side by
  side. The 1 s "keeps running" window stays as a named exception (kind D: nothing signals that a program did not die).
- **Finding (Windows, product behaviour, not fixed here).** A program started to leave the group
  (`CREATE_BREAKAWAY_FROM_JOB`) is ended with the group when the group ends within a few milliseconds of its start. The old
  escape test passed only because its 50 ms poll gave the program time; with a 1 ms poll it failed 15 times out of 15. The
  test now waits for the escaped program's own number (it writes it once running), and passes 15 out of 15. Worth an item:
  a plugin that starts a program outside its group and crashes at once may take that program with it.
- Named exceptions in the stand-ins' strings: the stop-handler polls (`while not asked: time.sleep`), since a stop handler
  may take no lock; `released()` (a program outliving its group on purpose, bounded at 60 s).
- MAC NUMBER: step 6f.

#### 6g. The guard's inner runs (kind E)

- Threads that must outlive a test or the session wait on `WITH_RELEASE`'s `RELEASE`, set in `pytest_unconfigure` after
  every check. The inner run lowers `TEST_THREAD_WAIT` or `SESSION_THREAD_WAIT` where that limit is what is shown.
  `DELETE_LATER`'s thread refuses at once (the checks join every thread before they look). The dummy-thread case asserts its
  `asked.wait(5)`. The thrown-away `.join(5)` uses `waiting.held`; the inner MISSES case asserts its join.
- Each check was removed once by hand (per-test still running, per-test refusal, end still running, end refusal): its
  one-process case and its worker case both fail. Restored.
- `test_conftest.py`: 62 passed, 1 skipped, 15.7 s with `-n 0` on Windows.
- MAC NUMBER: step 6g.

#### 6h. The rest

- Step 7's check found 110 waits before; after, only the named exceptions. Thrown-away waits on the test's own thread became
  `assert x.wait(n), "..."`; joins and waits on other threads (stand-ins, fakes) `waiting.held`. A rewriter did the plain
  ones, and each changed line was read by hand. The collector's own `join` (with no `is_alive`): a `finished` helper holds
  its threads; the one test of `join` with a thread that never started keeps `assert reporter.join(1) is None`.
- Two "does not hold the lock" tests: `held(asked, 10, ...)` before the release, instead of `join(2)` and `is_alive`.
  `test_join_waits_for_a_discard`: the move is released from inside the discarding thread's join (which proves that join
  waits), not by a Timer. The 0.3 s "refusal blocked on the lock" window stays, named.
- `test_desktop`: as the spec's table says (`held`, 10 s; the "never set" test sets it once the stand-in's wait gave up;
  ending late says nothing). Logs: pacing loops go through `waiting.until`; the window and picture log test uses ordering
  markers (the engine's next ask, then two problem lines); breaking the once-per-change picture line fails it. UI parts:
  five more drawing checks are counted instead of ten 30 ms steps. Subscriptions: the first event is held until closing
  begins.
- Windows capture fakes: a Condition instead of a 10 ms poll; `when_waiting` (called once when a grab first waits)
  replaces the three Timers and the 0.1 s padding; `held_stop` replaces the 2 s sleep in stop; the clock check replaces
  `sleep(0.01)` (Windows' clock ticks every 15.6 ms); the passing of `SILENCE` is polled on the clock (time passing is the
  behaviour).
- Named exceptions: the overlay's own `wait` (spec table), `win_wgc`'s real message loop and its grab padding,
  `wgc_logic`'s Timer (the keeper is the code under test), the two-grabs lock window.
- **Not done:** 10 runs in a row of each file changed in 6h. Each ran once, and the full suite passed.
- MAC NUMBER: step 6h.

### Step 7. The check that keeps sleeps out

`tests/test_no_fixed_sleeps.py` refuses forms 1 to 4 of spec D4, in code and in strings (dedented first; f-strings with
`{...}` read as names; a text scan when a string is not Python). It passes over its own file. `EXCEPTIONS` gives a reason
for each entry, and a test checks that each names a file that exists. There are cases for every form in criterion 4, and
it passes on `clock.sleep`, a `def sleep`, a cleanup reap and a limit in a name.

### Step 8. The longest tests split

- Windows one-process times before the split (much longer than the Mac's in spec D9's table): real covers 74.7 s and
  68.9 s; capital I 28.2 s and 27.4 s; the inventory over-slot browser 25.3 s; the pointer hand browser 20.8 to 22.5 s;
  dots 17.9 s and 14.8 s.
- Each split's parts take every Nth case of the same list, so together they are exactly the old case list: real covers 8
  parts a font set (`COVER_PARTS`); dots 2 (`DOTS_PARTS`); capital I 3 (`PARTS`); the inventory over-slot one case a test
  for each count; the pointer hand one case a test for each (form, arrival, count).
- Collected tests: `test_shop_covers.py` 71 to 87, `test_pointer_hand.py` 80 to 119, `test_inventory.py` 53 to 60,
  `test_player_shop_capital_i.py` 10 to 14. The cases swept inside are unchanged (the same lists, sliced).
- Capital I: the MISREAD check is made in the part that sweeps it, and each part also checks that every MISREAD name is
  among the names swept, so none can fall between parts.
- **Decision.** `test_descriptions.py::test_every_recorded_description_has_a_name` is not split. Its checks are on the set
  of names gathered over all frames (exactly the worn set, more than 75), which a slice cannot make; it is owner data and
  runs only on the Mac. The Mac may split it if it measures it as setting the run's end.
- Run of the four changed files in one process on Windows (`-n 0`): 265 passed, 15 skipped, 9 min 44 s. The longest call
  is `test_inventory.py::test_a_count_whose_next_digit_the_hand_hides_is_never_read_short[browser]`, 20.1 s on Windows. It is
  not in D9's table (8.97 s on the Mac), so it was not split; the Mac's criterion 9 run says whether it must be. The longest
  split parts take 10 to 11.6 s on Windows (capital I's windows parts, real covers' parts), which the Mac's
  2-to-3-times-quicker run should bring well under 10 s.
- `capture_names` (8.2) and the ordering (8.3) are Mac measurements; not done here. MAC NUMBER: step 8 (criterion 9 on
  the quiet Mac, and the parallel time against step 7).

### Step 9. Windows

- pytest-xdist 3.9.0 and execnet 2.1.2 installed by name in the main `.venv`.
- 16 logical processors: the hook gives 6 workers ("created: 6/6 workers"). The chosen count is the Mac's.
- A probe in workers: `tmp_path` is inside `C:\Temp\leafpeek-tests\run-*\`, and `PYTEST_XDIST_WORKER` is `gwN`.
- Ctrl+Break: the tests that ask a program to stop (`test_processes`, the browser share, `host_process`) ran in workers in
  the full run; no worker crashed or was replaced ("ended without finishing" never printed).
- Both passes: see "Test result".

### Step 10. Final measurement

MAC NUMBER: step 10 (3 timed runs of `tools/test.py` on the quiet Mac, and 5 parallel passes each beside a second one).

### Documentation Sync

- `CONTRIBUTING.md`: "Running the tests" names `tools/test.py` and its two passes, the plain `.venv/bin/pytest` as the
  parallel pass alone, the timing pass and that `-m timing` needs `-n 0`, `-n 0` for one test, a debugger or a narrow
  filter, how the worker count is chosen and bounded, the Windows form, and the no-fixed-sleeps rule with
  `tests/waiting.py`. "Setting up": the `dev` extra brings pytest-xdist. "Where tests may write": the guard holds in every
  worker, and each worker has its own temporary folder. The live-test line says a live run is one process.
- `AGENTS.md` (and so `CLAUDE.md`): run `tools/test.py` after each change, the plain command as the quicker check, at most
  two full runs at once, and never a fixed sleep.
- `.tcw/tcw-config.yaml`: the implement rule's test command is `tools/test.py`, by the main tree's `.venv` from a worktree.
- `docs/game-data.md`: run `tools/test.py`, whose timing pass checks the tables' lookups.
- **Not done here:** `docs/design.md` section 14.4 and its review history (the plan does this block after step 10, with
  the Mac's numbers). No release note: 6e made no product change.

## Test result

Run just now in this worktree on the Windows PC (16 logical processors, 6 workers), after every step above:
`..\..\..\.venv\Scripts\python tools\test.py -q`, 225 s from start to end, exit 1.

- Parallel pass: 4246 passed, 304 skipped, 2 failed, 199.7 s. Its last line says 22 timing tests were left out, with the
  command for them. The two failures are the upper-case hex layout tests in `tests/test_overlay_layout.py`
  (`test_a_wrapped_row_that_fits_is_drawn_as_the_same_row_without_wrap`,
  `test_a_card_closed_or_open_with_every_line_shown_draws_as_today`), which fail on main too and which the layout-hex
  item fixes. Nothing else failed, and no worker crashed or was replaced.
- Timing pass: 18 passed, 5 skipped, 23.4 s.
- Earlier, before step 8: parallel pass 203 s at the end of step 7, 264 s at step 4 (Windows).
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings. `os.kill`, `CTRL_C_EVENT` and
  `send_signal` appear in `tests/` outside `tests/system_help.py` only in `tests/test_os_boundary.py`'s lists of names the
  boundary check looks for, unchanged from main.
- Criterion 3's Windows half therefore holds except for the layout-hex item's two tests; the Mac half, and criteria 1, 2
  and 9, are Mac numbers.

## The merge of main (2026-12-18)

The branch was 161 commits behind main (641ea9cf, LeafPeek 0.1.0), so origin/main was merged into it.

- One conflict, in `tests/test_browser_share.py`. Main's three new tests were kept: the page's timings, a reader behind
  getting the newest picture, and a slower reader reading the newest. The waiting test kept this branch's form, with `WAIT`
  lowered to 0.5 s and the second picture sent once the reader's question is waiting, instead of main's fixed 0.3 s timer.
- `tests/test_no_fixed_sleeps.py` then found seven fixed waits that main had added since the branch began. Each now waits
  on what the code signals, with the wait's result checked. No exception was added.
  - `tests/test_browser_share.py`, four: the thread that closes a question unanswered, the input closed (twice, in two
    stand-ins), and the reader's thread ended. Each is now `waiting.held`, which fails the test even from a thread whose
    errors nobody sees.
  - `tests/test_built_app.py`: the look server's `child.wait(timeout=30)` now asserts that the program ended with 0.
  - `tests/test_web_page.py`: `_until` had its own 0.05 s sleep loop and now goes through `waiting.until`. The slow page's
    `released.wait(3)` is now `waiting.held(released, 10, ...)`.
- One single-measurement timing came with main. In `tests/test_web_page.py`, a slow page had to fail within 2.9 s, with
  the client's timeout at 2 s and the view held for 3 s, so a busy computer could fail it. The view is now held until the
  test releases it, and the limit is 8 s. That still tells the client's own timeout from the view's answer, by a wide
  margin. Main's other new time checks use a stand-in clock, or are safety nets of `waiting`.

Run on the Windows PC after the merge, in this worktree: `..\..\..\.venv\Scripts\python tools\test.py -q`, 262 s
from start to end, exit 0.

- Parallel pass: 4835 passed, 306 skipped, 0 failed, 239.6 s. The layout-hex item's two tests now pass, because main
  fixed them.
- Timing pass: 18 passed, 5 skipped, 19.9 s.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings. The full run above came before the 8 s change; the web page tests and the fixed-sleeps check passed again after it (118 passed).

## The second merge of main, on the Mac (2026-12-18)

Branch `test-speed-mac`, made from `test-speed` (b09e388a), with main at 9999dcbd merged into it. pytest-xdist 3.9.0 and
execnet 2.1.2 were installed by name in the main tree's `.venv`; pip changed no other package.

- One conflict, in the text at the top of `tests/plugins/escapes/main.py`. Both sides are kept: main's flags and streams, as
  `docs/plugins.md` tells, and this branch's `written` and `stop` files. The program's code below it had merged rightly.
- `tests/test_no_fixed_sleeps.py` found three fixed waits in main's new tests, all in `tests/test_processes.py`. No
  exception was added.
  - The Windows test of a program that outlives its group now starts it through `released()`, which can also write a file
    once released: the sign that the program was still running then. It may live 60 seconds instead of 30.
  - That test's stand-in plugin runs until its group is ended, instead of sleeping for 60 seconds.
  - The stand-in that waits for its own program now checks that the program ended with 0.
- The text of `test_a_program_that_leaves_the_group_on_purpose_is_not_ended` now gives the cause main found for step 6f's
  finding: with the breakaway flag alone, the program shares its starter's hidden console.
- The other files changed on both sides were read as merged, and needed no change. Main's new tests use no fixed port, write
  nothing in the repository, and measure no speed.

Run on the Mac (18 logical processors, 7 workers) at 01228705. Other programs were running, so these are not timings:

- The files changed on both sides, with `test_no_fixed_sleeps.py`, `test_conftest.py`, `test_plugins.py`, `test_own_tree.py`
  and `test_look.py`, with `-n 0`: 888 passed, 8 skipped.
- `tools/test.py`, exit 0. Parallel pass: 5261 passed, 115 skipped, 0 failed. Timing pass: 20 passed, 2 skipped.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.
- **Not run:** the changed Windows test, which is skipped on the Mac. The program `released()` makes was run by hand on the
  Mac, and wrote its number, then its file once released. The test itself needs a run on the Windows PC.

## Fixes after the review, on the Mac (2026-12-18)

No product code changed. Where this section differs from a step above, this section holds.

### `tools/test.py` could exit 0 with nothing run

- **The defect.** The timing pass got the paths only. With a mistyped `-k` or `-m` the parallel pass found no test (5), the
  timing pass ran every timing test (0), and the script gave 0. An option's value with the name of a file or folder
  (`tests -k web`) was also taken for a path of tests.
- **The fix.** The script splits the command line as pytest does. The timing pass now gets everything that chooses tests:
  paths, `-k`, `-m` (as `timing and (<theirs>)`), `--ignore`, `--ignore-glob` and `--deselect`, in every form pytest takes.
  Every other option still goes to the parallel pass only.
- **Options with a value** are a list in the script. A test compares it with the installed pytest's own, and found one missing
  when first run (`--runpytest`).
- **Paths from another folder.** Options' values that are paths are made absolute, also in the `=` form. `--deselect` takes the
  start of a test's name, not a path, so it is written from the tree's folder: an absolute path there matches no test.
- The rule for the exit code did not change: `-m timing` needs 5 and 0 to give 0.
- Against the old script, 38 of the 72 tests in `tests/test_tools_test.py` fail.

The real script, tried on this repository:

| Arguments | Exit code |
| --- | ---: |
| `tests/test_settings.py -k slto` | 5 |
| `tests/test_settings.py -m timming` | 5 |
| `tests/test_game_tables.py -m "not timing" -k lookups` | 5 |
| from `tests/`: `test_game_tables.py -k lookups --deselect test_game_tables.py::test_lookups_are_quick` | 5 |
| `test_settings.py --ignore tests/platform_contract` (no such file) | 4 |
| `tests/test_game_tables.py -k lookups`, and the same with `-n 0` | 0 |
| `tests/test_game_tables.py -m timing` | 0 |

### The guard and a run that collected no test

A late refusal, a thread still running or a missed wait found at the end of a run now makes exit code 5 into 1 too. It stayed
5 before, which `tools/test.py` can take as passing. Shown by inner runs with `-n 0` and `-n 2`; both fail without the fix.

### The collector's `join` and a report

`finished` waits for the collector's threads itself, so no test noticed if `join`, which `Host.stop` relies on, stopped waiting
for a report. `test_join_waits_for_a_report_being_saved` lets the report be written only once `join` waits for it. With `join`
changed to skip `_saving`, it is the one test of the file that fails.

### The check that keeps sleeps out

- Each exception has the number of waits it covers, whole files and folders too, and the check fails when the number differs.
  A `time.sleep(0.1)` added to `tests/test_processes.py` is now refused; it passed before.
- The entry with `{release}` matched nothing and is gone. The wait it was for was covered by the entry for `time.sleep(0.05)`,
  whose reason now says so. The two entries for `time.sleep(0.1)` in the same file are one, with both reasons.
- `assert not x.wait(<number>)` is refused as a fifth form. No test used it. Spec D4 lists the forms the check does not see.

### Limits

- `test_engine.py` and `test_host.py`, stopping: under 8 s, not 15 s. The code's own limits come to about 3 s, so 15 s would
  not have noticed one that grew. Spec D3's rule says when to do this.
- `test_browser_share.py`, the second picture: `WAIT` is 6 s for that question, and the answer must come within 3 s (it was
  0.45 s). With the share's wake-up removed, so that the answer comes only at `WAIT`, the test fails.

### Spec and plan

Both still described a change to `browser-app` and a release note for it (step 6e found neither was needed). Corrected, with
D13, D4, D3's rule 2, criterion 4 and CONTRIBUTING.md brought up to date with the fixes above.

### Checks

Run on the Mac while another full run was going, so nothing was timed and the full suite was **not** run:

- The eight test files that changed or test what changed (`test_tools_test`, `test_no_fixed_sleeps`, `test_conftest`,
  `test_collecting`, `test_engine`, `test_host`, `test_browser_share`, `test_waiting`), with `-n 0`: 533 passed, 3 skipped.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- Spec D8 and the plan's [User-Visible] row: `browser-app` already printed its address and took `--port 0` (6e).
- Plan 6b's break does not fail the settings tests; a different break does (6b).
- Plan 6d's line numbers were from an older file.
- Step 6b's crashes test stays at 1.6 s, over the plan's "under a second".

## Records changed

None: capabilities.yaml declares no changes, and no taxonomy term or capability record changed.

## Rejections answered

None; this is the first round.
