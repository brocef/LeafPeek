# Request

Reported by the owner on 2026-12-18, playing on Windows and sharing from Chrome: the Progression Tracker is "struggling to watch
meso gains and it doesn't have any items but it should".

## What was measured

60 pictures in a row of the gain area (Chrome 159 on Windows, 2560 x 1440, interface at 2x, format I420, about 1.1 seconds apart),
kept on the Mac in `~/LeafPeekData/debug/2026-12-18-browser-gain-lines/` (they show players' names: never in the repository).

- By eye, at least 7 meso lines (+79, +30, +34, +80, +31, +78, +35) and several item lines (Lupin's Banana, and the shortened
  "Delicious Snow..." and "Green Mushroo...") are there to be read.
- Over the same time the tracker went from 14 to 92 mesos, one line of the 7, and stayed at 0 items.
- The reader run alone on the same pictures, halved by averaging as the engine does for a browser: windows letters read 15 EXP, 3
  party EXP and 1 meso lines (counted once per picture) and no item line; crossover (Mac) letters read nothing at all.
- No line was reported as fresh but unread (`gain_unread`), so nothing tells the player that messages are being missed.

So the lines reach the Mac, and the reader does not read them.

## Suspected, to be measured first

- `_in_range` asks for the exact text colour within SLACK (8) in all three channels, and `_item` for every pixel of the last bracket.
  Chrome's I420 pictures keep colour only for each 2 x 2 block, so ink takes colour from its surroundings. The status bar and the
  inventory have browser rules for this (brightness, `extend.from_browser()`); the gain reader has none.
- Bright ground behind the text (2026-12-12 item about fresh lines over bright ground): most of these lines cross it.
- One picture a second, with lines that fade and scroll: some lines may come and go between two pictures. Count how many.

## Product changes

- Changed: EXP, meso and item messages are read from a browser's pictures at the 2x interface, never with a wrong amount or item.
- Changed: a fresh line that cannot be read there is reported as unread.

## Constraints

- A wrong amount or a wrong item is worse than an unread line.
- What is read from LeafPeek's own capture does not change.
- Pictures with players' names stay in the data folder; committed crops show none. `docs/compatibility.md` changes too.

## References

- leafpeek/builtin/gain_messages.py, leafpeek/helpers/gains.py.
- 2026-12-12 "Gain messages over bright ground"; 2026-12-05 "Read the inventory and shops from a browser's screen sharing" (its spec).
