---
verdict: rejected
judges: 1
---

# Review round 4

Reviewed at e62b265 (the changes since 721bde7) by a separate, read-only agent (the `layout-review4` reviewer). Its verdict:
NOT DONE. The orchestrator checked each finding and accepted all three for this change.

## What the reviewer confirmed

- Round 3's reproductions hold steady: the card whose lines cross its cap keeps 370 (310 through the screen), and the
  card the player folded opens at 2.0 s at 6 lines, as a fresh layout places it.
- No card folds and unfolds sooner than 3 s apart in the flicker sweeps. The few quick shrinks left are the held height
  cut back to the place found when a card above grows, which the spec asks for.
- The cut-back never makes a card shorter than its closed height at that cap, and never puts it on what lies below.
- Round 3's overlap sweeps give the same result as before: once the areas settle, nothing meets a keep-out area or
  another card, and nothing is dimmed.
- Each of round 3's new tests fails without its fix, apart from finding 3 below.

## Findings accepted for this change

1. **With "N more" open, the closed height from before it was opened stayed held with no time limit** (blocking). The
   height is now kept only under the open key, but `_fit` still judges by the closed one, and nothing kept that key any
   more, so its 3-second shrink never ran. In one column the card was folded for want of room for 3 s for no reason; at
   1366 x 768 it moved to the second column and stayed there.
2. **Reopening "N more" showed an open height from long before for 3 s** (450 tall where 370 was right). This was
   already so in round 3; the fix for finding 1 cures it.
3. **Nothing tested the dragged path's dropping of open heights when the card is folded**: removing it left every test
   passing.

## What implement must do

Fix finding 1 by dropping the height held under the other "N more" key whenever one is kept, and add tests for findings 1
to 3 on a controllable clock, each failing without its fix.
