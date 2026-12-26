# Implement round 3

On the Windows PC, 26 December 2026, after QA round 1 (Design 7).

- **Tests first:** `tests/test_pointer_hand.py`, the cut of picture 112 (`tests/fixtures/windows/inventory-item-dragged-over-a-count.png`) and 30 made-up cases. All 31 fail without the mend and pass with it.
- **The mend:** `pointer.DRAGGED`, `AROUND` and `CARRIES`; `hand_over(..., dragging=True)` in `InventoryReader` and in both places of the learner.
- **Over 5,128 stored pictures,** by our own rules and by a browser's, nothing differs but the inventory, and there only counts left unread: 112 by our own rules in 93 pictures, 142 by a browser's in 113. Most are of the pointer's recording, where stacks were dragged on purpose. 41 of those counts are of pictures cut from it, so they are counted twice.
- **Not known:** whether a dragged item stands at the same place on a Mac. No recording was looked at for it.
