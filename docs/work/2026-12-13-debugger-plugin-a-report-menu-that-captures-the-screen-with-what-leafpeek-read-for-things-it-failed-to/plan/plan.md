# Plan: a Report menu in the Development plugin that saves the picture with what LeafPeek read from it

Revised on 2026-12-13 with the spec (spec review round 1). Five steps of code and tests, then the records, the documents and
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
  KeptPicture | None = None`. New method `_kept_picture(self) -> KeptPicture | None`.
- `Engine.process`: `used = font_set or self.font_set()` passed to `analyse`; after the snapshot (loop.py:126), when
  `self._keep`: with a picture, `self._kept = KeptPicture(time.monotonic(), seen.time, seen.window, seen.pixels, used,
  self._frames.pictures_from, MappingProxyType(dict(readings_seen)), MappingProxyType({n: r for n, r in readings.items() if
  readings_seen.get(n) != r}), MappingProxyType(areas), self.state._values)` in one assignment; without one, `self._kept =
  None` when `seen.reason in GONE` or `self._kept` is older than `KEPT_FOR` by `seen.time`. Import `time`. `StateView` is
  not changed.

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

`leafpeek/host/collecting.py`:

- Constants: `REPORTS = "reports"` (beside `tasks/` in the data folder), `MOST_REPORTS = 100`, `FRESH = KEPT_FOR` (from
  loop.py), `ABOUT = re.compile(r"[a-z][a-z-]{0,19}")`, `READER = re.compile(r"[a-z][a-z0-9_]{0,39}")`, `MOST_READERS = 20`,
  `READINGS = "readings.json"`, `TRIES = 5`, `PAUSE = 0.1`. `KINDS` gains `report`.
- `__init__`: `self.reports = folder.parent / REPORTS` (worked out once, as `folder`), `self._engine = None`,
  `self._saving: threading.Thread | None = None`. `read_from(engine)` sets `_engine`.
- `ask`: right after the kind check, `if kind == "report": return self._save_miss(message, answer)`, so the task, amount and
  seconds checks are untouched.
- `_save_miss(message, answer)`: every check uses `fullmatch`. The refusals of the spec, in its order and with its texts (the
  age with one decimal: `f"{age:.1f}"`). Then, under `_lock`: the name (`report-<about>-<%Y%m%d-%H%M%S>`, `-2`, `-3` … while
  the folder exists), and the writer made at once by `RecordingWriter(path, notes=f"report {about}", start=kept.time)`:
  `FileExistsError` refuses with the error and removes nothing; another `OSError` removes the folder only if it did not exist
  before this call, and answers `failed`. Then a thread `leafpeek report`: `with writer: writer.frame(Frame(...))`, then
  `readings.json.new` written and `replace`d, the `replace` tried once more after `PAUSE` on `OSError`. On any exception:
  the writer is closed (it is, by `with`), then `_remove(path)`, `log.exception`, `failed`. Every outcome with a valid
  `about` writes its line through `_line` under `_lock` before `answer`; `text` cut as in `_note`.
- `_remove(path)`: `shutil.rmtree(path)` tried up to `TRIES` times, `PAUSE` apart; after the last, if `path` still exists, a
  warning names it. Returns nothing; the line's `folder` is `str(path) if path.is_dir() else ""`, read afterwards.
- `join(timeout)`: joins `_saving`. `end()` also calls `join(2)`.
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
  it, the line's `folder` is its path); `test_a_folder_that_already_exists_is_refused_and_left_alone` (`FileExistsError`
  from the writer: a file placed inside beforehand is still there); `test_a_rename_that_fails_once_is_retried` (`Path.replace`
  patched to fail the first time: `saved`).
- `test_each_report_adds_one_line_to_the_events_file` (criterion 11): for saved, failed and refused, parse the new line with
  `json.loads`; `list(line) == ["time", "event", "about", "status", "name", "folder", "text"]`; each of `event`, `about`,
  `status`, `name`, `folder`, `text` equals its expected value (name and folder from the answer and `tmp_path`, text from the
  answer); `datetime.fromisoformat(line["time"]).utcoffset() is not None`. No search for digits.
  `test_a_report_s_long_text_is_cut` (a failure whose error is 400 letters: `len(text) == 300`);
  `test_a_report_is_saved_when_the_events_file_cannot_be_written` (the events path made a folder first);
  `test_a_bad_about_writes_no_line`.
- `test_a_report_never_lands_between_a_result_and_its_complete_line` (criterion 12): hold a task capture's `told` callback
  until a report has been asked for and is waiting on `_lock`, then release; the file's lines are result, complete, report
  or report, result, complete.
- `test_a_report_s_name_is_numbered_within_one_second` (two reports with a fixed `datetime`).

Done when tests/test_collecting.py and tests/test_development.py pass.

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

Tests, tests/test_development.py:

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
  tests/test_readings_file.py tests/test_engine.py tests/test_host.py tests/test_development.py tests/test_plugins.py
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
| 9-12 | 3 |
| 13 | 4 |
| 15 | 3 (docstring), 7 |
| 16 | 8 |
