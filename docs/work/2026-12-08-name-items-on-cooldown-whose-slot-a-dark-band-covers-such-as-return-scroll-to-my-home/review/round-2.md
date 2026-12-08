---
verdict: accepted
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer). Round 1's finding is fixed: Magic Potion 96 under the band reads 96 with no
pointer; 1,805 placements of 1 to 19 pointer pixels on the digits of every two-digit kept picture gave 1,760 None, 45 the
right count and no wrong count. The path without a band is untouched. `tests/test_cooldown.py` and
`tests/test_inventory.py` 33 passed.

Belongs to this change: nothing. Separate, minor (also in round 1): under the band, a stray pure-black pixel on the second
digit gave 9 for 96, which the same pixel without the band does not; the pointer's outline could do this only if its other
colours stayed outside the 8 columns checked. Noted on the item for a test on a real capture.
