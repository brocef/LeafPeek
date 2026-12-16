# Spec: make the test suite fast

The request asks for five things: measure first, run in parallel, no fixed sleeps, whatever else the measurement points to,
and documents that say how to run the tests. This spec gives the measurement, judges each proposed change by it, and sets
the target.

Words used below:

- **xdist** is pytest-xdist, a pytest plugin that runs tests in several Python processes at once.
- A **worker** is one of those processes; the **controller** is the pytest process that starts the workers and gathers
  their results.
- A **fixed sleep** is a wait of a set number of seconds (`time.sleep(0.5)`) that does not end when the awaited thing
  happens.
- A **polling loop** checks a condition again and again with a short pause between checks.
- **Setup** and **teardown** are the parts of a test that pytest runs before and after the test's own body (its fixtures);
  **call** is the body.

## Capability changes

None. No player or plugin author can do anything new or different. `capabilities.yaml` declares no change.

One small change to a program's output is planned (decision D8: `leafpeek browser-app` prints the address of its page). It
changes no capability; it is listed under the release notes in the plan.

## Problem

### The measurement (2026-12-15)

One run on the main tree as it was at 20:08, with `.venv/bin/pytest -p no:cacheprovider -q --durations=0 -rs`. The raw
output and the analysis are in the session's scratch folder; the numbers that matter are copied here.

| What | Value |
| --- | --- |
| Result | 3,946 passed, 62 skipped, exit 0 |
| Time pytest reported | 706.98 s (11 min 47 s) |
| Time from start to end, measured outside | 721 s |
| Sum of all listed test times | 701.9 s: call 679.5 s, teardown 20.8 s, setup 1.5 s |
| Machine | Mac, 18 logical processors (6 performance cores, 12 efficiency cores), 128 GB |
| Load average before / after | 4.52 / 5.06 (1-minute) |

**The run was partly disturbed.** Another project's full pytest suite (a worktree named `TCW-169`) ran from 20:09:50 to
20:19:51, about 10 of the 12 minutes, and two short single-file runs started beside it. The load average stayed between 3.0
and 6.2 on 18 logical processors, so the machine was at most about a third busy. Each test runs on one core (see "Where the
time goes"), so a third of the machine busy should change the result little; the total matches the owner's own figure of 12
minutes on a quiet Mac. Step 1 of the plan measures the baseline again, on a quiet machine, before anything changes.

`--durations=0` lists only phases of 0.005 s or more: 1,296 of the about 11,800 phases of the tests that ran. The 701.9 s they add up to is
99.3% of pytest's own time, so what it leaves out does not matter here.

### Where the time goes

1. **Almost all of it is computation inside the test body.** Call is 97% of the total. Setup is 1.5 s for the whole run
   and teardown 20.8 s, of which 13.4 s is six teardowns that wait for programs to end (listed below).
2. **The computation is on one core.** The slowest test, run alone, took 36.8 s of wall time and 35.96 s of processor time
   with 0.68 s of system time, and used at most 140 MB of memory (`/usr/bin/time -l`). So OpenCV and NumPy do not spread it
   over several cores, and running tests side by side should scale with the number of cores.
3. **A few tests hold much of the time.** By test total:

   | Band | Tests | Seconds | Share |
   | --- | ---: | ---: | ---: |
   | 10 s or more | 14 | 230.8 | 33% |
   | 5 to 10 s | 16 | 109.5 | 16% |
   | 1 to 5 s | 114 | 235.1 | 33% |
   | 0.1 to 1 s | 301 | 109.5 | 16% |
   | under 0.1 s | 747 | 16.9 | 2% |

4. **The longest single test sets the floor of a parallel run.** No parallel run can end before its slowest test does:
   32.2 s today (`test_real_covers_never_give_a_wrong_line[windows]`), longer if that test lands on an efficiency core.
5. **The owner's recordings are a third of the time.** The 300 tests marked `owner_data` took 224.5 s. They are skipped
   wherever the recordings are missing (Windows PC, other contributors), so the suite there is already shorter.
6. **Fixed sleeps are a small part of the time.** The tests whose time is mostly waiting on programs or threads
   (`test_plugins.py`, `test_browser_share.py`, `test_host_settings.py`, `test_host_process.py`, `test_conftest.py`,
   `test_processes.py`, `test_browser_check.py`, `test_collecting.py`, `test_logs.py`, `test_ui_parts_host.py`) took about
   130 s in all, and the fixed sleeps and fixed-length waits inside them about 40 to 45 s (6% of the total). Removing them
   matters for the owner's rule and for reliability (a wait that is too short fails under load), much more than for speed.

### The 50 slowest tests

Seconds for setup, call and teardown; "owner" marks tests that read the owner's recordings.

| # | Setup | Call | Teardown | Total | Test | Owner |
| ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | 0.00 | 32.19 | 0.00 | 32.19 | `tests/test_shop_covers.py::test_real_covers_never_give_a_wrong_line[windows]` | |
| 2 | 0.00 | 32.03 | 0.00 | 32.03 | `tests/test_shop_covers.py::test_real_covers_never_give_a_wrong_line[crossover]` | |
| 3 | 0.00 | 23.68 | 0.00 | 23.68 | `tests/test_learning.py::test_no_item_of_a_recording_is_learned_wrongly` | yes |
| 4 | 0.00 | 19.53 | 0.00 | 19.53 | `tests/test_capture_names.py::test_every_capture_the_repository_names_is_there_and_sorted` | yes |
| 5 | 0.00 | 13.78 | 0.00 | 13.78 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[closed-browser]` | |
| 6 | 0.00 | 13.27 | 0.00 | 13.27 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[pointing-browser]` | |
| 7 | 0.00 | 13.02 | 0.00 | 13.02 | `tests/test_inventory.py::test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot[browser]` | |
| 8 | 0.00 | 12.85 | 0.00 | 12.85 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[open-browser]` | |
| 9 | 0.00 | 12.73 | 0.00 | 12.73 | `tests/test_descriptions.py::test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description[auto-session-20261204-105026]` | yes |
| 10 | 0.00 | 12.43 | 0.00 | 12.43 | `tests/test_descriptions.py::test_every_recorded_description_has_a_name` | yes |
| 11 | 0.00 | 12.43 | 0.00 | 12.43 | `tests/test_gains.py::test_the_messages_of_a_recording_are_counted_once[gameplay-2026-12-03]` | yes |
| 12 | 0.00 | 12.22 | 0.00 | 12.22 | `tests/test_inventory.py::test_covered_counts_are_not_read_shorter_and_moved_shops_are_read` | yes |
| 13 | 0.00 | 10.63 | 0.00 | 10.63 | `tests/test_player_shop_capital_i.py::test_no_drawn_name_with_an_l_or_an_i_reads_as_another_item[windows]` | |
| 14 | 0.00 | 10.06 | 0.00 | 10.06 | `tests/test_player_shop_capital_i.py::test_no_drawn_name_with_an_l_or_an_i_reads_as_another_item[crossover]` | |
| 15 | 0.00 | 8.97 | 0.00 | 8.97 | `tests/test_inventory.py::test_a_count_whose_next_digit_the_hand_hides_is_never_read_short[browser]` | |
| 16 | 0.00 | 8.72 | 0.00 | 8.72 | `tests/test_shop_covers.py::test_the_hand_round_a_shortened_name_s_dots_never_gives_a_wrong_line[windows]` | |
| 17 | 0.00 | 8.30 | 0.00 | 8.30 | `tests/test_minimap.py::test_recordings[auto-session-20261204-105026]` | yes |
| 18 | 0.00 | 7.84 | 0.00 | 7.84 | `tests/test_gains.py::test_no_single_missing_picture_changes_the_total` | yes |
| 19 | 0.00 | 7.61 | 0.00 | 7.61 | `tests/test_gains.py::test_the_messages_of_a_recording_are_counted_once[gains-bright-2]` | yes |
| 20 | 0.00 | 7.46 | 0.00 | 7.46 | `tests/test_descriptions.py::test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description[sizes-lg-2026-12-03]` | yes |
| 21 | 0.00 | 7.33 | 0.00 | 7.33 | `tests/test_shop_covers.py::test_the_hand_round_a_shortened_name_s_dots_never_gives_a_wrong_line[crossover]` | |
| 22 | 0.00 | 7.27 | 0.00 | 7.27 | `tests/test_status_bar_recordings.py::test_nothing_is_read_wrongly_when_part_of_the_status_bar_is_covered` | yes |
| 23 | 0.00 | 7.18 | 0.00 | 7.18 | `tests/test_gains.py::test_the_messages_of_a_recording_are_counted_once[gains-bright]` | yes |
| 24 | 0.00 | 6.39 | 0.00 | 6.39 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[closed-mac]` | |
| 25 | 0.00 | 6.10 | 0.00 | 6.10 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[pointing-mac]` | |
| 26 | 0.00 | 5.90 | 0.00 | 5.90 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[open-mac]` | |
| 27 | 0.00 | 2.06 | 3.08 | 5.14 | `tests/test_plugins.py::test_a_run_turned_off_is_silenced_once_its_output_had_its_time` | |
| 28 | 0.00 | 3.08 | 2.04 | 5.12 | `tests/test_plugins.py::test_a_program_outside_the_group_is_left_alone_and_silent` | |
| 29 | 0.00 | 2.58 | 2.54 | 5.12 | `tests/test_plugins.py::test_a_closed_plugin_log_is_not_opened_again` | |
| 30 | 0.00 | 5.09 | 0.00 | 5.09 | `tests/test_minimap.py::test_recordings[sizes-lg-2026-12-03]` | yes |
| 31 | 0.00 | 4.68 | 0.05 | 4.73 | `tests/test_host_settings.py::test_a_change_in_the_file_reaches_the_plugin_once` | |
| 32 | 0.00 | 4.36 | 0.13 | 4.49 | `tests/test_host_settings.py::test_a_whole_number_too_long_to_write_in_the_core_s_file_while_running_keeps_the_values` | |
| 33 | 0.00 | 4.44 | 0.00 | 4.44 | `tests/test_host_process.py::test_it_ends_with_2_when_nobody_reads_its_output` | |
| 34 | 0.00 | 4.10 | 0.00 | 4.10 | `tests/test_descriptions.py::test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description[m0-p2-dell-2-2026-12-03]` | yes |
| 35 | 0.00 | 4.08 | 0.00 | 4.08 | `tests/test_processes.py::test_a_program_that_leaves_the_group_on_purpose_is_not_ended` | |
| 36 | 0.00 | 4.06 | 0.00 | 4.06 | `tests/test_debugger.py::test_what_is_read_in_a_recording_can_be_drawn` | yes |
| 37 | 0.00 | 2.18 | 1.86 | 4.04 | `tests/test_browser_share.py::test_the_app_writes_only_in_its_own_folder_and_saves_when_asked_to_stop` | |
| 38 | 0.00 | 3.90 | 0.08 | 3.98 | `tests/test_host_settings.py::test_crashes_write_nothing_and_turning_on_is_always_acted_on` | |
| 39 | 0.00 | 3.94 | 0.00 | 3.94 | `tests/test_descriptions.py::test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description[gameplay-2026-12-03]` | yes |
| 40 | 0.00 | 3.86 | 0.00 | 3.86 | `tests/test_inventory.py::test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot[mac]` | |
| 41 | 0.00 | 3.57 | 0.00 | 3.57 | `tests/test_plugins.py::test_misbehaving_plugins_do_not_disturb_the_others` | |
| 42 | 0.00 | 3.53 | 0.00 | 3.53 | `tests/test_status_bar_recordings.py::test_the_level_reads_45_then_46_through_the_level_up` | yes |
| 43 | 0.00 | 3.45 | 0.00 | 3.45 | `tests/test_items.py::test_a_count_drawn_over_a_cleared_kept_picture_is_read` | |
| 44 | 0.00 | 3.36 | 0.00 | 3.36 | `tests/test_status_bar_recordings.py::test_the_level_reads_44_then_45_through_the_level_up` | yes |
| 45 | 0.00 | 3.34 | 0.00 | 3.34 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[leaning-browser]` | |
| 46 | 0.00 | 3.31 | 0.00 | 3.31 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[leaning-far-browser]` | |
| 47 | 0.00 | 3.28 | 0.00 | 3.28 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[closed-thumb-out-browser]` | |
| 48 | 0.00 | 3.21 | 0.00 | 3.21 | `tests/test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[pointing-thumb-browser]` | |
| 49 | 0.00 | 3.21 | 0.00 | 3.21 | `tests/test_conftest.py::test_a_thread_still_running_at_the_end_fails_the_run` | |
| 50 | 0.00 | 3.16 | 0.00 | 3.16 | `tests/test_shop_recording.py::test_no_other_recording_shows_an_npc_shop` | yes |

### Time per test file

The 30 files that take the most time, which together hold 98% of it (the other 66 files take 0 to 0.8 s each).

| File | Tests listed | Setup | Call | Teardown | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| `tests/test_shop_covers.py` | 57 | 0.0 | 116.0 | 0.0 | 116.0 |
| `tests/test_pointer_hand.py` | 56 | 0.0 | 111.5 | 0.0 | 111.5 |
| `tests/test_descriptions.py` | 90 | 0.0 | 49.4 | 0.0 | 49.4 |
| `tests/test_inventory.py` | 16 | 0.0 | 39.9 | 0.0 | 39.9 |
| `tests/test_gains.py` | 4 | 0.0 | 35.1 | 0.0 | 35.1 |
| `tests/test_plugins.py` | 39 | 0.0 | 25.0 | 9.9 | 34.9 |
| `tests/test_browser_share.py` | 16 | 0.0 | 23.5 | 6.2 | 29.7 |
| `tests/test_minimap.py` | 53 | 0.0 | 29.1 | 0.0 | 29.1 |
| `tests/test_player_shop.py` | 74 | 0.0 | 26.3 | 0.0 | 26.3 |
| `tests/test_learning.py` | 4 | 0.0 | 23.7 | 0.0 | 23.7 |
| `tests/test_player_shop_capital_i.py` | 3 | 0.0 | 20.7 | 0.0 | 20.7 |
| `tests/test_capture_names.py` | 1 | 0.0 | 19.5 | 0.0 | 19.5 |
| `tests/test_host_settings.py` | 29 | 0.0 | 17.1 | 1.0 | 18.1 |
| `tests/test_host_process.py` | 13 | 0.0 | 15.7 | 0.0 | 15.7 |
| `tests/test_status_bar_recordings.py` | 14 | 0.0 | 14.6 | 0.0 | 14.6 |
| `tests/test_status_bar.py` | 90 | 0.0 | 12.0 | 0.0 | 12.0 |
| `tests/test_sizes_recording.py` | 5 | 0.0 | 10.8 | 0.0 | 10.8 |
| `tests/test_conftest.py` | 7 | 0.0 | 8.2 | 0.0 | 8.2 |
| `tests/test_browser_recordings.py` | 15 | 0.0 | 7.4 | 0.0 | 7.4 |
| `tests/test_processes.py` | 12 | 0.0 | 6.8 | 0.0 | 6.8 |
| `tests/test_browser_check.py` | 9 | 0.0 | 2.7 | 3.5 | 6.2 |
| `tests/test_shop_recording.py` | 4 | 0.0 | 5.5 | 0.0 | 5.5 |
| `tests/test_investigate.py` | 6 | 0.0 | 5.0 | 0.0 | 5.0 |
| `tests/test_debugger.py` | 4 | 0.3 | 4.2 | 0.2 | 4.7 |
| `tests/test_shop.py` | 29 | 0.0 | 4.6 | 0.0 | 4.6 |
| `tests/test_win_capture.py` | 16 | 0.0 | 4.5 | 0.0 | 4.5 |
| `tests/test_items.py` | 5 | 0.0 | 4.2 | 0.0 | 4.2 |
| `tests/test_collecting.py` | 12 | 0.0 | 4.0 | 0.0 | 4.1 |
| `tests/test_host.py` | 38 | 0.0 | 3.5 | 0.0 | 3.5 |
| `tests/test_logs.py` | 14 | 0.0 | 2.7 | 0.0 | 2.7 |

### Teardowns of one second or more

| Seconds | Test | What it waits for |
| ---: | --- | --- |
| 3.08 | `test_plugins.py::test_a_run_turned_off_is_silenced_once_its_output_had_its_time` | the `escapes` stand-in's programs ending when the fixture closes the plugins |
| 2.54 | `test_plugins.py::test_a_closed_plugin_log_is_not_opened_again` | the same |
| 2.04 | `test_plugins.py::test_a_program_outside_the_group_is_left_alone_and_silent` | the same |
| 2.00 | `test_plugins.py::test_drawings_sent_without_a_pause_are_held_back` | the `flood` stand-in ending |
| 1.87 | `test_browser_share.py::test_the_app_reads_the_share_s_pictures_as_a_browser_s` | the browser app ending |
| 1.86 | `test_browser_share.py::test_the_app_writes_only_in_its_own_folder_and_saves_when_asked_to_stop` | the same |

"What it waits for" is read from the tests; step 6 of the plan confirms each before changing it.

### Fixed sleeps in `tests/` today

`grep -rn "time\.sleep" tests --include=*.py` finds 93 lines (the request's 77 was an earlier count). Sorted into kinds
(a first sort, from reading each site; each is confirmed when it is changed):

| Kind | Where (file: lines) | Count |
| --- | --- | ---: |
| **A. Polling helpers** (`until`, `wait_for`, `_wait`, `wait_until` and loops like them, 5 to 100 ms a turn) | `test_plugins.py`: 51, 63, 127, 142, 177, 368, 401, 422, 440, 856; `test_processes.py`: 37, 46, 261, 265, 312, 320; `test_host_settings.py`: 44; `test_host.py`: 159; `test_desktop.py`: 156; `test_settings_window_tools.py`: 82; `test_ui_parts_host.py`: 215, 232, 296; `test_logs.py`: 365, 393, 397, 420; `test_development.py`: 1013, 1023, 1057; `test_browser_share.py`: 91; `test_cli_openblas.py`: 165; `test_subscriptions.py`: 19; `test_win_wgc.py`: 43; `test_win_capture.py`: 157 | 35 |
| **B. "Nothing happens" windows**: wait, then check that something did not happen | `test_host_settings.py`: 247, 303; `test_plugins.py`: 210, 597, 607, 609, 683, 694, 696, 858; `test_browser_share.py`: 272; `test_logs.py`: 399 | 12 |
| **C. Padding for readiness**: wait so that something has probably started or arrived | `test_browser_share.py`: 206, 249, 268; `test_plugins.py`: 678; `test_win_capture.py`: 238, 307, 309, 313; `test_win_wgc.py`: 109 | 9 |
| **D. Time passing is the behaviour** | `test_host_process.py`: 208 (a sweep of delays), 305 (`KEEP_ALIVE + 1`); `test_subscriptions.py`: 87 (a slow handler); `test_win_capture.py`: 69 (a stand-in's slow stop), 325 (a slow factory) | 5 |
| **E. Inner pytest runs of the guard's own tests** (code in strings) | `test_conftest.py`: 188, 206, 221, 258, 278, 284, 314 | 7 |
| **F. Programs that must keep running until ended** (`time.sleep(60)` and the like, in stand-in programs) | `test_processes.py`: 54, 57, 88, 122, 138, 152, 154, 173, 238, 298, 305; `test_system_help.py`: 15; `tests/plugins/`: `stubborn/main.py` 5, `deaf/main.py` 4, `orphans/main.py` 23, 29, 37, `escapes/main.py` 29, 38, `forks/main.py` 7 | 20 |
| **G. Live tests** (`tests/platform_contract/`, run only with the game open) | `test_contract.py`: 81; `test_win_overlay.py`: 305, 346, 394; `test_win_own_window.py`: 64 | 5 |

Fake clocks (`tests/fakes.py:23`, `clock.sleep` in `test_collect.py` and `test_record_and_doctor.py`) only move a number
forward and wait for nothing; they are not fixed sleeps.

### Fixed waits in the product code the tests wait on

| Where | What | Decision |
| --- | --- | --- |
| `leafpeek/host/settings.py:441-454`, `CHECKED` | A settings file is looked at most once a second, and a change is taken only when two looks agree. The 2.5 s sleeps in `test_host_settings.py:247,303` exist to outlast two looks. | Keep the behaviour. Add a count of looks the test can wait on (D5). |
| `leafpeek/host/process.py:36,193`, `KEEP_ALIVE` | The view is written again after 2 s even if unchanged. `test_host_process.py:305` sleeps 3 s to see it. | Keep the behaviour. Let the test give the clock (D6). |
| `leafpeek/host/plugins.py:377-378` | While a run is being ended, a loop checks every 20 ms whether it has stopped. | Change to waiting on the run's own end (an Event), since the run already knows when it ends. Saves up to 20 ms a close; done for the rule, not the time. |
| `leafpeek/host/plugins.py:289` | A pause after each message from a plugin that sends without pausing. | Keep: a deliberate brake on a plugin, the behaviour `test_plugins.py:210` checks. |
| `leafpeek/host/plugins.py:51,55`, `PATIENCE`, `ENDED_WAIT` | How long a plugin has to end before it is ended, and how long an ended run is waited for. | Keep: these are limits, and they end early when the plugin ends. The teardowns above are long because stand-ins ignore the request to stop on purpose (D7). |
| `leafpeek/host/host.py:262`, `leafpeek/host/process.py:193`, `leafpeek/engine/loop.py:125,256` | `Event.wait(interval)`: a step at least every interval, at once when woken. | Keep: they already end on the event. |
| `leafpeek/tools/browser_app.py:43`, `leafpeek/tools/browser_check.py:209,245`, `leafpeek/tools/browser_share.py:225` | Fixed sleeps in the browser tools. | Step 7 of the plan reads each; a test that waits on one gets an event, the others are noted with their reason. |
| `leafpeek/frames/replay.py:88`, `leafpeek/tools/capture_loop.py:92` | Pacing a replay or a capture loop to real time. | Keep: the pacing is the behaviour; tests already pass a fake clock. |

## Goals

1. The full suite on a quiet Mac finishes in **2 minutes or less** (from 707 s; about a sixth), in two passes: the
   parallel pass and the timing pass (D3), counted together.
2. It passes **5 times in a row** in parallel on the Mac, and once in parallel on the Windows PC.
3. **No fixed sleeps in `tests/`**, kept so by a test that fails on a new one; the few real exceptions are named in that
   test with their reasons.
4. The guard in `tests/conftest.py` works in every worker and is not loosened: a refusal, a thread left after a test, and a
   thread or refusal after the last test each still fail the run, now also when they happen in a worker.
5. Timing tests are decided by the code's own speed, not by other workers.
6. CONTRIBUTING.md, AGENTS.md and the implement rule in `.tcw/tcw-config.yaml` say how to run the tests, on Mac and on
   Windows.

### How the 2-minute target was set

- The summed time after this work: 702 s, less about 40 s of fixed waits, is about 660 s of work.
- On this Mac, 8 workers on 6 performance and 2 efficiency cores give roughly 7 performance-core equivalents
  (an efficiency core does about half the work of a performance core, an assumption step 3 checks): 660 / 7 is about 95 s.
- Starting the workers (each imports NumPy, OpenCV and LeafPeek) and the uneven end of the run add perhaps 10 to 15 s.
- The timing pass is about 11 tests, a few seconds.
- So about 110 s is expected at 8 workers, and less with more. **2 minutes** is the target; it is missed only if the
  parallel run scales much worse than the measurement says, which step 3 shows early.

## Non-goals

- Making any one test cheaper by changing what it checks. The recording sweeps (`test_shop_covers.py`,
  `test_pointer_hand.py` and the like) keep every case; they may only be split into more pieces (D9).
- A quick set of tests for development (decision D10 says why not).
- Sharing one started program across tests (D11).
- Changing the guard's limits (`TEST_THREAD_WAIT`, `SESSION_THREAD_WAIT`) or what it refuses.
- Running the suite on a server, or splitting it across machines.
- Live tests in `tests/platform_contract/` (kind G): they run only with the game open and the owner present; their sleeps
  are listed as exceptions for now, and a later item may replace them.
- Other projects' suites that share the machine.

## Design

### D1. pytest-xdist, on by default

- `pytest-xdist` joins the `dev` extra in `pyproject.toml`, pinned to one version as the other dependencies are.
- `addopts` gets `-n <count>` and `--dist worksteal`. "worksteal" lets an idle worker take tests queued for a busy one,
  which suits a suite where 30 tests take half the time.
- **The default count** is chosen in plan step 3 from measured runs at 4, 6, 8, 12 and 18 workers: the smallest count
  within 10% of the fastest, and never more than the machine's logical processors less 4, so that the owner's game and
  desktop keep room (the owner has found that more than two suites at once lag the Mac). It is a fixed number, not
  `auto`, so the run behaves the same on every machine; the documents say how to choose another with `-n`.
- `-n 0` runs everything in one process, as today (for a debugger, or for one test).
- A command-line `-n` overrides the one in `addopts`, since pytest reads `addopts` first.

**Why on by default:** every agent and the owner run the plain command today. A default that needs a flag would be
forgotten, and the whole saving lost.

### D2. The guard in every worker, and its late findings reach the controller

What already works per worker, since each worker is a process that loads both `conftest.py` files:

- `pytest_configure` (`tests/conftest.py:252-293`) installs the write guard in each worker.
- `_guard` (`tests/conftest.py:296-316`) is a session fixture, so it is set up once in each worker.
- `_nothing_refused` (`tests/conftest.py:329-347`) runs after each test in the worker that ran it, and fails that test.
- `REFUSED` and `_reported` (`tests/conftest.py:99-100`) are per process, so each worker counts its own.

What does not, and must change:

- `pytest_sessionfinish` (`tests/conftest.py:353-367`) sets `session.exitstatus = 1` and prints. In a worker, neither
  reaches the person: as far as xdist's source shows, the controller decides the run's exit code from the test reports, and
  a worker's printed output is not shown. **A late thread or refusal in a worker would then pass silently.** Plan step 2
  shows this with an inner run before fixing it.
  - The fix: in a worker, the same check also puts what it found into `config.workeroutput` (the dictionary xdist sends from
    a worker to the controller when the worker ends). The controller reads it in `pytest_testnodedown`, prints it, and sets
    the exit status to 1, as a single-process run does today.
  - That xdist's worker-side `pytest_sessionfinish` sends `workeroutput` after this project's own `pytest_sessionfinish` runs
    (it is a wrapper around the hook) is an assumption that plan step 2 checks first, with an inner run.
- **The controller's own threads.** The controller loads `tests/conftest.py` too, so its `pytest_sessionfinish` joins every
  thread there. xdist's controller talks to workers through execnet, whose threads are started outside Python's threading
  module, so they should not be listed (and dummy threads are passed over, `tests/conftest.py:319-323`). This is also an
  assumption step 2 checks; if execnet's threads are listed, the controller passes over only threads whose names xdist or
  execnet give, named one by one, and the test of the guard shows that a thread of the test's own is still caught.
- `tests/test_conftest.py` gets inner runs with `-n 2` that prove each of the three failures above in a worker.

**Temporary folders per worker** need no change, from reading the code: the controller's `pytest_configure` chooses this
run's folder (`tests/conftest.py:262-274`) and puts it in `TMPDIR`, `TEMP` and `TMP`; workers inherit that, find it outside
the home folder and use it as it is, so only the controller clears old runs (`_clear_old_runs`). xdist gives each worker its
own base folder below the controller's (`popen-gw0`, `popen-gw1`, ...), and `ALLOWED` (`tests/conftest.py:283`) is taken
from each worker's own base. Step 2 confirms this on the Mac and step 9 on Windows.

**The worktree check** (root `conftest.py`) needs no change: workers inherit `PYTHONPATH` from the controller, and each
worker runs the same check in its own `pytest_configure`.

### D3. Timing tests: a pass of their own

The tests whose result depends on how fast the machine is:

| Test | What it asserts |
| --- | --- |
| `test_shop_recording.py::test_one_frame_takes_less_than_50_ms` | median frame under 50 ms |
| `test_status_bar_recordings.py::test_one_frame_takes_less_than_50_ms` | median frame under 50 ms |
| `test_status_bar.py::test_a_name_of_identical_letters_is_refused_quickly` | each reading under 50 ms |
| `test_minimap.py::test_speed` | under 5 ms a picture |
| `test_minimap.py::test_titles_read_back_when_every_gap_is_one_that_letters_and_words_share` | under 50 ms a title |
| `test_descriptions.py` (the test at line 220) | fastest of several under 50 ms |
| `test_scrolling.py` (the test at line 165) | fastest of several under 2 s |
| `test_game_tables.py::test_lookups_are_quick` | under 0.1 ms a lookup |
| `test_plugins.py` (the tests at lines 118, 360 and 410) | slowest step under 0.25 s or 0.1 s while a plugin misbehaves |

Plan step 4 confirms the list by searching for every `perf_counter`, `process_time` and `monotonic()` difference compared
with a number.

- Each gets a new marker, `timing`, registered in `pyproject.toml`.
- When the run has workers, `tests/conftest.py` leaves `timing` tests out at collection and the run's summary ends with one
  line naming how many were left out and the command for them.
- **The timing pass** is `.venv/bin/pytest -m timing -n 0`: one process, nothing else of this suite beside it.
- Where a timing test takes a single measurement, it takes the fastest of several (at least 5) after one unmeasured warm-up,
  keeping its limit. The fastest is the measurement least changed by other programs on the machine. Tests that already take
  a median of many frames keep the median. The limits stay as they are.

**Why not CPU time instead of wall time:** on this Mac a process may run on an efficiency core at about half speed, and CPU
time grows with it, so CPU time would not stop load from deciding the result either. **Why not one worker for all timing
tests** (xdist's `--dist loadgroup`): the other workers would still load the machine while they run.

### D4. No fixed sleeps, and a test that keeps it so

Each kind from the table above, and what replaces it. "Registered before the work starts" means the test sets up what it
waits on (an Event, a queue, a pipe, a count read beforehand) before it causes the thing, so that it cannot miss it.

| Kind | Replacement |
| --- | --- |
| A. Polling helpers | Each waits on what the code under test already signals: an Event or Condition, a queue, a line read from a program's output, `Popen.wait`, `Thread.join`, or a count of messages. Where the code gives no signal, a small one is added to the code (an Event set or a count raised where the thing happens). Polling stays only where nothing can signal (a file written by a program not ours, a process's end on Windows through `alive`); it then goes through one helper (below). |
| B. "Nothing happens" windows | Wait for the code's own sign that it has handled the input (a count of looks, steps or lines read, raised after the handling), then check that nothing happened. |
| C. Padding for readiness | Wait for the sign of readiness itself: the server has the request (a count of waiting readers), the thread has started (an Event it sets), the session exists. |
| D. Time passing is the behaviour | A clock the test controls, given to the code, moved past the limit; the test then waits on the event that follows (the view written again). Real time stays only where the test is about a real blocked thread outlasting a real limit; it is then a named exception with the shortest wait that proves it. |
| E. Inner runs of the guard's own tests | A thread that must outlive its test or the session waits on an Event set by an inner hook that runs after the check (`pytest_sessionfinish` with `trylast`, or a later fixture), not on a number of seconds. Where the check's own time limit is what is shown (`TEST_THREAD_WAIT`, `SESSION_THREAD_WAIT`), the inner run lowers the limit, as it already does, and the thread waits on an Event that is set only after it. |
| F. Programs that must keep running until ended | Block on something that ends with the test: reading standard input to its end (it ends when the test, or its process, goes), or `threading.Event().wait()` with no limit where the program is ended by the test. A program that must outlive its parent on purpose, with a bounded life (`escapes`), keeps a bounded wait and is a named exception. |
| G. Live tests | Named exceptions for now (non-goal). |

**The one polling helper.** `tests/waiting.py` holds `until(condition, seconds, why)`: it checks `condition` every 20 ms
and fails the test with `why` after `seconds`. Every remaining poll uses it, and `why` says what it waits for and why no
event exists. It is the only place in `tests/` allowed to call `time.sleep`.

**The check.** `tests/test_no_fixed_sleeps.py` reads every `.py` file under `tests/` as text and fails on any line with
`time.sleep(`, `asyncio.sleep(`, `from time import sleep` or `Event().wait(` followed by a number, unless the file and line
text are in its list of exceptions, each with its reason. Text, not Python's syntax tree, so that it also finds sleeps in
code held in strings (kinds E and F). The exceptions list starts with `tests/waiting.py`, the live tests and the named ones
from kinds D and F, and must not grow without a reason written beside the entry.

**Time limits as safety nets.** Every wait has a limit; reaching it fails the test with a message saying what did not
happen. Limits are generous (10 s or more for things that take milliseconds) because they cost nothing when things work.

### D5. The settings file's looks

`leafpeek/host/settings.py` gains a count of completed looks on each settings file, raised in `check` after the file is
read (`leafpeek/host/settings.py:447`), and the host lets a test wait for it to pass a number (a Condition). The two
"nothing happens" tests then set `CHECKED` low with `monkeypatch`, read the count, write the file, wait until two more
looks are done, and check. This keeps the behaviour (a change is taken only when two looks agree) and takes the tests from
2.5 s each to well under a second.

### D6. The view's keep-alive

`leafpeek/host/process.Process` takes its clock as an argument (default `time.monotonic`), as `capture_loop.py` and
`replay.py` already do. `test_the_view_is_written_again_when_it_has_not_changed` gives a clock it moves past `KEEP_ALIVE`
and waits for the second view on an Event its collector sets when it receives one. From 3.1 s to about 0.1 s.

### D7. The long teardowns

The plugin stand-ins that ignore a request to stop do so because some tests are about that. Where a test is not about it
(step 6 reads each), the stand-in is asked to end in a way it obeys (closing its standard input, or a file the test makes),
so the fixture's close returns at once. Where it is about it, the test keeps the wait and lowers `PATIENCE` with
`monkeypatch`, which the tests already do for other limits (for example `test_host_process.py:316`). Expected: most of the
13.4 s.

### D8. No guessed free ports

`free_port()` in `tests/test_browser_share.py:69-72` asks the system for a free port, closes it, and gives it to a program,
which may find it taken by then: rare in one process, likelier with many workers. `tests/test_browser_check.py:117-120`
does the same to name a port where nothing listens, which another worker may start listening on meanwhile; there the test
keeps the socket bound, without listening, until the check is done, so connections to it are refused and nobody else can
take it. For the programs, the program is started with `--port 0` (the system chooses) and prints the address it listens on as its
first line; the test reads that line. `leafpeek browser-app` already accepts `--port` (`leafpeek/tools/browser_app.py:22`)
and prints a line when ready (`browser_app.py:41`); that line gains the address. Step 7 checks whether `browser-check` needs
the same.

No test uses a fixed port today: the sweep (`grep` for `bind(`, `port=` with a number and `:NNNN` in `tests/`) found only
port 0 and `free_port`.

### D9. Split the longest tests

The longest test sets the end of a parallel run. Tests over 8 s whose cases are independent are split, with
`pytest.mark.parametrize`, into pieces of about 4 s each, keeping every case:

| Test | Seconds | How it splits |
| --- | ---: | --- |
| `test_shop_covers.py::test_real_covers_never_give_a_wrong_line[windows, crossover]` | 32.2, 32.0 | by slices of its sample of names and prices |
| `test_pointer_hand.py::test_a_count_is_never_read_short_with_the_hand_s_shape_given[*-browser]` | 12.9 to 13.8 | by slices of its counts or places |
| `test_inventory.py::test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot[browser]` | 13.0 | the same |
| `test_descriptions.py::test_every_recorded_description_has_a_name` | 12.4 | by slices of the recorded descriptions |
| `test_player_shop_capital_i.py::test_no_drawn_name_with_an_l_or_an_i_reads_as_another_item[*]` | 10.6, 10.1 | by slices of its names |
| `test_shop_covers.py::test_the_hand_round_a_shortened_name_s_dots_never_gives_a_wrong_line[*]` | 8.7, 7.3 | by slices |

Tests that carry state from one frame to the next (`test_learning.py::test_no_item_of_a_recording_is_learned_wrongly`,
23.7 s; `test_gains.py`, the recording sweeps of `test_descriptions.py` and `test_minimap.py::test_recordings`) are not
split: a slice would not start from the state the whole run reaches. They are owner-data tests and run only on the owner's
Mac. `test_capture_names.py::test_every_capture_the_repository_names_is_there_and_sorted` (19.5 s) is looked at in step 8
to find what takes the time; it is changed only if that is repeated work, not what it checks.

With `worksteal`, the long tests that remain should start early: xdist hands tests out in collection order, so step 8 also
compares the run with and without moving the slowest files first (`pytest_collection_modifyitems` ordering by a short list
of files in `tests/conftest.py`). It is kept only if it saves 5 s or more.

### D10. No quick set

A quick set (for example `-m "not slow"`) would save at most the time of the slowest tests, about 30 to 40 s of a run
expected near 100 s, and it adds a second "it passes" that can hide a failure until merge. People already run one file
when they want speed. Revisit only if the parallel run misses the 2-minute target.

### D11. No shared started programs

Tests that start programs (`test_host_process.py`, `test_host_settings.py`, `test_plugins.py`, `test_processes.py`,
`test_browser_share.py`) total about 105 s, mostly in waits that D4 to D7 remove, and in a parallel run they overlap with
the computation-heavy tests. Sharing a program across tests would make each test depend on what the one before left
behind, for a few seconds at most.

### D12. Native thread limits in workers

Each worker imports NumPy, whose OpenBLAS starts one thread per logical processor, and each such thread reserves memory
(about 480 MB in all for 16 threads on Windows, `leafpeek/cli.py:48-53`). With 8 or more workers that is several
gigabytes reserved for arithmetic the tests do not use. The root `conftest.py` sets `OPENBLAS_NUM_THREADS=1` in a worker
when it is not already set, before anything imports NumPy (the root conftest runs first, `conftest.py:1-12`).

- That xdist sets `PYTEST_XDIST_WORKER` before a worker loads the conftest files is an assumption step 5 checks.
- `tests/test_cli_openblas.py` builds its own environment for each case without the variable
  (`tests/test_cli_openblas.py:27-29`), so its checks are unchanged; step 5 confirms it passes.
- Kept only if the run is no slower; the memory saved is measured with `/usr/bin/time -l` on the controller's process group.

OpenCV's own thread count is left alone: the slowest test runs on one core already (Problem, item 2).

### Decisions on Codex's 12 ideas

| # | Idea | Decision | Why |
| ---: | --- | --- | --- |
| 1 | pytest-xdist, start with 4 to 8 workers, target 3 to 6 minutes | **Accepted, target tightened** | The measurement shows one-core work that splits well; 2 minutes is reachable (Goals). Worker count measured in step 3 (D1). |
| 2 | The guards per worker and controller; the session check may catch xdist's threads | **Accepted** | The real gap is that a worker's late findings never reach the exit code (D2). The thread question is checked first in step 2. |
| 3 | Every mutable resource private per test; per-worker temporary folders; check Windows folders | **Accepted, narrowed** | Reading the code shows the temporary folders already work per worker (D2). The one shared resource found is the guessed port (D8). The repository itself is writable by tests; the sweep found no test writing in it, and step 2 adds no new guard for it (non-goal: the guard is not changed). |
| 4 | One BLAS/OpenMP thread per worker; an OpenCV thread limit | **Narrowed** | OpenBLAS to 1 for memory, kept if no slower (D12). No OpenCV limit: the work is on one core already. |
| 5 | Replace readiness sleeps with observable completion | **Accepted** | D4, kinds A to C. The owner's rule. |
| 6 | Controlled clocks for timeouts and debounce | **Accepted for `KEEP_ALIVE`; narrowed for settings** | `KEEP_ALIVE` gets a clock (D6). The settings files are better served by a count of looks plus a lowered `CHECKED` (D5), since the host's own thread decides when to look. |
| 7 | Explicit child-program readiness and cleanup | **Accepted, mostly done already** | Programs are started with `stoppable=True` and stopped through `Child.ask_to_stop` (CLAUDE.md). What remains is the readiness padding (kind C) and stand-ins that sleep (kind F). |
| 8 | System-chosen ports; a serial phase for exclusive resources | **Port part accepted** (D8). **Serial phase only for timing tests** (D3) | No test needs the desktop or another exclusive resource outside the live tests, which are skipped. |
| 9 | Frame-time tests in their own quiet pass, with warm-up and repeats | **Accepted** | D3. Limits unchanged. |
| 10 | Measure setup, call and teardown; compare worker counts; balance scheduling | **Accepted** | Done here (Problem) and in step 3; balancing by splitting (D9) and `worksteal` (D1). Session fixtures cost 1.5 s in all, so their running once per worker does not matter. |
| 11 | Make test-owned threads stop promptly; do not lower the guard's limits | **Accepted** | Part of D4 and D7; the guard's limits stay (non-goal). |
| 12 | The hardest sleeps: guard self-tests, `KEEP_ALIVE`, settings waits, delayed simulated work | **Accepted, with the plans above** | Guard self-tests: kind E. `KEEP_ALIVE`: D6. Settings: D5. `test_host_process.py:208` (the sweep of delays between closing input and asking to stop): the delays are the behaviour, a list of times at which the request arrives; they become a named exception unless step 6 finds an event at each stage of stopping to wait on instead. |

## Acceptance criteria

1. **Baseline.** The plan's step 1 records a new baseline from a quiet machine (no other `pytest` process during the run,
   checked every 20 s), in the implement round, with the same command as above.
2. **Time.** On a quiet Mac, `.venv/bin/pytest` (the parallel pass) and `.venv/bin/pytest -m timing -n 0` (the timing
   pass) together take 120 s or less from start to end, measured outside pytest, on the median of 3 runs.
3. **Repeated passes.** The parallel pass passes 5 times in a row on the Mac with no change between runs, and both passes
   pass once on the Windows PC with `.venv\Scripts\pytest`.
4. **No fixed sleeps.** `tests/test_no_fixed_sleeps.py` passes, and fails when a line `time.sleep(1)` is added to any test
   file (shown by a case inside it that runs its check on a temporary file). Its exception list names each entry's reason.
   `grep -rn "time\.sleep" tests --include=*.py` lists only the exceptions.
5. **The guard per worker.** `tests/test_conftest.py` has inner runs with `-n 2` that show, each in a worker: a refusal fails
   its test; a thread still running after its test fails that test; a thread still running, or a refusal, after the last
   test makes the run exit with 1 and prints its name or path. The existing inner runs still pass unchanged in what they
   check.
6. **Timing tests.** Every test in D3's table, and any other step 4 finds, carries `timing`; a parallel run reports them as
   left out with the command for them; `-m timing -n 0` runs them.
7. **Ports.** No test chooses a port by binding and closing a socket; `grep -rn "def free_port" tests` finds nothing.
8. **Longest test.** No test that is not an owner-data test takes more than 10 s in the call phase on the quiet Mac's
   baseline run (one process).
9. **Rules kept.** `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `os.kill`, `CTRL_C_EVENT` and `send_signal` appear in
   `tests/` only in `tests/system_help.py`; `tcw validate` passes.
10. **Documents.** CONTRIBUTING.md "Running the tests", AGENTS.md's development lines and the implement rule in
    `.tcw/tcw-config.yaml` give the parallel command, the timing pass, `-n 0` for debugging, and the Windows form of each.

## Risks

| Risk | What limits it |
| --- | --- |
| A test that passed alone fails beside others (shared state, a file in the repository, a port). | Five repeated parallel runs (criterion 3); the port fix (D8); xdist runs each worker in its own process, so module-level state is never shared. |
| A worker's late failure is lost (the gap in D2). | The inner runs of criterion 5 fail if it is. |
| A replaced sleep waits for the wrong thing and the test stops testing what it did. | Each change is read against what the test asserts; a test whose wait is replaced must still fail when the behaviour is broken: step 6 breaks the behaviour once by hand for each kind B test and records that it fails. |
| Efficiency cores make one worker much slower than another. | The count is measured (D1), and the longest tests are split (D9). |
| Two suites at once (agents) make each slower than alone. | Out of scope; the default count leaves 4 logical processors free, and the guard's limits are not lowered. |
| xdist behaves differently on Windows (workers started differently, Ctrl+Break, `tasklist`). | Criterion 3 runs it there; `tests/system_help.py` is unchanged. |
| A debugger (`pdb`) does not work in a worker. | The documents say to use `-n 0`. |
