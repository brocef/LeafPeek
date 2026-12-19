# Spec: the Debugger tells a covered shop row from an unreadable one

## Capability changes

- `reading/shops` and `reading/player-shops` (changed): beside its rows, a shop's value says of each row that could not be read
  whether it is covered, in plain view, or neither for certain.
- `tools/overlay` (changed): the Debugger says "covered", "unreadable" or "unreadable or covered" for such a row.

## Problem

A shop row that cannot be read is None. The Debugger writes "unreadable or covered" for each
(`leafpeek/plugins/debugger/main.py:141` and `:166`), because nothing says which it is.

### Measured on 2026-12-19

Every picture in the owner's data folder was read: 2,139 shop windows with 17,149 rows, of which 1,806 were not read.
16 more windows came from a browser; every row in them was read.

| Side | Not read | Covered | In plain view |
|---|---|---|---|
| NPC shop, stock | 569 | 550 | 19 |
| NPC shop, the player's items | 1,195 | 1,195 | 0 |
| Player shop | 42 | 42 | 0 |

- The hand is over the text of 589 of the covered rows. An item's description, a dialog or the red scroll arrows cover the other 1,198.
- The 19 are one selected row ("Lemon", 150 Mesos) in pictures where nothing covers it. On the shop's side a selected row's text is
  white, and the reader only knows dark text.
- About 180 of the unread rows were looked at by eye, and each agreed with the table.

## Goals

1. "covered" is said only when something certainly lies over the row, "unreadable" only when the row is certainly in plain view, and
   today's text otherwise.
2. What plugins have today does not change: a row that is not read stays None in `stock`, `own` and `rows`.

## Non-goals

- Reading any row that is not read today, such as a selected row with white text. That is an item of its own.
- Saying what covers a row.
- Player shops from a browser, which are not read at all.

## Design

### Decision 1: one field beside the rows

`Shop` and `PlayerShop` each get one field, `covered`: a tuple with one entry for each row. For `Shop` these are the rows of `stock`, then
those of `own`, the order in which the Debugger numbers them. An entry is True (covered), False (in plain view), or None (not certain,
or the row was read).

The field counts when two values are compared, as `Slot.covered` does: the game state keeps the older of two equal values.

### Decision 2: a colour that does not belong in the text is not enough

Today's readers take any unknown colour in a row as a cover. The selected row with white text shows that this is not certain. The button
"Rech." is another such colour.

What is certain is a change outside the row. Around each row is a gap of one colour, (247, 246, 245): one line above, two lines below, and
the columns to the right. It is the same around plain, selected and sold rows, which were compared pixel by pixel.

### Decision 3: when a row is covered

A row is covered when one of its text lines could not be read, has a pixel of an unknown colour, and either:

- the pointer's hand, found by its picture, is over that line; or
- an unbroken patch of unknown colours reaches from that line into the gap around the row.

A player shop's row is also covered when its count could not be read and the hand is over its picture.

### Decision 4: when a row is in plain view

All of these hold:

- The gap around the row has its own colour everywhere, and the hand is nowhere over the row.
- Both text lines, and the empty lines above and between them, have only the row's known colours. White is one of them in a selected row
  of an NPC shop, in the game's own pictures only: no browser's picture of such a row was recorded, so there it stays "not certain".
- The frame of the row's picture is in plain view, by the test the inventory's slots use. That test moves to `slots.py` and is shared.

### Decision 5: near colours in a browser's pictures

There the gap is at most 6 from its colour above and below the row and at most 15 on its right, so a pixel within 16 counts as the gap's.
The text's dark pixels are at most 8 from their colour, so a pixel within 16 counts as text. (Found while building: the reader's own test for
text, any dark pixel, takes a dark description for text.) The other tolerances are those the readers already use.

## Acceptance criteria

1. For every recorded picture, `stock`, `own`, `rows` and all the other fields are the same before and after.
2. Over the recordings, at least 1,780 of the 1,806 unread rows are True, the 19 rows in plain view are False, and no row that was read has
   an entry other than None.
3. On generated pictures, in exact and in browser-like colours: the hand, a box and a description-like box over a text line give True; an
   unknown colour that stays inside the row gives None; a name the font cannot read gives False.
4. In a player shop, a name that is not in the tables gives False in plain view, and None when something covers only the end of its line.
5. The Debugger writes "covered", "unreadable" and "unreadable or covered" for True, False and None, and the last one when the value has no
   `covered`.
6. The inventory's readings do not change: its tests pass unchanged.
7. Reading a picture whose shop rows are all read does not take measurably longer, and one with unread rows at most 3 ms longer. (Changed
   while building: the first version said "not measurably longer" for both.)

## Risks

- **A state of a row never recorded** that also changes the gap would be called covered. The three states known leave it alone.
- **On Windows** the windows look the same, and the rule does not use the letters. It is tested on crops only.
- **A browser's pictures** with an unread shop row were never recorded, so there the rule is tested on generated pictures only.
