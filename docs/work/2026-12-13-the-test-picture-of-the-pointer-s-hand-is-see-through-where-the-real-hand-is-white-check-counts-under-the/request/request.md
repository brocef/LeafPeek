# The test picture of the pointer's hand is see-through where the real hand is white: check counts under the real hand

Written on 2026-12-14 from the item as filed on 2026-12-13 (kept below, "As filed") and the measurements in its comment. The
owner was away and was not asked; every assumption is marked **(assumption)**.

## What and why

The tests that move the mouse pointer's hand over a count, to prove a covered count is left unread and never read short,
use a picture of the hand (`tests/fixtures/pointer-hand.png`) that is see-through inside: inside the finger, the palm and
the thumb. The game draws the hand white there. So the tests prove less than they claim: a digit under a hole stays in
view in the test, where the game would draw white over it.

The comment of 2026-12-13 measured what happens with the holes filled white: on the Mac, counts beside two Windows scroll
pictures and on the inventory tests' made-up item picture are read short (for example 14 as 1, 63 as 6, 552 as 5 or 55,
100 as 1 or 10) at a few places each, by the readers on `main`. A count read short is a wrong value, which the design ranks
worse than none (design 6.4, "Never guess"). Programs trust the inventory's and shops' counts, so this is a defect in
reading, not only in the tests.

Wanted:

- a test picture of the hand as the game really draws it, with its white inside, taken where the whole hand shows;
- the hand sweeps run again with it, on the Mac's exact colours and in browser pictures;
- every count they then read short fixed, so that it is left unread instead; or, where it cannot be fixed, recorded as a
  gap in the capabilities.

## Product changes

A count partly under the mouse pointer's hand is left unread, never read short, in the inventory, NPC shops and player
shops (all three use the same count reader), also where the hand's white inside lies over the count's next digit. Today
some such counts are read short.

Counts that are read today with the hand nowhere near them are read as before **(assumption: the fix may leave a few more
counts near the hand unread; a small loss is accepted, as in the item that first fixed short counts under the hand, which
allowed at most 1% of the counts read from the recordings)**.

## Out of scope

- Reading a count the hand covers (it stays unread; the Debugger and the Market Analyzer already show the last count read
  before, design 6.5 and 8.4).
- Browser pictures' short reads that come from the blur near the hand's black outline, with the test hand as it is today:
  they are the older item `2026-12-06-never-read-a-count-short-in-browser-pictures-when-the-pointer-s-hand-covers-its-next-digit`,
  which stays where it is. If this item's change happens to fix some of them, that is recorded, not aimed for.
- Other covers over a count (an item's description box, other windows).
- Prices and names under the hand in shop rows (they have their own covered checks).

## Constraints

- Read-only rules (design section 2): pictures only.
- The test picture must come from lossless frames, never the game's own JPEG screenshots (design section 10), and only the
  hand itself may be committed, not a whole frame (design 14.5).
- Both the Mac and Windows: the Windows session reads the same counts with the same reader.
- **(assumption)** The owner wants this before more readers rely on counts under the pointer: it was filed at high
  priority.

## References

- Comment 20261213T223005Z on this item: the measurements with the holes filled white, and the scratch scripts.
- `2026-12-13-player-shop-rows-read-rows-covered-only-beyond-their-text-and-counts-beside-icons-that-share-the-pointer-s`
  (completed): where this was found (its spec, Risks); it added `HAND_BODY` and the white-filled hand in `tests/fakes.py`.
- `2026-12-06-never-read-a-count-short-when-the-pointer-s-hand-covers-its-next-digit` (completed): the rules this item
  checks again (`_hand_hides`, `_beside_hand`, `_tinted` in `leafpeek/builtin/slots.py`), and its sweeps.
- `2026-12-06-never-read-a-count-short-in-browser-pictures-when-the-pointer-s-hand-covers-its-next-digit` (request): the
  browser-only short reads, out of scope here.
- `2026-12-06-stop-the-mac-s-tinted-digit-check-losing-counts-beside-one-item-picture` (commit dea29f1, completed): the
  kept-picture helper the sweeps over real item pictures use, and the measurements behind keeping `_tinted`.
- `tests/fixtures/windows/shop-covers/row-2-hand-over-price-end.png`: a Windows crop with the finger's white inside.
- Owner asked: not possible (away); none provided beyond the item as filed.

## As filed

`tests/fixtures/pointer-hand.png` (used by the hand sweeps in `tests/test_inventory.py` and `tests/test_shop.py`) has
see-through holes inside the hand: inside the finger (its rows 4 to 16) and the palm. The hand the game really draws is white
(255, 255, 255) there. The Windows crop `tests/fixtures/windows/shop-covers/row-2-hand-over-price-end.png` shows the finger
with a white inside, in the same shape as the holes. A Mac frame (`m0-p2-dell-2-2026-12-03` frame 626) also shows white at
the hand's edge.

Why it matters: when the sweeps put this hand over a count, the digit under a hole stays in view. The game would draw white
there instead. White is not one of `slots.HAND`'s colours (digits and item pictures have it), so `hand_pixels` counts the
same either way. But `_tinted` and `_beside_hand` look at the digit's pixels that are left showing. Under the real hand, white
over a digit's tinted lower rows would look wrong to `_beside_hand` on the Mac, and would hide fill that `_tinted` relies on.
So the sweeps may pass where the real hand would still let a count be read short.

Wanted:
- a test hand with its white inside, cut from a picture where the whole hand is in view on a plain background, on the Mac
  and on Windows (a collection task);
- the sweeps run again with it, on both;
- any count they then read short fixed, or recorded as a gap.

Found while specifying `2026-12-13-player-shop-rows-read-rows-covered-only-beyond-their-text-and-counts-beside-icons-that-share-the-pointer-s`
(its spec, Risks).
