# Spec: keep at most a set number of manual screenshots and debug pictures, deleting the oldest

Part of the epic "Overlay clean-up" (the parent folder). It needs the configuration part
(`2026-12-08-configuration-for-the-core-and-each-plugin-…`), which makes the core's settings file and gives the host
checked values; that part's table of core settings says this part brings `screenshots_kept` (integer, 1000, from 1 to
100000, local) and `debug_pictures_kept` (left for this part to settle). The request asks for the first; the
orchestrator's comment of 2026-12-08 adds the second (the debug folder, 217 MB, is never cleaned; the owner does not
mind other players' names in those pictures, so this is about disk use only).

Words used here:

- **Data folder**: as in the configuration part: `leafpeek.frames.data.data_folder()` (today `LEAFPEEK_DATA` or
  `~/LeafPeekData`, `leafpeek/frames/data.py:13-15`; after that part, its `data_folder` setting).
- **Capture**: what one click of the overlay's Capture button saves. On disk it is a recording of one picture: a folder
  in `<data folder>/recordings` named `capture-YYYYMMDD-HHMMSS`, with `-2`, `-3` … for more in the same second
  (`leafpeek/frames/clips.py:84-90`), holding `recording.jsonl` and `frames/000001.png`. Its header's notes are
  `saved with the overlay's Capture button` (`leafpeek/frames/clips.py:90`).
- **Debug picture**: what `leafpeek run` saves when reading fails: `<data folder>/debug/<time>-<what failed>.png` and,
  beside it, the same name ending in `.json` (`leafpeek/frames/debug.py:17-39`, called from
  `leafpeek/host/diagnostics.py:73-82`).
- **Sorted**: given a category, by `leafpeek recording describe` (written to the recording's `about.json`,
  `leafpeek/frames/cutting.py:66-72`) or by `leafpeek recording cut` (written in the part's header,
  `leafpeek/frames/cutting.py:45`). `docs/recordings.md` asks for captures to be sorted "like any recording".

## Capability changes

- **Changed** `tools/overlay`: the Capture button keeps at most `screenshots_kept` captures that have not been sorted
  (1000 unless changed), deleting the oldest; and `leafpeek run` keeps at most `debug_pictures_kept` debug pictures
  (100 unless changed), deleting the oldest. Its description gains these two sentences.
- No other capability changes. No taxonomy changes: "setting" comes from the configuration part, and "capture" and
  "debug picture" are already described in the overlay capability and in `docs/recordings.md`.

## Problem

What is on disk today (folder and file names listed, no picture opened):

- `~/LeafPeekData/recordings` holds 78 recordings, 10 GB in all; 44 of them are captures (2026-12-07 and -08), about
  5.5 MB each. Nothing ever deletes a capture: `Clips.capture` only writes (`leafpeek/frames/clips.py:77-118`), and
  nothing else in `leafpeek/` removes a recording except on a failed write (`clips.py:95`, `107`).
- `~/LeafPeekData/debug` holds 75 debug pictures (150 files, 217 MB; 46 pictures over 2 MB, the whole game, and 29 under,
  the message area alone), about 15 a day since 2026-12-03. Nothing deletes them; `docs/recordings.md` only says "once
  the cause is known, offer them for deletion".
- **None of the 44 captures is sorted** (no `about.json`, no category in any header), yet the repository reads 40 of
  them by name: the tests `tests/test_minimap.py` (lines 192-224), `tests/test_player_shop.py`, `tests/test_cooldown.py`,
  `tests/test_names_font.py`, and the comments that say where a constant was measured (`leafpeek/builtin/player_shop.py:2`,
  `7`, `90`; `leafpeek/builtin/slots.py:34`). Two more (`capture-20261208-110214`, `-110218`) are named in work items
  under `docs/work`. The tests skip when the capture is missing (`tests/test_minimap.py:231-233`,
  `tests/test_player_shop.py:18-20`), so deleting one would silently turn a test off. `docs/recordings.md` (step 5) says
  a recording the repository reads must stay whole and keep its name.

Searched repository-wide (`grep -rn` for `debug` folder paths and `capture-` names in `leafpeek`, `tests`, `tools`,
`docs`): no other code writes to `debug/` (only `leafpeek/frames/debug.py:20` and `:32`), and only `Clips.capture` makes
captures. Automatic recordings (`auto-…`, `clips.py:68`) also grow without a limit, but the request leaves recordings to
`docs/recordings.md`; see Non-goals.

## Goals

1. At most `screenshots_kept` unsorted captures stay in the recordings folder; past that, the oldest are deleted.
2. At most `debug_pictures_kept` debug pictures stay in the debug folder; past that, the oldest are deleted.
3. Nothing else is ever deleted: no other recording, no sorted capture, nothing renamed or moved by the owner.
4. Before this ships, every capture the repository reads is sorted, so the limit can never reach it.
5. Every deletion is written to the core's log, by name.
6. A file that cannot be deleted never stops LeafPeek.

## Non-goals

- **Automatic recordings** (`auto-level-up-…`, `auto-session-…` and the others) and every other recording: they follow
  `docs/recordings.md`, as the request says. Their own limit, if wanted, is a separate item.
- **A limit by size** (megabytes) rather than by number. The request and the comment both ask for a number.
- **Moving deleted files to the system's Trash.** It would make a deletion reversible, but needs a new dependency for
  Windows and leaves the space used until the Trash is emptied, which is what the owner wants freed. Every deletion is
  logged instead.
- **The settings themselves**: their file, checking, and noticing changes are the configuration part's. This part
  declares the two settings (with descriptions, defaults and limits) and uses their values.
- **Showing the limit or a deletion on the overlay.** The overlay keeps saying `saved <name>` after a capture
  (`clips.py:104`). The settings window part draws the settings.
- **On a server**: the host process saves no captures or debug pictures (it runs no `Watcher`; compare
  `leafpeek/tools/run.py:30` with `leafpeek/host/process.py:178`), and both settings are `local`, as the configuration
  part lists.

## Design

### What counts as one screenshot

A capture is counted, and may be deleted, only when all of these hold:

1. It is a folder directly inside `<data folder>/recordings` (not deeper, and not a folder whose name starts with `.`,
   which `cut` uses for a part still being made, `cutting.py:46`).
2. Its whole name matches `capture-YYYYMMDD-HHMMSS` or `capture-YYYYMMDD-HHMMSS-N` (N a whole number from 2), with a
   real date and time. A capture the owner renamed no longer matches, and is kept.
3. Its `recording.jsonl` can be read, and its header's notes are exactly `saved with the overlay's Capture button`.
   This keeps out anything else that happens to have such a name (for example a part cut under that name).
4. It is **not sorted**: neither its header nor its `about.json` has a non-empty `category` (read the way
   `leafpeek recording list` reads it: `recording.read_entries` merges `about.json` into the header,
   `leafpeek/frames/recording.py:152`).

Anything that fails a test is neither counted nor deleted. So **sorting a capture is how the owner keeps it**, and a
sorted capture does not take the place of a new one. One capture is one folder; deleting it deletes the folder and
everything in it.

Deleting a capture never damages a part cut from it: `cut` gives the part its own hard links to the same picture files
(`leafpeek/frames/cutting.py:22-28`), and `docs/recordings.md` (step 2) already relies on this.

### What counts as one debug picture

One debug picture is the files directly inside `<data folder>/debug` whose names, without `.png` or `.json`, are the
same and match `YYYYMMDD-HHMMSS-ffffff-<what>` (made since microseconds were added, `debug.py:20`) or
`YYYYMMDD-HHMMSS-<what>` (older ones on disk, such as `20261203-210514-item`), with a real date and time. Both files
are one picture: they are counted once and deleted together. A `.png` without its `.json`, or the reverse (a write that
failed half-way, `debug.py:22-26`), counts as one picture too. Files with other names or endings, and anything in a
folder inside `debug`, are neither counted nor deleted: **moving a picture into a folder inside `debug`, or renaming
it, is how the owner keeps it.**

### How "oldest" is decided

By the time written in the name, never by file times. A capture's name is its time to the second, then its number
(no number counts as 1); a debug picture's is its date, time and microseconds (none counts as 0), then the rest of its
name. File times are not used because they change when files are copied or restored, and a capture's folder changes
when `describe` writes `about.json` into it. Names are the computer's local time (`datetime.now()`, `clips.py:84`,
`debug.py:19`); see Risks for the clock going back.

### The settings

Both are core settings in `settings/core.yaml`, declared by this part in the configuration part's way, both `local`.

| Setting | Type, default, limits | Description (the file's comment) |
|---|---|---|
| `screenshots_kept` | integer, **1000**, from 1 to 100000 | How many captures from the Capture button to keep. When there are more, the oldest are deleted. A capture given a category (`leafpeek recording describe`) or renamed is kept and not counted. |
| `debug_pictures_kept` | integer, **100**, from 1 to 10000 | How many debug pictures (in the data folder's `debug` folder) to keep. When there are more, the oldest are deleted. A picture moved into a folder inside `debug`, or renamed, is kept and not counted. |

- `screenshots_kept`: the owner's number and the configuration part's limits, unchanged.
- `debug_pictures_kept` = 100: about a week at today's rate of 15 a day, and at most about 300 MB at today's mix of
  sizes (600 MB if every one were of the whole game, about 6 MB each). Higher than the 75 on disk, so the first start
  deletes none of them (below). The lower limit 1 rather than 0: turning pictures off is `debug_pictures` (the
  configuration part), not a limit of 0. The upper limit is a guard against a typing slip, not a need.
- A value outside the limits is handled by the configuration part (the default is used and the problem reported).

### When deleting happens

Each limit is applied (the oldest deleted until no more than the number kept are left):

- **when `leafpeek run` starts**, for both folders, before the overlay is shown (`leafpeek/tools/run.py:26-31`);
- **after each capture is written** in full, on the capture's own thread (after `told = f"saved {name}"`,
  `clips.py:104`), for captures; a capture that failed to write deletes nothing;
- **after each debug picture is written** in full, on its own thread (`diagnostics.py:76-80`), for debug pictures.

Changing either setting while LeafPeek runs deletes nothing at that moment: the new value is used at the next capture,
debug picture or start. This is what "applies at once" means for these two (configuration part, "What changes when"),
and it means a slip in the file, such as `1` for `1000`, is not acted on until something is saved; the log line
(Goal 5) then names what went.

Within one process, applying a limit to one folder is done by one thread at a time (a lock), so two captures in the
same second do not both delete. The capture just written is the newest and the limit is at least 1, so it is never
the one deleted. A capture whose name is taken but whose picture is still being written by another click
(`clips.py:84-90`, written at `103`) is newer than the one that finished, so it is not deleted either; and a folder that
disappears while it is being deleted (the owner, or another process) is skipped.

Only the data folder in use is touched. If the owner moves the data folder (`data_folder` setting), the old one is
left alone.

### Failure

A capture or picture that cannot be deleted (permissions, a file open on Windows) is skipped, the reason logged once
per application, and the next one tried; LeafPeek goes on. A capture whose `recording.jsonl` cannot be read is not
counted (rule 3), so a damaged capture is never deleted and never blocks the limit.

### The log

Each application that deletes something writes one line to the core's log (the logs part's file; until then, the
`leafpeek` logger) naming the folder, the number kept and each name deleted, for example
`kept 1000 captures; deleted the oldest: capture-20261207-093421`. An application that deletes nothing writes nothing.

### What happens to what is already there

The limit counts what is already on disk exactly as it counts what is saved later: there is no "only files made after
this change" rule. Reasons:

- The owner's complaint is the 217 MB already in `debug`; a rule that spared existing files would not free it.
- Debug pictures are meant to be temporary (`docs/recordings.md`: "offer them for deletion"); the owner said they hold
  nothing private to protect, and nothing in the repository reads one (searched: only `tests/test_clips.py:152` names
  the folder, for a picture the test makes).
- The one thing on disk that must not be lost is the captures the repository reads, and those are protected by
  sorting them first (below), not by a date rule that would also spare every unsorted capture.

At the defaults, **the first start deletes nothing on the owner's computer today**: 44 captures ≤ 1000, 75 debug
pictures ≤ 100. The first deletions come only after about two more days of debug pictures, or 956 more captures, or a
lower value the owner sets. Deleting cannot be undone; this choice of defaults is why the first start is safe, and the
log says what any later start deletes.

### Sorting the captures the repository reads (done during implement, on the owner's computer)

Before the change is used, implement gives a category, with `leafpeek recording describe NAME --category …`, to each
capture on the owner's computer whose name appears anywhere in the repository (`grep -rhoE
"capture-[0-9]{8}-[0-9]{6}(-[0-9]+)?"` over the whole repository, `docs/work` included: 42 on disk today). The category
is the one in `docs/recordings.md`'s table that fits what the reading test or comment uses it for (for example `shop`
for the player-shop captures, `map-change` for the minimap's). Notes are left as they are. `describe` writes only
`about.json` and never changes the recording (`cutting.py:66-72`), so the tests read them as before. Implement says
which it sorted, with which category. The two captures the repository does not name (`capture-20261207-093421`,
`capture-20261208-122127`) stay unsorted and are counted like any new one.

A private test (skipped without the owner's recordings, like `tests/test_minimap.py:231-233`) keeps this true: every
capture named in `leafpeek/`, `tests/` or `tools/` that exists in the data folder is sorted. A new test that reads an
unsorted capture then fails on the owner's computer instead of silently skipping later.

### Documents

- `docs/recordings.md`: in the Capture paragraph, that LeafPeek keeps at most `screenshots_kept` unsorted captures and
  deletes the oldest, so sort the ones to keep, and do so before any test or code reads one; in "Debug pictures", that
  at most `debug_pictures_kept` are kept, and that moving one into a folder inside `debug` keeps it.
- `README.md:113` (the debug pictures sentence): that only the newest 100 are kept unless the setting says otherwise.
- `docs/design.md`: beside the debug paragraph (line 985, "in `~/LeafPeekData/debug`") and in 14.2 (line 1411, where
  recordings live), one sentence each on the two limits and what is never deleted.
- The configuration part's spec table marks `debug_pictures_kept` "(a proposal)" with limits left to this part; this
  spec settles it (100, from 1 to 10000). The plan updates that row, or the configuration part's implement takes this
  row as written.

## Acceptance criteria

Each test uses a temporary data folder (`tests/conftest.py:22-25`, the `data_folder` fixture) and makes its own small
captures and debug pictures; none opens the owner's folder except the private test in 11.

1. **Captures, limit applied after a capture.** With `screenshots_kept` 3 and five unsorted captures already made with
   the Capture note (names `capture-20261201-000001` … `-000005`), one more `Clips.capture()` that is written in full
   leaves exactly the newest three by name, including the new one; the two oldest folders are gone.
2. **Same second.** With the limit 2 and captures `capture-20261201-000001`, `capture-20261201-000001-2`,
   `capture-20261201-000001-3`, applying the limit deletes only `capture-20261201-000001`; `-2` and `-3` stay. A
   name with `-10` is newer than one with `-9`.
3. **Never deleted.** With the limit 1, after applying it these all still exist, unchanged: a capture with
   `about.json` holding a category; a part made with `cutting.cut` whose name is `capture-…`; a folder
   `capture-20261201-000009-old` (renamed); a folder `my-capture`; `auto-level-up-20261201-000000`; `.capture-x.unfinished`;
   a `capture-…` folder whose `recording.jsonl` is missing or unreadable; a `capture-…` recording whose notes are not the
   Capture note; and a capture folder inside a subfolder of `recordings`. Sorted ones are not counted: with the limit
   2, two unsorted captures and three sorted ones, nothing is deleted.
4. **A cut part survives its capture.** A part cut from a capture still plays (`recording.read_entries` and its
   `frames/000001.png` reads with `cv2.imread`) after the capture is deleted by the limit.
5. **Debug pictures.** With `debug_pictures_kept` 2 and three pictures (each a `.png` and `.json`, one with the older
   name without microseconds, older than the rest), saving one more with `debug.save` and its thread leaves the newest
   two pictures, both files of each; the deleted ones leave neither file. A lone `.png` without `.json` counts as one
   picture and is deleted alone. `debug/keep/x.png`, `debug/notes.txt` and `debug/renamed.png` are never deleted.
6. **At start.** `leafpeek run`'s start (tested through the function it calls, without the game) applies both limits
   to what is already in the folders, before the first picture is taken.
7. **Changing the setting deletes nothing by itself.** Lowering either value while running deletes nothing until the
   next capture, debug picture or start, which then applies the new value.
8. **A file that cannot be deleted.** When deleting one capture raises `OSError` (made to fail in the test), the next
   oldest is still deleted, one log line names the failure, and `Clips.capture`'s message stays `saved <name>`.
9. **Log.** An application that deletes captures `a` and `b` writes one log line naming both; one that deletes
   nothing writes no line.
10. **Settings.** `settings/core.yaml` made at start holds `screenshots_kept: 1000` and `debug_pictures_kept: 100`, each
    under a comment with its description and default; `0` and `100001` for `screenshots_kept`, and `0` and `10001` for
    `debug_pictures_kept`, are refused as the configuration part refuses a value outside its limits.
11. **Captures the repository reads are sorted** (private test, skipped without the owner's recordings): every capture
    name found in `leafpeek/`, `tests/` and `tools/` that exists in the data folder has a category.
12. **The owner's folders after implement**: `leafpeek recording list` shows each of the 42 named captures with a
    category; applying both limits at their defaults to the owner's folders (the function `leafpeek run` calls at start, called
    directly, without the game) deletes no capture (`ls ~/LeafPeekData/recordings | grep -c "^capture-"` is the same before
    and after) and no debug picture while there are 100 or fewer. If the owner has saved more than 100 debug pictures by
    then, it deletes exactly the oldest beyond 100, each named in the log, and nothing else; implement reports which.
13. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` passes.

## Risks

- **Deleting cannot be undone.** A slip in the settings file (`1` for `1000`) deletes all but one unsorted capture at
  the next capture. Mitigations: the setting's comment says the oldest are deleted and how to keep one; nothing is
  deleted when the value changes, only at the next save or start; every name deleted is logged. Not mitigated: the
  files themselves (no Trash, see Non-goals).
- **A test that reads an unsorted capture**: the limit could delete it, and the test would start skipping without
  anyone noticing. Mitigated by sorting them now and the private test in criterion 11; it only runs where the owner's
  recordings are.
- **The clock going back** (a time-zone or daylight-saving change, or a wrong clock): names are local time, so a
  capture made in the repeated hour may be thought older than it is and deleted a little early. Acceptable for a limit
  of 1000; noted rather than fixed.
- **1000 captures is about 5.5 GB** at today's 5.5 MB each. That is the owner's number; the setting's comment does not
  state a size, since it depends on the screen.
- **Other programs writing into `recordings` or `debug`** (for example the owner copying captures back from a backup
  with new file times): ordering by name keeps this right; a copy under a new name is kept, by rule 2.
- **This depends on the configuration part** for reading the values. Until it lands, the two numbers cannot be
  changed; the plan orders this part after it (the item is already blocked by it).
