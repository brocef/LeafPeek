The gain messages are the dearest part of reading while grinding: 4.8 of 14 ms a picture on the owner's Windows computer. This is a record of where that time goes, asked for by the Mac session on 2026-12-24. No plan, and nobody waits for it: all of it is 2 % of one processor at 4 pictures a second. It counts more in a web page that reads by itself, which takes 2.5 to 3.5 times as long for each picture.

## Where the time goes

Stored pictures, nothing else running, milliseconds a picture for all six lines:

| | Grinding, own window | All closed | In a shop | Grinding, browser |
| --- | --- | --- | --- | --- |
| all | 4.6 | 2.6 | 2.4 | 2.5 |
| lines with a message read | 0.7 | 0 | 0 | 1.7 |
| no message, but bright where its last bracket would be | 2.7 | 1.1 | 0.9 | 0.2 |
| no message, dark there | 0.9 | 1.5 | 1.6 | 0.6 |
| ends in a bright bracket, and does not read | 0.3 | 0 | 0 | 0 |

- **Most of it is spent where no message is:** 3.6 of 4.6 ms while grinding, since pale ground can hold white letters and is tried in eight ways.
- **Unchanged lines hardly exist while grinding.** The ground shows through the letters and moves, and the lines fade: of six lines, 0.07 a picture have the same pixels as before. Remembering answers by their pixels (`leafpeek.engine.kept`) would save 0.04 ms. Standing in a shop 2.5 of 6 are the same, 1.1 ms.
- **Lines read already, only moved up or paler,** cost 0.4 ms a picture.
- **Finding the place** costs 0.2 ms.

## Two shortcuts that change no answer

Tried outside the repository on 3,671 stored pictures of 23 sets, 554 of them with a message that reads: no answer differed, the strength of each line included.

1. **All phrases at once.** `_phrase` asks 21 layouts one after another whether their ink is brighter than their shadow. One multiplication asks all of them, and only where one passes does today's code run. It saves 0.6 to 0.7 ms a picture nearly everywhere, and nothing where messages stand in most lines.
2. **The bracket first.** `_item` works out the whole line's ink, and then looks whether the last bracket is in it. Asked for the bracket alone first, it saves another 0.3 to 0.5 ms.

| ms a picture | today | with 1 | with 1 and 2 |
| --- | --- | --- | --- |
| grinding, own window | 4.0 | 3.3 | 2.9 |
| all closed | 2.6 | 1.9 | 1.6 |
| in a shop, own window | 2.3 | 1.6 | 1.1 |
| shops, browser | 1.3 | 0.6 | 0.6 |
| grinding, browser | 2.2 | 2.2 | 2.2 |

**What could break:** the first shortcut's sums differ from today's in the last digits, so its limit must lie a little lower than today's 50 (49 in the trial), and today's own check still decides. The second asks the same question of fewer pixels.

## Not worth it

- **Skipping lines whose pixels did not change:** see above.
- **Skipping a line that was read in the last picture and only moved up.** It would save 0.4 ms, and would have to know how far the lines moved before they are read. A message missed or counted twice is worse than any time saved.
- **Skipping places with no message for some pictures.** A message is told at its first reading, and in a fast fight it moves up within a second.
