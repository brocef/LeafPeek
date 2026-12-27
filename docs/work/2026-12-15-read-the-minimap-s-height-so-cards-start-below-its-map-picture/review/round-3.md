---
verdict: accepted
judges: 3
---

# Review round 3

A fresh reviewer read the branch as joined with main of 26 December (518fc98a), for version 0.2.0. Nothing blocks.

- **The edge** was read in all 740 minimaps found in 863 stored pictures and in all 59 of a browser's at double size. About 52,000 made covers by the pointer and by windows gave no wrong edge.
- **The cards:** none left the screen or covered the minimap; portals every 5 seconds moved nothing; a card that the player has moved stays.
- **Map name, channel and world** are read as before. Cost: 31 microseconds a picture.
- **Less room:** in low windows with large text more cards are folded, 360 of 1,800 made cases for 265 without the edge; at normal text size 2, before 0.

**Changed by the Mac session:** the documents say that pictures in parts give the edge only with the next whole one.

**Left:** three small parts have no test that fails without them (the `min` in `beside_the_minimap`, the limit of 2 pixels at double size, the comparison of the known state's corner). Not tried: a dragged minimap, a real window over its border, Windows' own pictures.
