# Spec: a letter that the background changed is put right, and two different items are never taken for one message

**Decision (2026-12-19, by the orchestrator): option C, and the names rule, both in this item.**

- **Option C:** a name that no item has is corrected when the letter's missing shadow proves it and exactly one item fits.
- **The names rule:** when `Gains` follows the lines from picture to picture, two item lines are one message only if their names are
  alike.
- **Why together:** only both count the lost potion. Picking up two different items one after the other, with the same count, is
  ordinary play, and today the second can be taken for the first.

## Capability changes

- `helpers/gain-messages`: a name in which bright background made one letter look like another is read as the item it shows, when the
  letter's missing shadow proves it and exactly one item fits. Two different items picked up one after the other are told apart.

No taxonomy term changes.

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

### Why this Orange Potion is never counted

| Picture | The potion's line | The Pie Flour's line |
|---|---|---|
| 526 | Orange Potion, 0.949: waits for a second reading | not there yet |
| 527 | not read: something bright covers its letters | Pie Flour, 0.835 |
| 528 | "Orange Potlon", 0.569 | not read |

- `_same` (`gains.py:93`) compares two item lines by kind and count, not by name. So in picture 527 the new Pie Flour is taken for the
  potion, and the whole stack is followed one line wrong.
- Followed rightly, picture 528 would be the second reading, but its name differs. So both faults must go for the potion to count.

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
- Two different items picked up one after the other are both followed, and each is told once.
- No line that is read right today is lost or changed.

## Non-goals

- Believing a name below 0.95 that was read only once.
- Reading a browser's pictures, the counts, and EXP and meso lines.
- Item lines that are not read at all today.

## Design

### Which letters can be confused

Background light can only add ink. So a letter can only be taken for one that moves the pen as far and whose ink, drawn at the same
place, contains its own. The table is worked out from the font in use, never written down. Today the Mac's and the Windows letters give
the same one. With at most 3 pixels added:

| True | Read as | Pixels added |
|---|---|---|
| i, ! | l | 1 |
| i | j | 2 |
| l | t | 3 |
| n | h | 2 |
| v | y | 2 |
| C | O | 3 |
| O | Q | 3 |
| . | , | 2 |
| . | : | 1 |

### The options

Measured without the names rule:

| | The two wrong names | Right readings lost, of 487 | An item missing from the tables | Events on the recordings |
|---|---|---|---|---|
| A. Change nothing | stay in `gain_lines` | 0 | told, as now | 125 items, none wrong |
| B. Refuse a name no item has | no name | 0 | **disappears**: all 84 live pictures | the same |
| **C. Correct it, with the shadow as proof** (chosen) | both right | 0 | told, as now | the same |
| D. Refuse a letter without its shadow | no name | 0 to 9, by the limit | lost where the ground is bright | not run |

- **B** makes a real item that the tables lack disappear, which must not happen.
- **D:** a shadow may be somewhat brighter than worked out, as the strength is an estimate. Allowing 8 more loses 9 right readings, 16
  loses 1, and 30 loses none. The two wrong names are over by 60 and 205. The letter's own brightness cannot decide: the false pixel
  is as bright as the ink around it.

### The correction (C)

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
- Among the 16,000 shortened forms, eight do, all equipment, such as "Mint Snow O..." from "Mint Snow C...". The shadow still has to be
  missing for that.
- The four live names give no correction.

### The names rule

Two item lines with the same count can be one message when their categories and their names are alike. Two names are alike when one of
these holds:

1. **They are equal.** A capital I and an l count as one letter, since they look the same. So do the two kinds of apostrophe.
2. **One is a shortened form of the other:** "Horny Mushroo..." and "Horny Mushroom Cap". Two shortened forms are alike when one begins
   with the letters of the other.
3. **One letter was misread:** at least one of the two names is in no table, they have the same number of letters, and wherever they
   differ, background light could have made both letters from one. This is the table above, without the limit of 3 pixels. A shortened
   name is compared as far as it goes.

What follows from it:

- **Two known names that differ, even in one letter, are never one message.** Rule 3 asks that one of them is in no table. No two whole
  names differ only by letters that light can change, so nothing is lost by it. For the eight shortened forms, a line misread as the
  other item would be taken for a new message.
- **No number of differences is allowed freely.** "Orange Potlon" and "Orange Potion" are alike; "Orange Potxon" and "Orange Potion"
  are not.
- **Two items whose shortened forms are the same** ("Dagger Attac..." of two scrolls) still look like one message, as today.

The helper needs the letters of the picture it follows. The engine therefore runs the helpers with the same font set as the readers.

### What both give on all recordings

| | Items told | EXP | Mesos |
|---|---|---|---|
| today | 125 | 11,332 | 7,196 |
| option C alone | 125 | 11,332 | 7,196 |
| names rule alone | 125 | 11,332 | 7,196 |
| both | 126: this Orange Potion is the only event added | 11,332 | 7,196 |

The first three rows were tried with a free likeness of names, before the rule above was written. The last is the finished code.

## Acceptance criteria

The correction:

1. `gameplay-2026-12-03/000528`, fourth place from the bottom, is read as Orange Potion, and `gains-bright-2/000035`, newest line, as
   "Bronze Aroa Bo...". Both tests fail without the change.
2. A drawn line with "Orange Potion" and a bright pixel in the gap of the "i", with no shadow beside it, is read as Orange Potion.
3. A drawn line that really says "Orange Potlon", with its shadow on dark ground, keeps that name and is told as `item_not_in_table`.
4. A drawn unknown name that no correction fits, over the same bright ground, keeps its name.
5. When two known names fit, the name read is kept.

On everything recorded:

6. The other 487 item readings and every EXP and meso reading are the same as before. The Orange Potion of picture 528 is the only event
   added, and none is lost.
7. No browser reading changes, and the events from a browser's pictures are compared.

The names rule:

8. Orange Potion read once and then out of sight, with Pie Flour of the same count new above it: each is told once when it is read
   for the second time.
9. One message read as "Orange Potlon" in one picture and "Orange Potion" in others is told once.
10. One message read whole in one picture and shortened in another is told once.
11. Two known names that differ in one letter are two messages.

Both:

12. The letter table and the correction hold with the Mac's and with the Windows letters, and the helper uses the set of the picture.

## Risks

- **Few examples.** Two wrong readings set the limit of 30. If it is too strict somewhere, the name stays as it is read today.
- **A new item whose name differs from a known one only by these letters,** met over bright ground before the tables have it, would be
  read as the known one. No two whole names of the tables are that near.
- **The Windows letters** are tested on drawn lines only: all 86 recordings are from the Mac.
- **A message told twice:** if one message were read under two names that are not alike, it could be told again. Every picture recorded is
  compared for this.
