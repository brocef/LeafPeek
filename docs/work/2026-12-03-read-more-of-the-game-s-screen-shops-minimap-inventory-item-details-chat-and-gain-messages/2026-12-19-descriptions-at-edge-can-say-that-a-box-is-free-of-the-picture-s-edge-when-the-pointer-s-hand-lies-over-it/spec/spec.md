# Spec: a description's box at the picture's edge is never called free

"The hand" is the mouse pointer's picture, 32 by 32 pixels, in any of its nine forms. "Free" means that `at_edge` is False. Distances are in
the interface's pixels.

## Capability changes

None. No capability, and no design text, says how the edge is measured.

## Problem

### The cause

`_box_touches_edge` (`leafpeek/builtin/descriptions.py`) measures the bottom along up to four columns, but **the right edge along one row only: the
name's top row**, to the right of what was read. A hand over that row cuts it short, and the box then seems to end at the hand.

In every wrong case in own capture the hand covered that row. The bottom edge was never wrong: a hand cannot cover the left and the right margin at once.

### Whether it can do harm today

**The request's claim does not hold in full.** There are places where the stats are read and the box is wrongly called free.

- They need a box of equipment that ends 3 to 8 columns from the right edge. Up to 2 columns, the stats' known width (224) already reaches the limit of 8.
- The only pushed box whose distance was measured ended 1 column from the right edge, so no picture is known in which the Market Analyzer's verdict would have been wrong.
- With the name alone read (another item, or stats that the hand covers), every distance was wrong. No rule uses that today.

## Goals

- A box at the edge is never called free because of a hand.
- A box that is free and not under a hand stays free.

## Non-goals

- Other covers than the hand, such as another window over the box.
- The limit of 8 itself, and any other reading.

## Design

| Way | For | Against |
|---|---|---|
| Find the hand (`pointer.hand_over`) and take what it covers for the box | Exact | Costs a search in each picture; from a browser it can miss |
| Call the box "at the edge" whenever the row ends early | Simple | Free boxes of a narrow name would be lost, since the width of the box is not read |
| **Use the box's known width, and a second row near the foot where it is not known** | No search and no new reading rule | Scenery in the box's colour beside that row could lengthen the box |

**Advice: the last one.**

- **With the stats read,** the box is 230 wide, so nothing needs measuring. So it was in the owner's recordings (122 of 125) and in the 495 browser pictures (187 of 200). Nearly all
  the others measured wider, because scenery in the box's colour lay beside them. No box is narrower.
- **Without them** it is 230 or 282 wide. The right edge is then measured a second time, 4 rows above the box's end. In all 281 descriptions of the recordings the rows 3 to 5 above the
  end are free of text. The lowest of those boxes ends 102 rows below the name's top, so one hand cannot cover both rows.
- **Against scenery:** the second row counts only where the box's colour also stands above it, from below the hand down to that row.

- **Where no margin shows a box as tall as boxes are,** it is "at the edge". A light line in the scenery behind a box can break all its margins a little below the name.
  This too is only for boxes whose stats are not read.

The first version used the second row for equipment too. One of the 495 browser pictures showed that to be wrong: scenery in the box's colour stood beside a free box from below the name to the
picture's edge, so the box was called "at the edge" with its stats read and no hand near.

## Acceptance criteria

1. Over all nine forms of the hand and a grid of places, in own capture and from a browser, no made box at the edge is called free.
2. Free made boxes under a hand: the count called "at the edge" is given before and after.
3. Everything else that is read, in the recorded captures with a description and in the 495 browser pictures, is the same before and after. Each change of
   `at_edge` there is looked at.
4. Tests at fixed places fail without the fix, and each part of the new rule, broken once, makes a test fail.

## Risks

- A free box whose stats are not read could be called "at the edge" more often before tall scenery in the box's colour. The verdict needs the stats, so it loses nothing there.
- A future kind of equipment box wider than 230 would be measured too narrow only under a hand; without one the name's row still shows its end.

## QA plan

No product change that a player can see is expected, so nothing needs the owner's game.

- **Confirm that nothing else changed:** the tests, and the comparison of criterion 3.
- **Not tested:** a real picture of a pushed box with the hand beside its name. None is recorded.
