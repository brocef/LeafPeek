# Plan: a Report menu in the Development plugin that saves the picture with what LeafPeek read from it

Revised on 2026-12-13 with the spec (spec review rounds 1 and 2). Five steps of code and tests, then the records, the documents and
the checks. `.venv/bin/pytest` passes after every step. Every test makes its own pictures (`test_status_bar.frame_with`, or
plain NumPy arrays) and writes only under `tmp_path`; none needs the game, and none is a live test. No code goes into
`leafpeek/platform` (spec, "Platforms").

## One item, not split

The core's part (steps 1 to 4) and the panel's menu (step 5) are of no use to the owner apart, and together they are smaller
than the first version, which no longer needs a reporter class, a second leave, new messages or a split of the events writer.
The steps keep each part separately tested. No child items. No blockers, and no collection task: the feature makes its own
data; the owner's part is the QA at the end. Two related items were filed with this revision (spec, Non-goals): the reading
classification test and the panel's waiting timeout; neither blocks this one.

## Step 1: the engine keeps its last picture, only when asked

`leafpeek/engine/loop.py`:

- `KEPT_FOR = 2.0` (seconds of game time a kept picture lasts without a newer one) and `GONE = {CaptureReason.WINDOW_GONE,
  CaptureReason.MINIMIZED, CaptureReason.OFF_SCREEN, CaptureReason.STREAM_LOST}`.
- New frozen dataclass `KeptPicture` with the spec's fields: `at`, `time`, `window`, `pixels`, `font_set`, `pictures_from`,
  `readings`, `completed`, `areas`, `values`. Its docstring: for the host's collector only (design 12.5); not part of the
  engine's public interface.
- `Engine.__init__` gains `keep_last_picture: bool = False` (docstring: "keeps the newest picture with what was read from it,
  for development mode's reports; off for every other program"); `self._keep = keep_last_picture`, `self._kept:
  KeptPicture | None = None`, `self._picture_at: float | None = None`, `self._kept_lock = threading.Lock()`.
- New method `_kept_picture(self) -> KeptPicture | None`: under `_kept_lock`, when `self._kept` is not None and
  `time.monotonic() - self._kept.at > KEPT_FOR`, sets `self._kept = None`; returns `self._kept`. New method
  `_newest_picture_at(self) -> float | None` returns `_picture_at` (for the refusal's age).
- `Engine.stop` sets `_kept` and `_picture_at` to None under `_kept_lock`.
- `Engine.process`: `used = font_set or self.font_set()` passed to `analyse`; after the snapshot (loop.py:126), when
  `self._keep`: with a picture, `self._kept = KeptPicture(time.monotonic(), seen.time, seen.window, seen.pixels, used,
  self._frames.pictures_from, MappingProxyType(dict(readings_seen)), MappingProxyType({n: r for n, r in readings.items() if
  readings_seen.get(n) != r}), MappingProxyType(areas), self.state._values)` and `self._picture_at` set to its `at`, in one
  block under `_kept_lock`; without one, `self._kept = None` (and `_picture_at` None) when `seen.reason in GONE`, or
  `self._kept = None` when it is older than `KEPT_FOR` by `seen.time`. Import `time`. `StateView` is not changed.

Before writing it, repeat the spec's search (`grep -rn "pixels\[.*\] *=\|pixels\.fill\|np\.copyto" leafpeek`); if anything
writes into an observation's pixels, store `seen.pixels.copy()` instead and say so in the implement round.

Tests, tests/test_engine.py (an `Engine(frames=PushInput(), keep_last_picture=True)` fed with `engine.process`), spec
criterion 6:

- `test_the_kept_picture_holds_what_was_read_from_it`: `_kept_picture().pixels is` the array; `.readings == analyse(...)`
  for the same font set; `.areas["level_badge"] == engine.state.areas()["level_badge"]`; `.font_set == engine.font_set()`.
- `test_a_moment_without_a_picture_keeps_it_until_the_window_goes_or_two_seconds_pass`: `TIMED_OUT` 1 s later keeps the same
  object; `MINIMIZED` makes it None; with a fresh picture again, no picture 2.5 s later makes it None.
- `test_nothing_is_kept_before_the_first_picture_or_by_default`: None on a new engine; an `Engine()` keeps nothing after the
  same observation; `StateView` has the same public names as before (compare `dir` with a list in the test).
- `test_a_stalled_engine_never_hands_out_an_old_picture`: after one picture, `leafpeek.engine.loop.time.monotonic` patched to
  return 2.5 seconds later: `_kept_picture()` is None and `engine._kept` is None; with the clock put back it stays None;
  `_newest_picture_at()` still gives the picture's `at`.
- `test_stopping_the_engine_drops_the_kept_picture`: after one picture, `engine.stop()`: `_kept_picture()` and
  `_newest_picture_at()` are None.

Fails before the change: no `keep_last_picture`. Done when these and all of tests/test_engine.py pass.

## Step 2: the readings file

New `leafpeek/host/readings_file.py`:

- `WITHHELD = {"player_shop": ("title", "seller")}`, with a comment: the value fields that hold other players' words; any new
  reader of another player's text (a party list, chat) adds its fields here (design 14.5; the separate classification item
  will make a test force the choice).
- `readings_file(kept: KeptPicture, about: str, readers: list[str]) -> dict`: the spec's fields in order, values through
  `leafpeek.host.plugins.plain`, areas by picking `x`, `y`, `width`, `height`, `reason`, `scale`, then `_withhold` on
  `values`, `completed` and `accepted`: for each name in `WITHHELD` whose value is a mapping, each listed field becomes
  `"withheld"` when it is not None.
- `counted(dump) -> tuple[int, int]`: values with and without a value.

Tests, new tests/test_readings_file.py, with a `KeptPicture` from a real `Engine(keep_last_picture=True).process` of
`frame_with(...)`: `test_the_fields_are_in_order_with_the_level_and_its_area` (part of criterion 7);
`test_other_players_words_are_withheld` (criterion 8: a `KeptPicture` whose `readings` and `values` hold a
`PlayerShop(title="Cheap Things", seller="Someone", …)`, built as tests/test_debugger.py builds one; neither text in
`json.dumps` of the result; both `"withheld"`; `withheld` lists both).

Done when tests/test_readings_file.py passes with the rest.

## Step 3: the collector saves reports (the riskiest change, isolated)

First, `leafpeek/frames/recording.py`: `RecordingWriter.__init__` gains the keyword `made: bool = False` (docstring: "`made`:
`path` is a folder the caller has just made, empty; only `frames/` is made inside it"). Without it, nothing changes (a path
that exists raises `FileExistsError`; `frames/` made with `parents=True`). With it: `path` must be a folder with nothing in
it, else `FileExistsError` (a missing folder too: "the folder for this recording was not made"); then `(path /
FRAMES_FOLDER).mkdir()` without `parents` or `exist_ok`. No other caller passes it. Tests, tests/test_recording.py:
`test_a_writer_fills_a_folder_its_caller_made` (an empty `tmp_path / "r"` made first; `read_entries` reads the result);
`test_a_made_folder_must_exist_and_be_empty` (missing, and one holding a file: both `FileExistsError`, the file untouched);
the existing test at :105 (a path that exists, without `made`) passes unchanged.

Then `leafpeek/host/collecting.py`:

- Constants: `REPORTS = "reports"` (beside `tasks/` in the data folder), `MOST_REPORTS = 100`, `FRESH = KEPT_FOR` (from
  loop.py), `ABOUT = re.compile(r"[a-z][a-z-]{0,19}")`, `READER = re.compile(r"[a-z][a-z0-9_]{0,39}")`, `MOST_READERS = 20`,
  `READINGS = "readings.json"`, `TRIES = 5`, `PAUSE = 0.1`. `KINDS` gains `report`.
- `__init__`: `self.reports = folder.parent / REPORTS` (worked out once, as `folder`), `self._engine = None`,
  `self._saving: threading.Thread | None = None`. `read_from(engine)` sets `_engine`.
- `ask`: right after the kind check, `if kind == "report": return self._save_miss(message, answer)`, so the task, amount and
  seconds checks are untouched.
- `_save_miss(message, answer)`: every check uses `fullmatch`. The refusals of the spec, in its order and with its texts:
  `kept = engine._kept_picture()`; when None, `at = engine._newest_picture_at()` gives the age text (`f"{age:.1f}"`) when
  not None, else the no-picture text. Then, under `_lock` and nothing else there (spec decision 11): the "still being saved"
  check (`_saving` alive), `self.reports.mkdir(parents=True, exist_ok=True)`, the name (`report-<about>-<%Y%m%d-%H%M%S>`,
  `-2`, `-3` … while that path exists), `os.mkdir(path)`, and `_saving` set to the new thread (started after the lock is
  released). `FileExistsError` from `os.mkdir`: refused with the error, nothing removed. Another `OSError`: `failed`,
  nothing to remove. The thread `leafpeek report`, outside the lock: `with RecordingWriter(path, notes=f"report {about}",
  start=kept.time, made=True) as writer: writer.frame(Frame(...))`, then `readings.json.new` written and `replace`d, the
  `replace` tried once more after `PAUSE` on `OSError`. On any exception (the header's included): the writer, if made, is
  closed (by `with`), then `_remove(path)`, since `os.mkdir`'s success proved the folder is this report's; `log.exception`;
  `failed`. Every outcome with a valid `about` writes its line through `_line` under `_lock` before `answer`; `text` cut as
  in `_note`; `folder` not cut (spec, "The events line").
- `_remove(path)`: `shutil.rmtree(path)` tried up to `TRIES` times, `PAUSE` apart; after the last, if `path` still exists, a
  warning names it. Returns nothing; the line's `folder` is `str(path) if path.is_dir() else ""`, read afterwards.
- `join(timeout)`: joins `_saving` for at most `timeout` seconds; it cannot stop a slow writer, which goes on and ends whole
  or removed. `end()` also calls `join(2)`; its docstring says that after 2 seconds the plugin is told the outcome so far.
- `_line`'s docstring: replace "another copy of LeafPeek appending at the same time cannot overwrite it" with the spec's
  decision 7 (whole lines, and a result kept with its complete line, within one program; no promise across programs, since
  `O_APPEND` is not atomic on Windows, CPython issue 86772; lines end in CRLF on Windows).

Tests, tests/test_collecting.py (a `TaskCollector(clips, tmp_path / "tasks")` with `read_from` given a fake engine whose
`_kept_picture()` returns a `KeptPicture` from a real `Engine.process`, its `at` set as each test needs; every test joins the
collector before it ends, since tests/conftest.py fails a test whose threads still run):

- `test_a_report_is_a_recording_of_the_picture_with_its_readings` (criterion 7).
- `test_wrong_report_requests_are_refused_and_make_nothing`, parametrized over criterion 9's `about` values (including
  `"level\n"`) and readers; `test_a_report_without_an_engine_is_refused`; `test_a_second_report_while_one_is_saved_is_refused`
  (hold `RecordingWriter.frame` on a `threading.Event`, as tests/test_clips.py holds a write);
  `test_a_hundred_waiting_reports_refuse_another`; `test_no_kept_picture_is_refused`;
  `test_an_old_picture_is_refused_with_its_age` (2.5 s: the text holds `2.5 seconds old`). Each leaves `reports/` as it was.
- `test_a_report_that_cannot_be_written_fails_and_leaves_nothing` (criterion 10, `caplog` has the traceback);
  `test_a_folder_that_resists_removal_is_retried` (`shutil.rmtree` patched to raise `PermissionError` twice, then the real
  one: the folder is gone); `test_a_folder_never_removed_is_named_in_the_log_and_the_line` (always raises: the warning names
  it, the line's `folder` is its path); `test_a_folder_that_already_exists_is_refused_and_left_alone` (`os.mkdir` patched
  in `leafpeek.host.collecting` to make the folder with a file in it and then raise `FileExistsError`: refused, the file
  still there); `test_a_header_that_cannot_be_written_fails_and_leaves_nothing` (`RecordingWriter` patched to raise
  `OSError`: `failed`, no folder); `test_a_rename_that_fails_once_is_retried` (`Path.replace` patched to fail the first time:
  `saved`); `test_a_slow_report_does_not_hold_the_lock` (hold `RecordingWriter.frame` on a `threading.Event`; meanwhile a
  task capture `ask` answers without waiting; then release and join).
- `test_each_report_adds_one_line_to_the_events_file` (criterion 11): for saved, failed and refused, parse the new line with
  `json.loads`; `list(line) == ["time", "event", "about", "status", "name", "folder", "text"]`; each of `event`, `about`,
  `status`, `name`, `folder`, `text` equals its expected value (name and folder from the answer and `tmp_path`, text from the
  answer); `datetime.fromisoformat(line["time"]).utcoffset() is not None`. No search for digits.
  `test_a_report_s_long_text_is_cut` (a failure whose error is 400 letters: `len(text) == 300`; `folder` is the whole path,
  not cut, with the data folder under a `tmp_path` subfolder whose name makes the path longer than 300 letters);
  `test_a_report_is_saved_when_the_events_file_cannot_be_written` (the events path made a folder first);
  `test_a_bad_about_writes_no_line`.
- `test_a_report_never_lands_between_a_result_and_its_complete_line` (criterion 12): hold a task capture's `told` callback
  until a report has been asked for and is waiting on `_lock`, then release; the file's lines are result, complete, report
  or report, result, complete.
- `test_a_report_s_name_is_numbered_within_one_second` (two reports with a fixed `datetime`).

Done when tests/test_recording.py, tests/test_collecting.py and tests/test_development.py pass.

## Step 4: the host turns keeping on and hands over the engine

`leafpeek/host/host.py`: `Engine(..., keep_last_picture=collector is not None)`; after it, `read_from = getattr(collector,
"read_from", None)`, called with `self.engine` when not None. Nothing else in the host or plugins.py changes.

Tests, tests/test_host.py (criterion 13), built as `test_only_plugins_in_the_development_folder_may_collect` (:573):

- `test_a_development_host_keeps_the_last_picture_and_gives_the_collector_its_engine`: a fake collector with `read_from`
  records its argument (`is host.engine`), and `host.engine._keep` is True; a Host without a collector: False.
- `test_a_renamed_copy_of_the_development_plugin_among_the_player_s_plugins_gets_no_leave`: copy
  `leafpeek/devtools/development` to `tmp_path / "plugins" / "devcopy"` with its `plugin.yaml` given another title; a Host
  with that plugins folder, a development folder and a fake collector: the copy's manifest has `collects` False, the real
  one's True.

Done when these and all of tests/test_host.py, tests/test_plugins.py and tests/test_run.py pass.

## Step 5: the Development panel's menu

- New `leafpeek/devtools/development/menu.py`: `KINDS`, a tuple of `(id, button text, readers)` in the spec's order;
  `REPORT_DELAY = 5`; `class Menu` with `level` (`closed`, `report`, `kinds`, `counting`, `saving`), `due`, `chosen`, `send`;
  `rows(now, blocked)` returning the spec's rows for its level (`blocked`: a task capture counts down, so `[Report]` does
  nothing), the kinds four to a row; actions `open`, `unrecognized`, `back`, `choose(kind)` (one bound action per kind
  button), `cancel`; `tick(now)` sends the `collect` once when due and goes to `saving`; `busy` (counting or saving);
  `answered()` back to closed.
- `leafpeek/devtools/development/tasks.py`, `Panel`: a `menu = Menu()` sharing `send`; `rows` puts `menu.rows(now,
  self.due is not None)` first whenever `self.results is not None`, including the "No collection tasks" and "No tasks folder"
  cases; Capture and Start Recording are not drawn while `menu.busy`; `tick` also ticks the menu; `answered` for `kind`
  `report` calls `menu.answered()`, sets `answer` (red for refused or failed) and returns before the task counts.
  `main.py`: `DevelopmentPlugin.receive` keeps the menu's `send` when it remakes the panel at `hello`. Nothing else.

Existing tests whose expectations change, updated in this same step so the suite passes after it. Every `Panel` these tests
make has a results folder (`panel_of` always passes one), so each now draws the Report row first and the `Report` button.
Each change is only that row inserted at index 0 (indices of the rows below move up by one) or `"Report"` put first in an
exact list of buttons; nothing else in them changes. Found with `grep -n 'texts(\|rows\[[0-9]\]\|buttons(' tests/test_development.py`,
then each read (line numbers as of a5e794f):

| Test | Lines | What changes |
|---|---|---|
| `test_the_panel_starts_on_the_first_unfinished_task_and_moves_between_tasks` | 172, 175, 177 | `texts(rows)[0]`, `[1]` become `[1]`, `[2]` |
| `test_only_the_tasks_that_fit_are_shown_with_a_count_of_the_others` | 201, 203 | `[:2]` becomes `[1:3]`, `[2]` becomes `[3]` |
| `test_with_no_task_that_fits_the_panel_says_so_and_offers_no_button` | 214, 216, 218 | the exact list gains `"Report"` first; `rows[2]` becomes `rows[3]`; `buttons(rows) == []` becomes `["Report"]`; `[0]` becomes `[1]` |
| `test_when_the_source_is_not_known_every_task_is_shown_with_a_warning` | 223, 225 | `[:3]` becomes `[1:4]`; the exact list gains `"Report"` first |
| `test_a_panel_given_a_computer_other_than_mac_or_windows_treats_it_as_not_known` | 237 | `[:3]` becomes `[1:4]` (line 233 compares two panels alike and is unchanged) |
| `test_the_panel_made_from_a_hello_shows_only_the_tasks_that_fit` | 258 | `[:2]` becomes `[1:3]` (line 261, a `hello` without `tasks_folder`, is unchanged: no menu) |
| `test_previous_and_next_are_shown_only_with_more_than_one_task` | 267 | `[0]` becomes `[1]`; buttons `["Report", "Start Recording"]` |
| `test_a_collected_task_is_green_and_keeps_its_button` | 274, 276 | `rows[1]` becomes `rows[2]`; buttons `["Report", "Start Recording"]` |
| `test_capture_with_a_delay_counts_down_and_then_asks_once` | 289, 293 | buttons `["Report", "Cancel"]` (the menu shows `[Report]`, doing nothing, during a task countdown) and `["Report", "Capture"]` |
| `test_cancel_during_the_countdown_asks_nothing` | 312 | buttons `["Report", "Capture"]` |
| `test_start_recording_asks_and_the_panel_shows_the_time_and_stop` | 321, 324, 330, 331 | buttons `["Report", "Stop Recording"]` (twice); `texts(rows)[1]` becomes `[2]`; buttons `["Report", "Previous", "Next", "Start Recording"]` |
| `test_a_recording_that_failed_part_way_is_counted_since_its_pictures_are_kept` | 341 | `texts(...)[1]` becomes `[2]` |
| `test_previous_and_next_are_hidden_during_a_countdown` | 349 | buttons `["Report", "Cancel"]` |
| `test_a_refused_recording_gives_the_buttons_back` | 358 | buttons `["Report", "Previous", "Next", "Start Recording"]` |
| `test_a_missing_tasks_folder_is_said_in_the_panel` | 408, 410 | both exact lists gain `"Report"` first |

Unchanged, checked: the tests that look only at the last row (`[-1]`), find a button by its text (`press`), compare two
panels' rows with each other (233, 372-374), check that no button text repeats (392-403: `Report` appears once), find a row
by its text (wrong task file), and the plugin process test (:428, which looks for "Development" anywhere in the panel). The
implementer runs the grep again before editing, and any further match is updated the same way and named in the implement
round. No other test file draws the Development panel (`grep -ln "panel_of\|Panel(" tests/`).

New tests, tests/test_development.py:

- `test_without_a_tasks_folder_the_panel_is_as_before` (criterion 1: rows for a panel without `results` equal today's,
  compared with the rows listed in the test); `test_the_menu_is_first_even_with_no_tasks`.
- `test_the_menu_steps_through_its_levels_with_back` (criterion 2).
- `test_a_report_is_asked_for_after_the_countdown`, `test_cancel_asks_for_nothing`,
  `test_no_capture_or_recording_button_while_a_report_counts_down_or_saves` (criterion 3, with a list as `send`).
- `test_a_report_s_answer_is_shown_and_counts_nothing` (criterion 4).
- `test_every_reader_that_comes_with_leafpeek_is_named_by_a_kind` (criterion 5).
- `test_a_development_host_shows_report_and_passes_a_report_to_the_collector` (criterion 14): a `leafpeek.Host(PushInput(),
  tmp_path / "data", development=REPOSITORY / "leafpeek" / "devtools", collector=FakeCollector(...))` whose fake collector
  answers `collected` `saved`; step the host with pushed observations until the Development panel shows `Report`; click
  Report, Unrecognized element and Level; push observations whose times pass the 5-second countdown; the fake collector got
  one `collect` with `kind` `report` and `about` `level`, and the panel shows the answer. Built like
  `test_the_development_plugin_runs_draws_its_panel_and_ends_a_leftover_recording` (:428) and the process tests of
  tests/test_host_process.py; the host is closed in a `finally`.

Done when tests/test_development.py, tests/test_tasks.py and tests/test_host_process.py pass.

## Step 6: the records

- `printf '%s' "<the spec's description>" | tcw capabilities add tools/development-reports` with the name, status Supported
  and subjects `leafpeek.taxonomy/recording-and-replay` and `leafpeek.taxonomy/diagnostics`.
- `printf '%s' "<the spec's description>" | tcw taxonomy add "Report" --parent leafpeek.taxonomy/frame/recording`.

Done when `tcw capabilities show leafpeek.capabilities/tools/development-reports` and `tcw taxonomy show
leafpeek.taxonomy/frame/recording/report` print them, and `tcw validate` is clean.

## Step 7: Documentation Sync

The project declares no `work.documentation`; the standing rules are "keep docs/design.md up to date when a decision
changes" and "keep the taxonomy and capabilities up to date" (step 6). These fire (criterion 15):

- `docs/recordings.md`: a new part **"Reports"** after "Collection tasks": the owner plays with `LEAFPEEK_DEVELOPMENT=1` on
  both computers (the PowerShell form too) so the button is there; how to file one (Report, Unrecognized element, the kind,
  5 seconds to put the mouse where it should be, Cancel); where it is (`reports/report-<about>-<time>/`, a recording of one
  picture with `readings.json`); `readings.json` field by field; other players' words `"withheld"`; never deleted by
  LeafPeek, the 101st refused; a folder there without `readings.json` is a failed report to delete; agents watch
  `tasks/events.jsonl` whenever the owner plays in development mode, and at the start of each session list `reports/` and
  handle any report missed; the session on the computer where the report was made handles it (look at the picture and
  `readings.json`, find why the kind's readers did not read it, note it in the work item that covers that reader or file a
  new one, cut any crop a test needs with names blurred, then delete the report folder and say so); a report folder never
  enters the repository. In "Watching for results": "Watching" no longer says "while a task waits" only; "The lines" gains
  the report line, says lines end in CRLF on Windows and readers strip line ends, and that lines are whole within one
  LeafPeek (one runs per computer); "On each line" gains `report`.
- `docs/design.md`: 12.5, the Development plugin's paragraph (:1391-1410): `collect` gains the kind `report` (`about`,
  `readers`), the engine's kept picture is only for development mode, the Report menu is there rather than in the Debugger
  (decided 2026-12-13, with the reason); 14.2 (:1652-1656): the `reports/` folder, never counted or deleted by the screenshot
  limit; 14.5: one sentence, a report's `readings.json` withholds other players' words (`WITHHELD` in
  leafpeek/host/readings_file.py) and the report stays in the data folder.
- `docs/plugins.md` (:194): the `collect` sentence gains the kind `report`.
- `README.md` (:165): the development paragraph gains the Report menu and "start it this way whenever you play, on both
  computers".
- `AGENTS.md` and `CLAUDE.md` (the sentence on `tasks/events.jsonl`, line 30 of CLAUDE.md): "…to process each result as it
  arrives, and each report the owner files, whenever the owner plays in development mode (docs/recordings.md, "Watching for
  results" and "Reports")."

Done when `grep -n "readings.json" docs/recordings.md docs/design.md`, `grep -n "CRLF" docs/recordings.md` and `grep -n
"Reports" AGENTS.md CLAUDE.md` each find their lines.

## Step 8: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (clean) (criterion 16).

## Verification beyond the tests

- **Windows.** The Windows session (`lp-win`) pulls and runs `.venv\Scripts\pytest tests/test_collecting.py
  tests/test_readings_file.py tests/test_recording.py tests/test_engine.py tests/test_host.py tests/test_development.py tests/test_plugins.py
  tests/test_os_boundary.py tests/test_host_process.py`, for removing a half-written report folder, renaming
  `readings.json.new`, appending with CRLF, and the plugin process on Windows; noted in the implement round.
- **The game**, by the owner at the end with the other QA: the QA plan's scenarios on the Mac and on Windows. Not testable
  here: that the picture saved has no overlay drawings, that clicking the menu never takes the keyboard from the game, and
  how old the newest picture is at 4K on Windows.
- **The owner's first real report**: the 48 that was not read on Windows (the request's origin) is the natural first one;
  the Windows session processes it following docs/recordings.md, "Reports".

## Traceability

| Spec criterion | Step |
|---|---|
| 1-5, 14 | 5 |
| 6 | 1 |
| 7, 8 | 2, 3 |
| 9-11 | 3 |
| 12 | 3, 5 |
| 13 | 4 |
| 15 | 3 (docstring), 7 |
| 16 | 8 |

## Corrected during implement round 1

- Step 3: the kept picture is asked for under `_lock`, after the "still being saved" and "100 reports" checks, so that the
  refusals come in the spec's order; and the report's thread is started under the lock, since a thread not yet started is not
  "alive" and a second request in that gap would pass the check. All writing stays outside the lock.
- Step 5: `Menu(send, blocked)` with `blocked` a function, instead of `rows(now, blocked)`, so that the menu's actions also wait
  during a task countdown; the panel's Capture and Start Recording actions wait while the menu is busy; the panels without tasks
  also draw a report's answer; `main.py` is unchanged, since the menu sends through the panel's `send`, which main.py already sets.
- Step 5's process test moves the host's clock on rather than pushing observations: the countdown runs on the host's clock.

## Corrected after the code reviews (implement round 2)

- Step 1: `KeptPicture` has no `at`; its age is `FrameInput.now() - time`, on the frame input's own clock (new `now()` on each
  input), and `_newest_picture_at()` became `_newest_picture_age()`. `process` keeps nothing once the engine is stopped. The
  stalled-engine test moves a `PushInput`'s clock rather than patching `time.monotonic`.
- Step 3: `end()` does not join; `Host.stop` closes the collector and then joins for `REPORT_WAIT` (5 s) before closing the plugins (step 4). Retries wait 0.1,
  0.2, 0.4 and 0.8 s, for the removal and for the rename. A thread that cannot start fails the report and removes its folder.
  The answer is passed inside a `try`. The criterion 12 test uses a report refused at once.
