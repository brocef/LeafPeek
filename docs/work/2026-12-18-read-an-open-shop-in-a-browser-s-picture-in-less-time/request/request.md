# Read an open shop in a browser's picture in less time

Reading an open NPC shop in a browser's picture took about 150 ms a picture, against 13 ms for the game's own pictures. This is the reader of the
shop's rows, not the search for its window. While a shop is open, LeafPeek then spends most of its time on it, and a server that serves many players
would spend it for each of them.

**What to find out first:** whether real pictures show the same. The figure comes from pictures made for the tests (the NPC shop the shop tests
draw, pasted in and made to look like a browser's), since there were no recorded browser pictures with a shop open.

**Then:** where the time goes in the reader, and whether it can be made cheaper with every reading unchanged. If not, say so with the numbers and
close this item.

## Measured on Windows, 2026-12-18, median of 7 runs of 10 pictures

- Browser, 2560 x 1440: 153 ms.
- Browser, 3840 x 2160: 164 ms.
- The game's own pictures: 13 ms.

## Origin

Found while measuring 2026-12-03-tell-a-covered-status-bar-from-an-unsupported-display-setting-and-search-large-frames-faster, in the autonomous
run of 2026-12-18.

## References

- That item's spec: how the pictures were made and measured.
- 2026-12-14-share-the-pointer-s-hand-between-windows-in-a-browser-s-pictures-too: another cost of a browser's pictures, which may be part of this one.
