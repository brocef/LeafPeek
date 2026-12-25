---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator, who had not built it, read the change and found no fault; so did a fresh reviewer on Windows. The fault was shown first with two real programs, which changed places at each of 28 drawings; now they come to rest, a newer one beside an older one too. Two older ones go on, which nobody needs to mend.

**Full runs of both changes together, c2b0032c.** Windows: Python 14,663 passed, 489 skipped; timing 139; 17 live tests with real overlay windows, twice. Mac: Python 14,952 passed, 216 skipped (50 of the new tests need Windows); timing 141; library 1,020 and 14; plain 752; two builds 102; containers 62; database 347 and browser 113. One database file and one browser test ran out of time on a Mac busy with other work; each passed when run again by itself (28 and 13 tests).
