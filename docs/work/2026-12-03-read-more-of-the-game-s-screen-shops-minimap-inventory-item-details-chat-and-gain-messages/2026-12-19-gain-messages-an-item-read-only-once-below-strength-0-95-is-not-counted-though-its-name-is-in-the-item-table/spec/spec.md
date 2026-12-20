# Spec: an item whose name the tables have is counted when it is read once, after three checks on the reading

**Decision (2026-12-19, by the orchestrator): option E, with all three checks and the helper rule.** It counts the 27 without losing a
recorded reading, and it stops the names that lose their beginning. B and C leave that open, and D rests on a strength that is wrong in
exactly those lines.

- **A name that the tables lack** needs two readings at every strength.
- **Below strength 0.58** the weaker shadow check is accepted, with no special rule for an 8.
- **Accepted as well:** a longer name that the tables lack, and a beginning under a window or the mouse pointer.
- All three limits are written in the capability's gaps.

## Capability changes

- `helpers/gain-messages`: an item message read only once is counted when the tables have its name and the reading passes three checks.
  A name that lost its beginning ("Snail Shell" from "Blue Snail Shell") is no longer read as the shorter item.

No taxonomy term changes.

## Problem

Below strength 0.95, `Gains` believes an item's name only when it was read twice (`SURE`, `leafpeek/helpers/gains.py:16` and `:73`).
On all 86 recordings (7,028 pictures, 489 readings of item lines) 126 items are told and 27 are lost this way.

### The 27, by eye

- **All 27 are right,** the name and the count. Every count is 1.
- **26 are messages of their own.** The two pictures before each were looked at as well: none had been told before.
- **One is not** (corrected while building). A "Lupin's Banana" was read in two pictures, but the helper took the second reading for a new
  message, and today's rule then told it a picture later. So the recordings hold 152 readable item messages, not 153, and 26 are lost.
- **Strength:** 0.459 to 0.949.

Why there was no second reading:

| Reason in the next picture | Messages |
|---|---|
| still there, but bright or uneven ground behind it | 21 |
| faded below 0.45, the weakest that is read | 4 |
| pushed out of the six places by newer messages | 2 |

Fewer pictures make it worse. With every second recorded picture only, today's rule tells 70 or 67 items, depending on which half is
taken. Believing a known name at once tells 135 or 130.

### What the recordings cannot show

Every item count in the recordings is 1, so they say nothing about misread counts. No message was read with two counts or with two
names. So the risk was measured on drawn lines.

**How they were drawn:** names of the tables, with counts, faded as the game fades them, over 40,620 pieces cut from the recorded game
world. The reader then read them. The ground moves and differs in play, so these numbers show what can happen, not how often it does.

### Can the count be wrong?

- **By added light, only a 3 can become an 8.** It takes 5 pixels. No other digit contains another one. Both font sets give the same.
- **By lost ink,** an 8 could become a 3 in the same way.
- **In drawn lines it never happened:** 0 wrong counts in about 65,500 readings, of which about 12,800 had counts made mostly of 3s or
  of 8s.
- **The missing shadow tells, with a limit.** When the light also lies where the shadow would be, the check finds it from strength 0.58
  up. In weaker lines a shadow may be as bright as ink, so only clearly bright ground is found. Light that covers exactly the 5 pixels and
  nothing else cannot be told from ink at any strength.

### The larger risk: a name that loses its beginning

This is not in the request. It was found with the drawn lines.

- **37 of 33,278 drawn lines read with a known name had the wrong one. All 37 had lost their beginning.** Examples: "Giant Lollipop" read
  as "Lollipop", "Coin Sword" as "Sword", "Rudolph Sl..." as "Sl...". A first run had 22 in 32,260, among them "Blue Snail Shell" read as
  "Snail Shell".
- **None was made by added light,** though 6,001 of the readings were of the shortened names that light can change.

Two causes:

1. **The strength is taken from the last bracket** (`gain_messages.py:282`). Over bright ground it comes out too high. Ink on darker
   ground further left is then too dark to count as ink, and the name seems to begin later.
2. **Yellow is tried before white** (`COLOURS`, `gain_messages.py:23`). White text at about half strength can pass as yellow where the
   ground is dark, and loses its beginning where the ground has some blue.

**Today's rule does not prevent it:**

- 10 of the 37 had a strength of 0.95 or more, because the strength was taken too high. They are believed at once today.
- 15 of the 37 were read with the same wrong name again when drawn 0.05 weaker on the same ground, as when the player stands still. Two
  readings then confirm it.

**In the recordings it did not happen.** "Snail Shell" (18 readings) and "Dexterity Potion" (8) are the only names read there that also
end a longer name. In none of them is any of the longer name's beginning there.

### Can one message be told twice, or two as one?

On the recordings, believing at once changes no EXP and no mesos. It tells one item twice (corrected while building; this said none): the
"Lupin's Banana" above. A fading mesos line looked a little brighter than in the picture before (0.557, then 0.588), so `_moved` took all
four lines for new ones. The mesos and the two EXP messages there are counted twice today already. The fault is in following the stack, not
in this rule, and needs an item of its own.

But a wrong first reading costs more than a missing one. `_same` (used at `gains.py:121`) takes a line with another count or another known
name for a new message. To measure this, each of the 489 readings was replaced by a wrong one, one at a time:

| Put in | Rule | The wrong item is told | and the right one as well |
|---|---|---|---|
| a count of 8 | today | 68 | 23 |
| | at once | 281 | 180 |
| another known name | today | 103 | 58 |
| | at once | 287 | 186 |

So two readings do protect today, in most cases. Believing at once is safe only if a wrong reading is stopped before the helper gets it.

### The eight shortened names

All are equipment, and light has to add 3 pixels to the first:

| True | Can be read as |
|---|---|
| Cherry Snow C... | Cherry Snow O... |
| Mint Snow C... | Mint Snow O... |
| Frieren's Sl... | Frieren's St... |
| Orange Cal... | Orange Cat... |
| Rudolph Sl... | Rudolph St... |
| Rudolph Sli... | Rudolph Sti... |
| Sapphire Sl... | Sapphire St... |
| Sapphire Sla... | Sapphire Sta... |

- With up to 8 pixels there are 65 such pairs with the Mac's letters. Two of them are whole names: Green No. 3 and 8, and Red No. 3 and 8.
- No list is needed. The shadow check looks at every letter and digit that light could have made, whatever the number of pixels.

## Goals

- Count an item message that was read once, when its name is in the tables and nothing speaks against the reading.
- Read no name that lost its beginning as a shorter item, at any strength.
- Tell an item that the tables lack only after two equal readings.

## Non-goals

- Reading the lines over bright ground that are not read today, or a better measure of the strength.
- EXP and meso lines.
- A browser's pictures. Their names are believed at once already, and their reader has its own checks (`_clearly_absent`, `SHORT`). The
  8 read as a 3 there has its own item.

## Design

### The options

| | Items told | Wrong known names let through, of the 37 drawn |
|---|---|---|
| A. Change nothing | 126 | 10 at once, and others when read twice |
| B. Believe a known name at once | 153 | 37 |
| C. B, only when every letter and digit that light could have made has its shadow | 153 | 33 |
| D. A lower strength than 0.95 | 0.9: 132, 0.8: 145, 0.7: 151, 0.45: 153 | 10 and more |
| **E. B with three checks** (chosen) | 153 | 0 |

- EXP (11,332), mesos (7,196) and the 126 items of today are the same in every row.
- **A browser's pictures** are not changed by any option: 149 items from the same recordings at about four pictures a second, 137 at two.
  In the 434 item lines read both ways, the name and the count are the same.
- **C** answers the question that was asked, but not the larger risk.
- **D** rests on the strength, which is too high in the very lines that are read wrong.

### The three checks (E)

They are made in the reader, on a name that the tables have, at every strength:

1. **Lit letters.** Every letter of the name and digit of the count that light could have made (`Font.lit_from`) must have its shadow. The
   limit is the one `_put_right` uses: 30 brighter than a shadow can be (`NO_SHADOW`). Right recorded readings are over by 8 at most. The
   letters of a name that was put right are not asked about again, only its count: putting right has already shown that it is the only
   known name that fits. (Corrected while building: the same light often lies beside the letter that was put right, and would have
   refused it.)
2. **A shortened name must be as wide as the game cuts it.** `items.known` accepts any beginning before the "...", so "C..." is a known name
   today. The reader for a browser's pictures already asks for 70 to 105 columns (`SHORT`). The recorded ones are 91 to 96.
3. **No longer name can be there.** When a longer name of the category ends with a space and the name read, its extra letters are drawn
   left of it. If at least half of their lower right edge is brighter than the pixel below and to the right, as ink is beside its shadow,
   the line is not read. A longer name too wide for the message area is left out, as the game shortens it.

**A reading that fails a check is no reading:** the line counts as not read in that picture. The helper therefore never sees it, and
cannot take it for a new message. A later picture can still read the line.

What each check stops, of the 37 wrong names: shadow 4, width 30, longer name 7. Some are stopped by two checks.

**What the checks cost:** no recorded reading. Of 33,241 right drawn ones, 132 (0.4 %), nearly all by the shadow check.

### The helper

- A name that the tables have is told at its first reading.
- A name that the tables lack is told as `item_not_in_table` after two equal readings, **at every strength**. Today one reading is
  enough from 0.95 up. Of 173 wrong names of no item in the first run, 33 had that strength. No recording has such a name now, so nothing
  recorded changes.
- `SURE` goes. `GainLine.drawn` is no longer asked for here, since a drawn name is always in the tables.

### What else changes for a plugin

Items are told sooner: in the first picture that reads them. Design section 8.4 gives times and limits that rest on two readings ("items
within 0.35 seconds in 95 of 100 cases", and the item read once before Pause and again after it). They are measured again and rewritten.

## Acceptance criteria

On the recordings (a measurement, reported in the implement round):

1. 153 items are told: the 126 of today and the 27 listed, one of them a second time (see "Can one message be told twice"). EXP stays 11,332 and
   mesos 7,196.
2. All 489 item readings are the same as before.
3. The events from the recordings as a browser would send them are the same as before.

Tests on drawn lines, each for both font sets, and seen failing without its part of the change:

4. A known name read once at strength 0.5 is told once, and is not told again by later readings of the line.
5. An unknown name read once at strength 1.0 is not told. Read twice, it is told once as `item_not_in_table`.
6. "Blue Snail Shell" over ground that hides its beginning from the reader is not read as "Snail Shell". A real "Snail Shell" on the same
   ground is read.
7. "Rudolph Sl..." over ground that leaves "Sl..." is not read.
8. A count of 3 at strength 0.7, with light on the 5 pixels that make it an 8 and where their shadow would be, is not read as 8. A real 8
   on dark ground is read.
9. The same with "Mint Snow C..." and "Mint Snow O...".
10. When one picture's reading fails a check and the next one passes, the message is told once.

Cost: reading the message area takes at most 5 % longer on the recorded pictures with an item line, smallest of six runs each, taken in
turns.

## Risks

- **A longer name that the tables lack** cannot be looked for. A new "Golden Crown" that loses its beginning would be counted as "Crown".
  Today it is too, when it is read twice or looks strong.
- **A beginning covered by a window or the mouse pointer** has no ink and no shadow, so check 3 does not find it. Two readings do not help
  there either, as a window stays.
- **Below strength 0.58** the shadow check is weaker, as said above. One of the 27 is that weak, with a count of 1 and no letter that light
  could have made. If this is not acceptable, a count with an 8 in such a weak line could still need two readings. It is not advised: it
  never happened in the drawn lines.
- **The drawn lines are a model.** They use the recorded world, but not monsters in motion behind the text, and only the Mac's letters.
- **Windows:** every recording here is from the Mac. Windows letters are covered by drawn tests only.

## Documents to change

`docs/design.md` (section 8.4), the gaps of `helpers/gain-messages`, `docs/compatibility.md` if its limits name this rule, and a release
note.
