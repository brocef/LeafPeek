---
verdict: accepted
judges: 1
---

# Review round 1

Two independent reviewers in turn, neither of whom built it.

- **The first** read 41f44ac6 and found two things to mend before the merge: a name that was taken away never came back, and the slot under the mouse was remembered over pictures without a description. Both were mended, with four smaller points and the missing tests.
- **The second** read the mends at 3efb821f: none is wrong, and none opens anything new.

Can wait:

- In a browser's picture a name that was taken away can still come from a learned picture (`leafpeek/tables/seen.py`, `_names`). It needs one of five items whose picture does not ship. To be mended with the next change.
- A learned picture that was marked as shared before this change stays without a name, also where the tab would tell the two items apart. It gives no wrong name.
