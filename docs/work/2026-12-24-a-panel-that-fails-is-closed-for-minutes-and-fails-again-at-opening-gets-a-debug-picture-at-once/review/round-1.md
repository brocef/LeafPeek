---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator, who had not built it, read the second version at bb4161c9 and found no fault. A fresh reviewer on Windows wrote the rule a second time in another way: no difference in 60,000 random sequences with two panels. Of 16 mutations two showed gaps in the tests; both have a test since c56916d2.

**Full runs of bb4161c9.** Mac: Python 14,935 passed, 165 skipped; timing 141; library 1,020 and 14; plain 752; two builds 102; database 375; containers 62; browser 114. Windows: Python 14,596 passed, 488 skipped; timing 139. After it came only two tests and records: 145 near tests passed on both computers.
