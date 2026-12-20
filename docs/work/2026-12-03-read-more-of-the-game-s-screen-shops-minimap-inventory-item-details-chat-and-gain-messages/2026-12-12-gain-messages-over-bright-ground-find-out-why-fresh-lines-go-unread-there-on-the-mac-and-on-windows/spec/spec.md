# Spec: gain lines over bright ground

**Outcome: item lines of LeafPeek's own capture get a second try, by their shadows.** The Mac's recordings hardly show the weakness. The
Windows recording does: 6 of its 22 item messages were read in none of its pictures. EXP and meso lines are left as they are.

## Capability changes

`helpers/gain-messages` changes. Over pale ground, item messages that were lost are told. Its gaps say which names still are not.

## Problem

On Windows, 95 of 719 pictures held a line counted as fresh and not read. 88% of those lines lay over bright ground (mean grey
above 120), against 32% of the lines read. Both computers' recordings were then counted without the reader: the Mac's first, then the
Windows one.

### How the Mac's lines were counted

- All recordings in `~/LeafPeekData` were used: every picture where the message area is found, each distinct area once.
- A line was found without the reader: the ink of a known ending or phrase must be brighter than the black shadow one pixel down
  and right of it, and the two must match the drawn text (correlation 0.6 or more).
- **True strength** is the median of ink less its own shadow, divided by 255. The ground adds about the same to both, so it
  cancels out.
- Ground is the mean grey between the letters. For an item line this covers the ending (" earned. (Etc)"), not the name.
- Checked by eye: all 10 fresh unread lines, about 60 other unread lines, and 24 pictures where no line was found (none had one).
  Every line the reader read was also found this way.

### How often a line is not read

Lines, not messages: one message is in several pictures.

| True strength | Dark ground: lines | not read | Bright ground: lines | not read |
|---|---|---|---|---|
| 0.85 or more (fresh) | 1411 | 7 (0.5%) | 145 | 3 (2%) |
| 0.70 to 0.85 | 1422 | 43 (3%) | 129 | 25 (19%) |
| 0.45 to 0.70 | 2487 | 469 (19%) | 172 | 106 (62%) |

- Every fresh EXP, party and meso line is read: 1248 over dark ground and 117 over bright.
- The 10 fresh unread lines are all items. In 8 of them something bright (a monster, fireworks, pale wood) is behind the name.
- Fading lines do go unread more often over bright ground. By then the message has nearly always been read.

### Messages never read in any picture

Messages were followed from picture to picture as the stack moves. Of about 1435 that reached strength 0.45, 20 were never read:
1 of 1124 that were seen fresh, and 19 first seen already faded. All 72 over bright ground in most of their pictures were read.

Following is not exact. In 29 cases it joined two messages into one, so a few more lost messages could be hidden.

### At which step a line is lost

All unread lines of strength 0.45 or more:

| Step | Dark (519) | Bright (134) |
|---|---|---|
| Finding the line: too faint | 9 | 0 |
| Separating, EXP or meso line: strength judged wrongly, phrase refused | 51 | 13 |
| Separating, item line: ground taken as ink, or ink missing | 174 | 53 |
| Matching: a digit is not clear enough | 265 | 64 |
| Matching: the item text does not fit the pattern | 4 | 1 |
| Only the last bracket could be found by the count | 16 | 3 |

### Why bright ground looks worse than it is

`_unread` (`leafpeek/builtin/gain_messages.py:428`) judges freshness by how bright the last bracket is. Light ground shines through
a faded bracket and makes it look fresh.

On the Mac, 42 lines are told as fresh and unread. Only 10 are fresh. 33 of the 42 (79%) are over bright ground, and only 3 of those
33 are fresh. This is close to the Windows 88%. If the Windows count used the same test, which its notes do not say, most of those
lines were probably faded ones. That is an assumption until it is measured there.

### The weakness that made lines show

`_phrase` (line 179) takes the strength from the darkest ink, because "some of the ink is always on something dark". Over evenly light
ground that is false: the strength comes out too high, and yellow ink's blue then lies outside the range allowed for it.

On lines drawn as the game blends them, with random EXP amounts:

- **Yellow over even ground of 200 or more:** read at strength 0.97, never at 0.93 or below. Over 160, never at 0.80 or below.
- **Yellow over 120 or darker, and white over 200 or darker:** always read, down to 0.5.

The Mac's recordings hold no yellow line over ground above 160, so they can neither show nor rule out that this matters in play.

## What a perfect step could gain on the Mac

- **Strength judged from the shadow, as a second try** when today's reading gives nothing: 88 more lines, but only 3 more messages
  of about 1435. Two of the three were first seen already faded. 85 of the 88 could be checked against other pictures of the same
  message, and all agree.
- **Item lines separated perfectly:** at most 7 more messages. 4 of them were never stronger than 0.5.

The second try for yellow EXP and meso lines was left out: no recording on either computer holds a yellow line of strength 0.45 or more over
light ground that is lost for good.

## The Windows recording

719 pictures, counted in the same way on 2026-12-19:

| Messages | Followed | Read | Read in no picture |
|---|---|---|---|
| EXP | 29 | 29 | 0 |
| Mesos | 15 | 15 | 0 |
| Items | 22 | 16 | 6 |

The 29 EXP messages add up to 698, and so did the EXP bar. The six lost items are Red Snail Shell, Leaf (twice), Arrows for Cros... x15, Red
Potion and Firewood. Five were seen fresh.

**Why they are lost.** `_item` takes a line apart by colour: every pixel of ink's colour must belong to a letter. Over almost white ground the
ground itself has that colour, mostly behind the ending. At the closest strength tried, 6 to 376 pixels too many were left, and in two lines some
of the ink was missing. The ink is still 100 or more brighter than its shadow. `_doubtful` was never asked.

## A fault found on the way: main reads a wrong name behind a see-through window

Lines were drawn as the game blends them, over ground cut from recordings: 43,432 lines, whole and with a window over the beginning of the name.
Of those with a see-through window (30% shows through) main reads 311 rightly and **21 as another item**; with a solid window 23. Each is a name
that loses its beginning: "Maple Leaf" is read "Leaf", "Turkey Egg" is read "Egg", "Green Apple" is read "Apple".

This is a fault of its own, in the first try, and is not changed here. What two checks would do to it:

| In the first try, refuse a name that ends a longer one | Wrong names left, see-through | Solid | Right whole lines lost, of 11,160 |
|---|---|---|---|
| always | 0 of 21 | 0 of 23 | 298 |
| when half the longer name's letters show faintly (15% of full contrast) | 0 of 21 | 23 of 23 | 7 |

The second check would cure the see-through window for almost nothing. It is proposed, not built.

## Goals

- Item messages of LeafPeek's own capture over pale ground are read, without adding one wrong name.
- No line read today reads differently, and a browser's pictures are read as before.

## Non-goals

- EXP and meso lines, and the digits of any line.
- The wrong names main reads behind a window (above).
- A looser colour range for item lines. It risks wrong names.
- `_unread`, which takes a faded line over bright ground for a fresh one. It only decides when a debug picture is saved.
- A new recording from the owner.

## Design

When `_item` finds no text, `_item_by_shadow` tries the line again. A line that `_doubtful` refused gets no second try.

1. **Is a message there?** The last bracket must be as much brighter than its shadow as the faintest line taken. Most places stop here.
2. **Read it by drawing,** as a browser's pictures are (`_item_drawn`).
3. **It must say exactly that.** All of the text's ink has ink's colour at the line's true strength, and the columns of the name and the count hold
   nothing else like ink beside a shadow. Drawing alone is forgiving: it takes "Orange Potian" for Orange Potion.
4. **A name that ends a longer known one is refused,** always. "Leaf" may be the end of "Maple Leaf" under a window.
5. **`_doubtful` is asked,** as for the first try.

The line carries its true strength, ink less shadow. `Gains` follows messages by it, and `_item_drawn`'s own value is far too high over pale ground.

**Why rule 4 is so strict.** Looking at the ground where the longer name would begin was tried: refuse only when letters show there. A solid window
shows none and looks like any ground, so 22 wrong names would be added behind solid windows. The strict rule costs 127 of 8,333 further right
lines on made ground, 37 of 2,925 over pale ground, and the two Leaf messages of the recording.

**The names are no longer drawn in advance.** Drawing all 16,000 ways to show Equip's names took 1.3 s at the first such line, which would now fall
into play on LeafPeek's own capture too. Where each name would begin is now worked out from the letters' widths, and only names that begin
where the line does are drawn. Both ways of reading use this; the lists are equal.

**Where it reaches.** LeafPeek's own capture with both sets of letters, the Mac's and the Windows ones. Not a browser's pictures.

## Acceptance criteria

1. This spec states, for the Mac's and the Windows recordings, the lines and messages unread, the step, and what a fix could gain. Met.
2. On the Windows recording 20 of 22 item messages are told, each rightly; the two Leaf messages stay unread.
3. No reading that exists today changes, on any recording of either computer or on the 240 kept browser pictures.
4. On the made lines behind a window the branch reads no more wrong names than main: 21 see-through, 23 solid. On whole lines it reads none wrong.
5. The line's strength is within 0.02 of the one it was drawn with.
6. An ordinary picture takes at most 5% longer. The cost of the worst picture, six messages that nothing reads, is stated.

## Risks

- **Few maps.** The recordings cover few of the game's maps. Made lines stand in for the rest, over ground cut from those recordings.
- **Names the tables lack.** One that looks like a known name could be told as it. Of 43,432 made lines with one letter changed, main
  reads 6 as a known name and the branch 8; the two more differ only by a capital I for an l, which the game draws alike.
- **Names that end a longer one stay unread over pale ground.** The capability's gaps say so.
