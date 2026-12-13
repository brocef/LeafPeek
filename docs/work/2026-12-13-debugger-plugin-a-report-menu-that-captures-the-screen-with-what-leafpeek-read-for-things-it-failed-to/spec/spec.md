# Spec: a Report menu in the Debugger plugin that saves the picture with what LeafPeek read from it

## Capability changes

- **New** `leafpeek.capabilities/tools/development-reports`, "Report what LeafPeek failed to read, from the game", status
  Supported, no gaps, subject `leafpeek.taxonomy/diagnostics`. Description: "As a LeafPeek developer running `leafpeek run`
  with `LEAFPEEK_DEVELOPMENT=1`, I can open Report in the Debugger's panel, choose Unrecognized element and then what was not
  recognized (an item, the map, the level, HP or MP, EXP, mesos, the job, the name, a gain message, or something else). After a
  countdown that I set in the Debugger's settings, in which I can put the mouse where I want it, LeafPeek saves the picture of
  the game with everything it read from that same picture (each value or the reason it has none, where each area was found,
  the font set and the computer) in `reports/` in the data folder, and adds a line to `tasks/events.jsonl` so that an agent
  can process the report as it arrives. Other players' names and shop titles are left out of what is saved as text. Without
  the variable, and in a packaged release, the Debugger has no Report button."
- **New vocabulary term** `leafpeek.taxonomy/frame/recording/report`, "Report": "A picture of the game that the owner saved
  on purpose from the Debugger's panel, saying what LeafPeek failed to recognize, kept as a recording of one picture in
  `reports/` in the data folder together with everything LeafPeek read from that picture."
- No other capability changes. `apps/overlay` and `tools/overlay` describe what every player sees, which does not change.

## Problem

When the owner sees LeafPeek miss something while playing (on 2026-12-13, on Windows, the level badge showed 48 and nothing
was read), there is no quick way to keep the evidence. The overlay's Capture button saves the picture only
(leafpeek/frames/clips.py:96-140, a recording of one frame with the notes of `keeping.CAPTURE_NOTE`,
leafpeek/frames/keeping.py:26); what LeafPeek read from it is not saved, an agent is not told, and the capture goes among the
1000 unsorted captures that the screenshot limit deletes oldest first (docs/recordings.md:11). The Debugger shows the
readings on the game (leafpeek/plugins/debugger/main.py:126-176), but nothing keeps them.

What LeafPeek read from one picture exists only for a moment inside the engine: `Engine.process` computes `readings_seen`
and `areas` for each picture (leafpeek/engine/loop.py:109-129) and keeps only the accepted values and the areas
(loop.py:126); the picture, the raw readings and their reasons are dropped. Plugins get the accepted values and the areas,
never the picture (design 12.5: "frames for plugins come later"). So no plugin can save a report by itself, and the only
plugin that may ask the core to save pictures is the Development plugin (`Manifest.collects`, leafpeek/host/plugins.py:63-65;
granted at leafpeek/host/host.py:89-102; others dropped at plugins.py:549-556).

## Goals

1. In development mode, the Debugger's panel has a **Report** button. Report → **Unrecognized element** → one of ten kinds
   (**Item**, **Map**, **Level**, **HP or MP**, **EXP**, **Mesos**, **Job**, **Name**, **Gain message**, **Something else**),
   with **Back** on each level, then a countdown with **Cancel**, then the report is saved and the panel says its name.
2. A report holds the newest picture the engine has read, with everything read from that same picture: each value read or
   the reason it was not, the reading learning completed, each reader's area and its reason, the accepted values at that
   moment, the kind chosen and the readers it concerns, the time, the font set and the computer the pictures come from.
3. Reports are kept apart from captures and recordings, are never deleted by LeafPeek, and are never counted by the
   screenshot limit.
4. Other players' words (a player shop's title and its seller's name) never appear as text in a report.
5. An agent learns of each report from a line in `tasks/events.jsonl`, the file it already watches for collection tasks.
6. Outside development mode, the Debugger looks and behaves exactly as today, and no plugin can save a report.

## Non-goals

- **Reports for players.** A packaged release has no Report button. Sharing a report outside the owner's computer would need
  crops with names blurred (design 14.5); that is separate work if players ever need it.
- **Other plugins reporting.** Only the Debugger may ask. A second plugin that needs it gets the leave in its own change.
- **Free text.** The overlay never takes the keyboard (design 12.8, docs/design.md:1551-1554; on Windows the game keeps the
  keyboard on purpose, design 5.3a), so a note cannot be typed on the game. Decided below.
- **Report kinds other than "Unrecognized element"** (for example "read wrongly"). The menu has the level for them; adding
  one is a later change.
- **A menu piece in the plugin kit.** Decided below.
- **Processing reports automatically**, or changing any reader. An agent processes each report by hand (docs/recordings.md).
- **The settings window's "Report issue"** (design 12.8, docs/design.md:1559), which opens a web address, is unrelated and
  unchanged.

## Design

### Decisions on the request's open questions

1. **Core or Debugger: the core saves, the Debugger asks.** Only the core has the picture and the raw readings of that
   picture (Problem). So the core gains a reporter (`leafpeek/host/reporting.py`) and the plugin protocol gains `report`
   (plugin to host) and `reported` (host to plugin). The host honours `report` **only from the Debugger that comes with
   LeafPeek, and only in development mode** (when `leafpeek run` has a collector, leafpeek/tools/run.py:38-52), through a
   new manifest field `reports` that, like `collects`, no `plugin.yaml` can set. Reasons: whole pictures show other players'
   names and chat (14.5), and a plugin that could save pictures at will could fill the disk; the same reasons kept `collect`
   to the Development plugin (design 12.5). Development mode is also where the agent's events file and the reports' reader,
   the agent, are. A `report` from any other plugin is dropped with one warning per run in the core's log, as `collect` is.
2. **Where reports go:** `<data folder>/reports/<name>/`, one folder per report, named
   `report-<kind>-<YYYYMMDD>-<HHMMSS>` (`-2`, `-3` … for more in the same second). Each is a recording of one picture in the
   usual format (`recording.jsonl` and `frames/000001.png`, leafpeek/frames/recording.py:1-5) with the notes
   `report <kind>`, plus `readings.json` beside them. So every recording tool reads it by its path, as for task results
   (docs/recordings.md, "Using the results"). Kept apart from captures because they are in another folder: the screenshot
   limit only ever touches `recordings/` (keeping.py:70, :74 refuse any other folder), and `recording list` lists only
   `recordings/`. **No newest-N limit and no automatic deletion**: each report was filed on purpose and waits for an agent,
   and deleting the oldest could delete one nobody has read. Instead, at most **100** reports may be waiting: the 101st is
   refused with a reason on the panel. At about 5 to 35 MB a picture, that is at most about 3.5 GB. The agent deletes each
   report once processed (docs/recordings.md, "Reports"). No category is given: the folder already says what it is; a report
   kept for later is moved into `recordings/` and given a category there like any recording.
3. **What the dump holds** (`readings.json`): everything the readers read from the picture, as data, except other players'
   words. The value fields that hold another player's words are replaced by the text `"withheld"` (or `null` when nothing
   was read): today only `player_shop`'s `title` and `seller` (leafpeek/builtin/player_shop.py:35). A repository-wide sweep of
   the readers (`BUILT_IN_EXTENSIONS`, leafpeek/engine/loop.py:26-27: `level_badge`, `exp_text`, `hp_text`, `mp_text`,
   `name_text`, `name_folded_text`, `job_text`, `gain_lines`, `shop`, `player_shop`, `inventory`, `descriptions`, `minimap`)
   finds no other: no reader reads chat; `gain_lines` holds the player's own gains (leafpeek/builtin/gain_messages.py:23,
   :32-34); `name_text` is the player's own name, which is kept, since reading it is what a Name report is about. Why
   withhold although the picture beside it shows the names: text is easy to paste into a test, a comment or a commit by
   mistake, while a picture is never committed whole and is cropped and blurred first (14.5). The report folder stays in
   the data folder and never enters the repository; only crops cut from it may, with names blurred, as for any picture.
   The core's log and the events line name the report and its kind only, never a value.
4. **How an agent learns of it:** one line in `<data folder>/tasks/events.jsonl`, the file agents already watch
   (docs/recordings.md, "Watching for results"), with `event` `report`. One file means one watch per computer, and both the
   Mac and the Windows sessions already run it. The line is written by the same writer as the task lines, which only appends
   (Design, "The events file").
5. **The menu:** made of the kit's existing `Row` and `Button` (leafpeek/plugin.py:90-99); **no new kit piece and no protocol
   change for drawing.** The Debugger keeps which level is shown and draws only that level's rows, with Back; this is the
   panel stepping through the levels, as the request suggested. A few dozen lines in one plugin do not justify a kit piece
   every display would have to draw; if a second plugin needs menus, that code moves into the kit then. Button texts are
   unique in each drawing, as the kit requires (plugin.py:272-273), and at most 11 buttons are shown at once, under the
   host's limit of 30 (leafpeek/host/plugins.py:41).
6. **No free text.** Typing would need the overlay to take the keyboard, which it never does by design. The kind chosen,
   the picture and the readings carry what is needed; the panel shows the report's name, so the owner can add a sentence in
   chat to the agent naming it, if ever needed.

### What the owner sees

Only when the Debugger's `hello` holds `reports_folder` (development mode), the first row of the Debugger's panel is the
report menu, above the recent events and items (main.py:180-184 draws those today). Its levels:

| Level | Rows |
|---|---|
| closed | `[Report]` |
| report | `Report:` `[Unrecognized element]` `[Back]` |
| kinds | `What was not recognized?` `[Back]`, then the ten kind buttons, four per row, in the order of Goal 1 |
| counting | `Report (<kind's button text>) in <n>` `[Cancel]`, `n` the whole seconds left, at least 1 |
| saving | `Saving the report…` |

Back goes up one level; Cancel goes back to closed. When the countdown ends, the Debugger sends `report` and shows
"saving"; the answer closes the menu, and a row under `[Report]` shows the answer's text for 10 seconds, green when saved
and red when refused or failed (as the Development plugin's `SHOWN`, leafpeek/devtools/development/tasks.py:20). A delay of
0 sends at once. While counting or saving, the menu cannot be opened again.

The countdown is the plugin's own, on the clock of `state.time`, as the Development plugin's
(tasks.py:220-237). Its length is a new Debugger setting, `report_delay`: integer, 0 to 30, default 5, "Seconds counted down
before a report's picture is taken, to put the mouse where it should be." It is read when a kind is chosen.

Each kind has an id (sent in `report`), its button text, and the readers it concerns (sent as `readers`):

| id | Button | Readers |
|---|---|---|
| `item` | Item | `inventory`, `shop`, `player_shop`, `descriptions` |
| `map` | Map | `minimap` |
| `level` | Level | `level_badge` |
| `hp-mp` | HP or MP | `hp_text`, `mp_text` |
| `exp` | EXP | `exp_text` |
| `mesos` | Mesos | `inventory`, `shop` |
| `job` | Job | `job_text` |
| `name` | Name | `name_text`, `name_folded_text` |
| `gain` | Gain message | `gain_lines` |
| `other` | Something else | none |

"The list follows the readers that exist" is kept true by a test: every reader of `BUILT_IN_EXTENSIONS` is named by some
kind. A new reader fails that test until a kind names it.

### The protocol

- `hello` gains `reports_folder`, the absolute path of `<data folder>/reports`, only for a plugin with leave to report.
- `report`, plugin to host: `kind`, a text matching `[a-z][a-z-]{0,19}`; `readers`, a list of at most 20 texts matching
  `[a-z][a-z0-9_]{0,39}`. Anything else is refused.
- `reported`, host to plugin: `kind` (as asked, or `""` when it was not text), `status` `saved`, `failed` or `refused`,
  `name` (the report's, `""` when refused), `text` (one line for the panel).

### What the core keeps of each picture

`Engine.process` keeps, for the newest observation that had a picture, one frozen record, `StateView.last_picture()`
returning a `LastPicture` or `None`: `at` (`time.monotonic()` when processed), `time`, `window`, `pixels` (the same array,
not a copy), `font_set` (the one used), `pictures_from` (the frame input's), `readings` (what `analyse` returned, before
learning), `completed` (only the readings learning changed, with their new value), `areas`, and `values` (the accepted
snapshot made at the same point). It is set by one assignment at the end of `process`, after the snapshot, so another thread
sees either the old record or the new one whole. An observation without a picture leaves the record as it was. The engine
already holds the last picture's areas the same way (loop.py:126); this adds the picture and readings. The array is the one
Clips and the capture source already hold (clips.py:62-67), so the cost is keeping one picture longer than Clips' 10 seconds
would at most.

### The reporter

`leafpeek/host/reporting.py`, class `Reporter(engine, folder, events)`: `folder` is `<data folder>/reports`, worked out once;
`events` is the events file writer (below). `ask(message, answer)` never raises, and answers `reported` once per request:

- Refused, with these texts, in this order: a bad `kind` or `readers` ("a report's kind must be lowercase letters and -, at
  most 20" / "readers must be a list of at most 20 reader names"); a report still being saved ("a report is still being
  saved"); 100 report folders already in `folder` ("100 reports are waiting in <folder>; process or delete some first"); no
  picture, or one processed more than 2 seconds ago by the monotonic clock ("there is no picture of the game from the last 2
  seconds").
- Otherwise it takes the name, makes nothing yet, and on a thread of its own (`leafpeek report`) writes the recording with
  `RecordingWriter(path, notes=f"report {kind}", start=record.time)` and one `frame`, then `readings.json` (written to
  `readings.json.new` and renamed, as `cutting.describe` writes `about.json`, leafpeek/frames/cutting.py:66-72). On success:
  `saved`, text `saved <name>: <r> values read, <u> not read`. On any failure: the folder is removed and the answer is
  `failed`, text `<name> could not be saved: <error>`; the core's log has the failure with its traceback.
- The core's log says `the report <name> (<kind>) was saved` or the failure; never a value.

`readings.json` (UTF-8, `ensure_ascii=False`, indented by 1), fields in this order:

| Field | Value |
|---|---|
| `format` | 1 |
| `kind`, `readers` | as asked |
| `created` | local time with its offset, to the second |
| `leafpeek` | the version |
| `font_set`, `pictures_from` | from the record (`pictures_from` may be `null`) |
| `picture` | `{"width": w, "height": h}` |
| `values` | every reading by value name: `{"value": <as JSON>, "reason": <text>}` |
| `completed` | the readings learning changed, by value name, `{"value": …}`; `{}` when none |
| `areas` | every area by reader name: `x`, `y`, `width`, `height`, `reason`, `scale` |
| `accepted` | the accepted values by name: `{"value": …, "seconds_old": <record.time - read_at, rounded to 0.01>, "visible": bool}` |
| `withheld` | the list of fields withheld, `["player_shop.title", "player_shop.seller"]` |

Values are turned into JSON by the host's `plain` (leafpeek/host/plugins.py:123-132), then the withheld fields replaced, in
`values`, `completed` and `accepted` alike. `r` and `u` in the answer count `values` with and without a value.

### The events file

The task collector's writer, `TaskCollector._line` (leafpeek/host/collecting.py:71-91), moves unchanged in behaviour into a
class `EventsFile(path)` in collecting.py with its own lock and its warn-once flag; its `write(lines)` appends one or more
lines in one `os.write`. The collector keeps its own lock for counting and calls `write` once with its result line and, when
due, its complete line (collecting.py:93-117), so the two still cannot be split by another writer's line. The collector
exposes it as `events_file`; the host gives the same object to the reporter, so there is one writer per file.

A report line, written before the answer, for `saved`, `failed` and `refused` (not for a request whose `kind` was bad):

```json
{"time": "2026-12-13T15:04:05+09:00", "event": "report", "kind": "level", "status": "saved", "name": "report-level-20261213-150405", "folder": "/Users/x/LeafPeekData/reports/report-level-20261213-150405", "text": "saved report-level-20261213-150405: 14 values read, 6 not read"}
```

`folder` is `""` unless the folder exists after the result. A failure to write the line never changes the report or the
answer (as for task lines).

### The host

- `Manifest` gains `reports: bool` (default False, not compared, never set by `read`), beside `collects`.
- `Host.__init__` makes a `Reporter(self.engine, self.folder / "reports", collector.events_file)` when it is given a
  collector, and gives leave (`dataclasses.replace(m, reports=True)`) to the one manifest whose folder is the `debugger`
  folder of the plugins that come with LeafPeek (`Path(leafpeek.plugins.__file__).parent / "debugger"`); that folder is
  searched first (host.py:61), so a player's own plugin named `debugger` cannot take its place.
- `Plugins` and `Running` take `reporter`. `_Process` puts `reports_folder` in `hello` when allowed, and passes each `report`
  it reads to `on_report`, as it passes `collect` (plugins.py:321-324). `Running` passes it to the reporter, with `_answer`
  for the reply, or drops it with one warning per run: "the plugin %s asked to save a report, which only the Debugger may do
  in development mode".

### The Debugger

`leafpeek/plugins/debugger/report.py` holds the kinds table and a `Menu` class (levels, countdown, answer), with `rows(now)`
returning the rows of the table above and taking `send`, like the Development plugin's `Panel`
(leafpeek/devtools/development/tasks.py:139). main.py's `plugin` becomes a `DebuggerPlugin(Plugin)` that, like
`DevelopmentPlugin` (leafpeek/devtools/development/main.py:17-40), reads `reports_folder` from `hello`, prints `report`
messages to the kit's output and passes `reported` to the menu, then draws again. `draw` puts the menu's rows first.

### Platforms

Nothing here differs between the Mac and Windows: the picture is written by `RecordingWriter`, the events line by the
`os.open` with `O_APPEND` that already runs on both, and the folders by `pathlib`. No code goes into `leafpeek/platform`, and
nothing here reads anything but the pictures LeafPeek already takes. The picture saved is the one the engine read, which never
holds the overlay's drawings (the readers would otherwise read them).

## Acceptance criteria

1. With a Debugger `hello` holding `reports_folder`, the panel's first row is `Report` (a button); without it, the Debugger's
   drawing for the same state is exactly today's (same shapes, same rows).
2. Report shows `Report:` with Unrecognized element and Back; Unrecognized element shows `What was not recognized?` with
   Back, then rows of at most four buttons with the ten kinds in the order of Goal 1; Back goes up one level each time.
3. With `report_delay` 5, choosing Level at state time 100 shows `Report (Level) in 5`, at 103.2 `... in 2`, and at 105 sends
   exactly one `{"type": "report", "kind": "level", "readers": ["level_badge"]}` and shows `Saving the report…`; Cancel before
   105 sends nothing and shows `[Report]`. With 0, choosing sends at once.
4. A `reported` `saved` closes the menu and shows its text in green for 10 seconds; `refused` or `failed` in red.
5. Every reader name of `BUILT_IN_EXTENSIONS` is in some kind's readers, and every kind's readers are reader names.
6. After `Engine.process` of an observation made from `frame_with(...)`, `engine.state.last_picture()` holds that pixel array
   (the same object), the readings `analyse` gives for it, its areas and the font set used; a following observation with no
   picture leaves it unchanged; before any picture it is `None`.
7. A reporter asked `{"kind": "level", "readers": ["level_badge"]}` with a fresh record answers `saved`; the folder
   `reports/report-level-<time>` holds a recording that `read_entries` reads, with notes `report level` and one frame whose
   PNG equals the record's pixels, and `readings.json` with the fields of the table in that order, `values.level` equal to
   the reading's value, and `areas.level_badge` its area.
8. A record whose `player_shop` reading has title `Cheap Things` and seller `Someone` gives a `readings.json` in which neither
   text appears anywhere, `values.player_shop.value.title` and `.seller` are `"withheld"`, and `withheld` lists both.
9. Refused, with nothing made in `reports/`: a kind `Level`, `""` or 21 letters long; readers not a list, 21 names, or a name
   with a capital; a second request while the first is being saved; 100 report folders present; no record; a record 2.5
   seconds old.
10. A recording write that fails (`RecordingWriter.frame` raising `OSError`) answers `failed`, leaves no report folder, and
    logs the failure.
11. Each saved, failed and refused report (with a valid kind) adds one line to `tasks/events.jsonl` with the fields above in
    that order and no value read from the picture; an events file that cannot be written leaves the report saved and the
    answer `saved`.
12. A task result and its complete line are still written by one `os.write`, and all existing tests of
    tests/test_collecting.py pass unchanged apart from names that moved.
13. Only the Debugger that comes with LeafPeek, in development mode, gets `reports_folder` in its `hello` and has its
    `report` passed to the reporter; the same message from another plugin, or from the Debugger without development mode,
    is dropped, with one warning in the core's log per run.
14. The settings file of the Debugger gains `report_delay` (integer, 0 to 30, default 5), and docs/plugins.md lists it.
15. docs/recordings.md has a part "Reports" saying where reports are, what `readings.json` holds, what is withheld, the
    events line, what an agent does with each, and that a report folder never enters the repository; design 12.5, 14.2 and
    14.5, docs/plugins.md and the agent guides (AGENTS.md and CLAUDE.md, the sentence on `tasks/events.jsonl`) say the same.
16. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass, on the Mac; the Windows session
    runs `.venv\Scripts\pytest` for the same files.

## Risks

- **The engine keeps one more picture.** At 4K, about 33 MB, for as long as no newer picture arrives. Accepted; it is
  usually the same array Clips holds anyway.
- **A picture changed after it was read.** The record keeps the array, not a copy, so code that wrote into a picture after
  observing it would change the report. Checked on 2026-12-13 with
  `grep -rn "pixels\[.*\] *=\|pixels\.fill\|np\.copyto" leafpeek`: the only writes are into the Windows overlay's own
  surface (leafpeek/platform/win/overlay.py:201) and into a new array the replay source builds (leafpeek/frames/replay.py:44),
  never into an observation's pixels; debug.py:33 only reads a slice. The plan repeats the search before relying on it.
- **Reports fill the disk.** At most 100, each about 5 to 35 MB, and each needs two clicks and a countdown.
- **The owner reports outside development mode** and finds no button. The Collection tasks part of docs/recordings.md
  already has the owner start in development mode; the QA plan checks that the button is absent outside it.
- **Withholding misses a future reader of other players' words** (a party list, chat). The sweep is repeated whenever a
  reader is added: the kinds test (criterion 5) fails for a new reader, and the plan puts a comment beside `WITHHELD` and a
  sentence in design 14.5 naming this list.
- **One events file for tasks and reports.** An agent's watch that handles only `result` and `complete` ignores `report`
  lines; docs/recordings.md adds them to "On each line".
