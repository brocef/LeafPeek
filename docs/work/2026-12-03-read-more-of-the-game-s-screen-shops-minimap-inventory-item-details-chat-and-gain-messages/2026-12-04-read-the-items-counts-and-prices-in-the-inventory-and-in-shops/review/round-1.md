---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** a separate agent that only read and ran things. It also reviewed `e6b2a79` (EXP goes on when only the level cannot be read), which nobody had reviewed.

1. After a gap with an unreadable level, a wrong level could be accepted and stay. Belongs to `e6b2a79`.
2. In the same case, a level-up could be missed. Belongs to `e6b2a79`.
3. Under a dragged item, 13 was read as 1: **criterion 1 not met**.
4. `learn_pictures.py` kept the first name of a picture that two items share.
5. Most counts of 1000 or more made the item unknown.
6. EXP can still stop when neither the name nor the level can be read. The identity check is older than this change.
7. A window partly below the screen asked for a debug picture, although nothing is broken.

Criteria 2 to 5: nothing found against them.
