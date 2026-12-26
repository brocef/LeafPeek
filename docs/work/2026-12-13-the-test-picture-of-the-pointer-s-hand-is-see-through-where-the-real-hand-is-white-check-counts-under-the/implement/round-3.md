# Implement round 3

On the Windows PC, 26 December 2026, after QA round 1 (Design 7).

- **Tests first:** `tests/test_pointer_hand.py`, the cut of picture 112 (`tests/fixtures/windows/inventory-item-dragged-over-a-count.png`) and 30 made-up cases. All 31 fail without the mend and pass with it.
- **The mend:** `pointer.DRAGGED`, `AROUND` and `CARRIES`; `hand_over(..., dragging=True)` in `InventoryReader` and in both places of the learner.
- **Over 5,128 stored pictures,** by our own rules and by a browser's, nothing differs but the inventory, and there only counts left unread: 112 by our own rules in 93 pictures, 142 by a browser's in 113. Most are of the pointer's recording, where stacks were dragged on purpose. 41 of those counts are of pictures cut from it, so they are counted twice.
  This was counted before the search beside the window (below), and not again since.
- **The window's sides,** after the review: a hand that is outside the window but for a few pixels was not found, and 554 read as 55 in the last column. `pointer.hand_dragging` looks for it 4 columns left and 16
  right of the window, in the reader, in both places of the learner and in `tools/learn_pictures.py`. A second review went through all 44,298 places of each closed hand: none is missed, and of 3,866 pictures with the hand at a side none reads short.
- **On the Mac** the dragged item stands at the same place: two cuts of a recording of 4 December 2026 (`tests/fixtures/inventory-quiver-dragged-over-11.png` and `-13.png`) with their test.
