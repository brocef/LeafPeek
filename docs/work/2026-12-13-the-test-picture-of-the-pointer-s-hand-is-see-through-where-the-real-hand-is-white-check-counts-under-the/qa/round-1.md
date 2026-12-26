---
verdict: rejected
judges: 2
decided-by: the Windows session, with the Mac session's agreement
---

# QA round 1

On the Windows recording `pointer-hand-windows-1` (360 pictures, 26 December 2026, code of 764a0f28).

- **Criterion 11, met:** `tools/cut_pointer_hand.py --check` finds the open hand 117 times and the pointing one 95 (20 needed each). Every form of the hand is one of the pictures. The one shape it calls new is an item, Pet Food.
- **Criterion 7, on this recording:** in 29 pictures the hand's white lies in the place of a count's next digit, in the inventory. All 29 counts are left unread, none is read short. An NPC shop's counts were not dragged over.
- **Rejected for one count of 3,583:** in picture 112 "Arrows for Crossbows" reads 2 instead of 23, and the engine passes it on. No hand lies there: the item being dragged, which the game draws see-through beside the closed hand, covers the 3. The spec's Risks named this and took the older checks to handle it. They do not.
- **The Mac's recordings** hold no such count (30,413 looked at there by the Mac session); whether any shows a dragged item over a count was not looked at.
