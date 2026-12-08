---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). tests/test_player_shop.py 60 passed; check-rules and tcw validate clean.
All eight criteria met as written; seller, title, rows and scroll bar identical before and after on all 1,151 frames
showing the window (compared by hash). Covers in the ink's own colour never gave a wrong reading; covers on the outline
change nothing; the one-step blue match is no more fragile than the rows' exact colours, and is stated.

Belongs to this change:
A. (Rejecting.) The title's white box continues past the area read (still white at window column 517; the area ends at
   509). A long title whose word space (4-5 columns) falls at columns 507-511 leaves the last two columns empty, so the end
   check passes and the words before the space are read as the whole title (17 of 17 shifted placements gave a prefix).
   The record's "a text that reaches the end of its box is left unread" is untrue for the title. Fix: any ink in the last
   7 or more columns of the title area counts as reaching the end (or read to the box's real end), with a test.
- Minor: the long edited line in docs/capabilities/reading/player-shops/description.md.
- Criterion 7: 2 of the 14 failing tests failed on a missing constant, not their assertion; round 2 should say so.

Needs a separate change (filed): checking where text should start (title at column 20, seller centred) to narrow the
background-colour cover gap; the same word-space reasoning in other readers' end checks.
