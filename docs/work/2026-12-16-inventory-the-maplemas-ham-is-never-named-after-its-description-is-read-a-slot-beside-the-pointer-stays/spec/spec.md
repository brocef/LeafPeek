# Spec: the Maplemas Ham is never named after its description is read

## Capability changes

- **Changed: `leafpeek.capabilities/reading/learned-items`.** Its body already says that an item whose picture reaches over
  its slot's frame is learned ("such as Cranberry Sauce"). Today that holds only when what reaches over is a black outline or
  a shadow. After this change it also holds when the item's own coloured pixels reach over, as the Maplemas Ham's plate does.
  The body is reworded to say so; the gaps stay as they are.
- `leafpeek.capabilities/reading/inventory` does not change: the reader itself is not touched.
- No taxonomy terms change.

## Problem

The owner filed three item reports on 2026-12-16 (Mac, Use tab, 1366 × 768). Each was re-run in a Python process: the
inventory reader on the window cut from each picture, and `Learner` (`leafpeek/engine/learning.py`) over the three pictures
in order, with a copy of the owner's learned items (`~/LeafPeekData/items`). The three faults the request lists come out as
follows.

### Fault 1: the Maplemas Ham is never named (confirmed, the cause is in learning)

How a hovered item gets its name: while its description is open, `_descriptions` keeps the description's double-size picture
under the item's name (`learning.py:70-89`). Later, with no description open, `_inventory` records the slot's picture and
names it after the description whose picture shows it (`learning.py:131-135`). That step runs only when `_framed` says the
slot's one-pixel frame is visible, so that nothing covers the item (`learning.py:131`).

`_framed` (`learning.py:143-154`) accepts a frame pixel only if it is the frame's colour, black, or the frame's colour
darkened evenly (a shadow), and then also needs no pixel of the hand's colours in the slot and its frame (`learning.py:153-154`).

The Maplemas Ham's plate reaches over its frame in colour. In `report-item-20261216-145457` (pointer away, no description
open), the ham's slot is at (72, 180) in the window:

- left side: 4 of 32 pixels are the green garnish, (0, 221, 136), (0, 238, 136), (34, 255, 221), (0, 187, 85);
- bottom side: 7 of 32 pixels are the plate's rim, (170, 153, 136) and (153, 136, 119);
- the slot and its frame hold 12 pixels of the hand's colours (`slots.HAND`), all on the plate's cream rim, in its lower rows.

So `_framed` answers no on every picture, the picture is never recorded, and the slot is never named. The hand finder
(`pointer.hand_over`) finds no hand anywhere in the window in that picture.

Proof that this is the only cause: with `_framed` forced to yes for the ham's slot alone, the same run names it
`Maplemas Ham`, count 16, id 2020036, in report 2 and again (scrolled, at (72, 112)) in report 3. Nothing else changes.

The clock and the "Usable Until" line do not matter: the clock lies outside the part of the slot the fingerprint covers
(`slots.py:137-139`), `cooldown_top` finds no band on the slot, and the description was read correctly.

### Fault 2: the blue scroll ×2 beside the pointer (not a defect; no change here)

The slot is report 3's (36, 214). Its fingerprint, `fe215f4bf3915599`, is exactly the one already stored, unnamed, in the
owner's learned pictures since 2026-12-06. So the pointer beside it changes nothing: the part the fingerprint covers is
uncovered.

The picture is the blue-grey Lesser tier picture that every equipment scroll of that tier shares (docs/items.md, "The
pictures of the scroll tiers"). Such scrolls are left out of picture learning on purpose (`learning.py:77`, docs/items.md
line 13), because one picture cannot say which of the scrolls it is. No step of this item can name it from its picture.

Decision: no change. Reason: naming it would mean guessing among every Lesser scroll.

A related wrong name shows in the same report. Slots (144, 180) and (0, 214), the gold Greater tier picture, are named
"Blackbull's Deed to the Land" after learning, an Etc item shown in the Use tab, and the hovered one's own description says
"Claw Attack Scroll: Greater". The stored picture `405f01a9636901f0` carries that name. This is exactly the existing item
`2026-12-14-learned-item-pictures-name-the-greater-scroll-s-picture-blackbull-s-deed-to-the-land-check-whether-the` (at
request), so it is not specified here. These reports are new evidence for it.

### Fault 3: the last slot not marked empty (not reproduced; no change)

In report 3 the last slot, (144, 214), is read `empty: true` in both `values` and `completed` of `readings.json`, and again
when the reader is re-run (`slots.is_empty`, `slots.py:63-67`). The Debugger draws nothing for an empty slot
(`leafpeek/plugins/debugger/main.py:121`).

Assumption, not checked with the owner: the claim came from the Debugger's list, whose last red row in that picture is
"27. unknown or covered", the blue scroll ×2, not slot 30.

Decision: no change. Reason: the evidence contradicts the claim. The orchestrator may amend the request.

### Sweep for the same fault

Every inventory and shop recording in the data folder (`auto-session-20261204-105026` at every third frame, the ten
`capture-20261208-*` pictures and the three reports) was checked for slots that are not empty, not named, have no cooldown,
no open description, and fail `_framed` while the hand finder finds no hand on them or their frame. 58 distinct
pictures fail `_framed`. For each, the smallest share of a frame side that is still frame colour, black or shadow was measured:

- 20 have the hand finder's hand on the slot or its frame every time they are seen;
- 37 have no hand found on them but are covered by something else: their worst side is at most 0.34 frame. Two frames were
  looked at by eye: in frame 571 a cash item's description covers the slots that the description reader did not find (so
  `free` was true and only the frame check stopped learning); in frame 784 the game's Short Cut menu covers them;
- one is the Maplemas Ham: its worst side is 0.78 frame (25 of 32).

So the ham is the only item in the recordings that reaches over its frame in colour. The shop's learning uses the same
`_framed` (`learning.py:99`) but names a picture from the row's own text; it is out of scope (below).

Windows: learning runs the same code on Windows pictures (`Learner.complete` skips only a browser's pictures,
`learning.py:43-44`), so the same item would fail the same way there. Assumption: the game draws the ham the same on Windows.

## Goals

1. An inventory item whose own coloured pixels reach over its slot's frame is learned from its description, like any other,
   once nothing covers it: the Maplemas Ham is named after its description has been read.
2. Every cover that stops learning today still stops it: the hand finder's hand, the hand's colours in bulk, another
   window over the slot, and a description the description reader does not find (as in frame 571 of
   `auto-session-20261204-105026`).

## Non-goals

- Naming equipment scrolls by their shared tier picture (fault 2).
- The wrong "Blackbull's Deed to the Land" name: the existing item named above.
- Fault 3: no change, as the evidence shows the slot read as empty.
- The shop's learning step (`learning.py:91-102`), which uses the same frame check. A shop names a picture from its row's
  text, and the inventory learns the same item from its description after this change.
- Naming items never hovered (`2026-12-06-name-every-inventory-item-by-its-picture-using-osms-data-explorer-s-item-icons`).
- The inventory reader (`leafpeek/builtin/inventory.py`) and its `empty` check.
- A browser's pictures, which learning skips.

## Design

The change is to the inventory's cover check in learning only (`learning.py:131`). The present rule stays first and unchanged:
a slot it accepts is still accepted. A second rule is added for a slot it refuses. The slot counts as uncovered when all of
these hold:

1. **No description is open** (`free`, `learning.py:50`), as today.
2. **Something on the frame is coloured.** At least one frame pixel is none of the frame's colour, black, or shadow. A frame
   with only black and shadow on it stays with today's rule, so an unknown hand form whose black outline alone crosses the
   frame is still refused (`test_a_pointer_over_the_frame_is_still_a_cover`).
3. **Each side is still mostly frame.** On each of the four sides at least half the pixels are frame colour, black or
   shadow. The sweep's 37 other covers reach at most 0.34; the ham's worst side is 0.78.
4. **The hand finder finds no hand on it.** The hand that `pointer.hand_over` finds over the window (as `_inventory`'s
   `hand()` already works out, `learning.py:112-116`) touches neither the slot nor its one-pixel frame.
5. **Few of the hand's colours.** The slot and its frame hold fewer than `slots.HIDES` (20) pixels of the hand's colours
   (`slots.HAND`). The ham has 12. A hand body over a slot has more (`slots.py:24-27`: a hidden digit alone has at least 26).

Only the inventory's path uses the new rule. `_framed` keeps its present behaviour for the shop path.

**What happens to a wrong acceptance.** If a cover passes every test (an unrecorded hand form over at most half of each
side, with fewer than 20 of the hand's colours), the covered picture is recorded unnamed after 3 identical pictures
(`OFTEN`). It gets a name only if a description's picture matches its own pixels exactly (`_shows`, `learning.py:177-180`),
which a covered picture does not. The cost is an unnamed picture in the learned-items folder, never a wrong name.

**Documents.** docs/items.md line 13 and docs/design.md section on learning (line 801) say which covers are not taken for
covers; add "an item's own colours over at most half of each side, with no hand found there". Update the capability's body
as above. `docs/compatibility.md` does not change: what LeafPeek works with is the same.

**Tests**, from the owner's PNG reports, never the game's JPEGs:

- the inventory window cut from `report-item-20261216-145457` (174 × 276, the window alone; it shows no player's name);
- the Maplemas Ham's double-size picture cut from the description in `report-item-20261216-145447` (the item picture only,
  no text, no name);
- made pictures for the refusals, as the existing tests in `tests/test_learning.py` do.

## Acceptance criteria

Each is run with `.venv/bin/pytest`, and the first one also as a run over the owner's pictures.

1. **The ham is learned.** A new `Learner` with an empty learned-items folder is given the ham's description twice (as in
   report 1), then the inventory window from report 2 with no description open three times (`OFTEN`). Afterwards the slot at
   (72, 180) reads `name` "Maplemas Ham", `count` 16, `id` 2020036. Run over the three reports in order with a copy of the
   owner's learned items, report 3's slot at (72, 112) reads the same.
2. **Not while the hand is on it.** The same as criterion 1, but with a recorded form of the hand
   (`leafpeek/builtin/templates/pointer-hand/`) pasted over the ham's slot in report 2's window, as report 1 shows it: the
   slot stays unnamed and no picture is recorded for it. (Report 1 itself cannot serve: its description is open, which stops
   learning on its own.)
3. **Not under another window.** A made slot whose item reaches over its frame in colour, with one side of its frame more
   than half covered by other colours: no picture is recorded.
4. **Not with many hand colours.** A made slot whose item reaches over its frame in colour, with 20 or more pixels of the
   hand's colours in the slot and its frame and no hand found by the finder: no picture is recorded.
5. **Black-only crossings keep today's rule.** `test_a_pointer_over_the_frame_is_still_a_cover` passes unchanged.
6. **Nothing else changes.** Every other test in `tests/` passes unchanged. Re-running the sweep's check over its 14 recordings with the
   new rule, the only picture it newly accepts is the Maplemas Ham's (`ec346359885c5d84`).
7. **Fault 3 stays as it is.** Report 3's last slot, (144, 214), is read `empty: true` before and after.
8. The learned-items capability body, docs/items.md and docs/design.md say that an item's own colours over its frame are
   not taken for a cover, within the limits of the Design.

## Risks

- **The half-side limit is measured on few covers.** The 37 other covers in the sweep reach at most 0.34, the ham 0.78. An item
  reaching over more than half of one side would still go unnamed; no such item is in the recordings.
- **The hand-colour limit is near the ham's count** (12 against 20). An item with more cream on its rim would go unnamed.
- **An unrecorded hand form** could pass the new rule; the cost is an unnamed learned picture, never a wrong name (Design).
- **Windows** is assumed to draw the ham the same; no Windows picture of it exists.
- **The request's faults 2 and 3 are answered with no change.** If the owner meant something else by either, a new report
  is needed.
