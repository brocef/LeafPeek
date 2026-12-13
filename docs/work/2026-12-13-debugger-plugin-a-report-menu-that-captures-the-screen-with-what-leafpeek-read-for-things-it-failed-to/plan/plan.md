# Plan: a Report menu in the Debugger plugin that saves the picture with what LeafPeek read from it

Five steps of code and tests, then the records, the documents and the checks. `.venv/bin/pytest` passes after every step.
Every test makes its own pictures (`test_status_bar.frame_with`, or plain NumPy arrays) and writes only under `tmp_path`;
none needs the game, and none is a live test. No code goes into `leafpeek/platform`: nothing here differs between the Mac and
Windows (spec, "Platforms").

## One item, not split

The work has two halves, the core's reporter (steps 1 to 4) and the Debugger's menu (step 5), but neither is of any use to
the owner without the other, and together they are about the size of the events-file item
(2026-12-11-development-plugin-each-task-result-…), which went through as one. The steps below keep each half separately
tested and the tests passing after each, which is what splitting would buy. So no child items. No blockers: nothing waits
on another item, and no collection task is needed, since the feature makes its own data; the owner's part is the QA at the
end (QA plan comment of 2026-12-13).

## Step 1: the events file writer becomes a class of its own

`leafpeek/host/collecting.py`:

- New class `EventsFile`, above `TaskCollector`: `__init__(self, path: Path)` keeps `path`, a `threading.Lock` and the
  warn-once flag (`_unwritten`). `write(self, lines: list[dict[str, Any]]) -> None` is today's `TaskCollector._line`
  (collecting.py:71-91) for several lines: under its own lock, makes `path.parent`, adds `time` first to each line, joins them
  each ending in `\n`, opens with `os.O_WRONLY | os.O_APPEND | os.O_CREAT`, one `os.write`, the same short-write check, the
  same warning text ("the task events file %s could not be written: %s") once until a write works. Never raises.
- `TaskCollector.__init__`: `self.events_file = EventsFile(folder / EVENTS)`; keep `self.events` (the path) for the tests
  that read it.
- `TaskCollector._note`: builds the result line and, when due, the complete line, and calls `self.events_file.write` once
  with both (one line or two), still under `self._lock`. `_line` is deleted.

Tests, tests/test_collecting.py: every existing test passes; any that called `_line` directly or checked `_unwritten` on the
collector now use `collector.events_file`. New `test_a_result_and_its_complete_line_are_written_in_one_write`: patch
`os.write` in collecting to record its calls; a capture that brings the count to the amount gives one call holding two lines
(spec criterion 12). Fails before the change (two calls).

Done when: tests/test_collecting.py, tests/test_development.py and tests/test_plugins.py pass.

## Step 2: the engine keeps its last picture with what it read

`leafpeek/engine/loop.py`:

- New frozen dataclass `LastPicture` with the fields of the spec ("What the core keeps of each picture"): `at`, `time`,
  `window`, `pixels`, `font_set`, `pictures_from`, `readings`, `completed`, `areas`, `values`.
- `StateView.__init__`: `self._last: LastPicture | None = None`; new method `last_picture(self) -> LastPicture | None`.
- `Engine.process`: keep `used = font_set or self.font_set()` and pass it to `analyse`; after line 126 (the snapshot), when
  `seen.pixels is not None`, set `self.state._last = LastPicture(time.monotonic(), seen.time, seen.window, seen.pixels, used,
  self._frames.pictures_from, MappingProxyType(dict(readings_seen)), MappingProxyType({n: r for n, r in readings.items() if
  readings_seen.get(n) != r}), MappingProxyType(areas), self.state._values)` in one assignment. Import `time`.

Before writing it, repeat the search of the spec's risk (`grep -rn "pixels\[.*\] *=\|pixels\.fill\|np\.copyto" leafpeek`);
if anything writes into an observation's pixels, store `seen.pixels.copy()` instead and say so in the implement round.

Tests, tests/test_engine.py (an `Engine(frames=PushInput())`, `PushInput` from leafpeek.engine.inputs, fed with `engine.process`):

- `test_the_last_picture_is_kept_with_what_was_read_from_it`: process `Observation(1.0, window, frame_with("<a level>"),
  None)`; `last_picture().pixels is` that array, `.readings == analyse(pixels, BUILT_IN_EXTENSIONS, font_set=...)` for the
  same font set, `.areas["level_badge"]` equals `engine.state.areas()["level_badge"]`, `.font_set == engine.font_set()`.
- `test_a_moment_without_a_picture_keeps_the_last_picture`: then an observation with `pixels=None`; the record is the same
  object.
- `test_there_is_no_last_picture_before_the_first`: `None` on a new engine.

(Spec criterion 6.) Fails before the change: no `last_picture`. Done when these and all of tests/test_engine.py pass.

## Step 3: the reporter (the riskiest change, isolated)

New `leafpeek/host/reporting.py`:

- Constants: `MOST_REPORTS = 100`, `FRESH = 2.0` (seconds), `KIND = re.compile(r"[a-z][a-z-]{0,19}")`,
  `READER = re.compile(r"[a-z][a-z0-9_]{0,39}")`, `MOST_READERS = 20`, `READINGS = "readings.json"`, and
  `WITHHELD = {"player_shop": ("title", "seller")}` with a comment: the value fields that hold other players' words; any new
  reader of another player's text (a party list, chat) adds its fields here (design 14.5).
- `class Reporter`: `__init__(self, engine, folder: Path, events: EventsFile | None)`; `_saving` (a flag under a lock).
  `ask(message, answer)` as the spec's "The reporter": the checks in the spec's order and texts; then the name
  (`report-<kind>-<%Y%m%d-%H%M%S>`, then `-2`, `-3` … while the folder exists); then a `threading.Thread(name="leafpeek
  report")` that writes the recording (`RecordingWriter(path, notes=f"report {kind}", start=record.time)`, one
  `writer.frame(Frame(pixels=record.pixels, time=record.time, window=record.window))`), then `readings.json` through
  `readings.json.new` and `replace`. On any exception: `shutil.rmtree(path, ignore_errors=True)` after the writer is closed
  (Windows cannot delete an open file), `log.exception`, answer `failed`. Every outcome for a valid kind calls
  `self._line(...)` (the events line of the spec, through `events.write([...])`) before `answer`. The thread clears
  `_saving` in a `finally`.
- `dump(record, kind, readers) -> dict`: builds the `readings.json` content in the spec's field order, using
  `leafpeek.host.plugins.plain` for values and `areas_for_plugins`-like field picking for areas (`x`, `y`, `width`,
  `height`, `reason`, `scale`), then `_withhold` on `values`, `completed` and `accepted`: for each name in `WITHHELD` whose
  value is a mapping, each listed field becomes `"withheld"` when it is not `None`.
- `join(timeout)` for tests: waits for the thread of the report being saved.

Tests, new tests/test_reporting.py, with a fake engine whose `state.last_picture()` returns a `LastPicture` made from a real
`Engine.process` of `frame_with(...)` (so the readings are real), its `at` set as each test needs; the reporter's folder is
`tmp_path / "reports"`, its events file `EventsFile(tmp_path / "tasks" / "events.jsonl")`:

- `test_a_report_is_a_recording_of_the_picture_with_its_readings` (criterion 7): answer `saved`; `read_entries` gives
  the header with notes `report level` and one frame; `pictures.read` of `frames/000001.png` equals the pixels;
  `readings.json`'s keys in the spec's order, `values.level`, `areas.level_badge`, `font_set`, `kind`, `readers`.
- `test_other_players_words_are_withheld` (criterion 8): a `LastPicture` whose `readings` and `values` hold a
  `PlayerShop(title="Cheap Things", seller="Someone", …)` (built as tests/test_debugger.py builds one); neither text in the
  file's bytes; both fields `"withheld"`; `withheld` lists both.
- `test_wrong_requests_are_refused_and_make_nothing`, parametrized over the kinds and readers of criterion 9;
  `test_a_second_report_while_one_is_saved_is_refused` (hold `RecordingWriter.frame` on a `threading.Event`, as
  tests/test_clips.py holds a write); `test_a_hundred_waiting_reports_refuse_another`; `test_no_picture_is_refused`;
  `test_a_picture_two_and_a_half_seconds_old_is_refused` (criterion 9): each answers `refused` with its text and leaves
  `reports/` as it was.
- `test_a_report_that_cannot_be_written_fails_and_leaves_nothing` (criterion 10, `caplog` has the traceback).
- `test_each_report_adds_one_line_to_the_events_file` (saved, failed, refused; fields in order; no value from the picture
  in the line, checked by the level's digits not being in it) and `test_a_report_is_saved_when_the_events_file_cannot_be_written`
  (the events path made a folder first) (criterion 11).
- `test_a_report_s_name_is_numbered_within_one_second` (two reports with a fixed `datetime`).

Every test joins the reporter's thread before it ends (tests/conftest.py fails a test whose threads still run).

Done when: tests/test_reporting.py passes with the rest.

## Step 4: the host gives the Debugger leave to report

- `leafpeek/host/plugins.py`: `Manifest.reports: bool = field(default=False, compare=False)` with a comment like `collects`'
  (:63-65). `_Process.__init__` takes `reports_folder: Path | None` and `on_report`; `hello["reports_folder"]` when given;
  `_read` passes a `report` dict to `on_report` beside `collect` (:323-324). `Running.__init__` and `Plugins.__init__` take
  `reporter: Any = None`; `Running.step` passes `self._reporter.folder` and `self._report` when
  `self.manifest.reports and self._reporter is not None`; `Running._report` is `_collect`'s twin (:549-556), with its own
  warn-once flag and the spec's warning text.
- `leafpeek/host/host.py`: after `_allow_development`, when `collector is not None`:
  `self._reporter = Reporter(self.engine, self.folder / "reports", getattr(collector, "events_file", None))` (made after
  the engine, so the `Plugins` call moves below it if needed), and `_allow_reports(manifests)` gives `reports=True` to the
  manifest whose `folder` is `Path(leafpeek.plugins.__file__).parent / "debugger"`. `Plugins(..., reporter=self._reporter)`.
- New test plugin `tests/plugins/reporter/main.py`, like tests/plugins/collector/main.py: writes its `hello` to
  `hello.json`, sends one `report` (`kind` `level`, `readers` `["level_badge"]`) at its first `state`, and appends each
  `reported` to `reported.jsonl`.

Tests:

- tests/test_plugins.py: `test_a_plugin_allowed_to_report_is_answered_and_told_the_reports_folder` (a `Manifest` of the
  test plugin with `reports=True` and a fake reporter that answers `saved`); `test_only_a_plugin_with_leave_may_report`
  (without leave: the fake reporter is never asked, no `reports_folder` in `hello`, one warning in `caplog` for two
  requests); `test_a_yaml_cannot_give_a_plugin_leave_to_report` (as :879).
- tests/test_host.py: `test_only_the_debugger_that_comes_with_leafpeek_may_report_in_development_mode` (a Host with a
  development folder and a fake collector: the built-in debugger's manifest has `reports`, no other has; a Host without a
  collector: none has, and it has no reporter), as `test_only_plugins_in_the_development_folder_may_collect` (:573) is
  built.

(Criterion 13.) Done when these and all of tests/test_plugins.py, tests/test_host.py and tests/test_run.py pass.

## Step 5: the Debugger's menu

- New `leafpeek/plugins/debugger/report.py`: `KINDS`, a tuple of `(id, button text, readers)` in the spec's table order;
  `class Menu` with `level` (`closed`, `report`, `kinds`, `counting`, `saving`), `due`, `chosen`, `answer`, `send`,
  `allowed` (set from `hello`); `rows(now, delay)` returning the spec's rows for its level (none when not `allowed`), the
  kind buttons four to a row, and the answer row under `[Report]` for `SHOWN` = 10 seconds in green or red; actions
  `open`, `unrecognized`, `back`, `choose(kind)` (one bound action per kind button), `cancel`; `tick(now)` sends
  `{"type": "report", "kind": id, "readers": [...]}` once when due and goes to `saving`; `answered(message, now)` for a
  `reported`.
- `leafpeek/plugins/debugger/main.py`: `class DebuggerPlugin(Plugin)` with a `menu`, overriding `receive` for `hello`
  (`menu.allowed = isinstance(message.get("reports_folder"), str)`, then the kit's own handling) and `reported`
  (`menu.answered`, then `_send_drawing()`), and `report(message)` printing it to `self._out`, as `DevelopmentPlugin.collect`
  does (leafpeek/devtools/development/main.py:26-27). `plugin = DebuggerPlugin()`, the rest of the module unchanged. `draw`
  calls `plugin.menu.tick(state.time)` and puts `plugin.menu.rows(state.time, plugin.settings.get("report_delay", 5))`
  first. `SETTINGS` stays the seven `show_` settings.
- `leafpeek/plugins/debugger/plugin.yaml`: `report_delay: {type: integer, default: 5, minimum: 0, maximum: 30, description:
  "Seconds counted down before a report's picture is taken, to put the mouse where it should be (development mode only)."}`

Tests, tests/test_debugger.py:

- `test_without_leave_to_report_the_drawing_is_as_before` (criterion 1: the same made state drawn by a plugin with and
  without `menu.allowed` differs only by the menu rows, and with `allowed` False not at all).
- `test_the_menu_steps_through_its_levels_with_back` (criterion 2).
- `test_a_report_is_asked_for_after_the_countdown`, `test_cancel_asks_for_nothing`, `test_no_delay_asks_at_once`
  (criterion 3, with a list as `send`).
- `test_the_answer_is_shown_for_ten_seconds_in_its_colour` (criterion 4).
- `test_every_reader_that_comes_with_leafpeek_is_named_by_a_kind` (criterion 5: the union of `KINDS` readers equals the
  reader names of `BUILT_IN_EXTENSIONS`).
- `test_a_hello_with_a_reports_folder_opens_the_menu` and `test_a_reported_message_reaches_the_menu` (through
  `plugin.receive`).
- `test_the_report_delay_setting_is_declared` (criterion 14: plugin.yaml's entry).

Done when: tests/test_debugger.py and tests/test_host_process.py (which runs the real Debugger) pass.

## Step 6: the records

- `printf '%s' "<the spec's description>" | tcw capabilities add tools/development-reports` with the name, status
  Supported and subject `leafpeek.taxonomy/diagnostics` (then `tcw capabilities set` for fields `add` does not take).
- `printf '%s' "<the spec's description>" | tcw taxonomy add "Report" --parent leafpeek.taxonomy/frame/recording`.

Done when `tcw capabilities show leafpeek.capabilities/tools/development-reports` and `tcw taxonomy show
leafpeek.taxonomy/frame/recording/report` print them, and `tcw validate` is clean.

## Step 7: Documentation Sync

The project declares no `work.documentation`, and AGENTS.md and CLAUDE.md have no Documentation Sync entries; the standing
rules are "keep docs/design.md up to date when a decision changes" and "keep the taxonomy and capabilities up to date"
(step 6). These fire:

- `docs/recordings.md`: a new part **"Reports"** after "Collection tasks": how the owner files one (development mode, the
  Debugger's Report menu, `report_delay`); where it is (`reports/report-<kind>-<time>/`, a recording of one picture with
  `readings.json`); what `readings.json` holds, field by field as in the spec; that other players' words are `"withheld"`;
  that LeafPeek never deletes reports and refuses the 101st; what an agent does on a `report` line (look at the picture and
  `readings.json`, find why the kind's readers did not read it, note it in the work item that covers that reader or file a
  new one, cut any crop a test needs with names blurred, then delete the report folder and say so, as for task results); and
  that a report folder never enters the repository. In "Watching for results", "The lines" and "On each line" gain the
  `report` line.
- `docs/design.md`: 12.5, after the Development plugin's paragraph, the `report` and `reported` messages, `reports_folder`,
  and the leave only for the Debugger that comes with LeafPeek in development mode, with the reasons (decided 2026-12-13);
  14.2, after the task results (:1650-1656), the `reports/` folder, never counted or deleted by the screenshot limit;
  14.5, one sentence: a report's `readings.json` withholds other players' words (`WITHHELD` in leafpeek/host/reporting.py)
  and the report stays in the data folder.
- `docs/plugins.md`: the Debugger's row of the table (:9) gains "and, in development mode, a Report menu"; the settings
  paragraph (:108-114) says the seven `show_` settings are `true` at first and adds `report_delay`; the sentence on `collect`
  (:194) gains that `report` is honoured only from the Debugger in development mode.
- `AGENTS.md` and `CLAUDE.md` (line 30 of each): "…watch `tasks/events.jsonl` in the data folder to process each result as
  it arrives, and each report filed from the Debugger (docs/recordings.md, "Watching for results" and "Reports")."

Done when `grep -n "readings.json" docs/recordings.md docs/design.md`, `grep -n "report_delay" docs/plugins.md` and
`grep -n "Reports" AGENTS.md CLAUDE.md` each find their lines (criterion 15).

## Step 8: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (clean) (criterion 16).

## Verification beyond the tests

- **Windows.** The Windows session (`lp-win`) pulls and runs `.venv\Scripts\pytest tests/test_reporting.py
  tests/test_collecting.py tests/test_engine.py tests/test_plugins.py tests/test_host.py tests/test_debugger.py`, for
  removing a half-written report folder and appending on Windows; noted in the implement round.
- **The game**, by the owner at the end with the other QA: the QA plan's scenarios 1 to 7,
  on the Mac and on Windows. Not testable here: that the picture saved has no overlay drawings, and that clicking the menu
  never takes the keyboard from the game (scenario 1).
- **The owner's first real report**: the 48 that was not read on Windows (the request's origin) is the natural first one;
  the agent processing it follows docs/recordings.md "Reports".

## Traceability

| Spec criterion | Step |
|---|---|
| 1-5 | 5 |
| 6 | 2 |
| 7-11 | 3 |
| 12 | 1 |
| 13 | 4 |
| 14 | 5, 7 |
| 15 | 7 |
| 16 | 8 |
