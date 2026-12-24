---
verdict: accepted
judges: 1
---

# Review round 1

Two independent reviewers in turn, neither of whom built it.

- **The first** read 2ef5a1a8 and compared 3,000 random steps with `main`: no other answer in any read. One thing to mend before the merge: with no room for temporary files nothing could be read. It is mended, with the smaller points and two older faults.
- **The second** read 316b68b6: nothing to mend before the merge. 2,500 random steps with two stores on one database gave the same as a fresh reading. What sold is the same in 3,000 of 3,000 ordinary comparisons with `main`.

Full runs at 316b68b6: on the Mac 13,002 Python tests passed, 158 skipped, and 141 timing tests; library, plain, builds, database, containers and browser all passed. On Windows 12,662 passed, 482 skipped, and 139 timing tests.

Can wait:

- An error between the database's commit and the sums in memory would leave the sums stale (`store.py`, `Names.write`). No input is known that raises there.
- While a second LeafPeek records into the same file, each of its writes makes this one read all visits again: right, and as slow as before.
