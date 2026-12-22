---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** Codex, read-only, at a38f98c7 (NOT DONE). The orchestrator read the code, checked each finding and wrote this round. It wrote none of the code.

1. **The hand's pixels can join the icon's cyan and be dropped with it** (`slots.py`, `_beside_blue`). Narrowed: possible by the code, but Codex named no picture that does it. The spec's sweep covers just this, the hand over the real icon with the colour checks alone, at 269,892 places: 12,227 refused before and after.
2. **That sweep is not in the tests.** Accepted.
   - The test of "11" and "15" gives the reader the hand's exact place, so another check can refuse first.
   - The test of the colour check uses the place after the "1" alone, with nothing of the icon around it.
   - **To do:** a test that puts the hand over the whole icon before it is made as Chrome sends it, reads with the colour checks alone (no hand's place given), and requires every refusal of the old rule to stay. A thinned sweep that includes places where the two areas join; say how many do. It must fail when the rule drops every joined area (`HAND_LEFT` 0, and rule 2 of the spec).
3. **Two comments claim too much** (`slots.py`: "is the item's own", "no hand is there"). Accepted: say what is measured, not what is certain.
4. Channel order, integer types, borders, the game's own pictures and `in_plain_view`: no defect.

**Real Chrome:** not checked. It needs a click in Chrome's dialog, so it waits for the owner. If real Chrome blurs the icons more, the rows stay unread, as today.
