# Spec: read the minimap's height, so cards start below its map picture

**Worth building: yes.** In the recordings kept, 30 of the 31 maps seen with the full minimap reach below the line where the cards
start. A card in the first column covers 8 to 84 interface pixels of the minimap there.

"Interface pixels" are pixels of the game's interface at its normal size. At double size each is 2 x 2 pixels of the picture.
Rows are counted from the top of the game's drawing.

## Capability changes

- `apps/overlay` (changed): the cards also keep clear of the minimap's map picture. Its "Gaps" says today that they do not.
- `reading/more-panels` (changed): a developer can also get where the minimap ends below (`minimap_bottom`).
- Taxonomy, `overlay/keep-out-area` (changed): the minimap's map picture moves the cards too, though it is not read.

## Problem

- The first column starts at `COLUMN_TOP`, 142 (`leafpeek/host/overlay_layout.py:35`). The comment beside it says "assumed".
- The minimap reader's area is 66 rows high (`leafpeek/builtin/minimap.py:35`), so the area kept clear ends there.
- `_start` (`overlay_layout.py:1587`) already moves a column below anything kept clear that crosses its top. It is never told
  about the map picture.

### What was measured

On 2026-12-22, read only: up to 60 pictures, evenly spaced, from each recording in the data folder, and as many from each folder
of browser pictures. 2,034 pictures in all.

| Minimap | Pictures | Lower edge, in rows |
|---|---|---|
| Full (picture and name) | 1,081 | 142 to 226 |
| Compact (picture, no name) | 51 | 106, 110 or 154 |
| Minimized (one bar) | 197 | 20 |

- 1,129 of the 1,132 pictures with an open minimap (full or compact) end below 142. The other three are two compact ones in the
  Free Market, and Henesys Town Hall, which ends exactly at 142.
- The tallest that was read exactly is Perion Dungeon Entrance, 226. Ant Tunnel III, in an early blurred recording, ends at about
  229 by eye.
- The compact minimap of a map is 44 rows shorter than its full one.
- The game has a few hundred maps, so a taller minimap than any of these is likely.

### What the recordings show, and what they do not

- **Mac, own capture**: all three states, at normal and double size, and in full screen with black bars, where the minimap starts
  78 rows lower.
- **Chrome on a Mac**, double size: full and minimized. **Chrome on Windows**, double size: compact only.
- **A browser at normal size**: 14 pictures. The minimap's button is not found there today, so nothing is known of its edges.
- **Windows, own capture**: no recording on this Mac.
- **The pointer on the minimap**: seen in one recording, over the lower line and not over the right border.
- **Not shown at all**: a window over the minimap's right border, the minimap being dragged, and the minimap away from the left
  edge. In every picture its left border is at the left edge of the game.

## Goals

1. A card placed by LeafPeek does not cover an open minimap whose lower edge is known.
2. A lower edge is given only when it is certain.
3. The cards do not jump at each change of map.

## Non-goals

- Moving the cards up when the minimap is small. They never start above 142, as today.
- Finding the minimap in a browser's pictures at normal size.
- Reading the map picture: the player's place, other players, portals.
- Moving or dimming cards the player dragged.
- The dock's place, which already follows `minimap_right`.
- Any change under `leafpeek/platform/` or to the dependencies.

## Design

### 1. How the lower edge is found

The reader already finds the WORLD button and the minimap's state. The frame around the minimap is drawn by the game in fixed
colours that let nothing through.

- **Full or compact.** From 5 rows below the button's top, go down the two columns of the right border: 38 columns right of the
  button's left (`#557799`) and 39 (white). They must be unbroken until the lower right corner begins.
- There, 8 rows by 12 columns must be the game's corner. There are two such corners, one for the full minimap and one for the
  compact one, which has four grey pixels at the curve and a grey line under the frame. The pixels outside the rounded corner are
  not compared.
- The minimap ends with the last of those 8 rows.
- **Minimized.** The bar always ends 15 rows below the button's top.

**State not known** (added after review round 1). The pointer on the "–" or "+" button hides the state, just when the player opens or
closes the minimap. The frame then says which it is, with nothing less compared:

- the whole border and one whole corner, of either drawing, for an open minimap;
- the bar's whole right border and lower right corner, 10 rows in the corner's columns, for the bar. It was exactly the same in all 197 bars
  of the own capture and all 16 from a browser.

If the hand also covers the WORLD button, no minimap is found, as before.

**How sure.** In the own capture every compared pixel must be exact. All 1,132 open minimaps were found, and each map gave a single
value for each state. In a browser's pictures at double size each compared pixel may be off by up to 16 in each channel; in 41 of
them the farthest was off by 14. All 145 open minimaps there were found, and the maps also recorded on the Mac gave the same values.

**Not sure.** If the border is broken or the corner does not fit, no edge is given. It never guesses from a part. A window or the
pointer over the right border or the corner therefore gives no edge. The pointer over the rest of the lower line does no harm.

### 2. The new value

- `MinimapReader` produces a third value, `minimap_bottom`: the first row below the minimap, in interface pixels from the top of
  the reader's area. It is not announced as an event, like `minimap_edge`.
- The border lies outside the reader's area. The reader looks down it in the whole picture through `extend._frame()`, as the
  description reader does. The area stays 66 rows high, because every display keeps clear of the areas it is given.
- When the button is not found, the reason is `not_open`.
- When the button is found but the edge is not sure, the value is None **with no reason** (`Reading()`). The area takes its reason
  from the first value that has none (`leafpeek/engine/analysis.py`, end of `_analyse`). With a reason, the Debugger would draw the
  minimap red although its map was read.

### 3. What the view and plugins see

- The host's view gets one new key, `minimap_bottom`, in pixels of the picture, or `null`. It is worked out like `minimap_right`
  (`leafpeek/host/host.py:308`): the area's y plus the value times the area's scale.
- The engine keeps the last accepted value, so while the minimap is found but its edge is not, the last edge stands.
- A display that does not know the key ignores it. A display that gets no key from an older host starts the cards at 142.
- Plugins get `minimap_bottom` among the state's values, as they get `minimap_edge`. Nothing else changes for them.

### 4. Where the column starts

The layout gets one more thing to keep clear: the rectangle from the minimap area's left and top to the held right and lower edges.
`_start` then does the rest, with no new rule.

- The first column starts 12 interface pixels below the minimap: the 4 around everything kept clear, and the gap of 8. It never
  starts above 142. So only a minimap that ends below 130 moves anything.
- A second column is moved only when it crosses the minimap's width.
- The rectangle does **not** dim a card the player dragged onto it. The map picture is not read, so nothing is lost for LeafPeek,
  and the player chose the place.
- With only one of the two edges known, there is no rectangle, as today.

### 5. When it moves

- **Down: at once**, on the first picture with a lower edge. Otherwise the minimap is covered.
- **Up: only after 60 seconds** in which no minimap reached the held edge. Walking through towns and fields then moves the cards
  down to the tallest minimap met, and not up and down at each portal.
- **After 3 seconds** the rectangle is dropped when the minimap is minimized, ends above 130, or is not found. Three seconds is the
  time already used for everything kept clear (`HOLD`). A change of map blackens the screen for about a second, so it drops nothing.
- The width is held in the same way.
- A change of the picture's size or of the interface's scale drops the rectangle at once. A height held from double size would be
  twice too large at normal size.

### 6. A tall minimap and little room

No new rule is needed. The existing ones apply in order: fewer lines (at least 4), the next column, folded to the title.

A trial with the real `Layout`, plain cards 220 wide and lines 18 high gave the lines shown in the first column:

| Window, text size | Today | Edge at 150 | 203 | 226 | 300 |
|---|---|---|---|---|---|
| 1366 x 768, 100% | 14 | 14 | 14 | 14 | 10 |
| 1366 x 768, 150% | 12 | 11 | 9 | 8 | 6 |
| 1280 x 720 (and 2560 x 1440 at double size), 100% | 14 | 14 | 13 | 11 | 7 |
| 1280 x 720 (and 2560 x 1440 at double size), 150% | 10 | 9 | 7 | 7 | 4 |

No card was folded or dimmed. "N more" still opens the rest.

At text size 250% there can be too little room (found in review round 1). A dimmed title bar can then lie over the status bar where it
did not before: in 84 of 900 made-up cases with two or three cards, at 1280 x 720 and an edge of 226. With five cards the new layout did
better than the old one.

### 7. A minimap moved from the corner

Whether the game allows this is not known. The rule is safe if it does: the edges come from the button, wherever it is.

- Moved right, the rectangle still begins at the left of the reader's area, so the first column may start lower than it needs to.
- Moved down, it begins at the area's top. A card then stops above it or starts below it, as with any window.
- Moved up or down by more than 2 interface pixels, the held edges are dropped at once, since they are places in the old picture (added
  after review round 1). Only the area's top counts. Its left differs from map to map where a minimap is wider than 560, and a change
  of map is not a move.

### 8. Cost

Measured on this Mac, middle value of 200 runs: 23 microseconds a picture, at both sizes and in a browser's picture. Reading
everything takes 4.0 ms at 1366 x 768, 6.1 ms at 2560 x 1440 and 16.3 ms from a browser. That is at most 0.6% more.

### What was considered instead

- **A lower fixed line, such as 240.** No reading is needed, but every player loses 98 rows always, also with the minimap minimized,
  and a taller map is still covered.
- **A table of heights by map.** It needs a picture of every map, and says nothing when the title is not read.
- **A taller reader's area.** Every display would keep the whole area clear, older ones too.

### The home overlay

`home-overlay` waits for the owner. It changes `leafpeek/host/screen.py` in `_value`, `_set` and a new `report`; this item changes
only `_areas` there. It does not touch `host.py` or `overlay_layout.py`. It draws from the same view, so it gets the new key.

## Acceptance criteria

1. On pieces cut from recordings, `minimap_bottom` is: Perion Dungeon Entrance, full, 226 from the top of the game; Free Market <1>,
   full, 150; Free Market <1>, compact, 106; a minimized bar, 20.
2. On a piece from Chrome on a Mac (Kerning City, full, double size) it is 218. On one from Chrome on Windows (compact, double
   size) it is 110.
3. With one pixel of the right border, or one compared pixel of the corner, changed in an own capture, there is no value. With
   pixels of the lower line left of the corner changed, the value is unchanged.
4. With the map read and the edge not sure, the minimap area's reason is empty. With no button, `minimap_bottom` has the reason
   `not_open`.
5. The minimap's entry in the view's `areas` is unchanged: at most 560 x 66 interface pixels.
6. The view's `minimap_bottom` is the area's y plus the value times the scale, and `null` without the area or without a value.
7. A card in the first column starts at 142 with the edge at 130, 154 with it at 142, and 238 with it at 226 (normal size). At
   double size all of these are doubled.
8. A second column right of the minimap starts at 142 whatever the lower edge is. One that crosses the minimap starts below it.
9. The edge going from 150 to 226 moves the card on that picture. Going from 226 to 150, the card moves after 60 seconds and not
   before. An edge of 226 within those 60 seconds starts them again.
10. With the edge at 20, or missing, the card goes back to 142 after 3 seconds and not before. Missing for 1.1 seconds moves nothing.
11. A change of the picture's size or scale drops the held edge on that picture.
12. A card dragged onto the map picture is not dimmed. One dragged onto the minimap's first 66 rows is, as today.
13. With no `minimap_bottom` in the view, or one that is not a number, every existing layout test passes unchanged.
14. Nothing under `leafpeek/platform/` and no dependency changes.

## Risks

- **A wrong edge.** It would take another thing with the same border, unbroken from the button down, and the same corner in the same
  columns. The game's other windows have a rounded top, which breaks the border. No recording shows such a case.
- **An old edge.** The pointer resting on the right border while the map changes leaves the old edge until it moves away. If the
  new minimap is taller, a card covers a part of it for that time.
- **Windows, own capture.** The frame is the game's own artwork, not text of the system, so it should be the same. This is an
  assumption until the capture below exists. If it is wrong, no edge is given and the cards start at 142, as today.
- **A tall map and large text.** The first card shows fewer lines than today (the table above).

### What the owner may want to decide

1. The 60 seconds before cards move up again. Shorter gives the room back sooner; longer moves the cards less.
2. A card dragged onto the map picture stays fully drawn. It could be drawn faint instead.
3. Cards never start above 142, also with the minimap minimized.

### Captures that would settle the rest

`tasks/minimap-lower-edge-windows.yaml` and `tasks/minimap-moved.yaml` ask for them. Each takes about a minute. The work does not
wait for them.

## QA plan

To be posted on the item with `tcw work comment`, as the lead does that.

> QA plan
>
> **Needed:** the game on a Mac, any character, LeafPeek started with `leafpeek run --overlay`, and one plugin with a card in the
> first column (the Tracker).
>
> 1. **A tall minimap.** Stand in Kerning City with the minimap fully open. Expected: the first card starts just below the minimap
>    and covers none of it.
> 2. **Walking.** Go from Kerning City to a map with a lower minimap, such as the Free Market, and back. Expected: the card stays
>    where it is. After a minute in the Free Market it moves up once, and stays below the minimap.
> 3. **Minimizing.** Press the minimap's minus until only a bar is left. Expected: after about 3 seconds the card moves up to where
>    it always was, with a gap under the bar. Open the minimap again: the card moves down at once.
> 4. **The pointer.** Rest the pointer on the minimap's right border for 10 seconds. Expected: the card does not move.
> 5. **A dragged card.** Drag a card onto the map picture. Expected: it stays there and is not faint.
>
> **Not tested:** a browser at normal size (the cards start where they did before), and maps with a taller minimap than those
> recorded.
