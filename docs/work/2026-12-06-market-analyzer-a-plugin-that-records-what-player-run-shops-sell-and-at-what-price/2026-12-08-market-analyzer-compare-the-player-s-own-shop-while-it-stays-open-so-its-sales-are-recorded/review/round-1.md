---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Market Analyzer tests 51 passed; 6 fail with cutting switched off, as the
round says; check-rules and tcw validate clean. Criteria 1 to 5 and 7 to 10 met; 11 and 12 not re-run.

Belongs to this change:
A. (Rejecting.) The "seen twice" rule compares only the places read in both pictures (visits.py, `change(visit.held[1],
   picture)`): picture A with Opal down and Garnet covered, then picture B with Garnet sold and Opal covered, cuts and
   records both sales though neither change was seen twice. Every place that differs from the top view, in either
   picture, must be read in both. The spec has the same hole.
B. (Rejecting.) The capability's Gaps and the spec's Risks say a change made while scrolled away records no sale; it is
   counted once the list is back at its top. They leave out what is missed: rows never shown at the top keep every count
   within a part (stale listings; a sale there only when a cut falls between two sightings), and short lists whose
   scroll bar is not read are never cut. The sale-time change moves times by the length of a long or rejoined visit, not
   "a few seconds".

No defect: the sale-time change elsewhere (stream order uses `seen`), JOIN/LONGEST and rejoined parts, the final part's
comparison.
