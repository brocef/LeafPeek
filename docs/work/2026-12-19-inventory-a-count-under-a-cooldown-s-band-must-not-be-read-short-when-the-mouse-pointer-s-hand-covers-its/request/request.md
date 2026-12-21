# Inventory: a count under a cooldown's band must not be read short when the mouse pointer's hand covers its next digit

In LeafPeek's own capture, an item on cooldown has a dark band over its slot, and its count is read under the band. When the mouse pointer's hand covers a digit after the first
ones, the count can be read short: 96 as 9, or 554 as 5. A wrong count is worse than none (design 6.4, "Never guess").

- **Measured on 2026-12-19:** wrong in 588 of 76,290 made-up places of the hand, over five banded slots. No recording is known to show it.
- **Why:** `slots.count` (`leafpeek/builtin/slots.py`) is given the hand's mask, but under a band it asks only whether the place after the last digit has pixels in the hand's colours. The
  hand is white inside, and that is not looked for.

## Wanted

- Under a band the hand's mask counts too, as it does without one. A count whose next digit may be hidden is not read.
- Every count that is read rightly today, with no hand near, is still read.

## Origin

Found by the work on `2026-12-18-name-an-item-under-a-cooldown-in-a-browser-s-pictures-such-as-return-scroll-to-my-home` (its spec, Risks).
