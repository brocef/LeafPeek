---
verdict: accepted
judges: 1
---

# Review round 1

**Reviews.** One reviewer on Windows in three rounds, then two fresh ones on the Mac. Each found sales that were made up or lost; all but the cases below are mended, and each mend has a test. The last corrections (a44b5e74) had no fresh reviewer: the Mac session read them, and repeated the reviewers' cases and evenings.

**The same made-up evenings on the branch and on main:**

| | Branch | Main |
|---|---|---|
| One LeafPeek: evenings with too many | 0 of 2,701 | 95 |
| One LeafPeek, rows covered at times | 3 of 578 | 46 |
| Two LeafPeeks | 42 of 1,555 | 70 |
| Sold items found, own shop | 67% | 34% |
| Sold items found, others' shops | 56% | 8% |

**An existing database:** old rows stay identical, main's code opens it afterwards, and a locked or read-only one is handled as before.

**Left as it is, by the owner's decision of 2026-12-27.** One LeafPeek can make up a sale that main did not, only with several stacks of one item:

- the last row of page 1 goes after that page was seen, and before page 2 is looked at for the first time;
- two rows go at once, and the shop loses a page by it;
- a row is covered among alike ones.

**Not tried:** the running game.
