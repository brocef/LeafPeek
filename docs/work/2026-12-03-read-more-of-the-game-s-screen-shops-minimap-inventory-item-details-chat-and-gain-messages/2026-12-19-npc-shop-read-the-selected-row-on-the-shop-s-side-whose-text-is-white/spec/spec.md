# Spec: read the selected row of an NPC shop's list

## Capability changes

- `reading/shops` (changed): the row the player has selected in the shop's own list is read like the others, in the game's own pictures. From a
  browser's screen sharing it is still left unread.

## Problem

The row the player clicks in the left list of an NPC shop turns orange and its text white. The reader takes only dark pixels as text
(`leafpeek/builtin/shop.py:111`, `_ink`), so white ones count as a cover (`_uncovered`, line 125) and the row is None.

### Measured on 2026-12-19

Every picture in the data folder was read: 2,155 shop windows.

| Selected rows | Pictures | Text | Read today |
|---|---|---|---|
| Shop's list (left), nothing over its text | 19 | white | no |
| Shop's list, the hand or a dialog over its text | 31 | white | no |
| Player's list (right), text free | 133 | dark | yes |
| Player's list, text covered | 122 | dark | no |

- **The white text.** In the 19 pictures every pixel of both lines is exactly white (255, 255, 255) or one of the three known colours of a
  selected row (`SELECTED`). With the white pixels as text, the font gives "Lemon" and "150 Mesos": the letters have the same shapes
  as the dark ones.
- **All 50 rows are the same one,** Lemon, 150 Mesos, in `auto-session-20261204-105026`, frames 630 to 679.
- **The item's picture** keeps its grey background in a selected row. Lemon shows no count. On the player's side the counts of selected rows are
  read today, so selecting a row does not change how a count looks.
- **White elsewhere in a row.** The word on the button "Rech." has white pixels, right of the part that is read as the name. No other row that was
  read has white in its text lines. White pixels of the hand, of dialogs and of descriptions lie over many unread rows.
- **A browser's pictures** show no selected row at all, on either side.

## Goals

1. A selected row of the shop's list is read when all its text is certain.
2. Nothing else changes: every other row, on both sides, is read or left unread as today.

## Non-goals

- White text in a browser's pictures. A collection task asks for them (decision 4).
- White text on the player's side, which the game was never seen to write.

## Design

### Decision 1: white is text only in the shop's list, on the selected colours

A line of text is read with white as its text only when every other pixel of the line has one of the colours of `SELECTED`. This is today's rule
for dark text, with another text colour. The plain background with white pixels stays unread.

The row of pixels just above the line and the one just below it must have only those colours too, and no white. They never hold text. (Added while
building: without it, a thin white line from above turned "Slime Bubble" into "Sllme Bubble" on a made picture.)

### Decision 2: one colour for the whole row

Both lines must be white. A row with one white and one dark line was never seen, and stays unread.

White is tried only when the name's line has a white pixel. Such a line is never read today, so no row that is read today can change.

### Decision 3: `covered`

A row that is now read has None in `covered`, as every read row has. A selected row with white text that still cannot be read keeps today's answers,
since white stays one of the colours that the row itself can have (`_known`).

### Decision 4: a browser's pictures stay as they are

There colours are only near the game's, and a thin stroke takes some of the colour beside it. How much white on orange changes was never
measured: the measured limits are for dark text. Such a row stays unread, and `covered` stays None for it.

`tasks/shop-selected-row-browser.yaml` asks the owner for the pictures.

## Acceptance criteria

1. Over all recordings, exactly the 19 rows named above change, each to Lemon, 150 Mesos, no count, with `covered` None. No other field of
   any shop window changes.
2. On made pictures: a selected row with white text is read in the shop's list, with its name, price and ID, and with a count.
3. White text on the plain background, white text on the player's side, and a row with one white and one dark line stay None.
4. A white row under the hand (every form), or with a box of white or of another window's colour over it or reaching into it, at any place, gives None
   or the right name and price, never another.
5. From a browser, a selected row with white text stays None.
6. Reading a picture takes no measurably longer.

## Risks

- **A white cover could pass for text,** since white is common in the game's windows. It would have to form exact letters, in the font's
  shapes and spacing. Criterion 4 tests it at every place.
- **On Windows** no selected row of the shop's list was recorded. If its white is not exact or its letters differ, the row stays unread, as today.

## What QA should see

In an NPC shop, click an item in the left list and move the mouse away. With the Debugger's shop setting on, the row keeps its name and price.
Before, it said "unreadable". Not checked: a browser's screen sharing.
