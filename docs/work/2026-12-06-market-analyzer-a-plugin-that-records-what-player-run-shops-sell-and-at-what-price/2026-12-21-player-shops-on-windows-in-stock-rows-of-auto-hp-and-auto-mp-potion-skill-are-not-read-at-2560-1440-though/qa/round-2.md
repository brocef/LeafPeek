---
verdict: accepted
judges: 2
---

# QA round 2 (the first QA round; numbered after implement round 2)

This is a bug fix, not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner. The Windows session ran scenario 1 on the owner's Windows PC on 2026-12-21:
- **The code:** 4fa9138c, in a throwaway worktree.
- **The recording:** `shop-identical-pages-1`, 2560×1440, 136 pictures.
- **The script:** `tools/investigate/shop_pages.py` from branch identical-pages-look.
- **Checking which code ran:** a small wrapper confirmed `leafpeek` was imported from the worktree. A plain `python -c "import leafpeek"` run from the main tree is misleading, because it puts the current folder first.
- **A comparison run:** main, ab2b8b23, run the same way.

1. **Passed.** Every thumb place now holds, with every row read:

   | Thumb | Pictures at 6/6 | Rows | Counts | Page |
   |---|---|---|---|---|
   | 0 | 20 | aabcbc, all sold | 0 ×6 | 985c75 |
   | 62 | 50 | BCBCBc: rows 1–5 in stock (Auto HP / Auto MP Potion Skill, 1 for 119,998), row 6 sold | 1,1,1,1,1,0 | cb547d |
   | 124 | 27 | BCBCBC, all in stock | 1 ×6 | 6113f5 |
   | 186 | 25 | BCBCBC, all in stock | 1 ×6 | 6113f5 |

   - The fix: "some row not read" in 1 of 136 pictures, and thumb places held 0, 62, 124 and 186 (even steps of 62).
   - Main: "some row not read" in 112 of 136, and only thumb 0 held.
   - The one picture with rows unread is 000133 (rows 3 of 6, BCB???). The pointer's hand is over rows 4 to 6 there, so it is expected.
   - Pictures taken while the thumb is being dragged ("-") also read 6 of 6.
   - The crops' one-column offset found in the spec did not affect the recording: the reader places rows itself.
2. **Not run:** the Market Analyzer's records of these rows. It uses the same reader, so scenario 1's rows are what it receives.

**Not tested:** pictures from a browser. That path is unchanged, a declared non-goal, and is filed as its own item.
