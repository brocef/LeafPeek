---
verdict: rejected
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer). Market Analyzer tests 54 passed; check-rules and tcw validate clean. Round 1's
finding A is fixed for its case (probes 1 and 2 give no sale; three rows with a moving cover give no cut); finding B is
fixed except as below. The stricter rule loses no real sale in ordinary use, only delays some (pointer resting on the
selling row).

Belongs to this change:
C. (Rejecting.) A place not read in the top view (None, the pointer over it when the shop opened, or in both pictures of
   a cut) takes its first reading without confirmation, so one misreading there, followed by the right count seen twice,
   records a made-up sale (probes N1 to N3, scratchpad/r2/probe_r2.py). A newly read place should need the same
   two-picture confirmation as a change.
- The Gaps, the spec's Risks and QA scenario 2 say only a misreading seen twice can make up a sale; untrue until C is fixed.
- Minor: the Gaps' "a row replaced by another records no sale" leaves out that the whole part goes uncompared (a sale
  elsewhere at that moment, or every sale if sold rows close up); and the pointer over the bar as a reason it is not read.

Needs a separate change: none.

The owner's rule on review gates: this is the second rejection; round 3 is the last before the remaining findings go to
the owner.
