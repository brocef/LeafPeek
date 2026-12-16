# Implement, round 1

Done on the item's worktree branch, after fast-forwarding it to `main` (the spec and plan commits were not on it yet). The
test speed-up item has not merged (no `tests/waiting.py`, no `tests/test_no_fixed_sleeps.py`), so this follows the spec's
"this item merges first": new tests wait only through the files' own helpers and the run's condition.

## What changed

- `leafpeek/host/plugins.py`: the pause after each line is gone. `_Process` now has `_fresh_state()` (shared by `__init__`
  and the tests' `_taker`), `stepped(now)`, `_read_line(line)`, a checking thread `_check` with `_check_once()`, and the
  `settled` property. Constants `MOST_LINES = 1_000`, `MOST_CHECKS = 2`, `MOST_SHARE = 0.2`, each with its reason.
  Every `notify()` became `notify_all()`. The lock is held only for the box, the counts and setting drawing and refusal;
  parsing, `collect`, checking and logging run without it. `Running.step` calls `stepped(now)` just before `send_state`.
  `end` writes the debug line about dropped drawings when the count is not zero. Docstrings of the class, `__init__` and
  `Running._collect` updated.
- Stand-ins `tests/plugins/burst/` and `tests/plugins/flood_listening/`. Neither sleeps.
- `docs/plugins.md` ("The host checks the newest drawing"), `docs/design.md` 12.5 (new paragraph "Reading a plugin's
  output", the discard paragraph's reason reworded) and section 19 (one entry), and the release note
  `docs/release-notes/upcoming/<this item>.md`.

## Step 1: the new tests failed on today's code, for the reasons the plan gives

- Criterion 1: `assert not ['_read: sleep']`.
- Criterion 2: the 5 s safety net reached (`it did not happen`), the drawing not yet `newest`.
- Criterion 4: `AssertionError: 3 checks between two steps` at the first step.
- The others failed only on missing names (`_fresh_state`, `MOST_CHECKS`, `settled`, `lines_read`).
- The restored criterion 3 test passed on today's code too (its plugin writes only on a change of mode, so nothing piles up);
  it is there so the case is covered through a running plugin.

## Criteria

1. No pause: `test_no_pause_in_reading_plugin_output` (syntax-tree check of `_read`, `_read_line`, `_check`,
   `_check_once`, `stepped`: no `sleep`, no `wait`/`wait_for`/`join` with a time). Passes.
2. Burst: `test_a_burst_of_stale_drawings_does_not_delay_the_newest`. Passes in about 0.1 s (today: the 5 s net).
3. Every refused case from a running plugin: `test_every_refused_case_from_a_running_plugin` in
   `tests/test_ui_parts_host.py`, restored. Whole, it took 2.2 s on this (busy) Mac, over the plan's 2 s, so it is split
   with `pytest.mark.parametrize` into 4 slices of every fourth case (about 0.6 s each). `_plugin_folder` gained
   `every_message` (default true, so the "says why once" test is unchanged).
4. Flood held back: `test_drawings_sent_without_a_pause_are_held_back`, rewritten as the plan says (steps with `now` moving
   0.1 s, waits on the run's condition for 3 checks or `settled`, 20 renewals). Passes.
5. Collect between drawings: `test_a_collect_between_drawings_is_handled_and_only_the_newest_is_checked`.
6. Refusals unchanged: `test_a_refused_drawing_keeps_the_last_good_one_and_says_why_once` (unchanged, through a running
   plugin) and `test_every_refused_case_is_the_plugin_s_problem_never_quoting` (now through `stepped`, `_read_line`,
   `_check_once`). Both pass with today's texts.
7. Threads end: `test_a_run_s_threads_end_without_another_step`, plus `tests/conftest.py`'s thread check over every test.
8. Closed while the reader is held: `test_a_run_closed_while_its_reader_is_held_says_goodbye` (goodbye file written,
   `stopped with exit code 0`, nothing "forcibly" in its log, all four threads end).
9. `test_an_unreadable_line_does_not_drop_a_waiting_drawing`.
10. `test_a_click_s_extra_drawing_does_not_leave_the_plugin_a_step_behind`.
11. `test_a_step_renews_only_within_the_share`.
12. The step-time tests (`test_misbehaving_plugins_do_not_disturb_the_others`, the loud plugin) pass unchanged.
13. Whole suite, check-rules and `tcw validate`: see "Checks" below. Windows: not run in this round (see below).

## Step 4: the work a flooding plugin costs

The host process's CPU time over wall time while stepping (`time.process_time` over `time.monotonic`, all its threads; the
plugin's own process not counted), main against this branch, Apple Mac. "big" is a stand-in writing, without end, a
drawing near the limits (2,000 outlines, 600 rows of 29 letters outside the basic range, 200 inputs, a chart of 4,000
points: 738,544 bytes, checked in about 5.6 ms); "flood" is `tests/plugins/flood` (tiny drawings).

The machine was not quiet: other sessions kept the load average at 6 to 9 before any full suite of this item ran, so the
"quiet" rows are really "busy", and "under load" added this item's full suite on top (load about 5 to 7).

| Plugin | Condition | main | branch |
|---|---|---|---|
| big | steps every 0.1 s, 100 steps | 0.181 | 0.150 |
| big | steps every 20 ms, 500 steps | 0.181 | 0.189 |
| big | every 0.1 s, during a full suite | 0.174 | 0.142 |
| flood | steps every 0.1 s | 0.003 | 0.012 |
| flood | steps every 20 ms | 0.005 | 0.046 |
| flood | every 0.1 s, during a full suite | 0.003 | 0.012 |

Every branch figure is under a quarter of a core, so `MOST_SHARE` (0.2) and the byte limit (`LONGEST`) are kept. The
flood figures rise because the branch reads 1,000 tiny lines per renewal where main read about 40 a second; they stay far
under the bound. The slowest `Plugins.step` was 0.1 ms on the branch in every condition (main: up to 5.8 ms). Checks per
second for "big": 19 at 0.1 s steps (two per renewal, as designed), 24 at 20 ms steps (renewals skipped by the share rule).
No wake-ups of the writer showed as a cost.

## Departures from the plan, and things found

- **`settled`** means: the reader waits for a renewal, or its output has ended; nothing is being checked; and the box is
  not both full and checkable. "Waiting for input" (blocked in `readline`) is not counted, because it cannot be told from a
  reader that is about to read the next of many lines without a flag that flickers with every line, which would let the
  flood test see a false "settled". The flood tests (criteria 4 and 8) need only the reader at its limit. The renewal
  clears the reader's "held" mark itself, so a test that steps and then waits cannot see the mark left from before.
- **Criterion 7's test** sets `MOST_CHECKS` to 0 for the run, so the checker is certain to be waiting for a renewal with
  the newest drawing in its box (with two checks it could, by timing, have checked the newest and be waiting for input). It
  waits by polling (the file's `wait_for`) for all 501 lines read and the box full, then turns the plugin off with no step.
- **`burst`** reads its `mode` file from its data folder (given in `hello`), not its own folder, so no test writes into
  `tests/plugins/`.
- **A test that relied on every drawing being checked:** `test_nothing_of_a_running_plugin_s_drawing_with_a_dialog_is_drawn`
  had its plugin answer `hello` with the good drawing and every later message with the refused one; the two arrive
  together, and the good one is now replaced before it is checked. Its plugin now sends the refused drawing only once a
  file exists, which the test writes after the good drawing is shown. The plan's risk search (waits on a drawing without
  stepping) found nothing else: `test_development.py` steps in its wait, and the `Host` tests step through the host.
- `_Process.end` keeps its own polling while it waits for the program to end; it is not on the reading or checking path,
  and the spec leaves it.

## Checks

- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors, 0 warnings.
- Full suite on the Mac: 4045 passed, 112 skipped in 704 s (11 min 44 s), exit 0.
- `tests/test_plugins.py` and `tests/test_ui_parts_host.py`: 317 passed (before the dialog test fix: 316 and that one).
- **Windows:** not run in this round; no Windows session was reachable from this agent. `tests/test_plugins.py` and
  `tests/test_ui_parts_host.py` on the Windows PC are left for the owner's QA (or the Windows peer session), as plan step
  6 allows. The code uses only `threading` and the pipes the platform layer already gives, the same on both systems.
