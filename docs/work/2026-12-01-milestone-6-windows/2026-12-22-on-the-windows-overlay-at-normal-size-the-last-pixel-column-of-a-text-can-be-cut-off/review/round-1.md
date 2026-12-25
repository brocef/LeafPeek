---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator, who had not built it, read the change and found no fault; so did a fresh reviewer on Windows. No card, button or text moves at 1x, 1.25x, 1.5x or 2x: 48 pixels differ at 1x on the sample sheet, 4 at 1.25x, none above.

**Full runs of both changes together, c2b0032c.** Windows: Python 14,663 passed, 489 skipped; timing 139; 17 live tests with real overlay windows, twice. Mac: Python 14,952 passed, 216 skipped (50 of the new tests need Windows); timing 141; library 1,020 and 14; plain 752; two builds 102; containers 62; database 347 and browser 113. One database file and one browser test ran out of time on a Mac busy with other work; each passed when run again by itself (28 and 13 tests).
