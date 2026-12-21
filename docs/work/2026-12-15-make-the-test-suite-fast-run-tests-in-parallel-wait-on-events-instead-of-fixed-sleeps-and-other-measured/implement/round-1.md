# Implement round 1

Branch `test-speed`, worktree `.claude/worktrees/test-speed` on the Windows PC. Merging into main is left to whoever moves
the item on.

The code, tests and Windows checks were done on the Windows PC. The Mac's numbers were measured afterwards, on 2026-12-18;
"The Mac's measurements" below says how. The Windows times are given for comparison only; the Windows PC is slower than the
Mac on most files and was not kept quiet.

**Criterion 2 is not met.** `tools/test.py` takes 131 s on the Mac (median of 3), not 120 s or less. It took 165 s at first,
and 147 s after the shorter waits; see "The third measurement".

## The Mac's measurements (2026-12-18)

Mac with 18 logical processors; the branch at e4b6fd54, main at 6baa1f8d (which the branch contains). One run after another,
each timed from outside. Every run ended with exit code 0.

| Run | Seconds | Processors busy, on average | Result |
| --- | ---: | ---: | --- |
| main, one process (the baseline) | 827 | 0.77 | 5,232 passed, 117 skipped |
| branch, parallel pass, 7 workers | 141 | 5.72 | 5,424 passed, 115 skipped |
| branch, parallel pass, 6 workers | 151 | 5.01 | the same |
| branch, parallel pass, 5 workers | 182 | 4.18 | the same |
| branch, parallel pass, 4 workers | 220 | 3.36 | the same |
| branch, 6 workers, `OPENBLAS_NUM_THREADS=18` | 159 | 4.96 | the same |
| `tools/test.py`, 6 workers, three times | 165, 164, 165 | 4.65 | the same, and 20 passed, 2 skipped in the timing pass |

- **How quiet it was.** No other test run was going when each began; that was not looked at again when each ended. The
  system's own programs ran at times (file search used up to 2.9 processors at one look). The 1-minute load average was 3.6
  to 7.7 before each run, partly from the run before it, and 1.5 after the last.
- **Times per test.** The parallel runs list only their 60 longest phases (setup, call or teardown), so a file's total there
  is **not measured**. Main's run lists every phase of 0.005 s or more.
- **Tests run slower beside other workers.** The 21 tests that are both on main and in the 6-worker list took 12% longer
  there than on main, in all. A parallel time is therefore not comparable with a one-process time as it stands.
- **Memory.** The peak in those results is the controlling process's own for the parallel runs (97 MB), and the whole suite's
  for main (2,593 MB). They cannot be compared.
- **Runs of single files.** Where a time below says "shared Mac", it comes from a later one-process run of those files on the
  branch, while other work was going on. It shows how long the tests wait, and is only a guide to how long they compute.

## What was done, step by step

### Step 1. Baseline

Main at 6baa1f8d in one process: 827.0 s from start to end, 826.6 s by pytest's own count. Load averages (1, 5 and 15 minutes)
5.86, 6.45, 6.23 before, and 1.48, 2.41, 3.70 after.

- The listed phases add up to 817 s: call 711 s, teardown 102 s, setup 5 s.
- The run used 639 s of processor time, so for about 188 s it waited instead of computing.
- The spec's run of 2026-12-15 took 707 s with 3,946 tests; main has 5,232 now.

The 30 files that take the most time (767 s of it):

| File | Seconds |
| --- | ---: |
| `test_shop_covers.py` | 114.4 |
| `test_pointer_hand.py` | 107.0 |
| `test_browser_share.py` | 69.5 |
| `test_descriptions.py` | 45.3 |
| `test_web_page.py` | 42.4 |
| `test_inventory.py` | 36.2 |
| `test_plugins.py` | 34.5 |
| `test_gains.py` | 32.3 |
| `test_learning.py` | 27.5 |
| `test_minimap.py` | 27.0 |
| `test_player_shop.py` | 24.1 |
| `test_gain_messages.py` | 20.3 |
| `test_player_shop_capital_i.py` | 19.1 |
| `test_host_settings.py` | 19.0 |
| `test_shop_capital_i.py` | 18.4 |
| `test_browser_check.py` | 16.8 |
| `test_status_bar_recordings.py` | 15.8 |
| `test_host_process.py` | 15.5 |
| `test_status_bar.py` | 12.2 |
| `test_sizes_recording.py` | 10.3 |
| `test_browser_recordings.py` | 8.4 |
| `test_conftest.py` | 8.3 |
| `test_quiet_server.py` | 7.5 |
| `test_processes.py` | 7.0 |
| `test_shop_recording.py` | 5.4 |
| `test_run.py` | 5.1 |
| `test_ui_parts_host.py` | 4.7 |
| `test_win_capture.py` | 4.5 |
| `test_investigate.py` | 4.5 |
| `test_shop.py` | 4.4 |

The 50 slowest tests (setup, call and teardown together):

| # | Seconds | Test |
| ---: | ---: | --- |
| 1 | 30.98 | `test_shop_covers.py::test_real_covers_never_give_a_wrong_line[windows]` |
| 2 | 30.93 | `test_shop_covers.py::test_real_covers_never_give_a_wrong_line[crossover]` |
| 3 | 24.41 | `test_learning.py::test_no_item_of_a_recording_is_learned_wrongly` |
| 4 | 13.20 | `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[closed-browser]` |
| 5 | 12.83 | `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[pointing-browser]` |
| 6 | 12.42 | `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[open-browser]` |
| 7 | 11.98 | `test_descriptions.py::test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description[auto-session-20261204-105026]` |
| 8 | 11.72 | `test_inventory.py::test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot[browser]` |
| 9 | 11.64 | `test_inventory.py::test_covered_counts_are_not_read_shorter_and_moved_shops_are_read` |
| 10 | 11.51 | `test_gains.py::test_the_messages_of_a_recording_are_counted_once[gameplay-2026-12-03]` |
| 11 | 11.25 | `test_descriptions.py::test_every_recorded_description_has_a_name` |
| 12 | 9.67 | `test_player_shop_capital_i.py::test_no_drawn_name_with_an_l_or_an_i_reads_as_another_item[windows]` |
| 13 | 9.56 | `test_shop_covers.py::test_the_hand_round_a_shortened_name_s_dots_never_gives_a_wrong_line[windows]` |
| 14 | 9.37 | `test_player_shop_capital_i.py::test_no_drawn_name_with_an_l_or_an_i_reads_as_another_item[crossover]` |
| 15 | 9.23 | `test_shop_capital_i.py::test_every_drawn_name_with_an_l_or_an_i_reads_as_itself[crossover]` |
| 16 | 9.18 | `test_shop_capital_i.py::test_every_drawn_name_with_an_l_or_an_i_reads_as_itself[windows]` |
| 17 | 8.27 | `test_shop_covers.py::test_the_hand_round_a_shortened_name_s_dots_never_gives_a_wrong_line[crossover]` |
| 18 | 7.75 | `test_minimap.py::test_recordings[auto-session-20261204-105026]` |
| 19 | 7.30 | `test_gains.py::test_no_single_missing_picture_changes_the_total` |
| 20 | 6.97 | `test_gains.py::test_the_messages_of_a_recording_are_counted_once[gains-bright-2]` |
| 21 | 6.85 | `test_descriptions.py::test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description[sizes-lg-2026-12-03]` |
| 22 | 6.80 | `test_status_bar_recordings.py::test_nothing_is_read_wrongly_when_part_of_the_status_bar_is_covered` |
| 23 | 6.57 | `test_gains.py::test_the_messages_of_a_recording_are_counted_once[gains-bright]` |
| 24 | 6.12 | `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[closed-mac]` |
| 25 | 5.91 | `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[pointing-mac]` |
| 26 | 5.78 | `test_inventory.py::test_a_count_whose_next_digit_the_hand_hides_is_never_read_short[browser]` |
| 27 | 5.73 | `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[open-mac]` |
| 28 | 5.08 | `test_plugins.py::test_a_run_turned_off_is_silenced_once_its_output_had_its_time` |
| 29 | 5.07 | `test_plugins.py::test_a_program_outside_the_group_is_left_alone_and_silent` |
| 30 | 5.07 | `test_plugins.py::test_a_closed_plugin_log_is_not_opened_again` |
| 31 | 4.80 | `test_host_settings.py::test_a_change_in_the_file_reaches_the_plugin_once` |
| 32 | 4.67 | `test_minimap.py::test_recordings[sizes-lg-2026-12-03]` |
| 33 | 4.49 | `test_host_settings.py::test_a_whole_number_too_long_to_write_in_the_core_s_file_while_running_keeps_the_values` |
| 34 | 4.09 | `test_processes.py::test_a_program_that_leaves_the_group_on_purpose_is_not_ended` |
| 35 | 4.07 | `test_browser_share.py::test_the_app_writes_only_in_its_own_folder_and_saves_when_asked_to_stop` |
| 36 | 4.05 | `test_host_settings.py::test_crashes_write_nothing_and_turning_on_is_always_acted_on` |
| 37 | 3.72 | `test_debugger.py::test_what_is_read_in_a_recording_can_be_drawn` |
| 38 | 3.64 | `test_host_process.py::test_it_ends_with_2_when_nobody_reads_its_output` |
| 39 | 3.61 | `test_descriptions.py::test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description[m0-p2-dell-2-2026-12-03]` |
| 40 | 3.57 | `test_descriptions.py::test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description[gameplay-2026-12-03]` |
| 41 | 3.52 | `test_plugins.py::test_misbehaving_plugins_do_not_disturb_the_others` |
| 42 | 3.50 | `test_inventory.py::test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot[mac]` |
| 43 | 3.23 | `test_status_bar_recordings.py::test_the_level_reads_45_then_46_through_the_level_up` |
| 44 | 3.22 | `test_conftest.py::test_a_thread_still_running_at_the_end_fails_the_run` |
| 45 | 3.18 | `test_shop_recording.py::test_no_other_recording_shows_an_npc_shop` |
| 46 | 3.18 | `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[leaning-far-browser]` |
| 47 | 3.17 | `test_status_bar_recordings.py::test_the_level_reads_44_then_45_through_the_level_up` |
| 48 | 3.15 | `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[leaning-browser]` |
| 49 | 3.14 | `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[closed-thumb-out-browser]` |
| 50 | 3.12 | `test_host_process.py::test_the_view_is_written_again_when_it_has_not_changed` |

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
pytest with `-n auto --dist worksteal`.

- **The chosen count is 6** (`CHOSEN`; 7 since "The second measurement"). 7 workers were the fastest (141 s); 6 took 151 s, within 10% of that (155 s); 5 took
  182 s. D1 takes the smallest count within 10%.
- It is 5.5 times as fast as main in one process (827 s), over the factor of 4 the plan asks for.
- The tests of the bound now leave the chosen count out, and new cases cover it.
- **Not measured:** two parallel passes at once, and the timing pass during a parallel pass. The runs were made one at a time.

### Step 5. One OpenBLAS thread per worker

The root conftest sets `OPENBLAS_NUM_THREADS=1` in a worker when it is unset. A probe in a throwaway run showed
`PYTEST_XDIST_WORKER` set and NumPy not yet imported when the root conftest loads in gw0 and gw1, and the variable unset in
the controller. `test_cli_openblas.py` and `test_conftest.py` pass with workers.

- **Time.** 151 s with the limit, and 159 s with `OPENBLAS_NUM_THREADS=18`, one run each. So the limit is no slower, which is
  what the plan asks.
- **What the run cannot tell: why.** On this Mac, NumPy and OpenCV both say they were built with Apple's Accelerate, and the
  `.venv` holds no OpenBLAS file, so nothing was found for the variable to act on. The parallel pass of the three
  `tools/test.py` runs took 151 to 152 s, so 8 s is more than those repeats differ, but it is one run, with other system
  programs going than in the run it is compared with.
- **Memory: not measured.** The peak recorded is the controlling process's own, not the workers'.
- The limit stays, for Windows, where NumPy uses OpenBLAS (spec D12). The plan keeps it only if it saves memory, and that is
  still to be shown there.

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
- Mac: 18.9 s on main; 12.1 s on the branch (shared Mac). The parallel list has one of its tests,
  `test_a_whole_number_too_long_to_write_in_the_core_s_file_while_running_keeps_the_values`: 4.37 s, and 4.49 s on main, so
  that one still waits as long as before. The file's total in the parallel run: not measured (under "The Mac's measurements").

#### 6c. The view's keep-alive (spec D6)

- The keep-alive test lowers `KEEP_ALIVE` to 0.2, and `_Collected(views=2)` sets `enough`: 0.41 s on Windows (was 3 s of
  sleep). Removing the keep-alive write makes it fail, at its 10 s limit. The file 10 times with `-n 0`: 16 passed each
  time.
- The stop-request sweep keeps its delays as a named exception: nothing outside the program signals each stage of
  stopping. 0.77 s.
- Mac: 15.5 s on main; 12.4 s on the branch (shared Mac). None of its tests is in the parallel list, so no phase took over
  3.7 s there. The file's total in the parallel run: not measured.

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
- Mac: 34.5 s on main, of which 6.4 s are tests that are timing tests now. The others took 28.1 s on main and 11.4 s on the
  branch (shared Mac). None is in the parallel list; the file's total there: not measured.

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
- Mac, `test_browser_share.py`: 69.5 s on main, 58.1 s on the branch (shared Mac). `test_browser_check.py`: 16.8 s and 15.8 s
  for the tests both have. None is in the parallel list; the files' totals there: not measured.
- The no-share and ignores-port tests take 3.5 s each on the Mac, not the short time expected above.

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
- Mac: 7.0 s on main, 2.0 s on the branch (shared Mac), both for `test_processes.py`; `test_system_help.py` is under 0.1 s.
  None is in the parallel list; the files' totals there: not measured.

#### 6g. The guard's inner runs (kind E)

- Threads that must outlive a test or the session wait on `WITH_RELEASE`'s `RELEASE`, set in `pytest_unconfigure` after
  every check. The inner run lowers `TEST_THREAD_WAIT` or `SESSION_THREAD_WAIT` where that limit is what is shown.
  `DELETE_LATER`'s thread refuses at once (the checks join every thread before they look). The dummy-thread case asserts its
  `asked.wait(5)`. The thrown-away `.join(5)` uses `waiting.held`; the inner MISSES case asserts its join.
- Each check was removed once by hand (per-test still running, per-test refusal, end still running, end refusal): its
  one-process case and its worker case both fail. Restored.
- `test_conftest.py`: 62 passed, 1 skipped, 15.7 s with `-n 0` on Windows.
- Mac: 8.3 s on main; the same tests take 2.2 s on the branch, and its new ones 5.5 s (shared Mac). None is in the parallel
  list; the file's total there: not measured.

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
- Mac, one process, main and then the branch (shared Mac): `test_win_capture.py` 4.5 and 3.1 s, `test_desktop.py` 1.1 and 0.2 s.
  `test_collecting.py`, `test_ui_parts_host.py`, `test_host.py`, `test_engine.py`, `test_subscriptions.py`,
  `test_development.py` and `test_cli_openblas.py` changed by 0.3 s or less.
- **`test_logs.py` became slower:** 2.9 s on main, 5.4 s on the branch. The cause is
  `test_the_game_s_window_found_and_lost_and_its_picture_s_size_are_each_one_line`, 0.95 s before and 3.45 s now.
- The other files of this step take 0.4 s or less each on main and were not run alone on the branch. None of the step's tests
  is in the parallel list; the files' totals there: not measured.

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
- **The split files on the Mac.** Seconds for the whole split test on main, and for its parts on the branch:

  | Test | Main | Parts, in all (shared Mac) | Longest part beside other workers |
  | --- | ---: | ---: | ---: |
  | `test_real_covers_never_give_a_wrong_line` | 61.9 | 68.4 | 5.95 |
  | `test_the_hand_round_a_shortened_name_s_dots_never_gives_a_wrong_line` | 17.8 | 20.6 | 6.61 |
  | `test_a_count_is_never_read_short_with_the_hand_s_shape_given` | 90.1 | 95.5 | 4.10 |
  | `test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot` | 15.2 | 16.6 | under 3.7 |
  | `test_no_drawn_name_with_an_l_or_an_i_reads_as_another_item` | 19.0 | 26.4 | 4.78 |

- **Splitting costs about 15 s of computing in all.** The parts take 23 s more than the whole tests did. The tests of the same
  files that were not split took 4% longer in that run, which accounts for about 8 s.
- **Criterion 9.** In one process, the longest call of these four files that does not read the owner's recordings is 5.9 s
  (shared Mac). Of the tests not split, the longest on main is `test_shop_capital_i.py`'s, at 9.2 s: under the limit of 10 s,
  though 10.6 s beside other workers. The whole branch in one process on the quiet Mac: not measured, as only main was run so.
- The parallel time against step 7: not measured, as no run was made without the splits.
- **8.2.** `test_every_capture_the_repository_names_is_there_and_sorted` takes 0.37 s on main now (19.5 s in the spec), so
  nothing is left to change.
- **8.3.** No ordering was built or timed. By calculation it saves less than the 5 s the plan asks for; see "Where the
  151 s goes".

### Step 9. Windows

- pytest-xdist 3.9.0 and execnet 2.1.2 installed by name in the main `.venv`.
- 16 logical processors: the hook gives 6 workers ("created: 6/6 workers"). The chosen count is the Mac's.
- A probe in workers: `tmp_path` is inside `C:\Temp\leafpeek-tests\run-*\`, and `PYTEST_XDIST_WORKER` is `gwN`.
- Ctrl+Break: the tests that ask a program to stop (`test_processes`, the browser share, `host_process`) ran in workers in
  the full run; no worker crashed or was replaced ("ended without finishing" never printed).
- Both passes: see "Test result".

### Step 10. Final measurement

- `tools/test.py` with 6 workers: 165.0, 164.2 and 165.5 s. **The median is 165 s, so criterion 2 (120 s or less) is not met.**
  The parallel pass takes 151 to 152 s of it and the timing pass 12.4 to 12.6 s.
- The baseline in one process is 827 s, so both passes together are 5.0 times as fast.
- **Not measured:** 5 parallel passes in a row, each beside a second one. The Mac half of criterion 3 is open. All 8 parallel
  passes of the day passed, each on its own.

### Where the 151 s goes

6 workers for 151 s are 906 seconds of worker time. Divided by 6, they go to:

| Part | Seconds of the 151 | How it was found |
| --- | ---: | --- |
| Starting the workers and collecting the tests | about 2 | Runs with 6 workers and no test selected: 1.7 and 2.3 s |
| Workers with nothing left at the end | about 5 | Calculated, see below; no log says when a test ran |
| Tests waiting, not computing | 20 to 28 | One-process runs of 28 files: time less processor time, 169 s in all. The processor time of the 151 s run allows only about 120 s |
| Tests computing slower beside others | about 12 | 41 tests took 12% longer with 6 workers than in one process on the branch |
| Computing, at one-process speed | 104 to 112 | The rest |

**How the end was calculated.** A script plays how pytest-xdist 3.9.0 hands out tests, with each test's time. It gives 230,
189, 158 and 133 s or so for 4, 5, 6 and 7 workers, where 220, 182, 151 and 141 s were measured. The times below are scaled to
the measured ones. They are estimates, good to a few seconds at best.

**How `worksteal` hands out tests.** Each worker first gets one unbroken run of the list, a sixth each. A worker with fewer
than two tests left takes the last half of the longest remaining queue. So slow tests put first all go to the first worker,
which runs them one after another until others take from the end of its queue.

**The largest wait is a web server's stop.** Python's `serve_forever` looks for a request to stop every 0.5 s, so `shutdown()`
takes up to 0.5 s, and about 130 tests pay it. With that interval at 0.02 s, the same 750 tests took 65 s instead of 147 s.

### What would bring `tools/test.py` under 120 s

Ideas 1 and 2 were built afterwards: see "Shorter waits, after the measurements". The estimates were made before that. Estimated time of both passes after each idea, added to the ones above it:

| Idea | 6 workers | 7 workers | How sure | Cost |
| --- | ---: | ---: | --- | --- |
| As it is | 165 | 154 | measured (7: parallel pass only, plus 13 s) | |
| 1. A shorter look for a stop request in the tests' web servers | 150 | 143 | high | A few lines in `tests/conftest.py`; no product change |
| 2. Shorten the waits of the 63 other tests that wait over 0.3 s | 140 | 132 | medium | Careful work in several files, as in step 6; many are the share's `WAIT` of 2 s |
| 3. Slow tests dealt to the front of each worker's share | 139 | 131 | low | A list of slow tests to keep, and an order that depends on the number of workers |

- **4. A shorter timing pass:** perhaps 3 to 5 s. Three tests take 8.3 of its 11.5 s. Fewer repeats make them less reliable.
- **5. Cheaper sweeps:** the capital I sweep reads the font's file again several times for every name (over a third of its
  time under Python's profiler); keeping it would save about 1.5 s. `Font.texts` in `leafpeek/engine/glyphs.py` takes most of the time of the shop sweeps; a faster
  one might save 5 to 10 s, but it is product code, needs an item of its own, and the gain is a guess.
- **Not worth doing:** the slowest tests simply put first (under 1 s by calculation), splitting
  `test_no_item_of_a_recording_is_learned_wrongly` (no gain by calculation: it starts early enough, and its parts would each
  need the state the ones before it reach), and cheaper collecting (about 1 s at most).
- **Conclusion.** With 6 workers, ideas 1 to 5 together come to about 122 to 130 s, or 132 to 135 s without a faster
  `Font.texts`, so nothing found here is expected to reach 120 s. With 7 workers all five come to about 115 to 123 s. D1's rule
  gives 6, so 7 would need the rule changed.
- **Note, after the second measurement:** the new times changed this. D1's rule now gives 7, with no change to the rule. See
  "The second measurement".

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
- `docs/design.md`: section 14.4 says how the suite runs (two passes, the bound on workers, no fixed waits), and the review
  history has an entry. Section 2 keeps no list of packages, so nothing changes there.
- No release note: 6e made no product change. Every row of the plan's table was checked again after the Mac's numbers; nothing
  else was missing.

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

## Checks after the Mac's numbers (2026-12-18)

Only `CHOSEN`, its tests, CONTRIBUTING.md and this round changed. The Mac was shared, so the full suite was **not** run again.

- `test_conftest.py`, `test_tools_test.py`, `test_no_fixed_sleeps.py` and `test_waiting.py`, with `-n 0`: 188 passed, 2 skipped.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## Shorter waits, after the measurements (2026-12-18)

Ideas 1 and 2 of "What would bring `tools/test.py` under 120 s", and the slower log test. No product code changed. The 165 s
result above is from before this work; the new time is in "The second measurement".

### What was built

- **Idea 1.** `tests/conftest.py` lowers the default of `serve_forever`'s `poll_interval` from 0.5 to 0.02 s (`STOP_LOOK`). It
  reaches every server the tests start in their own process. An interval that a caller gives is used as given.
- **The log test.** `test_the_game_s_window_found_and_lost_and_its_picture_s_size_are_each_one_line` was slower because of this
  branch. It waited for the engine to ask for another picture, but looked at the count only after the engine had often asked
  already. It then waited 3 s for the engine's "no picture came". It now counts the pictures the engine finished.
- **Idea 2**, 17 tests (24 cases):

| Tests | Change |
| --- | --- |
| `test_browser_share.py`: refused requests, the app's and the engine's readings, the picture that cannot be read | A reader's question waits 0.1 s (`WAIT`), not 2 s |
| `test_browser_share.py`: a share stopped and started again | The same, and 0.05 s between questions to a stopped share. Closing is now checked with a question of 6 s surely waiting |
| `test_browser_check.py`: no share running, the port ignored | The question gives up after 0.3 s, not 3.5 s |
| `test_browser_check.py`: a refusal after pictures | The pause of 1 s is recorded and checked, not waited out |
| `test_host_settings.py`: two changes in the core's file | The file is looked at every 0.05 s (`CHECKED`) |
| `test_host_process.py`: nobody reads its output | The program writes its view again every 0.2 s (`KEEP_ALIVE`) |
| `test_collecting.py`: a folder never removed, a long text | As many tries, with no time between them (`WAITS`) |
| `test_web_page.py`: each connection state | The client gives up after 0.5 s, not 2 s |
| `test_plugins.py`: the same traceback again | Waits only while a click would not be taken |

### One-process times, in seconds (shared Mac)

| File | Before | With idea 1 | Now |
| --- | ---: | ---: | ---: |
| `test_browser_share.py` | 58.1 | 33.0 | 8.7 |
| `test_web_page.py` | 41.9 | 7.0 | 5.6 |
| `test_browser_check.py` | 22.8 | 10.5 | 3.0 |
| `test_host_settings.py` | 12.1 | | 7.0 |
| `test_host_process.py` | 12.4 | | 11.6 |
| `test_quiet_server.py` | 7.6 | 0.4 | 0.4 |
| `test_logs.py` | 5.4 | | 3.0 |
| `test_run.py` | 5.0 | 3.5 | 3.5 |
| `test_collecting.py` | 4.3 | | 1.5 |

Over nine files of servers and hosts, idea 1 took 147 s to 65 s. The log test itself went from 3.45 to 0.58 s.

### Each changed test still fails with its defect

23 defects were put into the code one at a time, and the tests written for each were run. With 22 of them the tests failed. With
the other, a share that is not running taken as running, they passed: those two tests looked for words that the check's first line always holds. They now look
for "Nothing answers at", and fail with it. The 48 cases changed or near them then passed 10 times in a row with 2 workers.

### Waits left, and why

In the files run again, 36 cases still wait 0.3 s or more, 20 s in all. Seven more, in files that did not change, waited 4 s in
all before. Those that could still be shortened would save less than 3 s together.

- **The limit is what the test shows, and is already short (0.2 to 0.8 s):** stopping the engine, the host, a subscription or
  a window's capture while something is stuck; a plugin that does not end or whose output does not; a thread left running.
- **A connection that stops sending (0.5 s, four tests):** with a shorter limit, a busy computer could close the connection
  before the short body came, and the test would pass without showing anything.
- **Programs starting again after crashes (about 1 s, four tests):** the programs' own start, and a restart delay. A test's
  clock that runs faster would make a slow start look like a plugin that hangs.
- **Product waits of 1 s:** `browser-share` looks for a stop request once a second, since a stop handler may take no lock; and
  a check runs for at least 1 s.
- **Many short steps:** the refused drawings (0.6 s in each of four tests) and the detached program's 1 s window, which
  nothing can signal.

### A possible item of its own

A faster `Font.texts` (`leafpeek/engine/glyphs.py`), where the shop sweeps spend most of their time. It is product code, and the
5 to 10 s it might save is a guess, so it would begin with a measurement.

### Checks

- The 16 test files that changed or start such servers, and `test_waiting.py`, with `-n 0`: 1,159 passed, 3 skipped. The full
  suite was **not** run, as the Mac was shared.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.
- **Not run on Windows:** none of these changes has been tried there yet.

## The second measurement (2026-12-18)

The same Mac, the branch at 75421655 with main at 15590391 merged in. Each run was timed from outside, one after another. No other test run was going,
and the 1-minute load average was 1.0 before the first. Every run ended with exit code 0: 5,472 passed and 115 skipped in the parallel pass, 20 passed
and 2 skipped in the timing pass.

| Run | Seconds | Parallel pass | Timing pass |
| --- | ---: | ---: | ---: |
| `tools/test.py`, 6 workers, three times | 149, 147, 147 | 137, 134, 134 | 11, 12, 12 |
| `tools/test.py`, 7 workers, once | 131 | 118 | 12 |

- **The median is 147 s: 18 s less than before the shorter waits, although the suite has 48 more tests.** Criterion 2 is still not met.
- **Against main:** 827 s in one process, measured the same day with fewer tests, so at least 5.6 times as fast.
- **7 workers** save 16 s more, and are now the chosen count (`CHOSEN`). D1 takes the smallest count within 10% of the fastest:
  the parallel pass took 118 s with 7 workers, so up to 130 s, and 6 workers took 134 s. Before the shorter waits 6 were within
  10%. D1's bound for this Mac is also 7, and already leaves 4 logical processors free with two runs at once.
- **The 7-worker time is from one run.** It was measured again: see "The third measurement".

## Windows, 2026-12-18: the whole run, and options learned from pytest

The branch at 75421655, on the Windows PC, run as `.venv\Scripts\python tools\test.py -q -rf` from its own worktree with
nothing else running beside it.
- 248 s from start to end, with 6 workers: D1's bound on this PC is (16 - 4) // 2 = 6, measured as "created: 6/6 workers".
- The parallel pass: `1 failed, 5253 passed, 317 skipped in 223.42s (0:03:43)`.
- The timing pass: `18 passed, 5 skipped, 5570 deselected in 18.83s`.
- For comparison, the whole suite in one process took 1,016 s the same day (another branch, 5,045 passed).

The failure was `test_tools_test.py::test_every_installed_option_that_takes_a_value_is_known`, 10 times out of 10 alone. Its
cause was pytest-timeout 2.4.0, installed in that `.venv` though nothing requires it. Its options `--timeout`,
`--timeout-method`, `--timeout_method` and `--session-timeout` take a value but were not in the script's fixed list, so a value
after them would have been taken for a path of tests. No test with the shorter waits failed, in either pass.

**The change** (branch `test-speed-options`).
- `tools/test.py` reads each option's `nargs` from the installed pytest's own parser instead of `TAKES_A_VALUE` and
  `MAY_TAKE_A_VALUE`, which are removed (spec D13).
- `read_options` starts `sys.executable -c` in the tree's folder with the run's arguments and environment. pytest's own start
  (`_prepareconfig`) loads the plugins the run loads: installed ones, `-p name`, `-p no:name`, PYTEST_ADDOPTS and the ini
  file's `addopts`.
- An option with several values (`nargs` a number, `*` or `+`) is split as argparse splits it.
- A command line pytest cannot use stops the script with pytest's reason and exit code 4. Examples:
  `-c: error: unrecognized arguments: --no-such-option`, and with `-p no:xdist`, `unrecognized arguments: -n --dist` (the ini
  file's).
- Reading adds 0.35 s to the start (7 runs, 0.35 to 0.37 s), against about 0.43 s for a separate Python started by hand.

**Tests** (`tests/test_tools_test.py`).
- The unit tests get the options from the running session's own parser.
- New:
  - the options read equal the running session's, with its own arguments;
  - `-p no:cacheprovider` leaves out `--cache-show`;
  - a command line that cannot be read gives exit code 4 and pytest's reason;
  - options with 2, `+` and `?` values, and a short option among others (`-xw`);
  - a plugin made in the test, loaded by `-p` or by PYTEST_ADDOPTS, whose `--extra-wait` value names a test file that does
    not exist: both passes run. With the fixed list, the value would have been taken for a path, and the timing pass would
    have failed on it.
- `--cache-show`'s case is skipped when the run leaves the cache plugin out: its value is then a path, as pytest takes it.
- With pytest-timeout still installed, `tools/test.py --timeout 600 tests/test_colours.py` runs both passes, exit 0.
- `-k slto` and `-m timming` still exit 5.

## Failures beside a second run, and their causes (2026-12-18)

Two parallel passes side by side, five times: four pairs passed, and two tests failed in the fifth. Both tests acted before
the plugin was ready. No product code changed.

### The debugger test

`test_with_everything_off_the_debugger_draws_nothing_and_keeps_running` failed in both runs at `assert "debugger" in before`.

- **Cause.** The Debugger's panel holds only events here: `stint_started` and `game_window_found`, both from the first picture.
  The fixture sent that picture at once. When the Debugger was told of events only after it, they never reached it, and its
  panel never came. Waiting longer would not have helped.
- **Evidence.** With 0.3 s put in before the Debugger's subscription, the events were published at 0.018 s and the
  subscription came at 0.307 s. The test failed with the same message and the same two other plugins.
- **A shorter window too.** The engine stores a picture's values before it publishes its events, so the EXP can be drawn before
  the panel. With 0.4 s put in between, the old test failed.
- **Another fault in the same test.** The pictures stopped after the fixture, and 3 s without one count as the game lost. With
  4 s put in before the last step, its last wait failed.
- **Fix.** The fixture sends the first picture once the Debugger is subscribed. The test waits for the Debugger's card, and
  sends the picture again while it waits for the EXP at the end.

The fixture's other test needs no panel. A search of the tests that read a started host's view or send a click found no other
with this fault.

### The browser app test

`test_the_app_writes_only_in_its_own_folder_and_saves_when_asked_to_stop` failed in one run. Its log does not say which of two
waits it was, so the cause below is the likely one, not a proven one.

- **Cause.** The test clicked "Start session" as soon as the first picture came, without looking whether the button was there. A
  click goes to a plugin before a state that is still waiting. Before its first drawing a plugin has no buttons, so the click
  does nothing, though `/send` answered 204.
- **Evidence.** With the thread that writes to the tracker held for 0.5 s after `hello`, the click was written before the first
  state, and the test failed with the same message after 20 s.
- **It did not happen by itself** in 8 runs of the old test at background priority (`taskpolicy -b`).
- **The first picture.** With the share's first three questions answered without a picture and two more failing, it still came
  after about 2 s: the reader asks again.
- **Fix.** The test waits for the "Start session" button before the click, as every other test that clicks it does. Each wait
  has a message of its own.

### Checks

- Each fixed test passes with each delay above that made it fail.
- 30 runs of each under load (3 busy processes and two tests at once, beside another session's 8), and 30 more at
  background priority: all passed.

## The second attempt at five pairs, and its causes (2026-12-18)

Five pairs in a row on 7adcd04f, 22:00 to 22:14, with no other tests beside them. Two runs of the ten had one failure each:
`pair-1-a` and `pair-5-b`. Both tests compared two things made at different moments as if they were made at one. Only tests
changed; no fault in LeafPeek was found.

### The two causes

- **`test_the_line_changes_nothing_else`** (`tests/test_progression_tracker.py`).
  - **Cause.** It starts two sessions one after the other and compares their data. The data holds `started`, the real clock's
    time in whole seconds. The log shows 22:00:39 against 22:00:40, and nothing else different.
  - **Evidence.** With a clock that moves on one second at each look, the old test fails every time, on `started` alone.
  - **Fix.** The clock stands still in the test. All the data is still compared, `started` too.
- **`test_the_example_web_page`** (`tests/test_host.py`).
  - **Cause.** It fetched `/view`, then asked the host for a view and compared the two. The plugins draw in between. The log
    shows only `plugins` different.
  - **Evidence.** With a drawing that differs in each view, the old test fails every time, on `plugins` alone.
  - **Fix.** `view_made_for` (`tests/test_web_page.py`) keeps the view the host made for that very request, and the answer is
    compared with it. It also checks that one view was made.

### What the search covered

- **The real clock's time.** Every use of the clock in `leafpeek/`, `tools/` and `tests/` was listed, and the tests that reach
  each one were read.
- **Two looks at something that changes.** The tests that start a host, an engine, a plugin or another program were read for two
  looks at a view, a snapshot or a file.
- **Acting before a plugin is ready.** The same tests were read for a click or a message sent before a wait. No new one was found.
- **Limits on real time.** The `grep` the task named, and the other comparisons with a clock. Tests marked `timing`, and those
  that run only with `LEAFPEEK_LIVE=1`, were left out.

### Found and changed

"Seen failing" is the old test with the fault put in on purpose. Each changed test passes with the same fault.

| Test | Fault | Seen failing with | Change |
|---|---|---|---|
| `test_web_page.py`, a server bound first answers the view | two views of a running host compared | a drawing that differs in each view | `view_made_for` |
| `test_host_settings.py`, a damaged file is kept as a copy | the new file read as soon as the copy is there; the host writes it after | 1.2 s between the two steps: the file is missing | waits for the view to show the value, which comes after both |
| `test_plugins.py`, three tests that read `hello.json` | the file read as soon as it exists, perhaps half written | the file written in two halves | the `collector` plugin puts the whole file in place |
| `test_clips.py`, captures in one second | the real clock: three names could span three seconds | the moving clock | the clock stands still; the three exact names are checked |
| `test_host.py`, a host without an overlay or a game | no picture sent while waiting for the Debugger; 3 s without one count as the game lost | the Debugger 4 s late | pictures go on until all is there |

### Limits on real time

The nine tests in this table failed with a delay of 1.2 s put in, and pass with it now. Each was also run with the defect it
guards against, and fails then.

| Test | Was | Now |
|---|---|---|
| `test_browser_share.py`, a reader waits for a newer picture | under 1.5 s | under 5 s, and the share is given exactly the 0.5 s wait |
| `test_desktop.py`, a program that never ends | under 0.5 s | no clock: the wait for the program was not given up when the caller had its answer |
| `test_host_process.py`, a message still being handled | under 1.5 s, held 10 s | under 4.5 s, held 30 s |
| `test_subscriptions.py`, a function that never returns | under 1.5 s | under 5 s; the function is held until after the check |
| `test_samples.py`, a slow disk | under 2 s, held 5 s | no clock: the four pictures were read before the first sample was written |
| `test_win_capture.py`, the two `close` tests | under 1 s | under 4 s, against 10 s; and `CLOSE_WAIT` is under 1 s |
| `test_win_overlay_logic.py`, messages without end | under 1 s | under 5 s; held by them, it would never return |
| `test_win_overlay_logic.py`, an early return after a drag | under 1 s of 2 s | under 5 s of 10 s |

**What the two `close` tests no longer show.** A close that took 1 to 4 s by its own work would pass here. The second itself is
measured by the live tests in `tests/platform_contract`, with a real window.

### Looked at and left

| Test | Why |
|---|---|
| `test_host.py`, views of a host that was not started (829 onward) | nothing draws, so nothing changes between two looks |
| `test_browser_share.py`, the app reads a shared Windows picture: two looks at the snapshot | passed with 4 s between them; the value stays |
| `test_logs.py`, the window found and lost | passed with 4 s without a picture |
| `test_host_process.py:104`, under 3 s | takes 0.14 to 0.19 s |
| `test_host.py`, a flood of clicks, under 2.5 s | takes 0.05 to 0.08 s |
| `test_host_settings.py`, a change in the file, under 3.5 s | takes 0.13 to 0.17 s |
| `test_plugins.py`, a plugin that cannot be ended, under 1.8 s | passed with a delay of 1.2 s: about 0.3 s is its own |
| `test_engine.py:97`, `test_host.py:712`, `test_web_page.py` (`< 8`) | 8 s, against something held far longer |
| `test_browser_share.py`, the two limits of 3 s against a wait of 6 s; `test_win_capture.py:238`, 2.5 s of 5 s | more than 2 s to spare |

Some waits that only guard against never ending were 2 or 3 s long. They were lengthened afterwards: see the next section.

### Checks

- The 20 changed tests, 30 times, two runs at once: all passed. 30 times more beside three busy processes: all passed. Other
  test runs were going on this Mac both times.
- Each changed file once in one process (`-n 0`), and `test_plugins.py`, `test_no_fixed_sleeps.py` and `test_os_boundary.py`:
  all passed.
- `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` reports 0 errors.
- The whole suite and the five pairs were not run again here, so criterion 3 is still open.

## Longer guarding waits (2026-12-18)

A wait that only guards against never ending now lasts 10 s or more, so that a stall of a few seconds fails no test. A test that
passes does not wait that long. The waits were found with a search of the calls in `tests/`, defaults and time limits of
connections included, and read one by one.

### Raised

- **22 test files** have longer waits. Where a test holds a thread while it waits for something else, the hold is now 30 s.
- **The grabs in `test_win_capture.py` that must give a picture** wait up to 10 s for it, not 0.2 to 2 s.
- **`test_web_page.py`, a refusal before the body is read:** 15 s, longer than the 10 s after which the server closes a silent
  connection. A server that waits for the body then closes without an answer, and the test fails on that (seen).
- **The `escapes` test plugin's program** now ends by itself after 30 s, not 5 s. The test of the line about a crash waited less
  than those 5 s, so both were raised. With a delay of 6 s the old test failed and the new one passes. With a line that waits
  for the program's output to end, it fails.

### The Debugger's tests

- **Fault.** `test_a_setting_applies_without_a_restart` sent no picture after the fixture, and 3 s without one count as the game
  lost.
- **Evidence.** With 4 s put in at its start, the old test failed, because no area was left.
- **Fix.** Each wait in the two tests that use the `host` fixture sends the picture again (`_drawn`). Both pass with 4 s at the
  start and with 4 s after the first setting is sent. With a setting that never reaches the plugin, the first one fails.

### Left, and why

| Wait | Why |
|---|---|
| 5 s in `conftest.py` for a test's threads to end | a rule of the project, written in `CLAUDE.md` and `CONTRIBUTING.md` |
| 5 s in `test_desktop.py` and `test_settings_window_tools.py` for the opener's threads to end | LeafPeek gives up on a program after 10 s, and a longer wait would reach that |
| 5 s in `closed_without_answer` (`test_web_page.py`) | the server closes any silent connection after 10 s; the tests that lower that to 0.5 s must be told from it |
| `child.wait(5)` and the like in a `finally` | cleaning up: the result is not looked at |
| short waits and grabs that must run out, the 0.3 s `join`, the second for which a detached program must go on | their length is what the test needs |
| `join(1)` in `test_collecting.py` | no thread was started, so it returns at once |
| the two `close` tests, 4 s, and `test_win_capture.py:237`, 5 s | their length is what the test proves |
| `test_win_wgc.py` and `tests/platform_contract` | run only with `LEAFPEEK_LIVE=1`, so they could not be checked here |

### Checks

- Each changed test file once in one process: all passed.
- The eight tests whose meaning changed, 30 times, two runs at once: all passed. They are the two of the Debugger, the three with
  the outside program, the two about a connection's limit, and two grabs at once.
- The first of the Debugger's tests was changed twice more after that. Its first new form looked for the areas before it sent the
  picture, and failed with the 4 s put in. In its final form it passes with them, and both of the Debugger's tests passed 30 times
  again.
- `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` reports 0 errors.
- The whole suite and the five pairs were not run here.

### After the merge of `first-events`

- **Two waits had lost their limit** in `test_plugins.py` (`_changed.wait_for`), so a fault would have hung the run. Both have 10 s
  now. A comparison of all waits with those before this change found no other.
- **The `host` fixture of `test_debugger.py`** no longer waits for the Debugger's subscription, which exists as soon as the host is
  made. Its two tests pass with 0.3 s, and with 4 s, put in before each plugin's program starts. With the subscription made only
  then, as before `first-events`, `test_with_everything_off_the_debugger_draws_nothing_and_keeps_running` fails.
- `test_debugger.py` and `test_plugins.py` passed in full, and the fixture's two tests 30 times.

## The third attempt at five pairs, and its cause (2026-12-18)

Five pairs on 2cfd6e80, 23:05 to 23:20. Every parallel pass failed on one test,
`test_every_capture_the_repository_names_is_there_and_sorted`; no other test failed in those passes. The fix of the second attempt
had written two made-up capture names out whole in `test_clips.py`, and that test takes such names for real captures. They are now
built from parts.

## The third measurement (2026-12-18)

The same Mac, with 7 workers as the default, at 90d3a507 (main at 9e045073 merged in). Every run ended with exit code 0.

| Run | Seconds | Result |
| --- | ---: | --- |
| `tools/test.py`, three times | 142, 131.6, 130 | 5,492 passed, 115 skipped; then 20 passed, 2 skipped |
| the whole suite in one process | 675 | 5,512 passed, 117 skipped |

- **The median is 131.6 s.** Criterion 2 is not met by 12 s. Against main in one process (827 s, with fewer tests) it is 6.3 times as fast.
- **The first run was not on a quiet Mac:** another project's short test run was going when it began.
- **Criterion 9 is met.** In one process, five tests take more than 10 s, the longest 23.7 s, and all five read the owner's recordings.
- **Criterion 3 is met on the Mac,** on e293c413, at the fourth attempt. The first two
  failed, each with two tests that could fail by chance before this item too ("Failures beside a second run, and their causes" and "The second attempt at
  five pairs, and its causes"). Those were fixed, and all tests were searched for the same faults. The third failed
  in every parallel pass on one test, because of a mistake in those fixes ("The third attempt at five pairs, and its cause"); no other test failed in it.
  After the correction, all five pairs were run from the start, with no
  change between them: five times, two parallel passes were started together, and all ten passed, with 5,515 passed and 116 skipped, in 139 to 150 s each. The timing pass also passed beside a parallel pass. `tools/test.py` then
  passed once more on the same commit. Its Windows half is in "Windows, 2026-12-18".

## What the plan or spec got wrong

- Spec D8 and the plan's [User-Visible] row: `browser-app` already printed its address and took `--port 0` (6e).
- Plan 6b's break does not fail the settings tests; a different break does (6b).
- Plan 6d's line numbers were from an older file.
- Step 6b's crashes test stays at 1.6 s, over the plan's "under a second".

## Records changed

None: capabilities.yaml declares no changes, and no taxonomy term or capability record changed.

## Rejections answered

None; this is the first round.
