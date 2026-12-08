---
verdict: accepted
judges: 3
---

# Review, round 3

Separate read-only reviewer (tcw:reviewer); `tests/test_market_analyzer.py` 19 passed, and `compare` run by hand on
the cases below.

- Round 2's finding is fixed: two stacks of 10, then a sold row and a stack of 5, gives 15 (sold row showing 0 or 10).
- The scroll case still counts nothing (two stacks of 4, then one).
- No sale is invented when an already-sold row stays and a stack is missed (3 rows before, 2 now).
- The spec and `compare`'s description agree with the code.

Belongs to this change: nothing. Every acceptance criterion was met in round 1's review, criterion 10 as recorded
there; rounds 2 and 3 changed only the sale rules, with tests.

Separate, rare, all needing a visit that missed a row or a stack added between visits: a sold row standing in for a
missed stack; turning the plugin off and on quickly while a shop is open. Noted on the player-shop reader part, whose
knowing that the whole list was seen would settle them.
