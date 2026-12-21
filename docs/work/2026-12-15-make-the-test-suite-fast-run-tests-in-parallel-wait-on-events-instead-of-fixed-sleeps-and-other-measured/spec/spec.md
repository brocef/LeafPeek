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

LeafPeek itself does not change, so there is no release note. Every change is in `tests/`, `tools/`, the root `conftest.py`,
`pyproject.toml`, `.tcw/tcw-config.yaml` and the documents. (An earlier form of this spec had `leafpeek browser-app` changed
for D8; it already did what D8 needs.)

## Review before merge

Adding pytest-xdist changes the list of dependencies. Design section 2 says every such change "is reviewed by a person
against these rules before it is merged", and CONTRIBUTING.md says the same. So this item stops at qa for the owner, and the
merge waits for that review (plan, "Stop for the owner's review"). What the reviewer needs is in D1.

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
| Machine | Mac, Apple M5 Max, 18 logical processors: 6 "Super" cores and 12 "Performance" cores (the system's own names, from `sysctl hw.perflevel0.name` and `hw.perflevel1.name`; the 6 are the faster kind), 128 GB |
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
   32.2 s today (`test_real_covers_never_give_a_wrong_line[windows]`), somewhat longer if that test lands on one of the 12
   slower cores.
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

"What it waits for" is read from the tests; plan step 6d and 6e confirm each before changing it.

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

### Fixed waits in `tests/` that do not use `time.sleep`

The search above misses these. Found with a search for `Timer(`, `.wait(<number>)` and `sleep` imported under another
name; the plan's check (D4) finds them by their form from now on.

| Form | Where | Kind, first reading |
| --- | --- | --- |
| `threading.Timer(<seconds>, ...)` that causes the thing a test then waits for | `test_browser_share.py`: 112 (0.3 s); `test_win_capture.py`: 173 (0.1 s), 187, 215 (0.05 s); `test_win_wgc_logic.py`: 130 (0.05 s); `test_collecting.py`: 1173 (0.2 s) | C or D: the test wants the thing to happen while a call is already waiting. Replaced by doing it when the code says it is waiting (a count of waiting readers, an Event the fake sets when asked), or a named exception where the waiting call gives no sign. |
| A loop that paces itself: `while not keep.wait(<seconds>)` | `test_browser_share.py`: 229 (0.5 s); `test_browser_check.py`: 102 (0.2 s) | C: a stand-in page posting pictures. Post when the share has a waiting reader, or a named exception. |
| A wait whose result is thrown away and whose Event is never set, used as a pause | `test_win_overlay_logic.py`: 425, 572, 576, 589 (0.01 to 0.2 s) | B: read each in step 6h. |
| A wait or join with a number limit whose result is thrown away (51 waits and one join; the next table decides each) | across `tests/` | Mostly safety nets whose limit fails nothing: when it is reached, the code carries on as if released. |
| `child.wait(0.1) is None` | `test_processes.py`: 90 | Kept: the limit is what the test checks (`wait` with a limit gives `None` while the program runs). The program it starts changes from `time.sleep(1)` to reading its standard input to the end (kind F), so the check can no longer race the program's end. |
| `threading.Timer(30, os._exit, ...)` watchdogs | `tests/plugins/escapes/main.py`: 16; `tests/plugins/orphans/main.py`: 15 | F: programs that must outlive their parent on purpose, with a bounded life. Named exceptions. |

### Waits whose result is thrown away: a decision for each

Found with a syntax-tree scan for an expression statement `<x>.wait(<number>)` (round 2 review). "Fail visibly" is the
helper described in D4, "Time limits as safety nets".

| Decision | Where (file: lines) | Count |
| --- | --- | ---: |
| **Cleanup reap, allowed as a category.** The statement just before ends the same program by force (`end_all()` or `kill()`); the wait only collects its exit code. A limit reached here means a system fault, and failing inside a `finally` would hide the test's own result. The check recognises the form (D4), so these need no list entry. | `test_browser_share.py`: 208, 255, 298; `test_host_process.py`: 36; `test_plugins.py`: 669, 970; `test_processes.py`: 94, 134, 144, 181, 210, 247, 279, 324; `test_system_help.py`: 20 | 15 |
| **On the test's own thread: becomes `assert <wait>, "<what did not happen>"`.** | `test_clips.py`: 268; `test_extension.py`: 199; `test_host.py`: 417; `test_engine.py`: 131 (`engine.wait(5)`, the engine's own wait for a recording's end) | 4 |
| **In a stand-in that runs on a product thread, or on a thread the test started: fail visibly.** An `AssertionError` there is lost: `host.py:259-261` logs any `Exception` and carries on, and pytest reports an exception that ends a thread only as a warning. | `test_clips.py`: 260 (a `.join(5)`), 262, 598; `test_collecting.py`: 278, 492, 691, 855; `test_engine.py`: 85, 184; `test_extension.py`: 194; `test_host.py`: 411, 647, 676; `test_host_process.py`: 324; `test_settings_window_tools.py`: 146 | 15 |
| **Behaviour the stand-in models: changed, not excepted.** `test_desktop.py:31` (`self._blocked.wait(1.0)`): "a program that never ends is taken to end a second later". It becomes a fail-visibly wait with a 10 s limit. `test_desktop.py:208` ("never set") then sets the event once the stand-in's `wait` has returned `None` (the stand-in sets an Event of its own when it does), so the reading thread ends and the test also checks that nothing is said when the program ends late. `test_desktop.py:199` already sets it. If step 6h finds that ending late makes `desktop._wait` say something, `:31` becomes a named exception with that reason instead. | `test_desktop.py`: 31 (and 208) | 1 |
| **The overlay's own `wait`, the code under test** (`leafpeek/platform/win/overlay.py:671`, which handles the window's messages for up to that long, here against a fake system). Named exceptions: 570, 589, 615 and 626 test `wait` itself; 425, 572 and 576 call it to have queued messages handled, and step 6h keeps each at the shortest limit that does it. | `test_win_overlay_logic.py`: 425, 570, 572, 576, 589, 615, 626 | 7 |
| **Inner-run code (kind E):** the thread records what happened in a list the inner test asserts on (the helper cannot be imported there). Step 6g. | `test_conftest.py`: the string at 305 (its line 12) | 1 |
| **A 10 ms poll in a fake** (`self.arrived.wait(min(left, 0.01))`), which the check's number rule does not catch: becomes a `threading.Condition` with `wait_for`. Step 6h. | `test_win_capture.py`: 66 | 1 |
| **Live tests (kind G):** named exceptions. | `platform_contract/test_win_overlay.py`: 139, 142, 191, 333, 360, 411, 431, 434, 446 | 9 |

### Fixed waits in the product code the tests wait on

| Where | What | Decision |
| --- | --- | --- |
| `leafpeek/host/settings.py:441-454`, `CHECKED` | A settings file is looked at most once a second, and a change is taken only when two looks agree. The 2.5 s sleeps in `test_host_settings.py:247,303` exist to outlast two looks. | Keep the behaviour and the code. The tests lower `CHECKED` with `monkeypatch` and use an ordering marker (D5). |
| `leafpeek/host/process.py:36,193`, `KEEP_ALIVE` | The view is written again after 2 s even if unchanged. `test_host_process.py:305` sleeps 3 s to see it. | Keep the behaviour and the code. The test lowers `KEEP_ALIVE` with `monkeypatch` (D6). |
| `leafpeek/host/plugins.py:377-378` | While a run is being ended, a loop checks every 20 ms whether it has stopped. | **Kept as a named product wait.** Nothing marks a run's end: `running` asks the program without collecting its exit code (`plugins.py:230-232`), so that `end` can still end its group. An Event would need a new watcher per system for a process's end, which is platform-layer code needing the person review of design section 2, to save at most 20 ms a close. |
| `leafpeek/host/plugins.py:289` | A pause after each message from a plugin that sends without pausing. | Keep: a deliberate brake on a plugin, the behaviour `test_plugins.py:210` checks. |
| `leafpeek/host/plugins.py:51,55`, `PATIENCE`, `ENDED_WAIT` | How long a plugin has to end before it is ended, and how long an ended run is waited for. | Keep: these are limits, and they end early when the plugin ends. The teardowns above are long because stand-ins ignore the request to stop on purpose (D7). |
| `leafpeek/host/host.py:262`, `leafpeek/host/process.py:193`, `leafpeek/engine/loop.py:125,256` | `Event.wait(interval)`: a step at least every interval, at once when woken. | Keep: they already end on the event. |
| `leafpeek/tools/browser_app.py:43`, `leafpeek/tools/browser_share.py:225` | A loop that reads, every 0.5 s or 1 s, a plain list that a stop request's handler fills. | **Kept as named product waits.** A stop handler may take no lock, not even an Event's (`platform/base.py:285-288`; `tools/run.py:87` and `browser_app.py:34` say the same): an Event here would bring back a deadlock that shows only when a stop request arrives at the wrong moment. The safe replacement (a wake-up file descriptor, `signal.set_wakeup_fd`) is platform-layer code and not worth a person review for at most 1 s at the end of a run. |
| `leafpeek/tools/browser_check.py:209,245` | A retry after the share was started again (1 s); a pause for the page's last answer (0.2 s). | Kept as named product waits; no test waits on them for long. Step 6e confirms. |
| `leafpeek/host/collecting.py:489,612,633`, `WAITS` | Retries, 0.1 to 0.8 s apart (1.5 s in all), when Windows holds a file open. | Keep: the waits are the behaviour (a file lock that clears by itself). A test that makes removal always fail patches `collecting.WAITS` to `()` or `collecting.time.sleep`, as `test_collecting.py:755` already does; `test_collecting.py:661` does not, and sits through 1.5 s. That is the one change for `test_collecting.py`. |
| `leafpeek/frames/replay.py:88`, `leafpeek/tools/capture_loop.py:92` | Pacing a replay or a capture loop to real time. | Keep: the pacing is the behaviour; tests already pass a fake clock. |

## Goals

1. The full suite on a quiet Mac finishes in **2 minutes or less** (from 707 s; about a sixth), in two passes: the
   parallel pass and the timing pass (D3), counted together.
2. It passes **5 times in a row** in parallel on the Mac with a second run of the suite going beside it, and once on the
   Windows PC.
3. **No fixed sleeps in `tests/`**, kept so by a test that fails on a new one; the few real exceptions are named in that
   test with their reasons.
4. The guard in `tests/conftest.py` works in every worker and is not loosened: a refusal, a thread left after a test, and a
   thread or refusal after the last test each still fail the run, now also when they happen in a worker.
5. Timing tests are decided by the code's own speed, not by this run's other workers. Another run of this suite going at the
   same time is limited by the bound in goal 7 and by taking the fastest of several measurements (D3), not by a lock.
6. One command runs both passes, and every document that tells people how to run the tests names it.
7. Two runs of this suite at once still leave the owner's game and other work at least 4 logical processors: each run
   takes at most half of the logical processors less 4 (D1).

### How the 2-minute target was set

- The summed time after this work: 702 s, less about 40 s of fixed waits, is about 660 s of work.
- The bound of goal 7 gives this Mac (18 logical processors) at most 7 workers: the 6 faster cores and one of the 12
  slower ones. If a slower core does about half the work of a faster one (an assumption plan step 4 checks; the true gap on
  this chip is probably smaller), that is roughly 6.5 faster-core equivalents: 660 / 6.5 is about 100 s.
- Starting the workers (each imports NumPy, OpenCV and LeafPeek) and the uneven end of the run add perhaps 10 to 15 s.
- The timing pass is about 11 tests, a few seconds.
- So about 115 s is expected at 7 workers. **2 minutes** stays the target. It is close at this bound, and plan step 4 shows
  early whether it holds; splitting the longest tests (D9) shortens the uneven end.

## Non-goals

- Making any one test cheaper by changing what it checks. The recording sweeps (`test_shop_covers.py`,
  `test_pointer_hand.py` and the like) keep every case; they may only be split into more pieces (D9).
- A quick set of tests for development (decision D10 says why not).
- Sharing one started program across tests (D11).
- Changing the guard's limits (`TEST_THREAD_WAIT`, `SESSION_THREAD_WAIT`) or what it refuses.
- Running the suite on a server, or splitting it across machines.
- Live tests in `tests/platform_contract/` (kind G): they run only with the game open and the owner present; their sleeps
  are listed as exceptions for now, and a later item may replace them.
- Other projects' suites that share the machine. This item limits only what LeafPeek's own runs take (D1, D3).
- Changing product waits that the stop-handler rule or the platform layer protect (the table above).

## Design

### D1. pytest-xdist, on by default, with a bounded count

**The packages.** `pytest-xdist==3.9.0` and `execnet==2.1.2` (the one package it brings in besides pytest) join the `dev`
extra in `pyproject.toml`, each pinned to that exact version. Today the `dev` extra is `["pytest"]`, unpinned, and only the
`windows` extra pins; these two follow the `windows` extra's way (every package, and every package they bring in), because
they are new. Plan step 2 confirms these versions install and behave as below; if not, it picks others and says why.

**For the person review (design section 2).** What a reviewer of the dependency change needs to know:

- Both are used only by the tests (`dev` extra). Nothing in `leafpeek/` imports them, and `leafpeek check-rules` is
  unchanged.
- execnet is a library for running Python code in other processes. It can also open them on other machines, over SSH or a
  socket. The suite uses only its local form (`popen`: worker processes on this machine, talking through pipes). No
  setting of this project names a remote one.
- Workers run each test on their main thread. This matters because `tests/test_label_window.py` makes a real `tk.Tk()`
  (Tk on the Mac must be on the main thread) and `leafpeek/platform/base.py:305-309` calls `signal.signal`, which works
  only on the main thread. Plan step 2 checks it with an inner run.

**The count.** `addopts` gets `-n auto` and `--dist worksteal`. "worksteal" lets an idle worker take tests queued for a busy
one, which suits a suite where 30 tests take half the time. `tests/conftest.py` answers xdist's
`pytest_xdist_auto_num_workers` hook with a plain function of its own, `worker_count(processors, arguments, live)`, so that
its rules can be tested with given numbers (criterion 7). "auto" means:

- **The bound.** At most `(logical processors - 4) // 2` workers, from `os.cpu_count()`. Two runs at once then still leave 4
  logical processors free: 7 on this 18-processor Mac (two runs, 14), 2 on an 8-processor laptop. No run registers itself
  or reads another's count. A third run at once would pass the bound; the standing rule of at most two full runs at once
  covers that.
- **The chosen count**, measured in plan step 4 (the smallest within 10% of the fastest), never more than the bound.
- **No workers on a small machine.** If the bound gives 1 or less (7 logical processors or fewer), or `os.cpu_count()`
  gives `None`, the hook returns 0 and the run is one process: one worker would cost xdist's start-up and leave the timing
  tests out, for no gain.
- **Fewer for a small run.** The command's path arguments decide it. A command naming one or two single tests
  (`file::test`) and nothing else gets 0 workers. A command naming only files, or tests within files, gets at most 4
  workers per file named. A command naming a folder anywhere (`tests`, `tests/platform_contract`) has no cap per file: the
  bound alone applies. A command with no path (only `-k` or `-m`) also gets the bound; CONTRIBUTING.md says to add `-n 0`
  for a narrow filter.
- **Never with live tests.** A run with `LEAFPEEK_LIVE` set, or naming any path inside `tests/platform_contract`, gets 0
  workers. Live tests share the one game window and the screen, and the owner sits at them, so the documented
  `LEAFPEEK_LIVE=1 .venv/bin/pytest tests/platform_contract` keeps running in one process.

`-n 0` (or any `-n` on the command line, which overrides `addopts`) still runs everything in one process, for a debugger
or one test.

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
  reaches the person: the controller decides the run's exit code from the test reports, and a worker's printed output is
  not shown. **A late thread or refusal in a worker would then pass silently.** Plan step 2 shows this with an inner run
  before fixing it.
- **The fix.** In a worker, the same check also puts what it found into `config.workeroutput` (the dictionary xdist sends
  from a worker to the controller when the worker ends). The controller reads it in `pytest_testnodedown`, prints it, and
  sets the exit status to 1, as a single-process run does today. That xdist sends `workeroutput` only after this project's
  `pytest_sessionfinish` has run (its own is a wrapper around the hook) is an assumption plan step 2 checks first.

Four details of the fix:

1. **"Is this a worker"** is decided by `hasattr(config, "workerinput")`, never by the `PYTEST_XDIST_WORKER` variable. That
   variable passes to every program a test starts, including the inner pytest runs of `tests/test_conftest.py`, which would
   then take on a worker's behaviour.
2. **A worker that crashed** reaches `pytest_testnodedown` with an error and may send no `workeroutput`. The controller
   reads it with a default, and a crashed worker itself fails the run (xdist already reports it; the controller makes sure
   the exit status is not 0).
3. **Counts a worker knows and the controller does not.** The controller does not collect tests, so the count of timing
   tests left out (D3) also comes from the workers through `workeroutput`.
4. **Threads on both sides.** At `pytest_sessionfinish`, the controller joins every thread it lists, and so does each
   worker. xdist and execnet may start threads in either. Plan step 2 lists `threading.enumerate()` in both. If their
   threads are listed, the check passes over those threads only, by the names they carry, and a new inner run shows that a
   thread of the test's own is still caught. Otherwise every worker, or the controller, would wait out
   `SESSION_THREAD_WAIT`.

`tests/test_conftest.py` gets inner runs with `-n 2` that prove each of the three failures above in a worker.

**All of it stays inside `tests/conftest.py`.** The inner runs copy only that file's text into a folder of their own
(`_inner`, `tests/test_conftest.py:164`), with the repository's root, not `tests/`, on the import path. So the forwarding to
the controller, the count hook (D1), leaving out timing tests (D3) and the record of missed waits (D4) are written in
`conftest.py` itself, and it imports no new module from `tests/`. `_inner` is unchanged. The new `tests/waiting.py` imports
`conftest` (as `tests/test_conftest.py` and `tests/fakes.py` already do), never the other way round. Inner runs get no
`-n auto` from `pyproject.toml`'s `addopts`, since they run in a folder of their own; each gives `-n` itself where it needs
workers.

**Temporary folders per worker** need no change, from reading the code: the controller's `pytest_configure` chooses this
run's folder (`tests/conftest.py:262-274`) and puts it in `TMPDIR`, `TEMP` and `TMP`; workers inherit that, find it outside
the home folder and use it as it is, so only the controller clears old runs (`_clear_old_runs`). xdist gives each worker its
own base folder below the controller's (`popen-gw0`, `popen-gw1`, ...), and `ALLOWED` (`tests/conftest.py:283`) is taken
from each worker's own base. Plan step 2 confirms this on the Mac and step 9 on Windows.

**The worktree check** (root `conftest.py`) needs no change: it runs in the controller first, so a wrong import stops the
run before any worker starts, and each worker runs the same check again.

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

Plan step 3.1 confirms the list (below, "Other elapsed-time checks").

- Each gets a new marker, `timing`, registered in `pyproject.toml`.
- **In a run with workers**, `tests/conftest.py` leaves `timing` tests out at collection, unless the command names that
  test itself (`file::test`): a test named on the command line is never left out. (A command naming one or two single tests
  runs in one process anyway, D1.) The run's summary ends with one line naming how many were left out and the command that
  runs them.
- **The timing pass** is `.venv/bin/pytest -m timing -n 0`: one process. `-m timing` without `-n 0` would run with workers
  and leave every timing test out (pytest then exits 5, "no tests collected"); CONTRIBUTING.md says so.
- **In a run without workers** (`-n 0`, or a count of 0 from D1), timing tests run with the others.
- Where a timing test takes a single measurement, it takes the fastest of several (at least 5) after one unmeasured
  warm-up, keeping its limit. The fastest is the measurement least changed by other programs on the machine, including a
  second run of this suite, which D1's bound keeps to at most half of the logical processors less 4. Where the
  code being timed keeps something per input (`engine/glyphs.py:127-134` keeps results by font set and arguments;
  `status_bar.py:38` keeps templates), the warm-up uses a different input from the measured ones, and a check made per input
  ("each reading under 50 ms") stays per input. Tests that already take a median of many frames keep the median. The
  limits stay as they are.

**Other runs of this suite.** Today a second run on the Mac uses one core; after this change it uses up to 7. No lock
makes runs take turns (a cross-run lock was designed in round 1 and dropped after round 2 found defects in each form of it;
see "Not in this item"). What keeps a timing test fair instead: a pass of its own in one process, the fastest of
at least 5 measurements after a warm-up, and D1's bound, which leaves at least 4 logical processors free with two runs going.

**Other elapsed-time checks.** A search for `monotonic()` and `perf_counter()` differences compared with a number finds
about 29 more outside `platform_contract`, mostly in functional tests: for example `test_subscriptions.py:77` (`< 0.1`),
`test_browser_share.py:111` (`1.8 < t < 3`), `test_desktop.py:201` (`< 0.5`), `test_host_settings.py:245` (`< 3.5`),
`test_collecting.py:797` (`< 0.5`). These are not timing tests. They prove that something did not wait for a limit, and
they stay in the parallel pass, under this rule:

1. **Prefer ordering to a clock.** Where the thing it must not wait for is held by the test (an Event it sets only
   afterwards, as in `test_collecting.py:797`), returning at all before the release proves it, and the clock comparison is
   dropped.
2. **Otherwise compare with the limit, not with a guess.** An upper bound says "it did not wait for the limit L": it is
   written as under L / 2, and the test raises L with `monkeypatch` where L is too small to leave room under load. A lower
   bound ("it waited at least L") is safe under load and stays. Where the code also has shorter limits of its own, L / 2 can
   be too loose to notice one that grows: the bound is then set nearer their sum, with the reason beside it
   (`test_engine.py` and `test_host.py`, stopping: 8 s, where L is 30 s and their own limits come to about 3 s).
3. **Only performance budgets** (the code's own speed, as in the table above) get the `timing` marker.

Plan step 3.1 sorts each of the 29 by this rule and lists the result in the implement round.

**Why not CPU time instead of wall time:** a process may run on one of the 12 slower cores, and its CPU time grows with
that, so CPU time would not stop load from deciding the result either. **Why not one worker for all timing tests**
(xdist's `--dist loadgroup`): the other workers would still load the machine while they run.

### D4. No fixed sleeps, and a test that keeps it so

Each kind from the tables above, and what replaces it. "Registered before the work starts" means the test sets up what it
waits on (an Event, a queue, a pipe, a count read beforehand) before it causes the thing, so that it cannot miss it.

| Kind | Replacement |
| --- | --- |
| A. Polling helpers | Each waits on what the code under test already signals: an Event or Condition, a queue, a line read from a program's output, `Popen.wait`, `Thread.join`, or a count of messages. Polling stays only where nothing can signal (a file written by a program not ours, a process's end on Windows through `alive`); it then goes through one helper (below). No product code is changed to add a signal. |
| B. "Nothing happens" windows | **An ordering marker**: after the window, cause one more, different thing and wait until it arrives. Messages from one source arrive in order, so a wrong earlier one would have arrived first and been seen. Example: in `test_host_settings.py`, after the file change that must reach the plugin once, write a second, different value, wait until the plugin reports that value, and only then check that `told` is 2. A wrong second tell of the first change would have arrived before it and made `told` 3. |
| C. Padding for readiness | Wait for the sign of readiness itself: the server has the request (a count of waiting readers), the thread has started (an Event it sets), the session exists, a line from the program. |
| D. Time passing is the behaviour | Lower the module constant that sets the time with `monkeypatch` (as `test_host_process.py:316` already does for `HANDLING_WAIT`), then wait on the event that follows. Real time stays only where the test is about a real blocked thread outlasting a real limit; it is then a named exception with the shortest wait that proves it. |
| E. Inner runs of the guard's own tests | A thread that must outlive its test or the session waits on an Event set by an inner hook that runs after the check (`pytest_sessionfinish` with `trylast`, or a later fixture), not on a number of seconds. Where the check's own time limit is what is shown (`TEST_THREAD_WAIT`, `SESSION_THREAD_WAIT`), the inner run lowers the limit, as it already does, and the thread waits on an Event that is set only after it. |
| F. Programs that must keep running until ended | Block on something that ends with the test: reading standard input to its end (it ends when the test, or its process, goes), or `threading.Event().wait()` with no limit where the program is ended by the test. A program that must outlive its parent on purpose, with a bounded life (`escapes`, `orphans`), keeps a bounded wait and is a named exception. |
| G. Live tests | Named exceptions for now (non-goal). |

**The one polling helper.** `tests/waiting.py` holds `until(condition, seconds, why)`: it checks `condition` every 20 ms
and fails the test with `why` after `seconds`. Every remaining poll uses it, and `why` says what it waits for and why no
event exists. It is the only place in `tests/` allowed to pause.

**The check.** `tests/test_no_fixed_sleeps.py` reads every `.py` file under `tests/` with Python's syntax tree and fails on
these forms.

1. **A sleep, under any name.** Any use (a call, or passing it on as a value) of `sleep` from the `time` or `asyncio`
   module: `time.sleep`, `t.sleep` after `import time as t`, `pause` after `from time import sleep as pause`, and
   `<anything>.time.sleep` (a module's own `time`, as in `collecting.time.sleep`). Names are resolved through the file's own
   imports. A fake clock's method (`clock.sleep` on `tests/fakes.py`'s clock, as in `test_collect.py:57` and
   `test_record_and_doctor.py:49,100,135`) is not reached through `time` or `asyncio`, so it is not flagged, and neither is
   a method defined as `def sleep`. Naming `sleep` as a string (`monkeypatch.setattr(collecting.time, "sleep", ...)`) is
   not a use.
2. **`threading.Timer(<number>, ...)`**, or `Timer(<number>, ...)` imported from `threading`.
3. **A wait whose result is thrown away.** An expression statement `<anything>.wait(<number>)`,
   `<anything>.wait(timeout=<number>)`, `<anything>.join(<number>)` or `<anything>.join(timeout=<number>)`. Such a wait is
   either a pause or a safety net that fails nothing. One form is allowed without a list entry, the cleanup reap: the
   statement just before it, in the same block, is `<same receiver>.end_all()`, `.kill()` or `.terminate()`.
4. **`while not <anything>.wait(<number>)`**: a loop that paces itself.
5. **`assert not <anything>.wait(<number>)`**, with or without `timeout=`: the usual way to write "nothing happens". An
   ordering marker (kind B) replaces it. A program that must end with 0 is written `assert child.wait(10) == 0`.

**Forms the check does not see.** Review catches these:

- a limit written as an expression (`wait(min(left, 0.01))`; the one such poll found today is changed, see the table of
  thrown-away waits) or held in a name (`wait(PAUSE)`);
- `if x.wait(0.5):`, where reaching the limit fails nothing;
- `_ = x.wait(0.5)`, a result kept and never looked at;
- `threading.Timer(interval=0.5, ...)`, the number given by name;
- `queue.get(timeout=0.5)` with `queue.Empty` passed over.

Code held in strings (kinds E and F, and the stand-in programs written by tests) is checked too. Each string constant that
parses as Python is checked the same way. An f-string is not one constant: its literal pieces are joined, with each `{...}`
part replaced by a plain name, and parsed. A string that does not parse is scanned as text for `sleep(`, `Timer(` and
`.wait(` followed by a number. The check passes over its own file.

An exception names the file, the line's text, how many waits it covers and a reason, and the list must not grow without a
reason written beside the entry. The check fails when the number differs: one more is a new wait that nobody gave a reason
for, and one fewer means the entry is too wide or no longer needed. Entries for a whole file or folder have a number too. The
check reads source, so the numbers are the same on the Mac and on Windows. The list starts with `tests/waiting.py`, the live tests, the named ones from kinds D and F, and the named entries of the
tables of other fixed waits and thrown-away waits.

**Time limits as safety nets.** Every wait has a limit, and reaching it fails the test with a message saying what did not
happen; a wait whose limit is reached and then carries on is not a safety net. Limits are generous (10 s or more for things
that take milliseconds) because they cost nothing when things work. How a reached limit fails depends on where the wait
runs.

- **On the test's own thread:** `assert event.wait(10), "<what did not happen>"`.
- **On any other thread** (a stand-in called by product code on the product's thread, or on a thread the test started):
  `tests/waiting.py`'s `held(waitable, seconds, why)`, which takes an Event or a Thread. When the limit is reached it adds
  `why` to `conftest.MISSED` and raises `WaitMissed`, a `BaseException` subclass defined in `conftest.py` beside
  `OwnerDataTouched`. Being a `BaseException`, it passes through product code's `except Exception` (`host.py:259-261`
  would otherwise log an `AssertionError` and carry on). A check after each test in `conftest.py`, written as
  `_nothing_refused` is, fails the test during which `MISSED` grew, whatever thread the wait was on. A missed wait after the
  last test fails the run, as a refusal does, and in a worker it reaches the controller the same way (D2).
- **In inner-run code (kind E)**, where `tests/waiting.py` is not importable, the thread records what happened in a list
  the inner test asserts on.

**Branches that add a sleep.** Other worktrees are open while this item is built, and the check will fail the first run of
any branch that adds a fixed wait to a test after this item merges. So:

- Before merging, this item's branch is brought up to date with `main`, and every fixed wait that other merged branches
  added meanwhile is replaced in this item.
- It merges after any item already at review when this one reaches qa; items behind it bring themselves up to date with it.
- When it merges, the orchestrator tells every open worktree's agent that the check exists, what it refuses, and that
  `tests/waiting.py` is the last resort. The check's own failure message says the same.

### D5. The settings file's looks

No product change. The two "nothing happens" tests in `test_host_settings.py` (lines 247 and 303) set `CHECKED` low with
`monkeypatch`, make their change, and then use an ordering marker (D4, kind B): one more, different change, and a wait until
the plugin reports it. That proves both that the first change was taken once and that nothing else came in between, and
it keeps the behaviour (a change is taken only when two looks agree). From 2.5 s each to well under a second.

### D6. The view's keep-alive

No product change. `KEEP_ALIVE` is a module constant read on each loop (`leafpeek/host/process.py:196`).
`test_the_view_is_written_again_when_it_has_not_changed` sets it low with `monkeypatch` (as the same file already does for
`HANDLING_WAIT`, `test_host_process.py:316`) and waits for the second view on an Event its collector sets when it receives
one. From 3.1 s to well under a second.

### D7. The long teardowns

The plugin stand-ins that ignore a request to stop do so because some tests are about that. Where a test is not about it
(plan step 6d reads each), the stand-in is asked to end in a way it obeys (closing its standard input, or a file the test
makes), so the fixture's close returns at once. Where it is about it, the test keeps the wait and lowers `PATIENCE` with
`monkeypatch`, which the tests already do for other limits. Expected: most of the 13.4 s.

### D8. No guessed free ports

`free_port()` in `tests/test_browser_share.py:69-72` asks the system for a free port, closes it, and gives it to a program,
which may find it taken by then: rare in one process, likelier with many workers. `tests/test_browser_check.py:117-120`
does the same to name a port where nothing listens, which another worker may start listening on meanwhile; there the test
keeps the socket bound, without listening, until the check is done, so connections to it are refused and nobody else can
take it.

For the programs, the program is started with `--port 0` (the system chooses) and prints the address it listens on; the
test reads it. `leafpeek browser-app` needs no change for this: it already takes `--port 0`, and prints "The plugins are at
http://127.0.0.1:<port>" before its ready line, whose flush sends both out. The test at `test_browser_share.py:223` starts the app with
`stdout=subprocess.DEVNULL` today; it changes to a pipe, and the test keeps reading that pipe to its end on a thread of its
own, so the app never blocks on a full pipe. Plan step 6e checks whether `browser-check` needs the same.

Two more uses of `free_port` in `tests/test_browser_share.py`:

- **Line 170 keeps it.** `test_a_reader_follows_the_share_through_stops_and_restarts` opens its reader on the share's
  address before the share runs, and starts the share again on the same port. Neither works with a port the system chooses
  at start. The share is in the test's own process, and the window between closing the probe socket and the share's bind is
  a few lines, so the risk is small; `free_port` stays, used only there, with a comment saying why.
- **Line 280 changes, with no product change.** `test_the_share_stops_cleanly_when_asked_to_stop` starts `leafpeek
  browser-share --port <guessed>`. browser-share already binds the port it is given and prints its real address in its first
  line (`browser_share.py:110,218-219`), so `--port 0` works today. That line is printed without `flush`, so the test sets
  `PYTHONUNBUFFERED=1` in the program's environment, reads its output on a pipe (read to its end on a thread of its own), and
  takes the address from the first line.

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
Mac. `test_capture_names.py::test_every_capture_the_repository_names_is_there_and_sorted` (19.5 s) is looked at in plan
step 8 to find what takes the time; it is changed only if that is repeated work, not what it checks.

With `worksteal`, the long tests that remain should start early: xdist hands tests out in collection order, so plan step 8
also compares the run with and without moving the slowest files first (`pytest_collection_modifyitems` ordering by a short
list of files in `tests/conftest.py`). It is kept only if it saves 5 s or more.

### D10. No quick set

A quick set (for example `-m "not slow"`) would save at most the time of the slowest tests, about 30 to 40 s of a run
expected near 115 s, and it adds a second "it passes" that can hide a failure until merge. People already run one file
when they want speed. Revisit only if the parallel run misses the 2-minute target.

### D11. No shared started programs

Tests that start programs (`test_host_process.py`, `test_host_settings.py`, `test_plugins.py`, `test_processes.py`,
`test_browser_share.py`) total about 105 s, mostly in waits that D4 to D7 remove, and in a parallel run they overlap with
the computation-heavy tests. Sharing a program across tests would make each test depend on what the one before left
behind, for a few seconds at most.

### D12. Native thread limits in workers

Each worker imports NumPy, whose OpenBLAS starts one thread per logical processor, and each such thread reserves memory
(about 480 MB in all for 16 threads on Windows, `leafpeek/cli.py:48-53`). With 7 workers that is several
gigabytes reserved for arithmetic the tests do not use. The root `conftest.py` sets `OPENBLAS_NUM_THREADS=1` when
`PYTEST_XDIST_WORKER` is set and `OPENBLAS_NUM_THREADS` is not, before anything imports NumPy (the root conftest runs
first, `conftest.py:1-12`).

- This is the one place that uses the variable rather than `config.workerinput` (D2), because it must act when the file is
  loaded, before any hook runs. That the variable also reaches programs the tests start, and inner runs, is harmless here:
  they get one OpenBLAS thread too, which changes nothing they check.
- That xdist sets `PYTEST_XDIST_WORKER` before a worker loads the conftest files is an assumption plan step 5 checks.
- `tests/test_cli_openblas.py` builds its own environment for each case without the variable
  (`tests/test_cli_openblas.py:27-29`), so its checks are unchanged; plan step 5 confirms it passes.
- Kept only if the run is no slower; the memory saved is measured with `/usr/bin/time -l` on the controller's process group.

OpenCV's own thread count is left alone: the slowest test runs on one core already (Problem, item 2).

### D13. One command for both passes

People run single files and the plain command; there is no CI here to catch what a local run leaves out. So:

- `tools/test.py` runs the parallel pass and then the timing pass. Run as `.venv/bin/python tools/test.py [pytest
  arguments]`; on Windows `.venv\Scripts\python tools\test.py`. Its rules follow.
- **Which pytest.** It starts `sys.executable -m pytest`: the Python that started it, which is the `.venv` one in every
  documented command (from a worktree, the main tree's `.venv`, by its full path, as the implement rule already says). The
  current folder for both passes is the tree that holds this `tools/test.py`, so a worktree's copy tests the worktree (the
  root `conftest.py` then makes sure its code is the one imported).
- **What is a path of tests.** The script splits the command line as pytest does, so an option's value is never taken for a
  path, even when a file or folder has that name (`tests -k web`). It learns which options take a value, and how many, from
  the installed pytest's own parser, read in a process of its own with the Python, folder and environment of the run, so the
  plugins the run loads count: installed ones, `-p name`, `-p no:name`, PYTEST_ADDOPTS and the ini file's `addopts`. When the
  parser cannot be read it stops with pytest's reason and exit code 4, and never guesses. Which options' values are paths
  stays a list in the script, since the parser does not say. (At first it held a fixed list of the options that take a value,
  and a test failed when an installed plugin had another: on Windows, pytest-timeout's; implement round 1.)
- **Paths keep their meaning.** Before changing folder, paths of tests that exist, and options' values that are paths
  (`--ignore`, `--junitxml`, `-c` and the like), are made absolute from the caller's folder. `--deselect` takes the start of a
  test's name, which pytest writes from the tree's folder, so a path inside the tree is written from there instead.
- **The parallel pass** gets every argument. A `-n` the person gives applies to this pass only.
- **The timing pass** gets `-m timing -n 0` and what chooses tests: the paths, `-k`, `--ignore`, `--ignore-glob`,
  `--deselect`, and the person's `-m` joined to its own as `timing and (<theirs>)`. Every form pytest takes counts (`-k web`,
  `-kweb`, `-xk web`, `--ignore=web`). Every other option is left out of it: `--basetemp` or `--junitxml` in both would
  overwrite the first pass's files. When nothing chooses tests it runs every timing test. When the person gave `-n 0`, the
  parallel pass already ran the timing tests it selected, so the timing pass is skipped. (When D1's count is 0 for another reason, such as
  one named test, a selected timing test runs in both passes; that costs a few seconds and keeps the script simple.)
- **Exit code.** Both passes always run. Exit 5 ("no tests collected") counts as passing for a pass only when the other pass
  ran something; if both exit 5, the script exits 5. Since both choose by the same arguments, a mistyped `-k` or `-m` matches
  nothing in either and gives 5, while `-m timing`, or a `-k` matching only timing tests, gives 0. Otherwise it exits with the first failing pass's code, or 0.
- Every document that tells people to run the tests names this command (plan, Documentation Sync), including
  `docs/game-data.md:113`, whose table update is exactly what `test_game_tables.py::test_lookups_are_quick` checks.
- **The plain `.venv/bin/pytest` stays documented and keeps working.** It is the parallel pass alone: it runs everything
  but the timing tests, and its last line says how many it left out and the command that runs them. The documents give it
  beside `tools/test.py`, as the quicker check that leaves the timing tests out.

### Decisions on Codex's 12 ideas

| # | Idea | Decision | Why |
| ---: | --- | --- | --- |
| 1 | pytest-xdist, start with 4 to 8 workers, target 3 to 6 minutes | **Accepted, target tightened** | The measurement shows one-core work that splits well; 2 minutes is reachable (Goals). Worker count measured in plan step 4 and bounded per machine (D1). |
| 2 | The guards per worker and controller; the session check may catch xdist's threads | **Accepted** | The real gap is that a worker's late findings never reach the exit code (D2). The thread question is checked first in plan step 2, in the controller and the workers. |
| 3 | Every mutable resource private per test; per-worker temporary folders; check Windows folders | **Accepted, narrowed** | Reading the code shows the temporary folders already work per worker (D2). The one shared resource found is the guessed port (D8). The repository itself is writable by tests; a spot check found no test writing in it, and no new guard is added (non-goal: the guard is not changed). See "Not in this item". |
| 4 | One BLAS/OpenMP thread per worker; an OpenCV thread limit | **Narrowed** | OpenBLAS to 1 for memory, kept if no slower (D12). No OpenCV limit: the work is on one core already. |
| 5 | Replace readiness sleeps with observable completion | **Accepted** | D4, kinds A to C. The owner's rule. |
| 6 | Controlled clocks for timeouts and debounce | **Narrowed** | No clock is given to product code. `KEEP_ALIVE` and `CHECKED` are module constants a test lowers with `monkeypatch`, and ordering markers replace "nothing happens" windows (D5, D6). |
| 7 | Explicit child-program readiness and cleanup | **Accepted, mostly done already** | Programs are started with `stoppable=True` and stopped through `Child.ask_to_stop` (CLAUDE.md). What remains is the readiness padding (kind C) and stand-ins that sleep (kind F). |
| 8 | System-chosen ports; a serial phase for exclusive resources | **Port part accepted** (D8). **Serial phase only for timing tests** (D3) | No test needs the desktop or another exclusive resource outside the live tests, which are skipped. |
| 9 | Frame-time tests in their own quiet pass, with warm-up and repeats | **Accepted** | D3: a pass of its own in one process, the fastest of at least 5 after a warm-up, and D1's bound against other runs. Limits unchanged. A cross-run lock was tried in the design and dropped ("Not in this item"). |
| 10 | Measure setup, call and teardown; compare worker counts; balance scheduling | **Accepted** | Done here (Problem) and in plan step 4; balancing by splitting (D9) and `worksteal` (D1). Session fixtures cost 1.5 s in all, so their running once per worker does not matter. |
| 11 | Make test-owned threads stop promptly; do not lower the guard's limits | **Accepted** | Part of D4 and D7; the guard's limits stay (non-goal). |
| 12 | The hardest sleeps: guard self-tests, `KEEP_ALIVE`, settings waits, delayed simulated work | **Accepted, with the plans above** | Guard self-tests: kind E. `KEEP_ALIVE`: D6. Settings: D5. `test_host_process.py:208` (the sweep of delays between closing input and asking to stop): the delays are the behaviour, a list of times at which the request arrives; they become a named exception unless plan step 6c finds an event at each stage of stopping to wait on instead. |

## Not in this item: things to watch

Found in review; nothing is filed for them now. If one shows up as a failure during this work, it is a defect of its own.

- **Data cached once per process.** `data.data_folder()` fixes its answer for the whole process
  (`tests/conftest.py:136-137`). Which test calls it first will differ by worker and by run under `worksteal`, so a hidden
  dependence on test order may show up only sometimes. Five repeated runs may not catch it.
- **Writes into the repository.** The guard allows the repository (`tests/conftest.py:283`). A spot check of `test_look.py`,
  `test_build_templates.py` and `test_font_sets.py` found them writing into temporary copies, but not every test was read.
  A test writing there would race with another worker without being refused.
- **A lock between runs of this suite.** Rounds 1 and 2 designed one (a gate and a file per parallel pass, so a timing test
  waits until no parallel pass runs) and found defects in each form: where its folder lives on each system, a time limit
  that is not a poll, Windows reading a locked file, and its own tests waiting on their parent run. It is not needed for
  the goals. If timing tests still fail under another run's load after this item lands, a cross-run lock gets an item of
  its own, starting from round 2's findings (this item's comments).
- **A third run at once.** D1's bound holds for two runs. A third (for example a single-file run beside two full runs)
  passes it; the standing rule of at most two full runs at once is what limits that.

## Acceptance criteria

1. **Baseline.** Plan step 1 records a new baseline from a quiet machine (no other `pytest` process at its start or end,
   and load averages that show none during it), in the implement round, with the same command as above.
2. **Time.** On a quiet Mac, `.venv/bin/python tools/test.py` (both passes) takes 120 s or less from start to end,
   measured outside pytest, on the median of 3 runs.
3. **Repeated passes.** On the Mac, the parallel pass passes 5 times in a row with no change between runs, each while a
   second parallel pass of the suite runs beside it (each with D1's bound). Both passes pass once on the
   Windows PC with `.venv\Scripts\python tools\test.py`.
4. **No fixed sleeps.** `tests/test_no_fixed_sleeps.py` passes, and fails on each of the five forms in D4 (shown by cases
   that run its check on temporary files, including `sleep` imported under another name, a sleep inside a string and inside
   an f-string, `wait(timeout=<number>)` and a thrown-away `join(<number>)`). It passes on a fake clock's `clock.sleep` and
   on a cleanup reap after `end_all()`. Its exception list gives each entry's reason and number, and the check fails when the
   number differs. Every wait in the table of thrown-away
   waits has the decision written there. A missed `held` wait fails its test: `tests/test_waiting.py` shows that one
   reached on another thread passes through `except Exception` and adds to `MISSED` (the case then takes its own entry out
   again), and an inner run in `tests/test_conftest.py`, with `-n 0` and with `-n 2`, shows that a test during which
   `MISSED` grows fails.
5. **The guard per worker.** `tests/test_conftest.py` has inner runs with `-n 2` that show, each in a worker: a refusal fails
   its test; a thread still running after its test fails that test; a thread still running, or a refusal, after the last
   test makes the run exit with 1 and prints its name or path. The existing inner runs still pass unchanged in what they
   check.
6. **Timing tests.** Every test in D3's table, and any other plan step 3.1 finds, carries `timing`; a parallel run reports
   them as left out with the command for them, but runs one named on the command line; `-m timing -n 0` runs them.
7. **The worker count.** Tests of `conftest.worker_count` with given numbers show D1's rules: 18 logical processors give at
   most 7, 8 give 2, 7 or fewer and `None` give 0; one or two named tests give 0; files only give at most 4 per file; a
   folder gives the bound; `LEAFPEEK_LIVE` set, or a path inside `tests/platform_contract`, gives 0. An inner run with
   `-n auto` and `--dist worksteal` whose hook returns 0 runs in one process and runs its timing test.
8. **Ports.** No test chooses a port by binding and closing a socket, except
   `test_a_reader_follows_the_share_through_stops_and_restarts` (D8): `grep -rn "free_port" tests` finds only its
   definition and that test.
9. **Longest test.** After plan step 8, on a one-process run on the quiet Mac, no test that is not an owner-data test takes
   more than 10 s in the call phase.
10. **Rules kept.** `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `os.kill`, `CTRL_C_EVENT` and `send_signal` appear
    in `tests/` only in `tests/system_help.py`; `tcw validate` passes.
11. **Documents.** CONTRIBUTING.md "Running the tests", AGENTS.md's development lines, the implement rule in
    `.tcw/tcw-config.yaml` and `docs/game-data.md` name `tools/test.py`, and CONTRIBUTING.md also gives the plain parallel
    pass, the timing pass, `-n 0` for debugging, and the Windows form of each.
12. **Dependency review.** `pyproject.toml` pins `pytest-xdist` and `execnet` with `==`, and the owner has reviewed the
    change against design section 2 before the merge (the item waits at qa for it).

## Risks

| Risk | What limits it |
| --- | --- |
| A test that passed alone fails beside others (shared state, a file in the repository, a port). | Five repeated parallel runs with a second run going (criterion 3); the port fix (D8); xdist runs each worker in its own process, so module-level state is never shared. See "Not in this item". |
| A worker's late failure is lost (the gap in D2). | The inner runs of criterion 5 fail if it is. |
| A replaced sleep waits for the wrong thing and the test stops testing what it did. | Each change is read against what the test asserts; a test whose wait is replaced must still fail when the behaviour is broken: plan step 6 breaks the behaviour once by hand for each kind B or C test and records that it fails. Ordering markers (kind B) cannot pass with a wrong message still in transit. |
| Threads that end in 1 to 3 s today pass `TEST_THREAD_WAIT` (5 s) under load. | The guard's limits stay (non-goal); criterion 3's runs are made with a second run going, so a test this affects fails there and is fixed at its cause. |
| Another run of this suite loads the machine during a timing test, or two parallel passes take every core. | D1's bound (two runs leave 4 logical processors free); timing tests in a pass of their own, taking the fastest of at least 5 (D3). If timing tests still fail under another run's load, a cross-run lock gets an item of its own ("Not in this item"). |
| The 12 slower cores make one worker much slower than another. | The count is measured (D1), and the longest tests are split (D9). |
| xdist behaves differently on Windows (workers started differently, Ctrl+Break, `tasklist`). | Criterion 3 runs it there; `tests/system_help.py` is unchanged. Workers are ordinary child processes in the controller's console group, so `Child.ask_to_stop`'s Ctrl+Break to a program's own group does not reach them; plan step 9 checks it. |
| A debugger (`pdb`) does not work in a worker. | The documents say to use `-n 0`. |
