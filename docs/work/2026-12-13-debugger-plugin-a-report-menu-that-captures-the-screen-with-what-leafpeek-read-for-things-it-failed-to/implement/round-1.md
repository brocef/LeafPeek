# Implement round 1

Answers no rejection: this is the first round. The spec and plan are those accepted after spec review rounds 1 and 2 (comments
of 2026-12-13); the QA plan is the comment 20261213T221721Z. Branch `report-menu`, from 4d11b92, one commit per plan step.

## What was done, step by step

1. **The engine keeps its newest picture, only when asked** (a74cf2c). `leafpeek/engine/loop.py`: `KEPT_FOR = 2.0`, `GONE`,
   the frozen `KeptPicture` (`at`, `time`, `window`, `pixels`, `font_set`, `pictures_from`, `readings`, `completed`, `areas`,
   `values`), `Engine(keep_last_picture=False)`, `_kept_picture()` (drops a record older than `KEPT_FOR` by the monotonic clock,
   under `_kept_lock`), `_newest_picture_at()`, and `stop` drops both. `process` reads with `used = font_set or
   self.font_set()` and, when keeping, stores the record in one assignment under `_kept_lock` after the snapshot (in a small
   method `_keep_picture`); a moment without a picture drops it for `GONE` reasons (and `_picture_at` with it) or when more than
   `KEPT_FOR` seconds of game time after it. The search `grep -rn "pixels\[.*\] *=\|pixels\.fill\|np\.copyto" leafpeek` was
   repeated first: only leafpeek/platform/win/overlay.py:201 (the overlay's own surface) and leafpeek/frames/replay.py:44 (a new
   array), as the spec says, so the array is kept, not copied. Five tests in tests/test_engine.py (criterion 6), red first
   (`TypeError` for `keep_last_picture`), then green.
2. **`readings.json`** (6c3ba69). New `leafpeek/host/readings_file.py`: `WITHHELD`, `readings_file(kept, about, readers)` with the
   spec's fields in order, `_withhold` over `values`, `completed` and `accepted`, and `counted`. New tests/test_readings_file.py:
   the field order with the level and its area (criterion 7's part), other players' words withheld (criterion 8), and a field
   with nothing read left `null`. The withholding test was seen red by turning the replacement off.
3. **The collector saves reports** (f3cd189). `RecordingWriter(made=False)` in leafpeek/frames/recording.py, with
   `test_a_writer_fills_a_folder_its_caller_made` and `test_a_made_folder_must_exist_and_be_empty` (missing; holding a file,
   left untouched); the existing test of a path that exists passes unchanged. leafpeek/host/collecting.py: the constants,
   `KINDS` gains `report`, `read_from`, `join`, `end` joins for 2 seconds, `_save_miss`, `_write_report` (thread `leafpeek
   report`), `_remove` (5 tries, 0.1 s apart, a warning naming what is left), `_report_line`, and `_line`'s docstring as decision
   7. 26 new tests in tests/test_collecting.py (criteria 7, 9, 10, 11, 12). They passed at their first run, so each rule was
   broken in turn and the matching test watched fail: one removal try (retry test), no rename retry, no cut of the text, `exist_ok`
   instead of `os.mkdir` (the folder-already-there test), no "still being saved" check, no removal at all (5 tests).
4. **The host** (10b6444). `Engine(..., keep_last_picture=collector is not None)`, then `read_from` through `getattr`. Two tests
   in tests/test_host.py (criterion 13): the first was red without the change; the renamed-copy test guards a rule that already
   held, so it was seen red by granting leave to every plugin found.
5. **The Development panel's menu** (5b43a58). New `leafpeek/devtools/development/menu.py` (`KINDS`, `REPORT_DELAY = 5`, `Menu`);
   `Panel` draws its rows first whenever it has a results folder, hides Capture and Start Recording while the menu is busy, ticks
   it, and handles a `collected` of kind `report` before any task count. The existing tests changed are exactly the 27 lines of
   the plan's table (the grep found no other), each only by the Report row placed first or `"Report"` added to a list of
   buttons. Nine new tests (criteria 1 to 5) and the host process test (criterion 14); with tasks.py put back as before, 27
   tests failed.
6. **Records** (19e3d57). `leafpeek.capabilities/tools/development-reports` (Supported, subjects
   `leafpeek.taxonomy/recording-and-replay` and `leafpeek.taxonomy/diagnostics`) and `leafpeek.taxonomy/frame/recording/report`,
   with the spec's texts, as capabilities.yaml declares. Checked against `tools/development-tasks`, which is unchanged and does
   not contradict it.
7. **Documentation Sync** (f60338e). The project declares no Documentation Sync entries; the standing rules fired as the plan
   says: docs/recordings.md (the opening paragraph names `reports/`; "Watching" also whenever the owner plays in development
   mode; "The lines" gains the report line, CRLF on Windows, whole lines within one LeafPeek and no promise across programs;
   "On each line" gains `report`; "How it works inside" gains the kind; the new part "Reports"), docs/design.md 12.5 (the menu,
   the kind, the kept picture, why the Development plugin and not the Debugger, decided 2026-12-13), 14.2 (`reports/`, never
   counted or deleted) and 14.5 (`WITHHELD`), docs/plugins.md, README's development paragraph, and the agent guide's sentence on
   `tasks/events.jsonl` (CLAUDE.md is a link to AGENTS.md, so one change covers both). The plan's three greps each find their lines.
8. **Checks**, below.

## Test result (run just now)

- `PYTHONPATH=<worktree> .venv/bin/pytest -q`: 2444 passed, 45 skipped in 355.80s (after step 7; the step 1 run gave 2397
  passed, 45 skipped).
- `PYTHONPATH=<worktree> .venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. (Without `PYTHONPATH`,
  in a worktree, the main repository's copy of the rules runs and lists its own table of forbidden names in
  leafpeek/tools/rules.py; that is the worktree setup, not this change.)
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **The refusal order.** The plan fetched the kept picture before taking the lock, which would refuse "no picture" before
  "still being saved" and "100 reports", against the spec's order. The picture is now asked for under `_lock`, after those two
  checks. The engine never takes the collector's lock while holding `_kept_lock`, so the two locks cannot wait on each other.
- **The saving thread is started under the lock**, not after it. A thread not yet started says `is_alive()` False, so a second
  request in that gap would have passed the "still being saved" check. Starting a thread is quick; the slow writing is still all
  outside the lock (`test_a_slow_report_does_not_hold_the_lock`).
- **`Menu.rows(now, blocked)` became `Menu(send, blocked)`**, `blocked` a function, so that the actions (Report, a kind) also do
  nothing while a task capture counts down, for a click on a drawing made just before. For the same reason the panel's
  `capture` and `start` do nothing while the menu is busy. The menu sends through `lambda message: self.send(message)`, so
  `main.py` needed no change: it already sets `panel.send` after remaking the panel at `hello`, which the menu then uses. The
  plan's main.py change was not needed.
- **The answer row in the panels without tasks.** Today they draw no answer (no task answer can reach them). A report's answer
  can, and criterion 4 asks that it be shown, so those panels now draw it after their rows; nothing changes for a panel without
  a results folder (criterion 1, tested).
- **The process test** moves the host's clock 6 seconds on (calling `Host._step` with it) rather than pushing observations:
  the panel's countdown runs on `state.time`, which the host takes from its own clock, and the fake collector needs no picture.
- Small choices the plan left open: the `FileExistsError` refusal's text is `the report's folder is already there: <error>`;
  `withheld` always lists every field of `WITHHELD` (the rule), not only those that held text; an extra test,
  `test_a_field_nothing_was_read_for_stays_empty`.

## Records changed

- Capabilities: new `leafpeek.capabilities/tools/development-reports`, as declared.
- Taxonomy: new `leafpeek.taxonomy/frame/recording/report`, as declared.
- This item: moved to implement; this round.

## Still to do outside this round

- **Windows.** The Windows session (`lp-win`) pulls the branch and runs `.venv\Scripts\pytest tests/test_collecting.py
  tests/test_readings_file.py tests/test_recording.py tests/test_engine.py tests/test_host.py tests/test_development.py
  tests/test_plugins.py tests/test_os_boundary.py tests/test_host_process.py`: removing a half-written report folder, renaming
  `readings.json.new`, appending with CRLF, and the plugin process on Windows.
- **QA** by the owner with the rest, as the QA plan says.

## Files

leafpeek/engine/loop.py, leafpeek/host/readings_file.py, leafpeek/frames/recording.py, leafpeek/host/collecting.py,
leafpeek/host/host.py, leafpeek/devtools/development/menu.py, leafpeek/devtools/development/tasks.py, tests/test_engine.py,
tests/test_readings_file.py, tests/test_recording.py, tests/test_collecting.py, tests/test_host.py, tests/test_development.py,
docs/recordings.md, docs/design.md, docs/plugins.md, README.md, AGENTS.md (CLAUDE.md links to it),
docs/capabilities/tools/development-reports/, docs/taxonomy/frame/recording/report/.
