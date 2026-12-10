# Spec: a Development plugin with a list of in-game data collection tasks

## Capability changes

- **New** `leafpeek.capabilities/tools/development-tasks`: "As a LeafPeek developer, I can start `leafpeek run` with
  `LEAFPEEK_DEVELOPMENT=1` and see a Development panel on the game listing the collection tasks kept in the repository's
  `tasks/` folder, one at a time, each with what to do in the game, a button that records or captures, and how many of
  the results it needs are already collected. The results of each task are kept together in `tasks/<task>/` in the data
  folder, each a recording named after the task and numbered, whose notes name the task. Without the variable, and in a
  packaged release, the plugin is not there." Status Supported; gaps: Mac only (like `leafpeek run`).
- **New taxonomy term** `leafpeek.taxonomy/frame/recording/collection-task` (Vocabulary): "A request, kept as a file in
  the repository's `tasks/` folder and linked to one work item, for the project owner to collect recordings or captures
  in the game; its results are kept in a folder of their own in the data folder."
- No other capability changes. `tools/overlay` (the Capture button and recordings saved by themselves) and
  `apps/connect` (the plugin kit) read the same afterwards: the new protocol messages are honoured only for the
  Development plugin and are not offered to plugin authors (Design, "Can a plugin ask the host to collect?").

## Problem

Agents ask the owner for recordings and captures in work items and chat (for example the "Needs data" section of the
market-value item, and QA scenario 3 of the scroll-bar item). The owner takes them with the overlay's Capture button or
`leafpeek run --record`, and they land in `recordings/` in the data folder named only by the time
(`capture-<time>`, leafpeek/frames/clips.py:90-95; `auto-<what>-<time>`, :72), with nothing that says which request
they answer. An agent then has to guess from times and chat which files to use.

Today a plugin cannot ask the host to record or capture. A plugin's only message to the host is `draw`
(leafpeek/host/plugins.py:313-316 reads `draw` and ignores every other type; docs/plugins.md, "In another language":
"The only answer is `draw`"), and the design keeps plugins away from pictures until a later milestone
(docs/design.md:1205-1206, "frames for plugins come later"). The recording and capture machinery is `Clips`
(leafpeek/frames/clips.py), which only `leafpeek run` builds and hands to the overlay's Capture button and to the
`Watcher` (leafpeek/tools/run.py:29-36); `Host` receives it only as its frame input (leafpeek/host/host.py:36, :57).
Every result `Clips` writes goes into `recordings/` (`data.recording_path(name)`, clips.py:75, :93, :98).

## Goals

1. A Development plugin exists only when `leafpeek run` starts with `LEAFPEEK_DEVELOPMENT=1`, and is left out of a
   packaged release.
2. Collection tasks are files in the repository's `tasks/` folder, one per task, each linked to one TCW work item, so
   agents add and remove them in commits.
3. The plugin's panel shows one task at a time, with its title in the form "(Recording x1) Shop scrolling", its
   instructions, its progress ("0 of 1"), and its buttons; buttons move between tasks.
4. A recording task's [Start Recording] records from the moment it is pressed until [Stop Recording] or the task's
   longest time; a capture task's [Capture] saves the picture on screen, after the task's delay when it has one.
5. Each result is a recording in the standard format (design 14.2), in `<data folder>/tasks/<task>/`, named
   `<task>-<n>`, whose notes name the task, so every existing recording tool reads it.
6. Task results are never deleted by LeafPeek: the screenshot limit does not count them.
7. The two tasks open today exist: `tasks/shop-scrolling.yaml` and `tasks/market-value-item.yaml`.
8. docs/recordings.md says how an agent adds a task and what it does with the results.

## Non-goals

- Questions to the owner, or tasks with no recording or capture.
- Frames for plugins in general, or letting any other plugin record or capture (design 12.5 keeps that for later).
- Changing `leafpeek collect`, collection guides, or their format.
- Labelling, sampling or adding task results to the building and checking sets (`collection.yaml`); a task whose aim
  is labelled frames for templates should be a collection guide instead (Design, "Tasks and collection guides").
- Checking the game window's size or the in-game settings before collecting (guides do this; a task says it in its
  instructions).
- Reloading task files while the plugin runs: turning the plugin off and on in the settings window reads them again.
- Deleting or discarding a result from the panel. Taking more than `amount` is allowed; the agent picks which to use.
- A host on a server (`leafpeek host-process`): it never looks for the Development plugin.

## Design

### Turning it on, and packaging

`leafpeek run` reads `LEAFPEEK_DEVELOPMENT` once, in `build` (leafpeek/tools/run.py:29). Exactly `1` turns development
mode on, but only when the repository's `tasks/` folder is beside the package (otherwise the core's log says why, and it stays
off); unset or empty leaves it off silently; any other value leaves it off and writes one warning in the core's
log ("LEAFPEEK_DEVELOPMENT is 'x'; only 1 turns development mode on"). When on, `build` adds the folder
`leafpeek/devtools/` to the host's plugin folders and gives the host a collector (below); the core's log says
"development mode is on: the Development plugin can record and capture for the tasks in <repository>/tasks".

Reading it at start is enough. "Build-time" would mean a different program for developers, which a Python package
installed in editable mode does not have; an environment variable read at start gives the same result (players never
see it) with no build step. The plugin lives in a folder of its own, `leafpeek/devtools/development/`, outside
`leafpeek/plugins/`, so the host's usual search (host.py:48) never finds it.

**Left out of a packaged release, too** (recommended): `pyproject.toml` excludes `leafpeek.devtools*` from
`[tool.setuptools.packages.find]`, and no `package-data` pattern names `devtools/` (today's patterns, pyproject.toml:32,
name only `plugins/*/plugin.yaml`). Reason: the plugin needs the repository's `tasks/` folder, which a release does not
have, and it is the only plugin allowed to save whole frames on request; leaving it out means a player cannot turn it
on by setting a variable. The editable install used for development maps the whole `leafpeek` folder
(`.venv/.../__editable___leafpeek_0_0_1_finder.py`, `MAPPING = {'leafpeek': '<repo>/leafpeek'}`), so the exclusion does
not hide it there. With the variable set and no `leafpeek/devtools/development/plugin.yaml` (a release), the core's log
says "development mode is on, but this copy of LeafPeek has no Development plugin" and nothing else changes.

### Can a plugin ask the host to collect? The smallest addition

It cannot today (Problem). The addition is two message types and one field, **honoured only for the Development
plugin**:

| Direction | Message | Holds |
|---|---|---|
| plugin to host | `collect` | `task` (the task's id), `kind`: `capture`, `record` or `stop`; with `record`, `seconds` (1 to 600, the longest it may run) |
| host to plugin | `collected` | `task`, `kind`, `status`: `started` (a recording began), `saved`, `refused` or `failed`; `name` (the result's name, when there is one); `text` (one line for the panel) |
| host to plugin | `hello` gains `tasks_folder` | the absolute path of `<data folder>/tasks`, sent only to a plugin allowed to collect |

Only this plugin, because whole frames show other players' names and chat (design 14.5), a plugin that could save
pictures at will could fill the disk, and frames for plugins are a separate design the milestones keep for later
(design 12.5). Permission is not something a `plugin.yaml` can claim: the host gives it, through a field of the
`Manifest` that the YAML does not set, only to plugins found in `leafpeek/devtools/`, and only when it has a collector.
A `collect` from any other plugin is dropped, with one warning per run in the core's log ("the plugin X asked to
collect pictures, which only the Development plugin may do"). The messages are written in design 12.5 and in
docs/recordings.md, not in docs/plugins.md's protocol table, which describes what every plugin may use; docs/plugins.md
gains one sentence saying that the host ignores `collect` from other plugins.

The public plugin kit (leafpeek/plugin.py) does not change. The Development plugin uses a subclass of `Plugin`, in its
own folder, that adds a `collect` method (writing the message on the kit's protocol output) and handles `collected`
and `hello`'s `tasks_folder` in `receive`; the kit already ignores message types it does not know (plugin.py:232).

### Recording and capturing for a task (Clips)

`Clips` gains two ways to write into a folder other than `recordings/`, and keeps its present behaviour otherwise:

- **A task capture**: the newest picture, as a recording of one frame, at a path the caller gives, with notes the
  caller gives. It is written on a thread of its own, like today's capture (clips.py:110-128), and the caller is told
  `saved` or `failed` with a line of text when the writing ends. The screenshot limit is not applied after it (today's
  capture applies it, clips.py:117-123), and it could not count it anyway: the limit counts only folders named
  `capture-<time>` in a folder named `recordings` whose notes are exactly `CAPTURE_NOTE`
  (leafpeek/frames/keeping.py:24-27, :128-131, :165-183). No picture yet: refused, "there is no picture of the game to
  save".
- **A task recording**: from the newest picture at the moment it is asked for (no seconds before; the owner is still
  reaching for the game), until it is stopped or its longest time has passed since its first picture, at a path and
  with notes the caller gives. It uses the same writer thread as recordings saved by themselves (clips.py:137-156). The
  caller is told `started`, and later `saved` (with the number of frames) or `failed`. While a recording of any kind is
  being saved (a moment, `--record`, or another task's), it is refused: "another recording is being saved (<name>);
  try again when it ends", or with `--record`, "LeafPeek is recording everything (--record); cut the part you need from
  that recording". While a task recording runs, a moment (level-up, death, unreadable level) starts no recording of
  its own and does not lengthen it; its pictures are in the task recording anyway. A task recording's failure is told
  to its task and the core's log, not kept in `Clips.failed`, which the overlay shows until the next start
  (leafpeek/host/diagnostics.py:110-114).
- **Stopping**: ends a task recording at the next picture. Stopping when none runs is refused, "nothing is being
  recorded".

### The collector

A small object built by `leafpeek run` from its `Clips` and `<data folder>/tasks` (new module
`leafpeek/host/collecting.py`). For each request it checks the task id (lowercase letters, digits and `-`, starting
with a letter or digit, at most 60 letters: no `/`, `.` or `..` can reach a path), makes `<data folder>/tasks/<task>/`,
picks the next name `<task>-<n>`, where `n` is one more than the larger of the highest number already there and the
highest number ever given, which it keeps in `tasks/<task>/.last` before the result is started (so the number of a
deleted result is never used again, the highest's included), and asks `Clips`. A refusal by `Clips` puts `.last` back as
it was and removes the folders made for it. The notes are `task <task>`. The answer (`collected`) goes back
to the plugin that asked, to its current run; if it has ended meanwhile the answer is dropped. `seconds` outside 1 to
600 (600 seconds is about 3 GB, at about 300 MB a minute, docs/recordings.md:3) is refused.

### Task files

One file per task, `tasks/<id>.yaml` at the top of the repository; the id is the file's name. Fields:

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | the task's name, at most 60 letters; the panel shows "(Recording x1) " or "(Capture x5) " before it |
| `work` | yes | the full reference of the TCW item it is for, `leafpeek.work/...` |
| `kind` | yes | `recording` or `capture` |
| `amount` | no, default 1 | how many results finish it, 1 to 50 |
| `seconds` | recordings only, default 120 | the longest one recording lasts, 1 to 600 |
| `delay` | captures only, default 0 | seconds counted down on the panel before each picture, 0 to 30 (the core's Capture delay allows the same, docs/plugins.md) |
| `instructions` | yes | what to do in the game, in plain words, at most 1,000 letters |

A field that is not one of these, a value of the wrong kind or out of range, or `seconds` on a capture or `delay` on a
recording, makes the file wrong; the panel lists it in red with the reason ("tasks/x.yaml: amount must be 1 to 50"),
and the other tasks still work. `instructions` uses the same word as a guide step's (leafpeek/frames/guide.py:28) on
purpose.

**Tasks and collection guides.** A task is not a collection guide, and does not reuse its format, for three reasons:
`leafpeek collect` runs in a terminal and takes the pictures itself, so it cannot run beside `leafpeek run`
(capability `tools/overlay`'s gap: "No other LeafPeek program can take pictures at the same time"), while a task is
collected inside `leafpeek run`, with the overlay and the readers live; a guide's steps are timed recordings that are
sampled, pre-labelled and listed in the building or checking set (leafpeek/tools/collect.py:1-12), while a task
gathers evidence for one work item and may be captures; and a guide has no link to a work item. They share the word
`instructions`. docs/recordings.md says which to use: a guide for labelled frames for templates and tests, a task for
anything one work item needs from the owner.

### The panel

One task at a time, the first unfinished one at start:

1. `Development: task 1 of 2` with [Previous] and [Next] (shown only with more than one task).
2. `(Recording x1) Shop scrolling: 0 of 1`, green once collected (`#60d060`), otherwise the usual colour.
3. The instructions, in rows of at most 70 letters, broken between words, at most 15 rows.
4. The action row:
   - a recording task: [Start Recording]; while recording, `recording 0:42 of 4:00` and [Stop Recording];
   - a capture task: [Capture]; during its delay, `Capture in 3` and [Cancel]; the countdown is the plugin's own,
     from `state.time`, and when it reaches 0 the plugin sends `collect`.
5. The last `collected` text, for 10 seconds (for example `saved shop-scrolling-1`, or a refusal), red for `refused`
   and `failed`.
   The count is read again on `saved` and on `failed`, since a recording that fails part way keeps its pictures.

Button texts are all different, as the kit requires (docs/plugins.md, "Rows"), which is why tasks are shown one at a
time rather than each with its own [Capture]. With no `tasks/` folder: `No tasks folder at <path>`; with no task
files: `No collection tasks.`

**Progress.** The plugin counts a task's results in `tasks_folder/<task>/`: folders named `<task>-<n>` (not starting
with `.`) whose `recording.jsonl` header has the notes `task <task>` and which have at least one `frame` entry, read
with `leafpeek.frames.recording.read_entries`. It counts at start and after each `collected` with status `saved`.
A task is **collected** when the count reaches `amount`: its title turns green and its button stays, so more can be
taken. A task is **finished** when an agent has used its results and deleted its file (below).

### What an agent does with the results

Added to docs/recordings.md as a section "Collection tasks":

1. **Adding a task**: when planning work that needs data from the owner, add `tasks/<id>.yaml` in the plan's commit,
   naming the work item in `work`, and say in the item that it waits on the task. Write the instructions so that the
   owner can follow them without asking.
2. **Using the results**: they are in `tasks/<id>/` in the data folder. Every recording tool takes their path:
   `.venv/bin/leafpeek recording moments ~/LeafPeekData/tasks/<id>/<id>-1`. Follow "After each recording" as for any
   recording: cut the key moments with `recording cut <path> <new name>` (the part goes to `recordings/`, with a
   category), and note in the work item which results and parts were used.
3. **Finishing**: delete `tasks/<id>.yaml` in the commit that uses the results. After the checks of step 5 of "After
   each recording", delete the folder `tasks/<id>/` in the data folder, and say what was deleted (no need to ask the
   owner, as for recordings).
4. **What may enter the repository**: never a whole frame or a task result; only cropped panel areas with other
   players' names blurred (design 14.5), and never anything built from the game's own JPEG screenshots (design 10).

### Sweep

Every place that writes a recording: `RecordingWriter` callers (`grep -rn "RecordingWriter(" leafpeek`): `Clips.save`
and `Clips.capture` (changed here), `leafpeek record`, `leafpeek collect` and `leafpeek doctor` (not changed); cutting
writes its own files (not changed). Every place a plugin's
message is read: `_Process._read` only (plugins.py:306-323). `leafpeek host-process` builds its `Host` without a
collector (leafpeek/host/process.py:200) and never adds `leafpeek/devtools/`.

## Acceptance criteria

1. With `LEAFPEEK_DEVELOPMENT` unset, empty, or `yes`, `build(...)` gives a host whose `view()["plugins"]` has no
   `development`; with `yes` the core's log has the warning naming the value. With `1` it has `development`, and with `1` but
   no repository `tasks/` folder it has none and the core's log says why.
2. A wheel built from the repository (`python3 -m pip wheel . --no-deps --no-build-isolation -w <scratch>`, with the
   system Python, since `.venv` has no setuptools) holds no file under `leafpeek/devtools/`; `import leafpeek.devtools.development.tasks` works in the development `.venv`.
3. A plugin found in an ordinary plugin folder that sends `collect` causes no file under `<data folder>/tasks`, gets no
   `collected` message, and the core's log has exactly one line saying only the Development plugin may collect.
4. A plugin found in the development folder, on a host with a collector, that sends `collect` `capture` for task `t`
   gets `collected` `saved` naming `t-1`, and `<data folder>/tasks/t/t-1` is a recording of one frame whose header
   notes are `task t`. Its `hello` holds `tasks_folder` equal to `<data folder>/tasks`; another plugin's `hello` has no
   `tasks_folder`.
5. A task recording asked for after 10 seconds of pictures starts at the newest picture (its first frame's time is that
   picture's), ends at `stop` or after `seconds`, and tells `started` then `saved`.
6. A task recording asked for while a moment recording, `--record`, or another task recording is being saved is
   refused with the texts in Design, and writes nothing. A level-up during a task recording starts no `auto-` recording.
7. After 3 task captures with `screenshots_kept` 1, all 3 remain, and so do the unsorted `capture-` recordings that the
   limit keeps.
8. With `t-1` and `t-4` in the task's folder, the next result is `t-5`. Task ids `../x`, `a/b`, `.x`, `X`, empty and a
   61-letter id are refused, and nothing is made outside `<data folder>/tasks`.
9. A task file missing `title`, `work`, `kind` or `instructions`, or with an unknown field, a wrong `kind`, `amount` 0
   or 51, `seconds` 601, `delay` 31, `seconds` on a capture or `delay` on a recording, is reported with a reason that
   names the file and the field, and the other tasks load.
10. The panel shows `(Recording x1) Shop scrolling: 0 of 1` for a recording task with `amount` 1 and no results, and
    `(Capture x5) Market-value item: 2 of 5` with two counted results; results with other notes, without frames, or in
    a folder starting with `.` are not counted.
11. Pressing [Capture] on a task with `delay` 5 sends nothing for 5 seconds of `state.time`, shows `Capture in N`, and
    then sends one `collect`; [Cancel] during the countdown sends nothing.
12. Every `tasks/*.yaml` in the repository loads without a problem, and its `work` names a folder that exists under
    `docs/work` (the reference with `leafpeek.work/` taken off).
13. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.
14. docs/design.md (12.5, 14.2, 15), docs/plugins.md, docs/recordings.md, README.md and AGENTS.md describe the plugin,
    the variable, the task files and the results as above.

## Risks

- **Clips is shared with recordings saved by themselves and the Capture button.** A mistake there could stop moments
  being recorded or let the limit count task results. Mitigated by doing this change first, alone, with its tests, and
  keeping today's tests of `test_clips.py` and `test_keeping.py` unchanged.
- **Disk use.** A 10-minute task recording is about 3 GB. The `seconds` limit bounds one recording; nothing bounds the
  number of results except the owner pressing the button.
- **A plugin process can claim nothing**, but the permission rests on the folder the manifest was found in. Anyone who
  can write into `leafpeek/devtools/` can already change LeafPeek itself, so this adds no new opening.
- **Nothing outside `leafpeek/devtools/` may import from it**, or a release would fail to start. The dependency runs
  one way: the plugin imports the collector's id pattern from `leafpeek/host/collecting.py`, never the reverse.
- **Editable installs made by another tool** may not map the whole `leafpeek` folder; then the exclusion in
  `pyproject.toml` hides the plugin in development too. Criterion 2 checks the setup used here.
- **The overlay's own panel in the pictures.** Captures are of the game window alone, as for the Capture button today,
  so the Development panel is not in them; this is the existing behaviour, not tested again here.

## Changes after plan review 1

Plan review 1 (comment 2026-12-10T21:56) asked for seven edits; they are made here and in the plan, and built:

1. Clips clears its task flag wherever it clears the recording queue, the failure path of its writer included, so a failed task
   recording never stops later moment recordings or the Watcher's `--record`.
2. The Development plugin sends `stop` when it starts, so a task recording left from a run of it that crashed ends. `stop` names
   no task (`task` may be empty): there is at most one task recording. A refused `stop` is not shown on the panel.
3. A task recording's `started` is told before anything else: the writer thread tells it as its first act, so no `failed` can
   come before it (see the plan's "Changes after plan review 1" for why the thread, not the caller, tells it).
4. Previous and Next are hidden while a countdown or a recording runs.
5. Packaging: the wheel check is required (Verification), and development mode turns on only when the repository's `tasks/`
   folder exists beside the package (criterion 1).
6. Tests: a task recording reaching its `seconds` with no further requests; the expected `capture-` count stated outright.
7. Small fixes: `tasks/<id>/` is made only once Clips takes the request, so a refusal leaves no empty folder; docs/recordings.md
   says a task id's numbers are never reused; when a plugin of the same name is found elsewhere first, the core's log names it
   instead of saying there is no Development plugin; the plugin's use of the kit's private `_out` and `_send_drawing` is
   accepted, since it is core code, and a comment says so.

## Changes in implement round 2 (review round 1)

1. A result's number is never reused: the collector keeps the highest number given in `tasks/<task>/.last`, written before the
   result is started, and the next is one more than the larger of that and the highest present. This replaces round 1's "highest
   present plus one", which gave a deleted highest result's number again. `.last` makes the task's folder before Clips takes the
   request, so edit 7 of plan review 1 now reads: a refusal puts `.last` back and removes the folders it made, leaving nothing
   behind.
2. A task recording that fails part way keeps the pictures written so far (as a moment recording does); the panel recounts on
   `failed` as well as `saved`, so it may count it; the core's log names the kept folder; docs/recordings.md tells the agent to
   check any result named there.
3. When a run of the Development plugin ends while LeafPeek runs (turned off, or crashed), the host stops any task recording
   (`TaskCollector.end`, from `Running._forget`); it is saved as usual and its answer goes to the plugin's next run, if any.
