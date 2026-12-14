# Spec: Descriptions: find a description whose dot the mouse pointer covers (the game moves the box up near the screen's bottom edge)

Written by the Mac session on 2026-12-13, revised the same day after two reviews (comment "Review rounds"). Sources:
- `leafpeek/builtin/descriptions.py` and `leafpeek/engine/learning.py` as they are at `b1fb837`;
- every frame of the owner's recordings and captures on the Mac (`~/LeafPeekData/recordings`, 77 recordings), searched
  by a scratch script outside the repository that printed only positions and counts, never a picture or any text;
- the capture `capture-20261208-122127` (an inventory with a description open), whose box frame was measured pixel by
  pixel.

The owner's Windows report, `report-item-20261213-184541`, stays on the Windows PC. The Windows session's reviewer ran the
design on it and on the other Windows equipment pictures there (Design 5).

**Scope against the request.** The request asks LeafPeek to find the box "and then read what it can". This item finds the
box and reports it as `covered`; it reads nothing from it. Design 3 says why, and a comment on the item records that this
part of the request is declined for now.

## Capability changes

- **Changed** `leafpeek.capabilities/reading/item-descriptions`. Its gaps gain one sentence: a description of an item that
  is not equipment, whose dot the mouse pointer covers, is reported as not open. Its description does not change: no
  description is read where none was read before. What changes for a program is the reason given when a description of
  equipment is shown but its dot is covered: `covered` instead of `not_open`.
- `leafpeek.capabilities/reading/learned-items` does not change in wording. Its behaviour becomes safer in one case
  (Design, "What changes for the learning step").

## Problem

### What the reader does today

`DescriptionPanel.locate` (`leafpeek/builtin/descriptions.py:211-216`) looks for the blue dot before an item's name with
`_dot()` (`:67-70`, a 5 × 5 diamond of exactly `DOT` (255, 204, 85)). When no dot is found anywhere in the picture it
returns `Reading.none("not_open")` (`:213-214`). Everything else is measured from the dot: the box's left edge and the
name's top are the dot's place minus `DOT_AT` (3, 2) (`:27`, `:215`), the name begins at column `NAME` = 9 (`:28`), and the
reader (`:222-236`) finds the dots again inside its area and reads one description per dot.

The only case where a covered dot is noticed today is a second description to the left: `_line_left` (`:199-204`) looks
for an equipment description's white line (a row of exactly `WIDTH` = 224 white pixels with no white just outside either
end) 238 columns (`BESIDE`) left of the dot that was found, and if there is one, `locate` says `covered`.

### The reported case

The game opens a description below and to the right of the pointer. Near the screen's bottom edge it moves the box up so
that it fits, and the box's top-left corner then lies under the pointer (the request). The hand covers the dot and the
name's first letter ("I" of "Iron Truncheon"), no dot is found, and `descriptions` is `not_open`: the same answer as
when nothing is shown.

### Why `not_open` is wrong, and not only unhelpful

- A program cannot tell "the description closed" from "a description is shown but cannot be read".
- The learning step treats `not_open` as "the pointer is on no item": `free` is true only when `descriptions` is missing or
  its reason is `not_open` (`leafpeek/engine/learning.py:50`, with the comment "with the mouse on an item, a part of it is
  covered"). While `free` is true it may record the picture in an inventory slot or a shop row as an item's picture
  (`:99`, `:120`). In the reported case the pointer *is* on an item, and that item's slot is the one the hand covers. Other
  checks (`_framed`, and a picture having to be seen `OFTEN` times) make a wrong picture unlikely, but the reason exists to
  rule that case out, and today it does not.

### What the box offers besides the dot

- **The frame is see-through.** Measured on `capture-20261208-122127` around the box's left, top, right and bottom
  edges: the outer line and the fill are the scene behind darkened by the same amount (over the inventory's light grey
  (213, 223, 225) both are (120, 76, 74); over (247, 246, 245), (130, 82, 80)), and the inner line is the scene itself,
  unchanged. No pixel of the frame has a colour of its own, so it cannot be found by exact colours, which is how every
  part of this reader works (its docstring, `:1-4`, and design section 6.5, "Item descriptions").
- **The name's remaining letters** are exact white or orange, but without the box's left edge nothing says where the name
  begins, so nothing proves that a letter before the first visible one is hidden (see Design 3).
- **The equipment white line, the jobs row and the stat marks** are opaque, exact colours, at fixed offsets from the box's
  left edge: the line is a row of exactly 224 `WHITE` pixels starting at the box's left edge (`_equipment`, `:179-182`);
  the jobs row is rows 16 to 10 above it, each job's columns (`JOBS`, `:32`) holding exactly one of `CAN` (0, 102, 255) and
  `CANNOT` (85, 102, 119) (`_jobs`, `:143-145`); the first stat's mark is `CAN` at row `line + STATS + 4` (`STATS` = 11),
  columns 4 to 6 (`:189`). Only equipment has them. The line lies 112 to 189 rows below the name's top (`LINE`, `:30`), so a
  pointer at the box's top-left corner does not reach it: the hand picture is 32 × 32 (`tests/fixtures/pointer-hand.png`).
  The reported item is equipment.

### Measured on the Mac recordings

The scan looked, at the interface's own size, for every row of exactly 224 white pixels with no white just outside it,
and checked the jobs row and the first stat's mark below the same left edge. Results:

- **365 places pass all three checks**, in 8 recordings (`auto-session-20261204-105026` 219, `gameplay-2026-12-03` 46,
  `gains-bright` 36, `gains-bright-2` 32, `sweatbottom-shop` 10, `m0-p2-dell-2-2026-12-03` 9, `sizes-lg-2026-12-03` 12,
  `m0-p2-dell-2026-12-03` 1). In 364 of them a dot sits exactly where the box's dot belongs: the three checks hold on
  every equipment description recorded on the Mac.
- **The dot's place**: in all 364, the dot is 3 columns right of the line's left end and 113 rows above the line (the
  name's top 115 rows above it).
- **The one without its dot** is `sizes-lg-2026-12-03` frame 414: the hand covers the hovered box's dot, and the worn
  item's box beside it shows its dot, so `_line_left` already says `covered` there today. Its name is wholly in view (Design
  3).
- **No recorded frame has a passing line and no dot at all.** So no Mac picture of the reported case exists yet (a
  collection task asks for one, Design 6), and the change alters the reading of no recorded frame (frame 414 is
  `covered` today and stays so).
- **Lines that fail the checks are common:** over 500 places of a lone 224-pixel white row (interface edges, scenery),
  none of them with the jobs row or the mark. The line alone would not do.

### The same kind of defect elsewhere (sweep)

Every built-in panel is found by one anchor: the inventory by its title (`inventory.py:58-62`), the NPC shop and the player
shop by a coin (`shop.py:81-85`, `player_shop.py:195-201`), the minimap by its world marker (`minimap.py:80-85`). Each says
`not_open` when its anchor is not found, so each would say `not_open` if the pointer covered its anchor. They differ from
this case in one way that matters: the game never moves those panels under the pointer; the player has to put the pointer
on the anchor. The status bar already tells a covered badge from a missing bar (`status_bar.py:77-85`). No other panel is
changed by this item (Non-goals).

## Goals

1. When an equipment description is shown and its dot cannot be seen, `descriptions` is `covered`, never `not_open`.
2. No description is ever read from a box found without its dot: no name, no equipment, no ID.
3. A description is read exactly as today whenever every equipment box in the picture shows its dot; on the owner's
   recordings no reading changes at all.
4. The same on Windows, where the anchor uses no letters at all.

## Non-goals

- Reading the name, or any part of the description, of a box whose dot is covered (Design 3 says why).
- A new value shape (a description without a name, or equipment without a name). No program could use it: items are
  named by their name, and the `Description` type requires one (`:58-64`).
- Finding a description of an item that is not equipment without its dot. It has none of the opaque parts above, and its
  frame has no colour of its own. It stays `not_open`, and the capability's gaps say so.
- Panels other than descriptions (the sweep above).
- Learning the bold letters on Windows (item `2026-12-12-learn-the-bold-description-letters-from-windows-pictures`). This
  item does not need them.
- Keeping the last description drawn while it is covered (item
  `2026-12-13-debugger-overlay-keep-drawing-what-was-read-before-when-the-mouse-covers-it-from-the-game-state`). That item
  can use the `covered` reason this one gives.

## Design

### 1. When the box is looked for

On every picture, after the dots are found and before `_line_left`'s check. The order is:
1. find every equipment box by its own parts (Design 2);
2. if any of them has no dot where its dot belongs (column `x + 3`, a dot whose name's top is 112 to 189 rows above the
   line, as `LINE` allows), return `Reading.none("covered")`;
3. otherwise, with no dot found, return `Reading.none("not_open")`, and with dots found, go on exactly as today
   (`_line_left`, then `PanelPlace`).

Step 2 also runs when other dots are found. That closes a case that today could give a wrong reading: the hovered box is
moved up with its dot under the hand while the worn item's comparison box beside it shows its dot. Today the worn item's
dot is found and `_line_left` looks for the hovered box's line only 88 to 189 rows below that dot (`:202`); if the game
moved the two boxes by different amounts, the line is outside that window and the worn item would be read as the item
under the mouse. With step 2, any equipment box without its dot makes the whole reading `covered`. On the owner's
recordings step 2 fires only in `sizes-lg-2026-12-03` frame 414, which is `covered` today already, so no recorded reading
changes. Whether the game moves the two boxes apart at all is not known; the collection task asks for a picture of it.

### 2. What counts as an equipment box

All of these, at one left edge `x` and one row `y`:
- **the first stat's mark**: row `y + 15` (`y + STATS + 4`), columns `x + 4` to `x + 6`, are all exactly `CAN`;
- **the line**: row `y`, columns `x` to `x + 223`, are all exactly `WHITE`, and the pixels at `x - 1` and `x + 224` on
  that row are not (or lie outside the picture);
- **the jobs row**: `_jobs` on rows `y - 16` to `y - 10`, columns `x` to `x + 223`, is not `None` (each job's columns
  hold exactly one of `CAN` and `CANNOT`).

These are the very checks and offsets `_equipment` reads with (`:179-189`), so they hold for every equipment description
the reader reads today.

**How it is searched, and what it costs.** One `Finder` (`leafpeek/engine/find.py`) of the line's row and the mark's three
pixels together (a 16 × 224 picture in which only those 227 pixels count). A `Finder` tries its rarest colours first, so
the 3 `CAN` pixels rule out nearly every place before any white is compared; the line's ends and the jobs row are then
checked only on the places it gives. Searching for the white row alone first is far too slow: a lone white row is common
(a white area holds thousands of places), and the reviewers measured 1,050 ms on `game-restart` frame 515 and up to 74 ms
on Windows. Measured for the mark-first search on every frame of the Mac recordings (6,841, at the size the reader sees
them): median 0.34 ms, 99th percentile 0.67 ms, worst 1.25 ms (`sizes-lg-2026-12-03` frame 369); it finds the same 365
places as the slow search. On Windows the reviewer measured a median of 1.2 ms and a maximum of 8.8 ms (the frame with
13,077 white-row places, `auto-new-level-digit-20261213-220804`). The limit is 5 ms on the worst Mac frame (criterion 10).
The Windows maximum is over it on one frame; it stays well within the 50 ms a reader may take (design section 12.6, "Time
limit"), and the plan records it rather than tuning for it.

The new function is named `_white_line_boxes`: `_line` already exists in this file (`:148`, the stat-line reader
`_equipment` uses at `:188`).

### 3. Why nothing is read from such a box

Decided: a box found without its dot gives `covered` and nothing else, even when its name looks whole. Reasons:
- **It is today's rule.** When a dot is covered beside a found one, `_line_left` already says `covered` and reads neither
  description (`:216`). The new path applies the same rule to the other ways a dot gets covered.
- **The name can look whole and still not be proved whole.** In `sizes-lg-2026-12-03` frame 414 the hand covers the
  hovered box's dot and none of its name ("Blue Bamboo Hat" shows in full), so the hand does not always cover the name's
  start. The line does give the box's left edge, so the column where the name must begin is known. Two things are still
  missing:
  - **the name's top row.** It is 115 rows above the line in every recorded Mac picture, but the reader allows 112 to 189
    (`LINE`), because lines such as "Untradable" can come between. Without the dot, the name would have to be searched
    for over those rows, under the hand, and a wrong row could read another line of the box as a name.
  - **the bold letters on Windows**, which are not learned yet (item
    `2026-12-12-learn-the-bold-description-letters-from-windows-pictures`), so a name could not be read there at all.
  A name read from what shows could also be the end of a longer one ("ron Truncheon") if the hand covers the first
  letter; the reader's rule is that a covered name is never read short (`tests/test_descriptions.py`,
  `test_a_covered_name_is_never_read_as_another`).
- **The equipment below the line could be read**, but only together with a name (Non-goals).

So refusing is the design, not a fallback: it gives up a reading in an uncommon case to rule out a wrong one. Reading a
whole name beside a covered dot (here and in `_line_left`'s case) is left for a later item, once the Windows bold letters
exist, if the owner asks for it.

### 4. What changes for the learning step

Nothing in `learning.py`: the rule at `:50` is unchanged. A test pins it (criterion 11), since nothing tests it today
with a `covered` description. With `descriptions` `covered` in this case, `free` (`:50`)
becomes false, as it is whenever a description is open, so no slot or shop-row picture is learned while the pointer is on an item whose description was
moved up.

### 5. Windows

The anchor uses only `WHITE`, `CAN` and `CANNOT` and pixel offsets; no letters of either font set. The Windows session's
reviewer checked it on the Windows PC (2026-12-13):
- the colours and offsets are identical in every Windows equipment box there: `report-item-20261213-184550` (Iron
  Truncheon), `report-item-20261213-184541`, and `win-fonts-descriptions-2`, `-3`, `-4`, `-8`, `-9` and `-10`;
- the dot is always 3 columns right of the line's left end and 113 rows above the line, as on the Mac;
- `report-item-20261213-184541` is equipment, and the change gives `covered` there (and finds 184550 too);
- no false `covered` in 200 Windows frames without a dot.
The plan's Windows step still checks it in the repository's tests, with a crop.

### 6. Pictures for tests

- Generated pictures (no owner data): a description drawn as `tests/test_descriptions.py`'s `picture()` does, with a line,
  a jobs row and a stat mark added at the offsets above, and the test pointer hand (`tests/fixtures/pointer-hand.png`, with
  its inside filled white as `tests/test_shop_covers.py`'s `white_hand()` does) pasted over the dot.
- The owner's Mac recordings (`owner_data` tests, skipped without them): the 8 recordings the scan names, for criterion 5b.
- The owner's Mac recordings with the dot hidden: in the equipment frames `tests/test_descriptions.py` already uses
  (`SEEN`), the test hand pasted over every dot in the picture. These are real descriptions, so they show the three
  checks hold on real pictures, even before a picture of the reported case exists.
- A Mac picture of the reported case: none exists (the scan above). Decided: ask for one with a collection task,
  `tasks/description-moved-up.yaml` (captures, Mac only), added with the plan: three pictures of the hand over a moved-up
  box's dot, and one with the worn item's comparison box showing beside it (Design 1). Only criterion 6 waits on it.
- On Windows: a crop of the report's box below the name (the line, the jobs row and the first stats), committed under
  `tests/fixtures/windows/`, with anything seen through the box that is not the game's interface blurred (design section
  14.5). The crop holds no dot, so `locate` on it must say `covered`.

## Acceptance criteria

1. In a generated 1280 × 720 picture with an equipment description (dot, name, line, jobs row, first stat's mark) whose
   dot the test hand covers, `descriptions` is `None` with the reason `covered`. Checked over 5 sceneries (seeds) and at
   least 3 hand places; for each place the test first asserts that `_dot().places` finds nothing in the picture, so a
   place that leaves the dot in view fails the test instead of passing it quietly.
2. In the same picture without the hand, the description is read as today (its name), and the reason is not `covered`.
3. In a generated picture with no dot, each of these says `not_open`: a lone 224-pixel white line; a 225-pixel white
   line with the jobs row and the mark; a 224-pixel line with the jobs row but no mark; a 224-pixel line with the mark but
   a jobs row where one job's columns hold both `CAN` and `CANNOT`.
4. A box found without its dot never gives a value: in criterion 1's pictures, with the name drawn in full and only the
   dot's 5 × 5 place painted over in another colour, `descriptions` is still `covered` with no value.
5. On the owner's Mac recordings (`owner_data` tests, skipped without them):
   a. in each frame of `SEEN` in `tests/test_descriptions.py`, with the test hand pasted over every dot that `_dot()`
      finds, `descriptions` is `covered` (today: `not_open`, or `covered` where a second box shows);
   b. in every second frame of the 8 recordings named in "Measured on the Mac recordings", and of `game-restart` and
      `m0-interruptions-3-2026-12-02` (where a white-row search is slowest), the reading is never `covered` except in
      `sizes-lg-2026-12-03` frame 414, and a frame where `_dot()` finds nothing says `not_open`.
   (5a's hand leaves a few of the dot's pixels in view, (5, 3), (5, 4) and (6, 4) of the hand's places; that still hides
   the dot from the finder, which needs every pixel, and stands for a partly covered dot.)
6. Mac: on each picture of the reported case kept from the Mac (Design 6), including the one with the comparison box,
   `descriptions` is `covered` (an `owner_data` test).
7. Windows: `locate` on the frame of `report-item-20261213-184541` says `covered`, with the `windows` font set; and a test
   on the committed crop (Design 6) says `covered` on any computer.
8. The capability record `reading/item-descriptions` has the new gap sentence; `docs/design.md` (section 6.5, "Item
   descriptions") says how a covered dot is told from a closed description.
9. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.
10. The search's time, measured on every frame of the Mac recordings, is at most 5 ms on the worst frame; the plan
    records the measurement (not a test: timings differ between computers).
11. The learning step records no slot picture while `descriptions` is `covered` (`tests/test_learning.py`, as
    `test_a_covered_item_is_not_recorded` does, with `descriptions` set to `Reading.none("covered")`); the same
    pictures with `not_open` do record it.
12. In a generated picture with two equipment boxes side by side, the left one's dot hidden by the hand and the right
    one's dot showing, with the left box 40 rows higher than the right (outside `_line_left`'s window), `descriptions`
    is `covered` (fails today: the right box is read as the item under the mouse).

## Risks

- **A wrong description is read.** Ruled out by design: the new path returns no value (Design 3, criterion 4).
- **A false `covered`.** Something else on screen could pass all three checks. Its cost is that `descriptions` says
  `covered` instead of `not_open`, and that the learning step learns nothing in that picture; no value is wrong. The three
  exact colours at fixed offsets make it unlikely; the scan found none in any recorded frame, and criterion 5b keeps checking it.
- **A description of equipment with no jobs row or no stat line.** It would not be found without its dot and would stay
  `not_open`, as today. The reader reads none such today either (`_equipment` needs both).
- **The hand covers the line, the jobs row or the first mark.** Then nothing is found, and the reason stays `not_open`, as
  today. The hand would have to reach 112 rows below the box's top, which a 32-row hand at the box's top-left corner does
  not.
- **Windows colours.** Design 5.
- **Cost.** At most 1.25 ms on every Mac frame and 8.8 ms on the worst Windows frame (Design 2). A search for the white
  row first would cost up to a second; the plan names the search order so it is not brought back.
- **A false `covered` beside found dots** (Design 1, step 2): it would hide a description that reads today. The scan found
  it only in frame 414, where it is right; criterion 5b keeps checking.
