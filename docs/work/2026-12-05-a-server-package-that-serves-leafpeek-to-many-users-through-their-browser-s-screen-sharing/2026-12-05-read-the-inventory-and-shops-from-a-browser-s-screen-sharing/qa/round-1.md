---
verdict: accepted
judges: 1
decided-by: Brian Cefali
---

# QA round 1

Decided by the project owner at the game on 2026-12-06, after seeing the evidence below.

## Scenario 1: inventory in a browser

Chrome 158 on the owner's Mac, the game full screen at 2560 × 1440 with its interface at double size, the inventory open
on the equip tab, `leafpeek browser-check --seconds 30`, the game's window shared.

- Two first runs sent black pictures: the overlay of `leafpeek run` was in front of the game. With it shut down, the
  third run (`~/LeafPeekData/browser-check/20261206-101629`) read 30 pictures, all recognised at double size.
- Tab "equip", mesos 1,555,045, the empty slots, and all counts (1) read right in every picture.
- In 29 pictures, 15 of the 18 items named, each checked by eye against the picture; the other 3 (two gloves, black
  boots) are 124 or more pixels from any kept picture, so they look like items not yet known, and were left unnamed.
- In the first picture, whose blocks start on an odd row, 4 more items (dark red and black) were 34 to 39 pixels from
  their own pictures, over the limit of 30, and were left unnamed. The simulation's hardest is 20, so Chrome at an odd
  start is harder than the simulation. Nothing was named wrongly.
- The pointer resting over a count was not captured in any picture: not checked here. The tests cover one position, and
  the separate item `2026-12-06-never-read-a-count-short-when-the-pointer-s-hand-covers-its-next-digit` covers the hole
  the reviewer found (on the Mac too).

## Scenario 2: shop in a browser

The same run, at a helmet shop (not the Sauna's).

- Found in every picture; own tab "equip", buy-back False, mesos 1,555,045, read right.
- 11 of 12 rows read right. "Bronze Viking Helm, 3,600" is left unread: the shop font's spacing after "V" is one column
  off, and the exact reader fails on the same ink, so the Mac has the same gap. Filed as
  `2026-12-06-read-shop-names-where-v-is-followed-by-a-lowercase-letter-such-as-bronze-viking-helm`.
- The pointer over a price was not captured: not checked here; covered by the tests.

## Scenario 3: the Mac's own capture

Every value of every recording identical before and after (author's comparison of 6,545 frames, and the reviewer's with
all five built-in extensions). `leafpeek run` ran during this session without errors before it was shut down for
scenario 1.

## Verdict

Accepted by the owner.
