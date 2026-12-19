# Spec: read the map name from a faded minimap

**Decision (2026-12-19, by the orchestrator): no code change; four sentences that speak of a faded minimap are corrected.** Reading the dimmed title is not
built: it would bring the name 0.25 to 0.35 seconds earlier in 6 of 10 map changes, and nothing is missed today. The recordings the request
names do not show a faded minimap. They were blurred by the way LeafPeek took pictures then, which was put right on 2026-12-03. The game does dim the
minimap, but only together with the whole screen at a map change, and the map's name was read about a second after the dimming began in every recorded case.

## Capability changes

None in what LeafPeek does. `reading/more-panels` is declared as changed only because the words "a faded minimap is not found" leave its "Gaps".

## Problem

The request says that the game fades the minimap, that its "WORLD" button is then not found, and that the map is reported as `not_open`.

The last two parts are true. `MinimapPanel.locate` (leafpeek/builtin/minimap.py:81) looks for the button's exact pixels and answers `not_open` without them.
The first part is not true of the recordings it names.

### How it was measured (2026-12-19)

- All 86 recordings in the Mac's data folder, 7,028 pictures, about 4 a second. The minimap is found in 6,057 and not in 971.
- In each of the 971, the place most like the button was found by its shape, and each of its colours was compared with the game's own.
- Of the 383 other pictures in the data folder, such as debug pictures and pictures from a browser, those large enough to show a minimap were searched
  too. None shows an evenly dimmed one.

### Why the minimap was not found

| Pictures | Cause |
|---|---|
| 458 | Another window size, a stretched or cut-off picture, or no minimap on the screen (login, game closed) |
| 429 | Blurred, at full strength |
| 46 | Black or nearly black: between two maps, or the game starting or closing |
| 20 | Sharp, but every colour a little off (`m0-smoke-2026-12-01`) |
| 18 | Dimmed: 9 sharp, and 9 in blurred recordings |

The last row is the only fading there is: 18 of 7,028 pictures, or 0.3%.

### The blurred recordings

`m0-kill-2026-12-02`, `own-shop-open` and most of each `map-change` recording are blurred, not faded:

- A fade gives each of the button's colours one new colour. Here one colour becomes many, because each pixel is mixed with the pixels beside it.
- It lasts for the whole recording, up to 34 seconds. The last recording like this began at 10:32 on 2026-12-03. Later ones are blurred only where the
  picture is stretched or the window was changing.
- `own-shop-open` was recorded at 10:32. `m0-p2-1366-sharp-2026-12-03`, of the same window in the same place, began at 10:36 and was "captured at full pixel
  size". Its minimap is found in every picture.
- Design section 5.1 and leafpeek/platform/mac/capture.py:4 describe the cause: pictures taken at point size mix neighbouring pixels. LeafPeek
  no longer takes them so.

### What the game really does

**What starts it.** A change of map. The whole screen goes dark, stays black, and comes back. The minimap never dims alone: in each of the 9 sharp dimmed
pictures the status bar is dimmed as much as the button, to within 0.005. (The game closing dims the screen too, in 2 blurred pictures.)

**How the colours change.** Each colour is multiplied by one number for the whole screen, so it is a mix with black, not with the ground behind the minimap.
The number can be worked out from the button: every pixel then fits to within 1 of 255. The strengths seen were 0.04 and 0.31 to 0.87.

**How long it lasts.** 10 map changes were recorded, 6 sharp and 4 blurred. Each has one or two dimmed pictures before the black, or none, and at most one after it.

| Time without a fully drawn minimap, from the first dimmed or black picture | Map changes |
|---|---|
| 0.75 to 0.77 seconds | 5 |
| 0.98 to 1.04 seconds | 5 |

### What a program loses today

- **Map changes missed:** none. The 6 sharp ones were played through LeafPeek's engine. Each told the new map in the first fully drawn picture.
- **The name coming later:** in 6 of the 10 changes one dimmed picture already shows the new map, so the name could come 0.25 to 0.35 seconds earlier. In the
  other 4 nothing could be gained.
- **In between:** the old map is kept and marked as not visible. The overlay holds the minimap's edge for 3 seconds (`HOLD`,
  leafpeek/host/overlay_layout.py:29), so nothing on the screen moves.
- **Who uses the name:** of the plugins that come with LeafPeek, the Market Analyzer, while a player's shop is open, and the Debugger, which shows it. No shop
  is open during a change of map.

## Goals

1. Decide, from numbers, whether a faded minimap should be read, reported, or left.
2. LeafPeek's documents and tests no longer say that the game fades the minimap in the named recordings.

## Non-goals

- Reading blurred pictures. LeafPeek no longer makes them.
- Reading the minimap from a browser's pictures, or in a stretched picture. Both have other causes.
- Telling plugins that a change of map is under way. Nobody has asked for it.

## Design

### The three ways compared

| | Read the dimmed title | Only report it as faded | Leave it |
|---|---|---|---|
| Pictures it changes | at most 18 of 7,028 | at most 18 of 7,028 | none |
| The name comes earlier | 0.25 to 0.35 seconds, in 6 of 10 changes | no | no |
| Map changes no longer missed | none, as none is missed | none | none |
| Time added to a pass without a minimap | 0.3 to 2 ms | the same | none |
| Wrong names | none in the trial | none | none |

The time is that of searching for the button by its shape, after the exact search has found nothing. A whole pass without a minimap usually takes 3.4 ms
(measured for the item "Read the minimap title only when it changes").

| Where the shape is searched for | Time |
|---|---|
| The top 24 rows, 720 columns wide, where the button stood in all 9 sharp dimmed pictures | 0.3 ms |
| The top 200 rows, 720 columns wide | 2 ms |
| The whole picture, 1366 x 768 | 9 ms |
| The whole picture, 1920 x 1200 | 19 ms |

Each is the middle of 60 repeats, measured twice, with no test run going on.

### The trial of reading it

A trial outside the repository found the button by its shape, worked out the strength, divided the colours by it, and read the title as today.

- **The 9 sharp dimmed pictures:** 6 right, 2 unreadable, and 1 too dark for the trial. No wrong name. All 3 that show the new map were read.
- **45 recorded titles, dimmed by calculation** to 12 strengths, rounded in two ways (1,080 readings): 688 right, 392 unreadable, none wrong.
- The 392 come from rounding: after the division, pixels that must be exactly equal no longer are. Reading them would mean loosening the checks that keep
  a covered title from giving a wrong name.

### Decided: leave it, and correct the sentences

No code changes, so a fully drawn minimap reads exactly as today and a pass takes no longer. The corrections:

1. **docs/design.md:828**, "A faded minimap is not found (`not_open`)": while the screen is dark between two maps, for about a second, the minimap is not
   found (`not_open`) and the last map is kept.
2. **`reading/more-panels`, Gaps**, "a faded minimap is not found": removed.
3. **tests/test_minimap.py:287**, the comment "a faded minimap: nothing is read, and nothing wrong": a blurred recording.
4. **tests/test_minimap.py:342**, which leaves out `own-shop-open` and `m0-kill-2026-12-02`: the comment says that they are blurred.

The records of finished work items keep their words.

### If the earlier name is wanted after all

Read the dimmed title as in the trial, only in leafpeek/builtin/minimap.py, only when the exact search finds nothing, and only when every pixel of
the button fits one strength.

### When to open it again

When a sharp picture shows the minimap dimmed while the rest of the screen is not, or when a program needs a change of map sooner than a second after it begins.

## Acceptance criteria

1. The commit changes only docs/design.md, the capability's record, comments in tests/test_minimap.py, and this item's folder.
   Merges of origin/main are not counted.
2. `grep -rniE "faded? minimap" docs/design.md docs/capabilities leafpeek tests` finds nothing.
3. tests/test_minimap.py passes as before, with the same number of tests.

## Risks

- **Few map changes.** Only 10 were recorded, all on the Mac, at about 4 pictures a second. The length of a dimming is known to about a quarter of a second.
- **Windows.** No map change recorded there was available, so it is assumed that the game dims the screen in the same way.
- **A slow computer** may stay black for longer between maps. Reading dimmed pictures would not help with that.
