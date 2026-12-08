---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Tests for the reader and the items table 30 passed; check-rules and tcw
validate clean.

Belongs to this change:
1. Criterion 3 not met: the coin is found exactly once on the player's own shop window in the recordings captured at full
   pixel size (m0-p2-1366-sharp 480 of 480 frames, m0-p2-dell-2 665 of 741, and others), and the window is read as a
   visited shop with the owner's own character as seller. `own-shop-open` never tested it, since it is not pixel-exact.
2. Wrong reasons: the `names` font has a J and a ")". "Pet Equip Jump Scroll..." stops at the J after a space; the
   capability's gaps should also carry the capital I / lowercase l gap.

Needs a separate change: the font's J after a space (affects every reader of that font); reporting whether the whole list
was seen, which the item's comments ask about but no criterion requires.

Questions 1, 2 and 5 (wrong values from `_row`, `items.shown_anywhere`, the value's form for plugins): no defect.
