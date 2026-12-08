# Learn items that reach over their slot's frame or have see-through edges, such as Cranberry Sauce

Requested by the project owner on 2026-12-08: "I just did two captures using the new system of an item that is not being
identified correctly in my inventory" (capture-20261208-110214, with the description shown by the delayed Capture, and
capture-20261208-110218, without it). The item is Cranberry Sauce (Use tab, a time-limited item with a clock).

## What and why

LeafPeek learns an unknown item's picture when its description is shown, but never learned Cranberry Sauce. Two causes:

1. A see-through pixel at the edge of the item, inside the compared part, darkens the slot's colour in the inventory and
   the description's own colour in the description, so the exact comparison failed on 1 pixel of 161.
2. The item reaches over its slot's frame (its black outline on the left, its shadow below), which the learner took for
   something covering the slot, so the picture was never recorded.

## Product changes

- Such items are learned from their description like any other.

## Assumptions (made without asking)

- The fix is in the learning, not in the fingerprint, so every picture learned before keeps its name.
