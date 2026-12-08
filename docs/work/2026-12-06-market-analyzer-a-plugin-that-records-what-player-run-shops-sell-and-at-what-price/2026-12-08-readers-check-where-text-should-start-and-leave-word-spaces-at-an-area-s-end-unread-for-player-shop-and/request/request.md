# Readers: check where text should start, and leave word spaces at an area's end unread

Filed by the orchestrator on 2026-12-08 from review round 1 of
2026-12-08-player-shop-reader-leave-the-seller-and-title-unread-when-anything-covers-them.

## What and why

- A cover in the background's own colour cannot be seen: white over a player shop title's first words gives the rest of
  the title; blue over one end of a seller's name gives part of it. The reader could narrow this by requiring the title's
  ink to start at its measured column (20) and the seller's ink to sit near the centre of its box (columns 41-42), as
  that item's spec measured.
- A reader that refuses text reaching the end of its area by looking at the last one or two columns can be fooled by a
  word space (4-5 columns in the names font) falling at the end: the words before it are read as the whole text. Check
  every reader with such an end check (NPC shops, status bar, minimap title, gain messages, player-shop rows) for areas
  whose box continues past the area read.

## Constraints

- No reading that works today may change on the owner's recordings (compare before and after by hash; never write names).
