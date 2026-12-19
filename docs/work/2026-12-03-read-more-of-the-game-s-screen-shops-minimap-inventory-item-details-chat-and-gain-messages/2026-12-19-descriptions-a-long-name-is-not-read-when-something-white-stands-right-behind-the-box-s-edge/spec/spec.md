# Spec: a long name is read although something white stands right behind the description's box

Distances are in the interface's pixels, counted from the left end of the box's white line. "The hand" is the mouse pointer's picture, in any of its nine forms.

## Capability changes

None is added or removed. `leafpeek.capabilities/reading/item-descriptions` loses one of its gaps: long names before something white.

## Problem

### The cause

The white is **on the box's border**, not beyond it.

- The border is three columns: one of the box's colour, **one that shows what is behind the box**, and one more of the box's colour.
- The see-through column is column 228 of a box of equipment (230 wide) and column 280 of another item's box (282 wide).
- Before a white window that column is white, like the letters. The name line ends only after 12 empty columns, so the column joins a name that ends close to it. The line then fits no letters.

In all seven pictures column 280 is white in all 13 rows of the name line, and column 281 has the box's colour. "Gloves Crit. Rate Scroll: Intermediate" ends 10 columns before it. "Overall Armor LUK
Scroll: Intermediate" ends right against it.

### LeafPeek's own capture has the fault too

- **Made boxes before white:** the same names are unread there, with the Mac's and with the Windows letters.
- **Recorded captures:** none shows it. All 829 descriptions in 674 captures read. The longest name ends at column 240 of a box of 282, so none comes near the border.

### How long names are

| | Ends at | What the game does |
|---|---|---|
| Longest that fits in 282 | column 279, "Overall Armor LUK Scroll: Intermediate" with the Windows letters | one line |
| "Ink-and-Wash Thought Bubble Ring" (a Cash Shop ring) | would end near 254, in a box of 230 | **two lines, centred, without a dot**; the reading is "covered", as before |
| Longest of the item table | would end near 404, "MapleStory Community VIP Label Ring Exchange Coupon" | no picture; by the ring, two lines |

So no picture shows a name that the border cuts.

## Goals

- A name that is all in view reads, whatever stands behind the box.
- A name is read whole or not at all, as before.

## Non-goals

- Names on two lines.
- White behind only a part of the name line's rows, such as a window's upper edge. The name stays unread there, as today.

## Design

| Way | For | Against |
|---|---|---|
| Work out the box's width first, and end the line there | Also covers white behind only some rows | The width is known only when the stats read; otherwise it needs a measurement, which the hand can spoil |
| Always end the line at column 280 | Simplest | Does nothing for equipment. A hand over the border would be cut off with it, and what is left of the name could be read |
| **End the line at the see-through column where it shows itself** | No width needed, and it proves that nothing lies over the border | Not for white behind only some rows |

**Advice: the last one.** At column 228 or 280, a column that has the name's colour in all 13 rows, with none of it in the next column, is the border. The line ends before it.

- **It is never a letter.** No letter of either letter set fills more than 11 of the 13 rows of a column.
- **It is never the hand.** The hand's white has a dark outline, and over the border it breaks the column. The name is then unread, as today.
- **Two boxes side by side:** the second box begins after the first one's border, so its name is no longer in reach.

The same line is kept for learning letters (`name_line`), which then also gets it without the border.

## Acceptance criteria

1. The seven names read, and nothing else that is read changes in the 495 browser pictures or in the own captures with a description.
2. Made boxes before white read in own capture, with both letter sets, and from a browser, for both widths of box.
3. Over all nine forms of the hand, over the end of long names, before white and before scenery, every name that is read is the whole one.
4. With two boxes side by side before white, each name is its own.
5. Each part of the rule, broken once, makes a test fail.

## Risks

- A box of another width would not profit. None is known: every one measured was 230 or 282 wide.

## QA plan

- **Confirm:** the tests, and the comparison of criterion 1, with each newly read name looked at by eye.
- **In play, if wanted:** hold the mouse over a "Gloves Crit. Rate Scroll: Intermediate" with a shop's white window behind the description's right edge. Its name should be given.
