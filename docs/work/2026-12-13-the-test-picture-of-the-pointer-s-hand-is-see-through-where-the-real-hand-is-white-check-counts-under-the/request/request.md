# The test picture of the pointer's hand is see-through where the real hand is white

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
