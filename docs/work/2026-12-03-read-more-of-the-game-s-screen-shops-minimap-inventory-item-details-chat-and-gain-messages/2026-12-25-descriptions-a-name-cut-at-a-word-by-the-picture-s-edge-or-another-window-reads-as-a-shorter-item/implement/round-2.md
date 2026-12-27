# Implement round 2

Branch `name-ends-chrome`, from `description-name-ends` at 00e51ec9. It mends one loss that the comparison with main showed.

## What was wrong

In a browser's picture the question whether something hides a next word lost right names. A bright inventory item shows through the box just after the name, and Chrome's blocks of colour spread it. Nothing covers the name.

Of 997 recorded white names, made as Chrome sends them, the limit of 16 was passed by none where the picture is lined up, and by 2 to 11 at the other starts. Examples are "Blue Potion" and "Fall Store Permit" in the recording auto-session-20261204-105026.

## The rule

In a browser's picture a name is asked only if it can be cut short:

- a longer name of the tables begins with it, or
- it is equipment for men or women alone, and its gender does not read, or
- the tables do not have it.

That is 572 of the 5,250 names. In the game's own pictures every white name is asked, as before: no stored picture loses a name by it, and a new item can be missing in the tables.

The ink says the same as the letters: in neither letter set does a name that is not asked have the ink of another name's beginning. A test holds this.

## What was measured and not taken

Something was put after 900 of the recorded names, made as Chrome sends them from both systems at each start. This is how many covers each rule let through that show in the game's own pictures:

| Limit | Pieces of real pictures (21,112) | Plain greys (7,200) | Any plain colour (20,600) | Next word, glow leaves 20% (7,136) |
|---|---|---|---|---|
| 16 | 52 | 480 | 771 | 144 |
| 30, which loses no name | 208 | 1,153 | 1,680 | 306 |
| 30, and brightness at most 3 outside the box's | 98 | 151 | 1,520 | 235 |

- **A higher limit** lets through two to four times as many.
- **Brightness** tells the spread from most covers, since Chrome sends it for every pixel: over the box alone it was never more than 2 outside the box's. But with the wider limit that it needs, twice as many pieces of real pictures pass as with 16.
- So the names that can be cut short keep the limit of 16, where a wrong name would do harm.

## Compared with main

- 970 recorded pictures with a description, as Chrome sends them from both systems at all four starts, 7,760 readings: none differs. Before this round, 3 differed in the 970 of a Mac's picture a row off.
- 2,686 readings of stored pictures that hold a description, 582 of them a browser's own: 37 differ, the same as with round 1's code, and none is a whole picture. 10 are cut-outs of the tests that end just after the name, five of them inside it. 27 are the cut-outs for the Windows letters, which do not have the box's colour round the name; `tests/test_windows_bold12.py` gives it to them before it reads.
- The names that go on, cut by a window and by the picture's end: none reads as the shorter item, in the game's own pictures and in a browser's.

## Tests

New in `tests/test_glowing_name.py`: a bright item behind the box, a window after names that can and cannot be longer, each at all eight ways of sending; every name that goes on, cut in a browser's picture; and the check of the ink. The bright item's 16 cases fail without the change.
