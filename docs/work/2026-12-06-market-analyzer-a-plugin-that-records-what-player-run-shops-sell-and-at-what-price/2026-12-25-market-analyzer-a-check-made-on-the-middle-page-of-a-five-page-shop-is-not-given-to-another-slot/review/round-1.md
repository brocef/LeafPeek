---
verdict: rejected
judges: 1
---
# Review round 1

Reviewed at e1be5255 against main (cc49f767). The reviewer played made-up shops through both and found two wrong checks that main does not give.

## Findings

1. **Blocking: rows that moved up onto the first page** (`later.py:140`). Where the page counts differ, only the first pages were compared, so nothing showed that a row had moved up. In a shop that went from 19 rows to 18, slot 6 got the check of the piece taken out. With seven alike rows, six were wrong.
   **Accepted, mended:** all slots are compared too, and both comparisons must agree.
2. **A shop that really grew from three pages to five** (`checks.py:200`), closed and opened again within 60 seconds, kept its checks at place 93, which was another page by then.
   **Accepted, mended:** no place is kept once the shop was out of sight.
3. **Minor: a check past slot 6 was ended for good** (`later.py:307`), since what the visit had shown kept its old numbers.
   **Accepted, mended:** it gets the new numbers.

The review also found that sums over whole lines hid these, since wrong checks fell elsewhere. They are counted piece by piece now (the spec's section 6).

## Not mended, since main does the same

Five pages, slot 6 taken out, the first visit counts three and the second five: slot 6 gets the old check. The first visit never saw the row that moved up.
