---
verdict: accepted
judges: 2
---

# Review round 2

A fresh reviewer read and played 460bbd71 and 23e006bd against main at cc49f767. The orchestrator, who wrote none of the code, read it too and accepts it.

## The three findings of round 1

They hold as mended. In 162,160 rows over three visits, with removals on page 1, alike rows across its end, growth and shrinking, no check was newly wrong. In 2,000 random shops wrong rows fell from 9,019 to 7,987, and asks rose from 43,005 to 50,387. 24 pieces were newly wrong, and main gives the same wrong check for all 24 once it is told the true number of pages.

Unchanged shops of one to four pages keep every check, with every kind of gap and at 1 picture a second.

## Found, and left as limits

1. **A short gap can end right checks for good** (`later.py:352-357`, `checks.py:208-212`), in shops of five pages or more of which a page was skipped: pages 1 and 3 looked at, the shop out of sight for a moment, then page 2.
   The old sight keeps its count of three pages and speaks against every row past page 1. The pieces ask for one more hover each.
   - A cure was tried: the check is withheld for this visit and not ended. It saved 196 asks and brought 12 more wrong rows in 1,600 shops, so it is left out.
2. **Two half-conditions have no test:** `then <= 1 == alike` (`later.py:142`), and sights compared without their places (`later.py:327`).
3. **Stats stored twice** after a second hover can go to another alike row. Main does this too. The cure tried makes one of two equal pieces ask at every visit.

## Together with `bar-through-box`

The code merges cleanly. 3,434 tests near the two pass, and with the bar read during every hover no piece was newly wrong in 800 shops.

## The final version, 503662ac

All branches of 2026-12-25 together. **Windows:** 16,183 passed and 501 skipped, timing 139 passed and 5 skipped. A run before that had one failure, a browser test that got no answer in 180 s; alone it passed 6 of 6. **Mac:** 16,260 passed and 241 skipped, timing 141 passed and 4 skipped. The browser tests that were skipped there for want of the built library passed afterwards, the one that timed out 4 of 4.
