# Implement, round 2

Branch `plus-n`, worktree `.claude/worktrees/plus-n`, after main with the browser's descriptions was merged in (5d319d3c). Tests and documents are in
871e9d13. Nothing under `leafpeek/` changed. It answers no rejection.

## Why a second round

Descriptions from a browser's pictures came to main while round 1 was built. They are read with the same letters, so names with "(+N)" now read there too. One test and several
texts still said that they do not.

## Both changes together, on the 495 real pictures from Chrome on Windows

| Of 338 descriptions | Before | Now |
|---|---|---|
| Names read | 237 | 303 |
| Equipment read whole | 42 | 58 |
| Pictures whose `descriptions` value is withheld | 94 | 35 |

- The 66 new names are 18 different pieces (name and N). All were compared with their pictures by eye: all right.
- No stats or remaining slots changed. 16 more pieces read whole: 11 improved ones, and 5 others beside an improved one, whose value was withheld before.

## The 35 names still unread

| Cause | Names | Which |
|---|---|---|
| An N not learned | 15 | Emerald Earrings (+5) 4, Purple Avenger (F) (+5) 5, Dark Avenger (F) (+10) 6 |
| A "-" in the name | 8 | Pink-Flowered Earrings 5, One-Handed ... 2, Storage Room 5-slot Coupon 1 (it has a 5 too) |
| A "q" | 2 | Pet Equip Jump Scroll |
| White right behind the box's edge | 7 | Gloves Crit. Rate Scroll: Intermediate 4, Overall Armor LUK Scroll: Intermediate 3 |
| The hand on the first letter | 3 | Red Lumati (F), Blue Avenger (F) (+1), Blue Avenger (F) (+2) |

The seven long names read as soon as what stands to the right of the box is blanked out, so no letter is missing there. "(+5)" was never seen before: two different items show it
here, but a browser's picture teaches no letters.

## The Market Analyzer's verdict

The pictures were run in their order again, as for the browser item's spec, with today's code:

| 153 pictures with the hovered piece's numbers | Spec | Now |
|---|---|---|
| a name in the picture is unread | 79 | 22 |
| no one row is certain | 55 | 103 |
| the box is at the edge | 7 | 7 |
| paired with one row, all of the right name | 12 | 21 |
| paired the same way in two pictures running, the box at the same place | 0 | 0 |
| the same, as the plugin counts it | not counted | 5 |

- **The spec's last row was stricter than the plugin.** The plugin does not ask that the box stays at its place, only that the same description is over the same row. Counted so, there
  are 5 pictures, 3 of them of clean pieces, whose names read before too.
- **A scrolled piece would still have got no verdict.** The plugin itself was run on the pictures as well. 9 of the 21 show a scrolled piece, and two of those twice running: Cat's Eye (+4),
  whose Type does not read, and Gold Arbion (+2), in a shop whose seller's name does not read.
- The two clean pieces that were judged, Green Sonata and Iron Knuckle, get no line, as any clean piece.
- So what stops it now is mostly the row: in 45 of the 103 the mouse was on no row, in 40 a row was covered.

## Tests

- The expected value for Ascetic Path (+1) is its name and N now. Emerald Earrings (+5) was added, so that "unread, with its numbers" stays tested.
- New, without the data folder: the kept Gold Arbion (+2), as both systems send it at the four starts, reads with its N; and with each of the 9 forms of the hand at 21 fixed places over
  the end of its name it gives its name and N or nothing.
- With the letters before round 1 all of the new tests fail, and the one of Ascetic Path. Emerald Earrings (+5) passes with them too, as it should.
- Related files, run just now: 530 passed, none skipped. `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors. The full suite was not run here.

## What the plan or spec got wrong

- The spec named two capabilities. The Market Analyzer's record said that names with a (+N) are not read on Windows, so it changed too; `capabilities.yaml` now names it.

## Records changed

- Capabilities `reading/item-descriptions` and `plugins/market-analyzer`, `docs/compatibility.md`, `docs/design.md`, and both items' release notes.

## Found, not changed here

- A seller's name in plain view was not read in 9 pictures of one shop. Without the seller the plugin gives no verdict.
- Long names are lost when something white stands behind the box's edge.
