# Spec: keep at most a set number of manual screenshots and debug pictures, deleting the oldest

Part of the epic "Overlay clean-up" (the parent folder). It needs two other parts of the epic, and the item is blocked
by both:

- the configuration part (`2026-12-08-configuration-for-the-core-and-each-plugin-…`), which makes the core's settings
  file and gives the host checked values; that part's table of core settings says this part brings `screenshots_kept`
  (integer, 1000, from 1 to 100000, local) and `debug_pictures_kept` (left for this part to settle);
- the logs part (`2026-12-08-keep-the-core-s-and-each-plugin-s-logs-in-files-…`), which sends the `leafpeek` logger to
  `<data folder>/logs/core.log`, so that every deletion is kept in a file (spec review 1, decision 3).

The request asks for the first setting; the orchestrator's comment of 2026-12-08 adds the second (the debug folder,
217 MB, is never cleaned; the owner does not mind other players' names in those pictures, so this is about disk use
only).

Words used here:

- **Data folder**: as in the configuration part: `leafpeek.frames.data.data_folder()` (today `LEAFPEEK_DATA` or
  `~/LeafPeekData`, `leafpeek/frames/data.py:13-15`; after that part, its `data_folder` setting).
- **Capture**: what one click of the overlay's Capture button saves. On disk it is a recording of one picture: a folder
  in `<data folder>/recordings` named `capture-YYYYMMDD-HHMMSS`, with `-2`, `-3` … for more in the same second
  (`leafpeek/frames/clips.py:84-88`), holding `recording.jsonl` and `frames/000001.png`. Its header's notes are
  `saved with the overlay's Capture button` (`leafpeek/frames/clips.py:90`).
- **Debug picture**: what `leafpeek run` saves when reading fails: `<data folder>/debug/<time>-<what failed>.png` and,
  beside it, the same name ending in `.json` (`leafpeek/frames/debug.py:17-39`, called from
  `leafpeek/host/diagnostics.py:74-85`).
- **Sorted**: given a category, by `leafpeek recording describe` (written to the recording's `about.json`,
  `leafpeek/frames/cutting.py:66-72`) or by `leafpeek recording cut` (written in the part's header,
  `leafpeek/frames/cutting.py:45`). `docs/recordings.md` asks for captures to be sorted "like any recording".
- **Applying a limit**: looking at one folder and deleting the oldest unsorted captures (or debug pictures) beyond the
  number kept, at most 10 at a time (see "When deleting happens").

## Capability changes

- **Changed** `tools/overlay`: the Capture button keeps at most `screenshots_kept` captures that have not been sorted
  (1000 unless changed), deleting the oldest; and `leafpeek run` keeps at most `debug_pictures_kept` debug pictures
  (100 unless changed), deleting the oldest. Its description gains these two sentences.
- No other capability changes. No taxonomy changes: "setting" comes from the configuration part, and "capture" and
  "debug picture" are already described in the overlay capability and in `docs/recordings.md`.

## Problem

What is on disk today (folder and file names listed, no picture opened; counted again on 2026-12-08 for this revision):

- `~/LeafPeekData/recordings` holds 76 recordings; 44 of them are captures (2026-12-07 and -08), about 5.5 MB each.
  Each of the 44 holds exactly `recording.jsonl` and `frames/000001.png`. Nothing ever deletes a capture:
  `Clips.capture` only writes (`leafpeek/frames/clips.py:75-115`), and nothing else in `leafpeek/` removes a recording
  except on a failed write (`clips.py:95`, `107`).
- `~/LeafPeekData/debug` holds 75 debug pictures (150 files, 217 MB, no folders and no other files), about 15 a day
  since 2026-12-03. Nothing deletes them; `docs/recordings.md` only says "once the cause is known, offer them for
  deletion".
- **None of the 44 captures is sorted** (no `about.json`, no category in any header), yet the repository names 42 of
  them (the list is under "The captures the repository names"): the tests `tests/test_minimap.py` (lines 192-224),
  `tests/test_player_shop.py`, `tests/test_cooldown.py`, `tests/test_names_font.py`, the comments that say where a
  constant was measured (`leafpeek/builtin/player_shop.py`, `leafpeek/builtin/slots.py`), and work items under
  `docs/work`. The tests skip when the capture is missing (`tests/test_minimap.py:231-233`,
  `tests/test_player_shop.py:18-20`), so deleting one would silently turn a test off. `docs/recordings.md` (step 5)
  says a recording the repository reads must stay whole and keep its name.
- **Tests use the owner's data folder unless they ask not to.** Only tests that take the `data_folder` fixture
  (`tests/conftest.py:22-25`) get a temporary one; every other test runs with `LEAFPEEK_DATA` unset, that is with
  `~/LeafPeekData`. Once a capture or a debug picture can delete files, a test that saves one without the fixture
  would delete the owner's files.

Searched repository-wide (`grep -rn` for `debug` folder paths and `capture-` names in `leafpeek`, `tests`, `tools`,
`docs`): no other code writes to `debug/` (only `leafpeek/frames/debug.py:20` and `:32`), and only `Clips.capture`
makes captures. Automatic recordings (`auto-…`, `clips.py:68`) also grow without a limit, but the request leaves
recordings to `docs/recordings.md`; see Non-goals.

## Goals

1. At most `screenshots_kept` unsorted captures stay in the recordings folder; past that, the oldest are deleted.
2. At most `debug_pictures_kept` debug pictures stay in the debug folder; past that, the oldest are deleted.
3. Nothing else is ever deleted: no other recording, no sorted capture, no capture holding anything more than its
   picture, nothing renamed or moved by the owner, and never the capture or debug picture just written.
4. Before this ships, every capture the repository names is sorted, so the limit can never reach it, and a test keeps
   it so.
5. Every deletion is written to the core's log file, by name.
6. A file that cannot be deleted never stops LeafPeek.
7. No test can delete anything in the owner's data folder.

## Non-goals

- **Automatic recordings** (`auto-level-up-…`, `auto-session-…` and the others) and every other recording: they follow
  `docs/recordings.md`, as the request says. A limit on automatic recordings is a separate change, not filed now.
- **Captures marked `to-remove`**: they are sorted, so the limit does not count or delete them; they are deleted by
  hand, as `docs/recordings.md` (step 6) says for any recording.
- **Overview pictures** left behind by `leafpeek recording moments`: a separate change, not filed now.
- **A folder of their own for captures**: captures stay in the recordings folder, mixed with other recordings, and the
  settings window's "View screenshots" opens that folder (the orchestrator's decision of 2026-12-08). Separating them
  is a separate change, not filed now.
- **A limit by size** (megabytes) rather than by number. The request and the comment both ask for a number.
- **Moving deleted files to the system's Trash.** Files are deleted. The Trash would make a deletion reversible, but
  needs a new dependency for Windows and leaves the space used until the Trash is emptied, which is what the owner
  wants freed. Every deletion is logged instead, and at most 10 go at a time.
- **The settings themselves**: their file, checking, and noticing changes are the configuration part's. This part
  declares the two settings (with descriptions, defaults and limits) and uses their values.
- **Showing the limit or a deletion on the overlay.** The overlay keeps saying `saved <name>` after a capture
  (`clips.py:104`). The settings window part draws no setting fields: its Configure button opens the settings file, and "View
  screenshots" opens the recordings folder.
- **On a server**: the host process saves no captures or debug pictures (it runs no `Watcher`; compare
  `leafpeek/tools/run.py:30` with `leafpeek/host/process.py:178`), and both settings are `local`, as the configuration
  part lists.

## Design

### What counts as one screenshot

A capture is counted, and may be deleted, only when all of these hold. They are checked in this order, so the name is
checked before any file is read:

1. It is a folder directly inside `<data folder>/recordings` (not deeper, and not a folder whose name starts with `.`,
   which `cut` uses for a part still being made, `cutting.py:46`, and this part for a capture being deleted, below).
2. Its whole name matches `capture-YYYYMMDD-HHMMSS` or `capture-YYYYMMDD-HHMMSS-N` (N a whole number from 2), with a
   real date and time. A capture the owner renamed no longer matches, and is kept. **Folders whose names do not match
   are never opened.**
3. It holds exactly two files and nothing else: `recording.jsonl` and `frames/000001.png` (and the folder `frames`).
   Anything more (an `about.json` from `describe`, labels, any file a later change adds, or a file the system adds
   such as `.DS_Store`) means the capture is kept and not counted (decision 5).
4. Its `recording.jsonl` can be read, its header's notes are exactly `saved with the overlay's Capture button`, and it
   has a `frame` entry after the header. A capture whose picture is still being written has no frame entry yet
   (`RecordingWriter` writes the header when it is made, `leafpeek/frames/recording.py:47-66`, and the frame entry only
   after the picture, `clips.py:102-103`), so it is skipped: not counted and not deleted (decision 1). The notes test
   keeps out anything else that happens to have such a name (for example a part cut under that name).
5. It is **not sorted**: neither its header nor its `about.json` has a non-empty `category` (read the way
   `leafpeek recording list` reads it: `recording.read_entries` merges `about.json` into the header,
   `leafpeek/frames/recording.py:152`). Rule 3 already keeps out any capture with an `about.json`; this rule stays so
   that a category written any other way also keeps it.
6. It is **not the capture just written**. The capture that has just been saved passes its own name to the limit, and
   that name is never deleted, even when the clock has gone back so that older captures carry later names
   (decision 1). It is still counted.

Anything that fails a test is neither counted nor deleted. So **sorting a capture is how the owner keeps it**, and a
sorted capture does not take the place of a new one. One capture is one folder; deleting it deletes the folder and
everything in it.

The notes string in `clips.py:90` gets a code comment saying that changing it stops captures saved before the change
from being counted (rule 4), so they would then be kept for ever.

Deleting a capture never damages a part cut from it: `cut` gives the part its own hard links to the same picture files
(`leafpeek/frames/cutting.py:22-28`), and `docs/recordings.md` (step 2) already relies on this.

### What counts as one debug picture

One debug picture is the regular files (not symbolic links) directly inside `<data folder>/debug` whose names, without
`.png` or `.json`, are the same, with a real date and time in the name, and **both files exist**, the `.png` and the
`.json` (strengthened after plan review 1). The name has one of two shapes:

- today's shape, `YYYYMMDD-HHMMSS-ffffff-<what>` (made since microseconds were added, `debug.py:20`); or
- the older shape, `YYYYMMDD-HHMMSS-<what>` (older ones on disk, such as `20261203-210514-item`).

Both files are one picture: they are counted once and deleted together. A `.png` of either shape without its `.json`, or
the reverse (a write that failed half-way, `debug.py:22-26`, or a picture still being written), is **neither counted
nor deleted**: a name alone is not enough evidence that LeafPeek made the file, since the data folder can be moved to a
folder of the player's own (`data_folder` setting) that may already hold a `debug` folder. Such a lone file stays until
it is deleted by hand. Checked on 2026-12-09 on the owner's computer (names listed only): `~/LeafPeekData/debug` holds
150 files, 75 `.png` and 75 `.json` and nothing else; 146 have today's shape and 4 the older shape, and every one has
its partner, so all 75 pictures count under this rule. Files with other names or endings, and anything in a folder
inside `debug`, are neither counted nor deleted: **moving a picture into a folder inside `debug`, or renaming it, is how
the owner keeps it.** The picture just written passes its own path to the limit and is never deleted.

### How "oldest" is decided

By the time written in the name, never by file times. A capture's name is its time to the second, then its number
(no number counts as 1, and numbers compare as numbers, so `-10` is newer than `-9`); a debug picture's is its date,
time and microseconds (none counts as 0), then the rest of its name. File times are not used because they change when
files are copied or restored, and a capture's folder changes when `describe` writes `about.json` into it. Names are the
computer's local time (`datetime.now()`, `clips.py:84`, `debug.py:19`); see Risks for the clock going back.

### The settings

Both are core settings in `settings/core.yaml`, declared by this part in the configuration part's way, both `local`.

| Setting | Type, default, limits | Description (the file's comment) |
|---|---|---|
| `screenshots_kept` | integer, **1000**, from 1 to 100000 | Capture-button pictures without a category to keep; past that, the oldest are deleted, at most 10 at a time. Give one a category to keep it. In a synced data folder, deletions reach every copy. |
| `debug_pictures_kept` | integer, **100**, from 1 to 10000 | Debug pictures to keep; past that, the oldest are deleted, at most 10 at a time. Move one into a folder inside debug to keep it. In a synced data folder, deletions reach every copy. |

- `screenshots_kept`: the owner's number and the configuration part's limits, unchanged.
- `debug_pictures_kept` = 100: about a week at today's rate of 15 a day, and at most about 300 MB at today's mix of
  sizes (600 MB if every one were of the whole game, about 6 MB each). Higher than the 75 on disk, so the first start
  deletes none of them (below). The lower limit 1 rather than 0: turning pictures off is `debug_pictures` (the
  configuration part), not a limit of 0. The upper limit is a guard against a typing slip, not a need. The owner's
  concern was disk use, so this limit stays (spec review 1 declined dropping it).
- A value outside the limits is handled by the configuration part (the default is used and the problem reported).
- **How the value reaches the code** (decision 12): `Clips` and `Watcher` are each given a function that returns the
  current value (for example `Clips(source, kept=lambda: settings["screenshots_kept"])`), not a number fixed when they
  are made. Each application of a limit calls it once, so a change in the file is used at the next application.
  The default, when no function is given (tests and tools that make a `Clips` of their own), is the setting's default.

### When deleting happens

Each limit is applied (the oldest deleted until no more than the number kept are left, **but at most 10 in one
application**):

- **when `leafpeek run` starts**, for both folders, after the settings are read and before the overlay's loop starts
  (`leafpeek/tools/run.py:28-40`);
- **after each capture is written** in full, on the capture's own thread (after `told = f"saved {name}"`,
  `clips.py:104`), for captures, passing the capture's name (rule 6); a capture that failed to write deletes nothing;
- **after each debug picture is written** in full, on its own thread (`diagnostics.py:78-85`), for debug pictures,
  passing the picture's path.

**At most 10 per application** (decision 8): one start deletes at most 10 captures and 10 debug pictures, and one save
at most 10 of its kind. So a lowered value, or a typing slip such as `1` for `1000`, takes effect gradually: each
capture deletes at most 10 more, each named in the log, and the owner can notice and correct the file long before
1000 captures are gone. In normal use one save deletes one file, so the bound costs nothing.

Changing either setting while LeafPeek runs deletes nothing at that moment: the new value is used at the next capture,
debug picture or start. This is what "applies at once" means for these two (configuration part, "What changes when").

Within one process, applying a limit to one folder is done by one thread at a time (a lock), so two captures in the
same second do not both delete. Two `leafpeek run`s on the same data folder at once are not prevented (see Risks). A capture whose name is taken but whose picture is still being written by another
click (`clips.py:84-90`, written at `103`) has no frame entry yet, so it is skipped (rule 4).

Only the data folder in use is touched. If the owner moves the data folder (`data_folder` setting), the old one is
left alone.

### How a capture is deleted

Deleting a whole folder is not one step, and the owner may sort a capture with `describe` at the moment it is chosen.
So a capture is deleted in three steps (decision 6):

1. Its folder is renamed to a dot name, `.capture-YYYYMMDD-HHMMSS[-N].deleting`, in the same recordings folder. From
   then on no tool sees it as a recording: `leafpeek recording list` skips dot names (`cutting.py:79`), this part's
   rule 1 skips them, and `describe` on the old name fails with an error, so the owner knows that capture is going.
2. The renamed folder is checked again against rules 3 to 5. If it no longer passes (for example `describe` wrote
   `about.json` just before the rename), it is renamed back to its name and kept. This covers a capture sorted while
   the limit runs. If that rename back fails (for example the name has been taken meanwhile), the dot folder is left
   as it is, nothing in it is deleted, and a log line names it; the next start handles it as a leftover (below), and
   since it holds the evidence that it was meant to be kept, it is renamed back then.
3. Otherwise the renamed folder is deleted.

**Leftovers at start**: a folder named `.capture-….deleting` left by a run that stopped in the middle (a crash, the
computer turned off, or a deletion that failed part-way) is handled when `leafpeek run` starts, before the limit is
applied. It is renamed back to its name **only when it shows it was meant to be kept**: it holds any file or folder
besides `recording.jsonl`, `frames` and `frames/000001.png` (an `about.json`, labels, anything else), or its
`recording.jsonl` can be read and has a non-empty `category`. Otherwise it is deleted and logged like any deletion. This
includes a leftover that a stopped deletion has already partly emptied (its `recording.jsonl` or its picture gone, or
`recording.jsonl` unreadable): it was chosen for deletion, nothing in it says to keep it, and renaming it back would
put a damaged recording in the folder. When a leftover is to be renamed back and its name is taken, it is left as it
is and logged. Leftovers do not count toward the 10. (Spec review 2, finding 2: before this, a leftover that failed
rule 4 because it was half-deleted would have been renamed back.)

Debug pictures are single files: each is deleted directly, the `.png` first and then the `.json`, so a deletion that
stops half-way leaves only the small `.json`. That lone `.json` no longer has its partner, so it is not counted and is
kept (a few hundred bytes) until deleted by hand.

Files are deleted, not moved to the system's Trash (Non-goals).

### Failure

A capture or picture that cannot be deleted (permissions, a file open on Windows) is skipped, the reason logged once
per application, and the next one tried; LeafPeek goes on. If the rename in step 1 fails, nothing of that capture is
touched. If the deletion in step 3 fails part-way, the dot folder stays and is handled at the next start. A capture
whose `recording.jsonl` cannot be read is not counted (rule 4), so a damaged capture is never deleted and never blocks
the limit.

### The log

Each application that deletes something writes one line through the `leafpeek` logger, which the logs part sends to
`<data folder>/logs/core.log`, naming the kind (captures or debug pictures), the number kept and each name deleted,
but never a path (the plan's decision 8: no log line here writes a path; the logs part's start line already says
where the data folder is), for example
`kept 1000 captures; deleted the oldest: capture-20261201-000001` (an example name already on the guard test's list).
When the bound of 10 stops it short, the line says so (for example `… 10 deleted, 5 more over the limit are left for
later`). An application that deletes nothing writes nothing. A capture that could not be renamed back (below) gets a
line too.

### What happens to what is already there

The limit counts what is already on disk exactly as it counts what is saved later: there is no "only files made after
this change" rule. Reasons:

- The owner's complaint is the 217 MB already in `debug`; a rule that spared existing files would not free it.
- Debug pictures are meant to be temporary (`docs/recordings.md`: "offer them for deletion"); the owner said they hold
  nothing private to protect, and nothing in the repository reads one (searched: only `tests/test_clips.py:152` names
  the folder, for a picture the test makes).
- The one thing on disk that must not be lost is the captures the repository names, and those are protected by
  sorting them first (below), not by a date rule that would also spare every unsorted capture.

At the defaults, **the first start deletes nothing on the owner's computer today**: 2 unsorted captures (after the
sorting below) ≤ 1000, 75 debug pictures ≤ 100. The first deletions come only after about two more days of debug
pictures, or 998 more captures, or a lower value the owner sets, and then at most 10 at a time. Deleting cannot be
undone; this choice of defaults is why the first start is safe, and the log says what any later start deletes.

### The captures the repository names, sorted during implement on the owner's computer

Before the change is used, implement gives a category, with `leafpeek recording describe NAME --category …`, to each
of these 42 captures (decision 2). The list is fixed here rather than found by a search during implement. It was made
on 2026-12-08 by listing the folder names in `~/LeafPeekData/recordings` and searching the whole repository (`grep -rF`,
untracked files included, `.git` and `.venv` left out, this item's own folder left out) for each `capture-…` name
there. Notes are left as they are. `describe` writes only `about.json` and never changes the recording
(`cutting.py:66-72`), so the tests read them as before.

`map-change` (the minimap and map-name tests, `tests/test_minimap.py:192-224`), 33 captures:

- `capture-20261207-102234`, `capture-20261207-102237`, `capture-20261207-102238`, `capture-20261207-102249`,
  `capture-20261207-102256`, `capture-20261207-102303`, `capture-20261207-102304`, `capture-20261207-102305`,
  `capture-20261207-102610`, `capture-20261207-102719`, `capture-20261207-102722`, `capture-20261207-102724`,
  `capture-20261207-102854`, `capture-20261207-102942`, `capture-20261207-102945`, `capture-20261207-103151`
- `capture-20261207-113546`, `capture-20261207-113550`, `capture-20261207-113556`, `capture-20261207-113558`,
  `capture-20261207-113608`, `capture-20261207-113610`, `capture-20261207-113621`, `capture-20261207-113624`,
  `capture-20261207-113633`, `capture-20261207-113634`, `capture-20261207-113924`, `capture-20261207-113927`,
  `capture-20261207-114016`, `capture-20261207-114409`, `capture-20261207-114412`
- `capture-20261208-095459`, `capture-20261208-095502`

`shop` (players' shops: `tests/test_player_shop.py`, `leafpeek/builtin/player_shop.py`, `tests/test_names_font.py`),
6 captures:

- `capture-20261208-123000`, `capture-20261208-123008`, `capture-20261208-123013`, `capture-20261208-123018`,
  `capture-20261208-132223`, `capture-20261208-132232`

`inventory` (items in their slots and an item on cooldown: `tests/test_cooldown.py`, `leafpeek/builtin/slots.py`, and
the work items about items reaching over their slot's frame and the capture delay), 3 captures:

- `capture-20261208-110214`, `capture-20261208-110218`, `capture-20261208-122122`

Implement says it sorted each, with which category. The two captures on disk that the repository does not name (the
one saved on 7 December 2026 at 09:34:21, and the one saved on 8 December 2026 at 12:21:27) stay unsorted and are
counted like any new one. They are described here in words, not by their folder names, on purpose: the guard test
finds every capture name written anywhere in the repository, this spec included, and would then require them to be
sorted (spec review 2, finding 1).

### The guard test

A private test (decision 4) keeps Goal 4 true. It opts out of the temporary data folder (below). It:

1. finds every `capture-YYYYMMDD-HHMMSS[-N]` name in the repository's files (the same search as above, this time with
   nothing but `.git`, `.venv` and `__pycache__` left out);
2. removes the names on its own explicit list of example or test-made names that are not real captures:
   `capture-20261201-000001`, `capture-20261201-000001-2`, `capture-20261201-000001-3`, `capture-20261201-000009`
   (examples in this spec) and `capture-20261207-101010` (the length of a name, `tests/test_clips.py:193`);
3. if **none** of the remaining names exists in the owner's recordings folder, it is skipped (a computer without the
   owner's recordings, such as a fresh clone; like `tests/test_minimap.py:231-233`);
4. otherwise, when at least one exists, asserts that **every** remaining name **exists** in the owner's recordings
   folder and **is sorted** (has a category).

It runs on whether a named capture exists, not on whether the recordings folder exists (spec review 2, finding 4): a
recordings folder can exist on a computer that never had the owner's captures (any `leafpeek run` makes one), and the
test would then fail there for no fault; and the test must not be skipped on the owner's computer just because one
capture is missing, which is exactly what it is there to catch.

So a new test, comment or work item that names an unsorted capture fails on the owner's computer instead of silently
skipping later, and so does one naming a capture that has gone. The fix is to sort the capture, or, for a new example
name, to add it to the test's list.

The new tests of this part make many example captures. So that the list stays at five, they build those names from
parts (for example `f"capture-20261201-{n:06}"`, or from a `datetime`) rather than writing them out whole, and the
search does not find them; the five examples written whole in this spec and in the criteria below are the ones
already on the list. Any example name written out whole later goes on the list.

### Tests never touch the owner's data folder

(decision 7.) `tests/conftest.py` gains a fixture used by every test (`autouse`) that points `LEAFPEEK_DATA` at a
temporary folder, the same one the existing `data_folder` fixture returns (that fixture stays, for tests that want the
path). Tests that read the owner's recordings opt out with a new marker, `owner_data` (registered beside `live` in
`pyproject.toml`'s `markers`), set on the test or on the whole file (`pytestmark`). An opted-out test keeps the data
folder as it was when the tests started, and must not save captures or debug pictures.

So that an opted-out test cannot delete anything even by mistake (spec review 2, finding 5), the same `autouse`
fixture, for a test marked `owner_data`, replaces the deleting step with one that raises. The limit's code does all its
changes to the folders through one small function of its own (for example `_remove(path)`, which renames a capture
to its dot name, deletes a dot folder, or deletes a debug picture file); the fixture swaps that function (with
`monkeypatch`) for one that raises an error which is **not** an `OSError`, so the limit's own handling of files that
cannot be deleted ("Failure", which catches `OSError`) does not swallow it, and the test fails at once, naming the
path. Unmarked tests keep the real function, since their data folder is a temporary one. (The plan, after plan
review 1, makes this stronger: a guard for the whole test session refuses any change outside the tests' temporary
folders, for every test, with an error that is not even an `Exception`; see its step 2.)

Paths worked out when a file is imported (for example `SMOKE = data.recording_path(…)`,
`tests/test_events_command.py:57`) are fixed before any fixture runs, so they keep pointing at the owner's folder; but
calls made inside a test (for example `tests/test_minimap.py:231`, `tests/test_player_shop.py:19`) would point at the
temporary folder and skip. So every test that reads the owner's data folder is marked. Today these are in
`tests/test_browser_recordings.py`, `tests/test_debugger.py`, `tests/test_descriptions.py`,
`tests/test_events_command.py`, `tests/test_gains.py`, `tests/test_inventory.py`, `tests/test_learning.py`,
`tests/test_minimap.py`, `tests/test_player_shop.py`, `tests/test_shop_recording.py`, `tests/test_sizes_recording.py`
and `tests/test_status_bar_recordings.py` (found with `grep -rnE "recording_path\(|recordings_folder\(|data_folder\(\)"
tests`); implement checks each and marks only the tests that read the owner's files. The check that nothing was
missed is criterion 15.

### Test counts before this change

Recorded on 2026-12-08 on the owner's computer, for criterion 15. Other parts of the epic were changing tests
(`tests/test_host*.py`, `tests/test_settings.py`, `tests/test_market_analyzer.py` and others) in the working tree at the
time, so the run used the committed version only: commit `b3b9061`, checked out in a separate git worktree and run with
that worktree first on `PYTHONPATH`, as `.venv/bin/pytest -q -rs`, with `LEAFPEEK_LIVE` unset and the owner's data
folder in place.

- **1183 passed, 4 skipped**, none failed.
- The four skipped, with their reasons:
  - `tests/platform_contract/test_mac_capture.py:29`, `:42` and `:52`: "needs the game on this Mac and LEAFPEEK_LIVE=1";
  - `tests/test_investigate.py:82`: "could not import 'PIL': No module named 'PIL'".
- So no test that reads the owner's recordings was skipped: every recording they name was there.
- Tests collected in the twelve files that read the owner's data folder (with parametrized cases counted one by one;
  the `def test_` functions are given in brackets, counted with `grep` in `git show b3b9061:<file>`):
  `test_browser_recordings.py` 15 (2), `test_debugger.py` 16 (8), `test_descriptions.py` 20 (7),
  `test_events_command.py` 4 (4), `test_gains.py` 27 (17), `test_inventory.py` 24 (14), `test_learning.py` 16 (15),
  `test_minimap.py` 71 (19), `test_player_shop.py` 64 (25), `test_shop_recording.py` 4 (4), `test_sizes_recording.py`
  9 (1), `test_status_bar_recordings.py` 14 (7); 284 in all (123 functions).

### Documents

- `docs/recordings.md`: in the Capture paragraph, that LeafPeek keeps at most `screenshots_kept` unsorted captures and
  deletes the oldest, at most 10 at a time; that only captures without a category are counted, so sort the ones to
  keep, and do so before any test, code or work item names one (the guard test checks it); and that captures marked
  `to-remove` are not counted and are still deleted by hand (step 6). In "Debug pictures", that at most
  `debug_pictures_kept` are kept, and that moving one into a folder inside `debug` keeps it. Also one sentence (spec
  review 2): captures copied in from another computer should be sorted there first, or given a category as soon as
  they are copied in, since unsorted ones are counted and the oldest deleted at the next capture or start.
- `README.md:113` (the debug pictures sentence): that only the newest 100 are kept unless the setting says otherwise.
- `docs/design.md`: beside the debug paragraph (line 985, "in `~/LeafPeekData/debug`") and in 14.2 (line 1411, where
  recordings live), one sentence each on the two limits and what is never deleted.
- The configuration part's spec table marks `debug_pictures_kept` "(a proposal)" with limits left to this part; this
  spec settles it (100, from 1 to 10000). The plan updates that row, or the configuration part's implement takes this
  row as written.

## Acceptance criteria

Each test uses the temporary data folder (the `autouse` fixture above) and makes its own small captures and debug
pictures; none opens the owner's folder except the guard test in 11.

1. **Captures, limit applied after a capture.** With `screenshots_kept` 3 and five unsorted captures already made with
   the Capture note (names `capture-20261201-000001` … `-000005`), one more `Clips.capture()` that is written in full
   counts six, deletes the three oldest, and leaves exactly the newest three by name, including the new one.
2. **Same second.** With the limit 2 and captures `capture-20261201-000001`, `capture-20261201-000001-2`,
   `capture-20261201-000001-3`, applying the limit deletes only `capture-20261201-000001`; `-2` and `-3` stay. A
   name with `-10` is newer than one with `-9`.
3. **Never deleted.** With the limit 1, after applying it these all still exist, unchanged: a capture with
   `about.json` holding a category; a capture holding one more file (for example `labels.json`) and no category; a part
   made with `cutting.cut` whose name is `capture-…`; a folder `capture-20261201-000009-old` (renamed); a folder
   `my-capture`; `auto-level-up-20261201-000000`; `.capture-x.unfinished`; a `capture-…` folder whose
   `recording.jsonl` is missing or unreadable; a `capture-…` recording whose notes are not the Capture note; a capture
   whose `recording.jsonl` has a header and no frame entry (being written); and a capture folder inside a subfolder of
   `recordings`. Sorted ones are not counted: with the limit 2, two unsorted captures and three sorted ones, nothing is
   deleted. A test spies on file reading and shows that no `recording.jsonl` is opened in a folder whose name fails
   rule 2.
4. **The capture just written, with captures named in the future.** With the limit 1 and two unsorted captures whose
   names carry a date in 2099, one second apart (as after the clock went back), one more `Clips.capture()` keeps the
   new capture and the later of the two, deletes the earlier, and logs it. The same for debug pictures:
   the picture just saved is never deleted.
5. **A cut part survives its capture.** A part cut from a capture still plays (`recording.read_entries` and its
   `frames/000001.png` reads with `cv2.imread`) after the capture is deleted by the limit.
6. **Debug pictures.** With `debug_pictures_kept` 2 and three pictures (each a `.png` and `.json`, one with the older
   name without microseconds, older than the rest), saving one more with `debug.save` and its thread leaves the newest
   two pictures, both files of each; the deleted ones leave neither file. A lone `.png` without its `.json`, and a lone
   `.json` without its `.png`, of either name shape, are neither counted nor deleted. `debug/keep/x.png`, `debug/notes.txt` and `debug/renamed.png` are never deleted.
7. **At start.** `leafpeek run`'s start (tested through the function it calls, without the game) applies both limits
   to what is already in the folders, before the first picture is taken.
8. **At most 10 at a time.** With the limit 5 and 25 unsorted captures, one application deletes exactly the 10
   oldest, and the log line says 10 more are left; the next deletes the next 10, leaving 5, at the limit; a
   `Clips.capture()` after that counts 6 and deletes the 1 oldest. The same for debug pictures, and for the start
   applying both (10 of each).
9. **Changing the setting deletes nothing by itself.** The value comes from a function; changing what it returns
   deletes nothing until the next capture, debug picture or start, which then uses the new value (within the bound
   of 10).
10. **Deleting through a dot name.** (a) While a capture is being deleted, it is under `.capture-….deleting` and not
    under its name. (b) When `about.json` with a category appears in the renamed folder before step 3 (made to happen
    in the test), the capture is renamed back and kept; when that rename back is made to fail, the dot folder is left
    whole and a log line names it. (c) At start, a leftover `.capture-….deleting` that passes rules 3 to 5 is deleted
    and logged; one that holds an `about.json` is renamed back; one that holds another extra file (for example
    `labels.json`) and no category is renamed back; one whose `recording.jsonl` is missing, or whose picture is missing,
    and which holds nothing else, is deleted and logged, not renamed back; one that is to be renamed back but whose name
    is taken is left and logged.
11. **A file that cannot be deleted.** When deleting one capture raises `OSError` (made to fail in the test), the next
    oldest is still deleted, one log line names the failure, and `Clips.capture`'s message stays `saved <name>`.
12. **Log.** An application that deletes captures `a` and `b` writes one line naming both through the `leafpeek`
    logger, and it appears in `<data folder>/logs/core.log` (the logs part's file); one that deletes nothing writes no
    line.
13. **Settings.** `settings/core.yaml` made at start holds `screenshots_kept: 1000` and `debug_pictures_kept: 100`, each
    under a comment with its description (as in the table, synced folders included) and default; `0` and `100001` for
    `screenshots_kept`, and `0` and `10001` for `debug_pictures_kept`, are refused as the configuration part refuses a
    value outside its limits.
14. **The guard test** (private; runs when at least one named capture exists in the owner's recordings folder,
    skipped when none does): every capture name found in the repository, except the five on its list, exists in the
    owner's recordings folder and has a category. A test of the test itself, in a temporary folder, shows that an
    unsorted named capture and a missing named capture (with the others present) each make it fail, and that an
    empty recordings folder makes it skip.
15. **Tests stay out of the owner's folder.** A test without the `owner_data` marker sees `data.data_folder()` inside
    a temporary folder. On the owner's computer, `.venv/bin/pytest -q -rs` is compared with the "before" numbers under
    "Test counts before this change": the skipped tests and their reasons are exactly the four recorded there (the guard
    test is not skipped, since the named captures exist); and the passed count is the recorded 1183, plus the tests
    this part adds, plus the tests the other parts of the epic that land first add; no test is lost. Implement records
    the numbers it saw, and how many tests each of those other parts added, so the sum can be checked. Each of the twelve
    files named under "Tests never touch the owner's data folder" collects at least as many tests as recorded there, and
    none of them is in the skip list.
16. **The owner's folders after implement**: `leafpeek recording list` shows each of the 42 captures listed above with
    the category given there; applying both limits at their defaults to the owner's folders (the function
    `leafpeek run` calls at start, called directly, without the game) deletes no capture (`ls <data folder>/recordings
    | grep -c "^capture-"` is the same before and after) and no debug picture while there are 100 or fewer. If the owner
    has saved more than 100 debug pictures by then, it deletes the oldest beyond 100, at most 10, each named in the log,
    and nothing else; implement reports which.
17. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` passes.

## Risks

- **Deleting cannot be undone.** A slip in the settings file (`1` for `1000`) deletes unsorted captures at the next
  capture. Mitigations: the setting's comment says the oldest are deleted and how to keep one; nothing is deleted when
  the value changes, only at the next save or start; at most 10 go at a time; every name deleted is logged in
  `core.log`. Not mitigated: the files themselves (no Trash, see Non-goals).
- **A synced data folder**: deletions reach the other copies. Said in both settings' comments.
- **A capture with an extra file is kept for ever**: for example `.DS_Store`, if the system writes one into a capture
  folder. This only ever keeps more than the limit, never deletes more; such a capture can still be deleted by hand.
- **A test that names an unsorted capture**: the limit could delete it, and the test would start skipping without
  anyone noticing. Mitigated by sorting the 42 now and by the guard test; it only runs where at least one of the
  named captures is (the owner's computer). A work item that names a capture which is later deleted by hand (as `to-remove`) makes the guard test fail; the
  answer is then to keep the capture or add its name to the test's list.
- **The clock going back** (a time-zone or daylight-saving change, or a wrong clock): names are local time, so a
  capture made in the repeated hour may be thought older than it is and deleted a little early. The capture just
  written is never deleted (rule 6). Acceptable for a limit of 1000; noted rather than fixed.
- **1000 captures is about 5.5 GB** at today's 5.5 MB each. That is the owner's number; the setting's comment does not
  state a size, since it depends on the screen.
- **Other programs writing into `recordings` or `debug`** (for example the owner copying captures back from a backup
  with new file times): ordering by name keeps this right; a copy under a new name is kept, by rule 2.
- **Two `leafpeek run`s on the same data folder at once are not prevented.** There is no lock between processes, only
  one per kind within a process. Plan review 1 traced the races this allows (both choosing the same capture, one
  renaming it while the other checks it, both handling the same leftover) and found none that deletes anything the
  rules had not already chosen: a rename or delete that the other process already made fails with an `OSError`,
  which is skipped and logged. Accepted as it is.
- **A lone debug-picture file is kept for ever** (a `.png` whose `.json` was never written, or the `.json` left by a
  deletion that stopped half-way): by the strengthened rule it is not counted. This only ever keeps more, never
  deletes more; such a file can be deleted by hand.
- **This depends on the configuration part** for reading the values **and on the logs part** for the log file. The item
  is blocked by both, and the plan orders this part after them.

## Changes after spec review 1

The orchestrator's decisions of 2026-12-08 (comment "Spec review 1 … The orchestrator's decisions"), each checked
against the code:

1. The capture just written is passed to the limit and never deleted (rule 6); a capture whose `recording.jsonl` has no
   frame entry yet is skipped (rule 4, checked against `RecordingWriter`, `recording.py:47-66`, which writes the header
   at once); criterion 4 tests captures named in the future.
2. The captures to sort are an explicit list of 42 names, with their categories ("The captures the repository names"),
   made from the folder names on disk and a search of the repository outside this item's folder; criterion 16 matches
   it. The 2 captures on disk that the repository does not name are named.
3. The item is blocked by the logs part as well, so every deletion goes to `core.log` ("The log", criterion 12); the
   "until then, the `leafpeek` logger" fallback is removed.
4. The guard test now runs whenever the owner's recordings folder exists, searches the whole repository, asserts each
   named capture both exists and is sorted, and keeps an explicit list of the five names that are not real captures
   (checked: four appear only in this spec, and `capture-20261207-101010` only in `tests/test_clips.py:193`; none is on
   disk). Criterion 14.
5. A capture folder holding anything besides `recording.jsonl` and `frames/000001.png` is kept and not counted
   (rule 3; checked: all 44 on disk hold exactly these today). Criterion 3.
6. A capture is deleted by first renaming it to `.capture-….deleting`, checking it again, then deleting it; leftovers
   are handled at start ("How a capture is deleted", criterion 10). This also covers a capture sorted while the limit
   runs (review finding 11).
7. `tests/conftest.py` points every test at a temporary data folder; only tests marked `owner_data` opt out ("Tests
   never touch the owner's data folder", criterion 15).
8. At most 10 captures and 10 debug pictures per application ("When deleting happens", criterion 8). Files are deleted,
   not moved to the Trash (Non-goals).
9. Documents say `to-remove` captures are still deleted by hand, and `screenshots_kept` counts only unsorted captures,
   as the setting's comment now says; both comments gain a sentence on synced folders.
10. The QA plan first copies `~/LeafPeekData/debug` and the `capture-*` folders aside and restores them afterwards (the
    new QA plan comment).
12. The current value reaches `Clips` and `Watcher` as a function returning it ("The settings", criterion 9).

Also: names are checked before any `recording.jsonl` is read (the order of the rules, criterion 3), and the Capture
note in `clips.py:90` gets a comment that changing it stops older captures from being counted.

Kept as written: the debug-picture limit. Recorded as separate changes in Non-goals, not filed now: overview pictures
left behind, a limit on automatic recordings, and captures mixed with other recordings in the folder "View
screenshots" opens.

## Changes after spec review 2

The orchestrator's decisions of 2026-12-08 (comment "Spec review 2 … The orchestrator's decisions"); every finding was
accepted:

1. The two unsorted captures on disk that the repository does not name are described by date and time in words, not by
   folder name ("The captures the repository names"), and the log example uses `capture-20261201-000001`, already on
   the guard test's list. Checked again after the edit (2026-12-08): the repository-wide search (`grep -rhoE`, untracked
   files included, `.git`, `.venv` and `__pycache__` left out) finds exactly 47 names, the 42 listed plus the five on
   the guard test's list, and the 44 captures on disk are the 42 listed plus those two.
2. A `.capture-….deleting` leftover at start is renamed back only when it holds any other file or has a category;
   otherwise it is deleted, a partly emptied one included. A failed rename-back during a run leaves the dot folder whole
   and is logged ("How a capture is deleted", "The log", criterion 10).
3. The QA plan's steps 2 to 4 work out each limit from a count taken at that moment, and click enough times to see one
   deletion per click, then 10 at once with the rest left, then the rest (the new QA plan comment of
   2026-12-09T00:25:19Z, which replaces the one of 2026-12-08T20:50:40Z).
4. The guard test is skipped when none of the named captures exists and, when at least one does, asserts all
   ("The guard test", criterion 14, Risks).
5. For tests marked `owner_data`, the `autouse` fixture swaps the limit's one changing function for one that raises an
   error that is not an `OSError` ("Tests never touch the owner's data folder").
6. Criterion 15 compares passed and skipped counts and the skip reasons with "before" numbers recorded in this spec
   ("Test counts before this change").
7. The QA plan's backup uses `mkdir` without `-p`, the restore counts the backup again just before deleting anything,
   and its paths use the data folder rather than `~/LeafPeekData`; criterion 16 says `<data folder>`.

Also, from the same comment: `docs/recordings.md` gains a sentence on captures copied in from another computer
("Documents").

Round limit (same comment): after these changes the spec goes to plan without a third review round; the plan's review
and the code review check them.

## Changes after planning

Found while writing the plan (plan decisions 6 and 11), each checked against the code:

1. The two settings' descriptions in the table are shortened to 193 and 181 letters. The configuration part allows a
   description of one line and at most 200 letters (`leafpeek/host/settings.py:26` and `:127`) and leaves out a
   setting whose description is longer, so the earlier texts (about 420 and 350 letters) would have dropped both
   settings. The new texts still say that the oldest are deleted, at most 10 at a time, how to keep one, and that
   deletions reach every copy of a synced folder. What they no longer say (a renamed capture, or one holding anything
   besides its picture, is kept too) is in `docs/recordings.md` ("Documents"). Criterion 13 is checked against these
   texts.
2. Criterion 1: with the limit 3, five captures and the new one, six are counted, so three are deleted (not two), and
   the newest three by name remain.
3. Criterion 8: the last clause now follows the rules: 10 deleted, then 10, leaving 5 at the limit; a capture after
   that counts 6 and deletes 1.

## Changes after plan review 1

The orchestrator's decisions on plan review 1 that change this spec (the plan's own changes are in its section of the
same name):

1. **Debug pictures count by name and partner** (finding N1): a `.png` or `.json` counts only when the other file of
   the pair exists, for both name shapes (the orchestrator's decision after the review). A lone file is now kept, not deleted
   ("What counts as one debug picture", "How a capture is deleted", criterion 6, Risks). Checked against the owner's
   `~/LeafPeekData/debug` on 2026-12-09 (names listed only): all 150 files (75 pictures, 146 files of today's shape and
   4 of the older shape, each with its partner) count under the new rule.
2. **Two `leafpeek run`s at once** (finding N2): the Risks now say plainly that this is not prevented, and that the
   races traced delete nothing not already chosen; the spec makes no claim that one process uses one data folder.
3. **The log line names no path** (minor finding): "The log" said the line names the folder; it now names the kind,
   the number kept and the names, as the plan's decision 8 says.
4. Line numbers in `leafpeek/host/diagnostics.py` brought up to date (74-85 and 78-85), and a pointer added under
   "Tests never touch the owner's data folder" to the plan's stronger guard (finding B1), so the two documents do not
   disagree.

## Changes during implement

- "The guard test", item 1: the search also leaves out `.pytest_cache`, where pytest keeps test identifiers that join
  a capture's name to its frame number (implement round 1; the plan's "Changes during implement").
