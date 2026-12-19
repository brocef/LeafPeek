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
| **Measure the right edge along a second row, near the foot** | No search and no new reading rule | Scenery in the box's colour beside that row could lengthen the box |

**Advice: the second row,** 4 rows above the box's end. In all 281 descriptions of the owner's recordings the rows 3 to 5 above the end are free of text. The
lowest of those boxes ends 102 rows below the name's top, so one hand cannot cover both rows.

- **Against scenery:** the second row counts only where the box's colour also stands above it, from below the hand down to that row.
- **The columns measured today stay,** so a box that is called "at the edge" today is never called free by the change.

## Acceptance criteria

1. Over all nine forms of the hand and a grid of places, in own capture and from a browser, no made box at the edge is called free.
2. Free made boxes under a hand: the count called "at the edge" is given before and after.
3. Everything else that is read, in the recorded captures with a description and in the 495 browser pictures, is the same before and after. Each change of
   `at_edge` there is looked at.
4. Tests at fixed places fail without the fix, and each part of the new rule, broken once, makes a test fail.

## Risks

- A free box under a hand, or before scenery in the box's colour, could be called "at the edge" more often, and the verdict would be missing there. Criteria 2 and 3 measure it.

## QA plan

No product change that a player can see is expected, so nothing needs the owner's game.

- **Confirm that nothing else changed:** the tests, and the comparison of criterion 3.
- **Not tested:** a real picture of a pushed box with the hand beside its name. None is recorded.
