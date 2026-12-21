---
verdict: accepted
judges: 1
---
# QA round 1

This is a speed change with nothing a player sees, not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner.

**What was checked:** the QA plan's three browser-share scenarios ask that nothing read changes. Each was covered on the owner's own browser pictures, a wider set than a play session would give.
- **Every browser picture:** the implementer read all 546 of the owner's browser pictures (player shops, the inventory, NPC shops) with today's `search` and the branch's. 0 readings differ, and 0 of 697 areas have different placements: 80 with a hand, 617 without.
- **A test on the owner's data:** `tests/test_pointer_browser_search.py` holds a test over a 55-picture sample of the owner's data, which runs where that data is present (it ran in the full run on this Mac). It also holds made pictures of a hand that moves far, of no hand, and of a hand at its outline's limit.

**Not tested:**
- play through Chrome;
- Windows, and a server, where only the tests run.
