---
verdict: accepted
judges: 2
---

# Review round 1

Two agents that had not built it read the change at 8f873968, one on the Mac and one on Windows; the orchestrator read the mends after it.

- **On the Mac:** 50 random sessions (92,824 drawings) and 47 of shops, with and without the card, with errors in each function: panel, overlay, page, files and database were the same. 6,864 drawings of shops had the page's rows, percents and violet marks.
- **On Windows:** 17 rules broken on purpose, all caught by a test. The page with the Windows letters: nothing overlaps or is cut off at 1,280, 1,000 and 700 pixels.

**Criteria:** all 25 are held by tests, as the reviewers' tables name them: `overview.test.tsx`, `test_overview_parts.py`, `test_market_overview.py`, `test_market_page_groups.py`, `test_progression_overview.py` and `test_overview_in_browser.py`, the last one run in Edge on Windows too.

**Mended after the review** (implement round 2): the rate of a minimised game stands still; a crash or a new start of LeafPeek moves no card; a long error text, or one with half a letter, no longer costs a plugin its drawing; two rules got tests.

**Full runs,** joined with the Debugger off by default and the mends of "What is read":

- **Mac, 2fdffea8:** Python 14,682 passed, timing 141. 14 tests were skipped for want of the built library and run by themselves; one of them had to wait for the right page and was mended. On aba666ec: library 1,016 and 14, plain 747, two builds 102, database 373, containers 62, browser 112 of 114. Of those two, one counted the Debugger among the plugins that start and was mended; the other met a cut connection on a very busy computer. Both passed when run again.
- **Windows:** Python 14,350 passed and the same one failed, which passed after its mend; timing 139.
