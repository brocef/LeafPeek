# Spec: a letter that the background changed is put right when its shadow is missing and exactly one item fits

**Decision asked for:** option C below (advised), or option A, change nothing. No event or total is wrong today.

## Capability changes

- `helpers/gain-messages` (with option C): a name in which bright background made one letter look like another is read as the item it
  shows, when the letter's missing shadow proves it and exactly one item fits.

No taxonomy term changes. With option A nothing changes.

## Problem

Measured on 2026-12-19 on all 86 recordings: 7,028 pictures with 489 readings of an item line, which are 154 messages.

### What a plugin gets

- **The raw value `gain_lines`** holds "Orange Potlon" for that one picture. The Debugger writes it beside the line
  (`leafpeek/plugins/debugger/main.py:308`).
- **No event.** The line's strength is 0.569, and below 0.95 `Gains` believes a name only when it is read twice
  (`leafpeek/helpers/gains.py:72`).
- **Had it been read twice,** it would be told as `item_not_in_table`, never as `item_gained` (`gains.py:75`). The message then counts
  as told, so the potion would be missed even if a later picture read it right.
- **Totals:** no wrong item is counted. The Progression Tracker counts only `item_gained`. The Market Analyzer takes no events, so its
  records are not affected.

This Orange Potion is in fact never counted, but the wrong letter is not the only cause (see "Found on the way").

### Why the "i" is read as an "l"

- In this font an "l" is an "i" with one more pixel: the gap under the dot.
- A narrow bright object stands behind that gap. The pixel there is (187, 221, 238) in blue, green and red.
- At strength 0.569, every pixel with all three colours from 137 up can be white ink (`_in_range`, `gain_messages.py:156`). The range
  has to be this wide, because the background shines through faded ink.
- `Font.texts` (`leafpeek/engine/glyphs.py:213`) must explain every pixel of ink, and only "l" explains this one.

**The shadow shows the truth.** Ink casts a black shadow one pixel down and right. At this strength a shadow can be at most 110 bright.
The pixel where an "l" would cast it is 170. The reader never looks at shadows of item names.

**From a browser the line is read right** because the reader there draws each known name and asks whether it fits (`_item_drawn`). It
allows up to 14 bright pixels that are not the name's, and it can only answer with a name from the tables.

### How often

| Read | True, by eye | Readings | Where |
|---|---|---|---|
| Orange Potlon | Orange Potion | 1 | `gameplay-2026-12-03/000528`, strength 0.569 |
| Brohze Aroa Bo... | Bronze Aroa Bo... | 1 | `gains-bright-2/000035`, strength 0.804 |

- The other 487 readings have 22 different names, all in the tables, whole or shortened.
- "Brohze" has the same cause: two bright pixels above the "n" make it an "h". Five earlier pictures of that message read it right, and
  it was counted once.
- These two are also the only messages where one picture has a known name and another a misspelt one.
- `items.named` alone finds no shortened name, so the count uses `items.known`, as the helper does.

**In live play** LeafPeek's log has 84 saved pictures for `item_not_in_table`, under four names: Delicious Snow..., Overdue Storyb...,
Codex Page and Red-Nose Gift.... All four are real items that the tables lacked then and have now. None was a misreading.

## Goals

- A name changed by background light is never given as a name that no item has, when the picture proves what it is.
- An item that the tables lack is still told as `item_not_in_table`, under the name read.
- No line that is read right today is lost or changed.

## Non-goals

- How `Gains` follows lines from picture to picture (see "Found on the way").
- Reading a browser's pictures, the counts, and EXP and meso lines.
- Item lines that are not read at all today.

## Design

### Which letters can be confused

Background light can only add ink. So a letter can only be taken for one of the same width whose ink contains its own. With at most 3
pixels added, the font has these:

| True | Read as | Pixels added |
|---|---|---|
| i, ! | l | 1 |
| n | h | 2 |
| v | y | 2 |
| C | O | 3 |
| O | Q | 3 |
| . | , | 2 |
| . | : | 1 |

### The options

| | The two wrong names | Right readings lost, of 487 | An item missing from the tables | Events on the recordings |
|---|---|---|---|---|
| A. Change nothing | stay in `gain_lines` | 0 | told, as now | 125 items, none wrong |
| B. Refuse a name no item has | no name | 0 | **disappears**: all 84 live pictures | the same |
| **C. Correct it, with the shadow as proof** (advised) | both right | 0 | told, as now | the same |
| D. Refuse a letter without its shadow | no name | 0 to 9, by the limit | lost where the ground is bright | not run |

- **B** breaks the second limit of the brief.
- **D:** a shadow may be somewhat brighter than worked out, as the strength is an estimate. Allowing 8 more loses 9 right readings, 16
  loses 1, and 30 loses none. The two wrong names are over by 60 and 205. The letter's own brightness cannot decide: the false pixel
  is as bright as the ink around it.

### The rule (C)

Only for a name that the tables do not have, whole or shortened, in its category:

1. Find the letters in the table above whose added pixels cast no shadow: the pixel down and right of one is more than 30 brighter than
   a shadow can be at the line's strength.
2. Try the smaller letter in those places only, with at most 3 added pixels in the whole name.
3. If exactly one known name results, the line is read as that name. Otherwise it keeps the name read, as today.

Two equal readings are still needed below 0.95.

### Why this gives no wrong name

- A name in the tables is never touched.
- Among the whole names of the tables, none turns into another of its category by these changes. So if any one of them were missing
  from the tables, it would not be taken for another.
- Among the shortened forms, two do: "Mint Snow O..." and "Cherry Snow O..." could be "Mint Snow C..." and "Cherry Snow C...". The shadow
  still has to be missing for that.
- The four live names give no correction.

### What it is worth

Little: the raw value and the Debugger become right in two pictures, and a name misread twice in a row would no longer cost the item.
No total on the recordings changes. If that is not worth about 30 lines of code, option A is sound.

### Found on the way: needs its own item

`_same` in `gains.py:93` compares two item lines by kind and count, not by name. In pictures 526 and 527 it takes the new "Pie Flour"
line for the "Orange Potion" line before it. Both messages are then lost.

Tried on all recordings with a rule that the names must be alike:

| | Items told |
|---|---|
| today | 125 |
| names alike | 125 |
| names alike, and option C | 126: this Orange Potion |

EXP, mesos and every other item stayed the same. So the potion is counted only with both changes.

## Acceptance criteria

For option C:

1. `gameplay-2026-12-03/000528`, fourth place from the bottom, is read as Orange Potion, and `gains-bright-2/000035`, newest line, as
   "Bronze Aroa Bo...". Both tests fail without the change.
2. A drawn line with "Orange Potion" and a bright pixel in the gap of the "i", with no shadow beside it, is read as Orange Potion.
3. A drawn line that really says "Orange Potlon", with its shadow on dark ground, keeps that name and is told as `item_not_in_table`.
4. A drawn unknown name that no correction fits, over the same bright ground, keeps its name.
5. When two known names fit, the name read is kept.
6. Over all recordings, the other 487 item readings and every event are the same as before.
7. No browser reading changes.

## Risks

- **Few examples.** Two wrong readings set the limit of 30. If it is too strict somewhere, the name stays as it is read today.
- **A new item whose name differs from a known one only by these letters,** met over bright ground before the tables have it, would be
  read as the known one. No two whole names of the tables are that near.
- **The Windows letters** were not measured: all 86 recordings are from the Mac. The letter table must be worked out from the font in
  use, not written down.
