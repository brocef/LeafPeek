# Spec: gain lines over bright ground

**Outcome: no change to the reader now.** The Mac's recordings do not show the weakness. Made lines show a real one, for yellow
lines over evenly light ground, but no recording on this Mac holds such a line. The Windows recording has to be measured first.

## Capability changes

None. `helpers/gain-messages` already says that fresh lines over bright ground often go unread on Windows, and names this item.

## Problem

On Windows, 95 of 719 pictures held a line counted as fresh and not read. 88% of those lines lay over bright ground (mean grey
above 120), against 32% of the lines read. Those pictures are not on this Mac; only eight cut-out lines are
(`tests/fixtures/windows/gain-*.png`), and all eight are read.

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

## Goals

- Know how often lines over bright ground are lost, at which step, and what a fix could gain.
- Decide whether to change the reader.

## Non-goals

- A looser colour range for item lines. It risks wrong names for at most 7 messages. At least one faded name is already misread
  over bright ground ("Brohze Aroa Bo..."); the item table catches it.
- A browser's pictures, which have their own rules and their own finished item.
- A new recording from the owner. The Windows one is kept for this item and should be enough.

## Design

Nothing is built for 3 messages. The next step is a measurement by the Windows session, on its kept recording of 719 pictures:

1. Find each line by its ink against its shadow, with the true strength as above.
2. Count the lines that are truly fresh (0.85 or more) and unread, by colour (yellow or white), kind, and ground.
3. Count the messages that are read in no picture.

**If yellow lines over light ground are lost there,** the change to plan is the second try: when `_phrase` finds nothing, judge the
strength from ink less shadow and try again, with the same limits on the phrase and the digits. Tried outside the repository on 4320
made lines, it read 1010 instead of 240 of 1080 yellow lines over light ground, added none elsewhere, and gave no wrong amount.

**If the lines lost there are items with something bright behind the name,** close this item without a change.

`_unread` could judge freshness the same way. It only decides when a debug picture is saved (at most once a minute), so this is not
worth a change of its own, but belongs in the second try if that is built.

## Acceptance criteria

1. This spec states, for the Mac's recordings, the lines and messages unread by ground and strength, the step, and the most a fix
   could gain. Met.
2. The same three counts exist for the Windows recording, made without the reader. Open.
3. If a change follows: no reading that exists today changes on any recording, every new reading agrees with the other pictures of its
   message, and the time per picture is measured before and after.

## Risks

- **Few light maps.** The Mac's recordings cover few of the game's maps. Snow or open sky behind yellow lines could lose messages that
  fade fast, and nothing here would show it.
- **The count knows only the known texts.** A message of another kind is seen by its last bracket alone, or not at all if it has none.
