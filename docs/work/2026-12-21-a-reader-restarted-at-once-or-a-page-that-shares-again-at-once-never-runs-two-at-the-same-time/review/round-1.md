---
verdict: accepted
judges: 2
---

# Review round 1

The orchestrator, who had not built it, read round 2 and found no fault. A fresh reviewer on Windows had six findings on round 1: four are mended in code or tests, two by saying exactly what is promised. Of the 7 new tests that drive the real page in a browser, 6 failed on the old page.

**Full runs of 90a56282.** Mac: Python 14,963 passed, 216 skipped; timing 141; library 1,020 and 14; plain 752; two builds 102; database 375; containers 62; browser 114. Windows: Python 14,674 passed, 489 skipped; timing 139. The browser's real window chooser was not tried: it asks the system for permission.
