---
verdict: rejected
judges: 1
---

# Review round 2

Reviewed at b6a51d7 (the changes since f6813b1) by a separate, read-only agent (the `layout-review2` reviewer). Its verdict:
NOT DONE. The orchestrator checked each finding: findings 1 to 3 are accepted for this change; findings 4 and 5 are not.

## What the reviewer confirmed

- Round 1's fixes are right, apart from finding 1 below: a card never takes a column too narrow for it; an open "N more"
  stays where it was clicked and stops above what lies below; the 30 buttons are shared through the screen; reports use
  the screen's clock.
- Each of round 1's new tests fails without its fix, except the no-room fold test (finding 2).
- No loop of folding, unfolding and folding again was found. A card's fit depends only on what was placed before it.
- At 150%, all six cases were checked at 0, 1, 2, 4.5, 8 and 20 seconds, with "N more" closed and with every card's
  "N more" open. Once the areas settled, nothing met the band, the minimap's cut or any area, and nothing overlapped.
- Round 2 changes no platform code. The pointer calls are still reads only (design section 2).

## Findings accepted for this change

1. **A card folded for want of room could stay folded for as long as the shortage lasted, even when it would fit at
   fewer lines.** While folded, only its folded height was kept, so the 3-second shrink of its open height never started.
   It "fitted" again only once the room grew back to its old full height. Reproduced: a 300 × 768 picture, the card above
   grows at 1 s, and the card below is still folded at 60 s, while a fresh layout places it open at 6 lines.
2. **The 3-second automatic unfold was not tested.** With the wait removed, every test still passed. Untested: the unfold
   3 s after room returns, the wait starting again when room is lost, the chip path, and a title bar with no place.
3. **"Fewer ▴" was drawn with nothing to fold.** A card whose lines dropped to what it shows closed, after the player
   opened "N more", kept a useless button, and the button's height could cost it a place.

## Findings not taken in this change

4. **A card's line cap looks only at the column's end, not at an area in the middle of the column.** This is the spec's
   rule as written ("from where the card starts to the column's end"). Trying fewer lines above such an area is a
   placement rule question for a separate change.
5. **The Mac's button count** (LeafPeek's own buttons and the plugins' 30 make about 47 button windows). A choice for the
   owner, not a defect here.

## What implement must do

Fix findings 1 to 3. Each new test for the 3-second unfold must fail when the wait is removed from `_fold_for_room`.
