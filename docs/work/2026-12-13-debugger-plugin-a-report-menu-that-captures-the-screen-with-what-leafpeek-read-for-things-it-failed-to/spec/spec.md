# Spec: a Report menu in the Development plugin that saves the picture with what LeafPeek read from it

Revised on 2026-12-13 after spec review round 1 (comment of that date). The first version put the menu in the Debugger with a
reporter of its own; this one puts it in the Development plugin and reuses that plugin's collecting (decision 1 below).
Revised again after spec review round 2 (Codex's re-review, comment of the same date): the kept picture's age is checked
when it is asked for and it is dropped when the engine stops (decision 4); the report's folder is made with `os.mkdir` under
the lock and everything else is written outside it (decision 11); paths are not cut (the events line); and the plan lists the
existing panel tests that change.

## Capability changes

- **New** `leafpeek.capabilities/tools/development-reports`, "Report what LeafPeek failed to read, from the game", status
  Supported, no gaps, subjects `leafpeek.taxonomy/recording-and-replay` and `leafpeek.taxonomy/diagnostics` (the first is
  the subject of its sibling `tools/development-tasks`). Description: "As a LeafPeek developer running `leafpeek run` with
  `LEAFPEEK_DEVELOPMENT=1`, I can open Report in the Development plugin's panel, choose Unrecognized element and then what was
  not recognized (an item, the map, the level, HP or MP, EXP, mesos, the job, the name, a gain message, or something else).
  After a countdown of 5 seconds, which I can cancel and in which I can put the mouse where I want it, LeafPeek saves the
  picture of the game with everything it read from that same picture (each value or the reason it has none, where each area
  was found, the font set and the computer) in `reports/` in the data folder, and adds a line to `tasks/events.jsonl` so that
  an agent can process the report as it arrives. Other players' names and shop titles are left out of what is saved as text.
  Without the variable, and in a packaged release, there is no Report button."
- **New vocabulary term** `leafpeek.taxonomy/frame/recording/report`, "Report": "A picture of the game that the owner saved
  on purpose from the Development plugin's panel, saying what LeafPeek failed to recognize, kept as a recording of one picture
  in `reports/` in the data folder together with everything LeafPeek read from that picture." A sibling of
  `frame/recording/collection-task`.
- No other capability changes. `tools/development-tasks` is unchanged (its tasks, counts and lines stay as they are).
  `apps/overlay`, `tools/overlay` and the Debugger's capabilities describe what every player sees, which does not change.

## Problem

When the owner sees LeafPeek miss something while playing (on 2026-12-13, on Windows, the level badge showed 48 and nothing
was read), there is no quick way to keep the evidence. The overlay's Capture button saves the picture only
(leafpeek/frames/clips.py:96-145, a recording of one frame with the notes of `keeping.CAPTURE_NOTE`,
leafpeek/frames/keeping.py:26); what LeafPeek read from it is not saved, an agent is not told, and the capture goes among the
1000 unsorted captures that the screenshot limit deletes oldest first (docs/recordings.md:11). The Debugger shows the readings
on the game (leafpeek/plugins/debugger/main.py:126-176), but nothing keeps them.

What LeafPeek read from one picture exists only for a moment inside the engine: `Engine.process` computes `readings_seen`
and `areas` for each picture (leafpeek/engine/loop.py:109-130) and keeps only the accepted values and the areas
(loop.py:126); the picture, the raw readings and their reasons are dropped. Plugins get the accepted values and the areas,
never the picture (design 12.5). The only plugin that may ask the core to save pictures is the Development plugin
(`Manifest.collects`, leafpeek/host/plugins.py:63-65; granted at leafpeek/host/host.py:89-102 to plugins in the development
folder; others' requests dropped at plugins.py:549-556), through `TaskCollector` (leafpeek/host/collecting.py), which also
writes `tasks/events.jsonl`.

## Goals

1. In development mode, the Development plugin's panel has a **Report** button. Report → **Unrecognized element** → one of
   ten kinds (**Item**, **Map**, **Level**, **HP or MP**, **EXP**, **Mesos**, **Job**, **Name**, **Gain message**,
   **Something else**), with **Back** on each level, then a 5-second countdown with **Cancel**, then the report is saved and
   the panel says its name.
2. A report holds the newest picture the engine has read, with everything read from that same picture: each value read or
   the reason it was not, the readings learning completed, each reader's area and its reason, the accepted values at that
   moment, the kind chosen and the readers it concerns, the time, the font set and the computer the pictures come from.
3. Reports are kept apart from captures and recordings, are never deleted by LeafPeek, and are never counted by the
   screenshot limit.
4. Other players' words (a player shop's title and its seller's name) never appear as text in a report.
5. An agent learns of each report from a line in `tasks/events.jsonl`, the file it already watches for collection tasks,
   and agents watch it whenever the owner plays in development mode.
6. Outside development mode nothing changes: no Report button, no picture kept by the engine, nothing in any player's
   settings. The engine keeps an extra picture only when the host has a collector, which needs `LEAFPEEK_DEVELOPMENT=1` and a
   `tasks` folder beside the `leafpeek` package (leafpeek/tools/run.py:38-52); a packaged release has no such folder unless
   someone makes one there by hand, and a program that embeds the engine keeps nothing unless it asks.

## Non-goals

- **Reports for players.** A packaged release has no Report button (the Development plugin is not in it). Sharing a report
  outside the owner's computer would need crops with names blurred (design 14.5); separate work if players ever need it.
- **Other plugins reporting.** Only the Development plugin may ask, as only it may collect.
- **A setting for the countdown.** It is fixed at 5 seconds, with Cancel, so nothing appears in players' settings.
- **Free text.** The overlay never takes the keyboard (design 12.8; on Windows the game keeps the keyboard on purpose, design
  5.3a), so a note cannot be typed on the game. The panel shows the report's name, so the owner can name it to an agent.
- **Report kinds other than "Unrecognized element"** (for example "read wrongly"). The menu has the level for them; adding
  one is a later change.
- **A menu piece in the plugin kit.** The panel steps through levels made of the existing `Row` and `Button`.
- **A timeout for the panel's waiting state** when the host never answers: a separate item (filed with this revision), since
  the task Capture and Start Recording buttons have the same gap today.
- **A test that makes every new reading choose "the player's own" or "withheld"**: a separate item (filed with this
  revision). Here the kinds test and a comment beside `WITHHELD` keep the list in view.
- **Processing reports automatically**, or changing any reader. An agent processes each report by hand (docs/recordings.md).
- **The settings window's "Report issue"** (design 12.8), which opens a web address, is unrelated and unchanged.
- **Moving the Debugger.** The Debugger plugin does not change.

## Design

### Decisions

1. **The menu is in the Development plugin, not the Debugger.** The owner asked for it "under the debugger plugin". It goes in
   the Development plugin (leafpeek/devtools/development/) instead, because a Report button exists only in development mode
   anyway, and that plugin already has everything a report needs: its leave to collect (`Manifest.collects`), its countdown
   with Cancel (leafpeek/devtools/development/tasks.py:220-237), its `collect` and `collected` messages, and `TaskCollector`
   with its events-line writer. A report is one more `collect`, of kind `report`. This drops a second leave field, a second
   pair of messages, a new `hello` key, a split of the events writer into its own class, a Debugger subclass that would use the
   kit's private methods, and a new setting: about half the work planned in the first version. Both plugins are debugging
   tools shown only to the developer. **This departs from the owner's words; the owner can object at QA**, and moving the
   menu to the Debugger later would need only the leave and messages this decision avoids. (Orchestrator, 2026-12-13.)
2. **Development mode stays the gate** (design 12.5): pictures that show other players are saved only in a copy of the
   repository, by its developer. So the owner starts LeafPeek with `LEAFPEEK_DEVELOPMENT=1` on both computers whenever they
   play, so that the button is there when they notice a miss; docs/recordings.md ("Reports") and README's development
   paragraph say so.
3. **Agents watch whenever the owner plays in development mode**, not only while a task waits: docs/recordings.md, "Reports",
   says so, and that at the start of each session an agent lists `reports/` in its computer's data folder and handles any
   report it missed. The session on the computer where the report was made handles it, and files or updates the work item
   (both sessions have `tcw`).
4. **The engine keeps its last picture only when asked, and privately.** `Engine(keep_last_picture=False)`; the host passes
   `True` only when it has a collector. No public `StateView` method: the collector reads it through the engine's private
   `_kept_picture()`, documented as for the host's collector only. Its age is counted from when it was taken, on the frame input's own clock
   (`FrameInput.now()`; corrected in code review, so that one clock serves for dropping it and for saying how old it is).
   `_kept_picture()` checks that age every time it is asked: a picture older than the freshness limit (2 seconds) is
   dropped then and None is returned, so a stalled engine never hands out an old picture. The engine also drops it when the
   game window is gone, when a moment without a picture comes more than 2 seconds after it, and when the engine stops (a reading
   that ends after the stop keeps nothing). While
   the engine is stalled and nobody asks, the one picture stays held: that is accepted, since it is one picture (about 33 MB at
   4K), in development mode only, and released at the next question or at the engine's stop. **Where this happens:** only
   when the host has a collector, which `leafpeek run` makes only with `LEAFPEEK_DEVELOPMENT=1` and a `tasks` folder beside
   the `leafpeek` package (leafpeek/tools/run.py:38-52). A packaged release has no such folder, so it keeps nothing extra,
   unless someone makes that folder by hand and sets the variable, which turns development mode on as intended.
5. **Where reports go:** `<data folder>/reports/<name>/`, one folder per report, named
   `report-<about>-<YYYYMMDD>-<HHMMSS>` (`-2`, `-3` … for more in the same second), `<about>` the kind's id. Each is a
   recording of one picture in the usual format (`recording.jsonl` and `frames/000001.png`, leafpeek/frames/recording.py:1-5)
   with the notes `report <about>`, plus `readings.json` beside them, so every recording tool reads it by its path. Kept apart
   from captures because the screenshot limit only ever touches `recordings/` (keeping.py:70, :74) and `recording list` lists
   only `recordings/`. **No newest-N deletion**: each report was filed on purpose and waits for an agent. At most **100** may
   be waiting: the 101st is refused with a reason on the panel (about 3.5 GB at most, at 5 to 35 MB a picture). The agent
   deletes each report once processed. A report kept for later is moved into `recordings/` and given a category there.
6. **What `readings.json` holds:** everything the readers read from the picture, as data, except other players' words: today
   only `player_shop`'s `title` and `seller` (leafpeek/builtin/player_shop.py:35), replaced by `"withheld"` (or left `null`
   when nothing was read). A sweep of the readers of `BUILT_IN_EXTENSIONS` (leafpeek/engine/loop.py:26-27) finds no other: no
   reader reads chat or a party list; `gain_lines` holds the player's own gains (leafpeek/builtin/gain_messages.py:23);
   `name_text` is the player's own name, kept, since reading it is what a Name report is about. Why withhold although the
   picture beside it shows the names: text is easy to paste into a test, a comment or a commit by mistake, while a picture is
   never committed whole and is cropped and blurred first (14.5). The core's log and the events line name the report and its
   kind only, never a value.
7. **The events file keeps its one writer.** The report line goes through `TaskCollector._line` under `TaskCollector._lock`,
   as the result and complete lines do (collecting.py:71-110). What is promised, corrected from the first version and from
   `_line`'s docstring: **within one LeafPeek program**, the lock and one `os.write` per line keep every line whole, and keep a
   task's result line and its complete line together, with no report line between them. **Across programs** nothing is
   promised: `O_APPEND` is not atomic on Windows (the C runtime seeks and then writes; CPython issue 86772), and only one
   LeafPeek runs on a computer (on the Mac only one program at a time can take the game's pictures, loop.py:153-154). Lines end
   in CRLF on Windows, since `os.open` there opens in text mode without `O_BINARY`, and binary mode would be platform code that
   belongs in `leafpeek/platform`; readers strip line ends (docs/recordings.md says so). The report line's `text` is cut at
   `LONGEST_TEXT` (300) letters like a result line's.
8. **The menu:** the existing `Row` and `Button` (leafpeek/plugin.py:90-99). The panel keeps which level is shown and draws
   only that level, with Back. At most 11 buttons at once from the menu, plus the panel's own (at most 3), under the host's
   limit of 30 (`MOST_BUTTONS`, leafpeek/host/plugins.py:43). Button texts are unique in each drawing (plugin.py:272-273).
9. **Alternatives considered and not taken.**
   - *A separate command (`leafpeek report`).* A second program cannot see the running engine's picture or readings, and on
     the Mac only one program at a time can take the game's pictures, so it would have to stop `leafpeek run` first.
   - *Saving the readings with every overlay Capture.* A capture holding anything besides its picture is never deleted by the
     screenshot limit (docs/recordings.md:11), so every capture would be kept forever; and players' captures would hold the
     readings, which they did not ask for.
   - *The menu in the Debugger* (the owner's words, and the first version): decision 1.
10. **Names.** New code avoids the bare name `report`, which already means other things: `Host._report` (host.py:291),
    `GameState.report` (leafpeek/engine/state.py:182) and the settings window's "Report issue". The protocol word is the
    `collect` kind `report`; the code says `KeptPicture`, `_kept_picture`, `_save_miss`, `readings_file`.
11. **The collector's lock covers only choosing the name and making the folder.** Under `TaskCollector._lock` the report's
    name is chosen and its top folder made with `os.mkdir` (no `exist_ok`). That call succeeding is the proof that this report
    made the folder; only a folder proved this way is ever removed. A `FileExistsError` there means the folder is someone
    else's: the request is refused and the folder is never touched. Everything slow (the recording's header, the PNG,
    `readings.json`) is written outside the lock, on the report's own thread, into that folder, so a slow disk never holds
    the lock that the task captures and the events line also take. `RecordingWriter` refuses a path that exists, so it gains a
    keyword `made=False`: with `made=True`, `path` must be a folder that exists and is empty (the caller has just made it),
    and the writer makes only `frames/` inside it; otherwise it raises `FileExistsError` as now. Every other caller keeps
    today's behaviour, and no caller gets `exist_ok`.

### What the owner sees

Only when the Development plugin's `hello` holds `tasks_folder` (it may collect), the panel's first row is the report menu,
above `Development: task 1 of N` (tasks.py:185 draws that today), and also when there are no tasks or the tasks folder is
missing. Its levels:

| Level | Rows |
|---|---|
| closed | `[Report]` |
| report | `Report:` `[Unrecognized element]` `[Back]` |
| kinds | `What was not recognized?` `[Back]`, then the ten kind buttons, four per row, in the order of Goal 1 |
| counting | `Report (<kind's button text>) in <n>` `[Cancel]`, `n` the whole seconds left, at least 1 |
| saving | `Saving the report…` |

Back goes up one level; Cancel goes back to closed. The countdown is the panel's own, on the clock of `state.time`, as for a
task capture (tasks.py:220-237), fixed at `REPORT_DELAY = 5` seconds. When it ends, the panel sends the `collect` and shows
"saving"; the `collected` answer closes the menu, and the panel's answer row (tasks.py:199-200) shows its text for 10 seconds,
as for a task's answer (red when refused or failed). One countdown at a time: while a report counts down or is being saved,
the task's Capture and Start Recording buttons are not drawn, and while a task capture counts down, the menu shows only
`[Report]` without acting on it. A task recording may run while a report is filed: a report does not use Clips' recording.

Each kind has an id (sent as `about`), its button text, and the readers it concerns (sent as `readers`):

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
kind, and every name a kind gives is a reader. A new reader fails that test until a kind names it.

### The protocol

No new message and no new `hello` key. `collect` gains the kind `report`: `{"type": "collect", "kind": "report", "about":
<id>, "readers": [...]}`, with no `task` and no `amount`. `about` must fullmatch `[a-z][a-z-]{0,19}`; `readers` must be a
list of at most 20 texts, each fullmatching `[a-z][a-z0-9_]{0,39}`. The answer is the usual `collected` with `task` `""`,
`kind` `report`, `status` `saved`, `failed` or `refused`, `name` (the report's, `""` when refused) and `text`. No `started`
is sent for a report.

### What the engine keeps of each picture

With `keep_last_picture=True`, `Engine.process` keeps, for the newest observation that had a picture, one frozen
`KeptPicture`: `time` (when the picture was taken, on the frame input's clock: its age is `FrameInput.now() - time`), `window`, `pixels` (the same array, not a copy), `font_set`
(the one used), `pictures_from` (the frame input's), `readings` (what `analyse` returned, before learning), `completed` (only
the readings learning changed, with their new value), `areas`, and `values` (the accepted snapshot made at the same point).
It is set at the end of `process`, after the snapshot, in one assignment under a small lock of the engine's own
(`_kept_lock`), so another thread sees either the old record or the new one whole. The engine also keeps `_picture_time`, the
`time` of the newest picture it processed (a number, no pixels), so that a refusal can say how old that picture is
(`_newest_picture_age()`, on the same clock). Each frame input tells the time on its observations' clock with `now()`: the
monotonic clock by default, the given clock for `LocalCapture` and `PushInput`, its source's for `Clips`, and for a `Replay` the
time of the last observation it gave.

The record is dropped (set to None) in four cases:
- in `process`, by an observation without a picture whose reason is `WINDOW_GONE`, `MINIMIZED`, `OFF_SCREEN` or
  `STREAM_LOST` (leafpeek/platform/base.py:72-81), which also clears `_picture_time`;
- in `process`, by an observation without a picture that comes more than `KEPT_FOR = 2.0` seconds of game time after the
  kept picture (any other observation without a picture leaves it);
- in `_kept_picture()`, which, under `_kept_lock`, drops the record and returns None when `FrameInput.now() - time` is more
  than `KEPT_FOR`, and otherwise returns it; this is what keeps a stalled engine, whose `process` no longer runs, from
  handing out an old picture;
- in `Engine.stop`, which drops it and clears `_picture_time`; `process` checks the engine's stop under `_kept_lock` and keeps
  nothing once it is set.

With the default `False`, nothing is kept and `_kept_picture()` is always None. The array is the one Clips and the capture
source already hold (clips.py:58-72), so the cost is at most one picture held a little longer, in development mode only; a
stalled engine holds it until the collector next asks or the engine stops (decision 4).

### The collector's report

`TaskCollector` gains `read_from(engine)`, which the host calls once (below), and handles `kind` `report` in `ask`, before
the task checks (a report names no task):

- **Refused**, with these texts, in this order, nothing made: a bad `about` ("a report's kind must be lowercase letters and
  -, at most 20"); bad `readers` ("readers must be a list of at most 20 reader names"); no engine given ("this LeafPeek keeps
  no picture for reports"); a report still being saved ("a report is still being saved"); 100 folders already in `reports/`
  ("100 reports are waiting in <folder>; process or delete some first"); `_kept_picture()` None while the newest picture was
  taken more than 2 seconds ago, on the frame input's clock ("the newest picture of the game is <age, one decimal>
  seconds old; a report needs one from the last 2 seconds"); `_kept_picture()` None otherwise ("there is no picture of the
  game from the last 2 seconds").
- **Otherwise**, under `_lock` (decision 11), and nothing more: `reports/` made if missing (`mkdir(parents=True,
  exist_ok=True)`: it is shared and never removed), the name chosen, the report's folder made with `os.mkdir(path)`, and the
  thread that saves it recorded in `_saving`. `FileExistsError` from `os.mkdir`: refused with the error; that folder is not
  this report's and is never removed. Any other `OSError` from `os.mkdir`: `failed`; nothing was made. Then, outside the lock,
  on the report's own thread (`leafpeek report`): `RecordingWriter(path, notes=f"report {about}", start=kept.time,
  made=True)` (the header), one `frame` (the PNG), the writer closed, then `readings.json` written to `readings.json.new` and
  renamed (`replace`), as `cutting.describe` writes `about.json` (leafpeek/frames/cutting.py:66-72); a rename that fails is
  tried again after 0.1, 0.2, 0.4 and 0.8 seconds (Windows can refuse a replace while another program has the file open for a
  moment). If the thread cannot be made or started after the folder was made, the folder (this report's) is removed outside
  the lock, `_saving` is set back to None, and the answer and the events line are `failed`, the line's `folder` as for any
  failure.
- **On success**: `saved`, text `saved <name>: <r> values read, <u> not read`.
- **On any failure** after the folder was made (by this report, as `os.mkdir`'s success proved): the writer, if made, is
  closed, then the folder is removed, tried again after 0.1, 0.2, 0.4 and 0.8 seconds, about 1.5 seconds in all (Windows Defender or the search indexer can hold `frames\000001.png` briefly); anything left is named in
  the core's log. The answer is `failed`, text `<name> could not be saved: <error>`; the core's log has the traceback.
- The core's log says `the report <name> (<about>) was saved` or the failure; never a value.
- The answer is passed to the plugin inside a `try`: an error from the plugin's bridge is logged in one line, not lost with the
  report's thread.
- `join(timeout)` waits up to `timeout` seconds for a report being saved, for the host's stop and for tests. It cannot stop
  a writer: a report still being written when it returns goes on, and ends whole or removed by the same rule.

`readings.json` (UTF-8, `ensure_ascii=False`, indented by 1), built by `readings_file(kept, about, readers)` in a new
`leafpeek/host/readings_file.py`, fields in this order:

| Field | Value |
|---|---|
| `format` | 1 |
| `about`, `readers` | as asked |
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

### The events line

Written through `_line` under `_lock` before the answer, for `saved`, `failed` and `refused`, but not for a request whose
`about` was bad (as a bad task id writes no line, collecting.py:183-184). Its keys, exactly and in this order:

```json
{"time": "2026-12-13T15:04:05+09:00", "event": "report", "about": "level", "status": "saved", "name": "report-level-20261213-150405", "folder": "/Users/x/LeafPeekData/reports/report-level-20261213-150405", "text": "saved report-level-20261213-150405: 14 values read, 6 not read"}
```

`folder` is the report's absolute path when that folder exists after the result (checked then, so a failed report whose
removal left something names it), otherwise `""`. `text` is cut at 300 letters, as a result line's (collecting.py:100-101).
`folder` and any other path are **not** cut, on purpose: a cut path cannot be used to find the report, and the path is the
data folder's own, not text from the game. `about` and `name` are short by their patterns, and `event` and `status` are fixed
words. A failure to write the line never changes the report or the answer.

### The host

- `Host.__init__` makes the engine with `keep_last_picture=collector is not None`, and then, when the collector has
  `read_from`, calls `collector.read_from(self.engine)` (test collectors without it still work, as `pictures_from` is read
  with `getattr`, plugins.py:534).
- The leave is unchanged: only a plugin found in the development folder collects (host.py:89-102). A copy of the Development
  plugin in the player's own plugins folder, under any folder name, gets no `tasks_folder` and so no Report button, and its
  `collect` is dropped.
- When the Development plugin ends, `TaskCollector.end` does not wait for a report being saved (corrected in code review: the
  plugin's run is already forgotten then, so an answer would be dropped anyway, and waiting would hold the host's thread). The
  report's thread ends whole or removed on its own, and its events line records it.
- When LeafPeek stops, `Host.stop` first calls the collector's `close`, after which a report asked for is refused ("LeafPeek is
  shutting down, so no report can be saved"), since a countdown may end while the plugins are being closed and nothing would
  wait for its thread. It then waits up to `REPORT_WAIT` (5 seconds, in collecting.py) for a report being saved, through the
  collector's `join`, before it closes the plugins, so that quitting just after a countdown still finishes the report and its answer reaches the
  plugin. 5 seconds covers the rename's waits and the removal's waits (about 1.5 seconds each) with time to write the picture.

### Platforms

Nothing here differs between the Mac and Windows except what decisions 7 and the removal retries say: the picture is written
by `RecordingWriter`, the events line by the `os.open` with `O_APPEND` that already runs on both, and the folders by
`pathlib`. No code goes into `leafpeek/platform`, and nothing here reads anything but the pictures LeafPeek already takes.
The picture saved is the one the engine read, which never holds the overlay's drawings.

## Acceptance criteria

1. With a Development `hello` holding `tasks_folder`, the panel's first row is `[Report]`, also when there are no tasks;
   without `tasks_folder`, the panel's rows are exactly today's for the same tasks folder.
2. Report shows `Report:` with Unrecognized element and Back; Unrecognized element shows `What was not recognized?` with
   Back, then rows of at most four buttons with the ten kinds in the order of Goal 1; Back goes up one level each time.
3. Choosing Level at state time 100 shows `Report (Level) in 5`, at 103.2 `Report (Level) in 2`, and at 105 sends exactly one
   `{"type": "collect", "kind": "report", "about": "level", "readers": ["level_badge"]}` and shows `Saving the report…`;
   Cancel before 105 sends nothing and shows `[Report]`. While a report counts down or is being saved, no Capture or Start
   Recording button is drawn.
4. A `collected` of kind `report` closes the menu and shows its text for 10 seconds, red when `refused` or `failed`; it
   changes no task's count.
5. The union of the kinds' readers equals the reader names of `BUILT_IN_EXTENSIONS`.
6. An `Engine(keep_last_picture=True)` that processed an observation made from `frame_with(...)` has a `_kept_picture()`
   holding that pixel array (the same object), the readings `analyse` gives for it, its areas and the font set used; a
   following observation with no picture and reason `TIMED_OUT` 1 second later leaves it the same object; one with reason
   `MINIMIZED`, or one with no picture 2.5 seconds later, makes it None; before any picture it is None. An `Engine()` keeps
   nothing (`_kept_picture()` is None after the same observation), and `StateView` has no new public attribute. With the
   frame input's clock 2.5 seconds on and no further observation, `_kept_picture()` is None and the record is gone (a
   later call with the clock back is still None); after `Engine.stop` it is None.
7. A collector given a fresh kept picture and asked `{"kind": "report", "about": "level", "readers": ["level_badge"]}`
   answers `saved`; `reports/report-level-<time>` holds a recording that `read_entries` reads, with notes `report level` and
   one frame whose PNG equals the record's pixels, and `readings.json` with the fields of the table in that order,
   `values.level` equal to the reading's value, and `areas.level_badge` its area.
8. A record whose `player_shop` reading has title `Cheap Things` and seller `Someone` gives a `readings.json` in which neither
   text appears anywhere, `values.player_shop.value.title` and `.seller` are `"withheld"`, and `withheld` lists both.
9. Refused, with nothing made in `reports/` and the exact texts of "The collector's report": `about` `Level`, `""`,
   `level\n` (fullmatch, not match) or 21 letters; readers not a list, 21 names, or a name with a capital; no engine; a second
   request while the first is being saved; 100 report folders present; no kept picture; a picture processed 2.5 seconds ago,
   whose text says `2.5 seconds old`.
10. A frame write that fails (`RecordingWriter.frame` raising `OSError`) answers `failed`, leaves no report folder, and logs
    the failure; so does a header write that fails (`RecordingWriter` raising `OSError` on the report's thread). When removal
    fails at first (patched to raise `PermissionError` twice), it is retried and the folder is gone; when it never succeeds,
    the log names what is left and the events line's `folder` is that folder's path. A `FileExistsError` from `os.mkdir`
    refuses the request and leaves that folder and its contents untouched. A rename of `readings.json.new` that fails once is
    retried and the report is `saved`. While the report's thread is held in its frame write, another task capture's `ask`
    returns without waiting for it (the lock is free). `RecordingWriter(path, made=True)` writes into an empty folder that
    exists and raises `FileExistsError` for a missing folder or one with anything in it; without `made`, a folder that exists
    still raises `FileExistsError`, as today.
11. Each saved, failed and refused report with a valid `about` adds one line to `tasks/events.jsonl`; the test parses it and
    checks that its keys are exactly `time, event, about, status, name, folder, text` in that order and that each of
    `event`, `about`, `status`, `name`, `folder` and `text` equals its expected value (`time` parses as a local time with an
    offset). A `text` over 300 letters is cut to 300. An events file that cannot be written leaves the report saved and the
    answer `saved`. A bad `about` writes no line.
12. All existing tests of tests/test_collecting.py and tests/test_recording.py pass unchanged. In tests/test_development.py,
    only the expectations the plan's step 5 lists change, each only by the Report row placed first or the `Report` button
    added; every other existing test there passes unchanged. A report line written between a task's result and its reaching
    the amount never lands between that task's result and complete lines.
13. A Host with a development folder and a collector makes its engine with `keep_last_picture=True` and calls `read_from`
    once; a Host without a collector keeps no picture. A renamed copy of the Development plugin in the player's plugins
    folder gets no leave to collect, and so no `tasks_folder` in its `hello`.
14. A process test, built like those of tests/test_host_process.py and tests/test_development.py:428: a development Host with
    a fake collector runs the real Development plugin; its panel shows `Report`; clicks on Report, Unrecognized element and
    Level, and states past the countdown, bring one `collect` of kind `report` with `about` `level` to the fake collector,
    whose `collected` answer is shown on the panel.
15. docs/recordings.md has a part "Reports" (where reports are, what `readings.json` holds, what is withheld, the events
    line, what an agent does with each, that agents watch whenever the owner plays in development mode and list `reports/`
    at the start of each session, that a folder in `reports/` without `readings.json` is a failed report to delete, that the
    owner plays with `LEAFPEEK_DEVELOPMENT=1` on both computers, and that a report folder never enters the repository); "The
    lines" says lines end in CRLF on Windows and readers strip line ends, and makes no promise across programs; design 12.5,
    14.2 and 14.5, docs/plugins.md (:194), README (:165) and the agent guides (AGENTS.md and CLAUDE.md, the sentence on
    `tasks/events.jsonl`) say the same; `_line`'s docstring no longer claims another program cannot overwrite a line.
16. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass on the Mac; the Windows session
    runs `.venv\Scripts\pytest` for the files the plan names, including tests/test_os_boundary.py and
    tests/test_host_process.py.

## Risks

- **The owner wanted it under the Debugger.** Decision 1; the QA plan asks.
- **The engine keeps one more picture**, in development mode only: at 4K about 33 MB, usually the same array Clips holds
  anyway. It is never handed out older than 2 seconds; while the engine is stalled it stays held until the collector next
  asks or the engine stops (decision 4), which is accepted as one picture's worth.
- **A picture changed after it was read.** The record keeps the array, not a copy. Checked on 2026-12-13 with
  `grep -rn "pixels\[.*\] *=\|pixels\.fill\|np\.copyto" leafpeek`: the only writes are into the Windows overlay's own surface
  (leafpeek/platform/win/overlay.py:201) and into a new array the replay source builds (leafpeek/frames/replay.py:44). The
  plan repeats the search before relying on it.
- **Refusals as too old on a slow computer.** At 4K on Windows, reading a picture can take long enough that the newest one
  is more than 2 seconds old when the countdown ends; the refusal states the age, and the QA plan watches for it. If it
  happens, the limit is raised in a follow-up, not here.
- **Reports fill the disk.** At most 100, each about 5 to 35 MB, and each needs three clicks and a countdown.
- **The owner forgets development mode** and finds no button: decision 2's docs; the QA plan checks the button's absence
  outside it.
- **Withholding misses a future reader of other players' words** (a party list, chat): the kinds test fails for a new
  reader, `WITHHELD` has a comment, design 14.5 names the list, and a separate item adds a test that forces the choice.
- **The panel waits for ever** if a `collected` never comes: the same gap as task captures today; a separate item.
- **One events file for tasks and reports.** A watch that handles only `result` and `complete` ignores `report` lines;
  docs/recordings.md adds them to "On each line".
- **A replay's clock.** `Replay.now()` is the time of the last entry it gave, so in paced playback, during a gap between entries,
  or after the recording has ended, an old picture can look fresh. Only tests give a `Replay` a collector today; if that ever
  changes, a replay should count its now as `time.monotonic() - started` (its paced start) instead.
