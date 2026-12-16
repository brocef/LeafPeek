---
verdict: rejected
judges: 1
---

# Review round 3

Reviewed at 721bde7 (the changes since b6a51d7) by a separate, read-only agent (the `layout-review3` reviewer). Its verdict:
NOT DONE. The orchestrator checked each finding and accepted all four for this change.

## What the reviewer confirmed

- `forget` on a card folded for want of room does not bring back flicker: the 3-second wait restarts whenever the card
  does not fit, and sweeps of room and lines showed no fold and unfold sooner than about 3 s apart.
- `Placed.opened` is read wherever `more_open` was read before, apart from findings 1 and 3.
- On the normal path an open card never reaches over what lies below or over the band, at 150% too; round 2's sweeps
  were rerun with every card's "N more" open, and once the areas settled nothing met a keep-out area or another card.
- Each of round 2's new tests fails without its fix.

## Findings accepted for this change

1. **With "N more" open, a card whose line count crosses its closed cap changed height with each picture** (blocking).
   The height was held under a key that included whether "N more" was drawn open, which flips with the lines, so the
   3-second shrink never applied: 270, 370, 270... at layout level, and every card below moved with it.
2. **A card the player folded, then unfolded after its room had shrunk, was folded for want of room for about 3 s**,
   because its open heights from before the fold were still held.
3. **The dimmed card with no place at all ignored "N more"**: it drew "N more" while the player had opened it, and held
   its height under a key shared with the open one.
4. **The dragged card's "more lines than 14" condition had no test**: removing it left every test passing.

## What implement must do

Fix findings 1 to 4, each with a test on a controllable clock that fails without its fix.
