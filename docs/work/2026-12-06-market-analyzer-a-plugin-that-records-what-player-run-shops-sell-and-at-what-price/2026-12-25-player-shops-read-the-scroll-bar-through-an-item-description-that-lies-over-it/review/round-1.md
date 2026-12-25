---
verdict: accepted
judges: 1
---

# Review round 1

A review of the code at 2d23a1de. The agent that mended the findings wrote this round, and **the orchestrator accepted it,** who wrote none of the code. What was done is in `implement/round-2.md`.

## The findings

| | Finding | What was done |
|---|---|---|
| 1, significant | `visits.py:383`: when a second picture confirms other rows, the reading of a row that it covers is dropped, against design 8. Six different items, all read, then the last one covered, then all read, then the last one sold from: no sale, where 2 are counted with the bar hidden | Mended (5847f664) |
| 2 | `visits.py:370` and `402`: the time outlives the reading it came from. A sale read at 40 s was stored as at 2 s, when another row had been misread | Mended (5847f664) |
| 3 | The spec did not say that sales are also lost just after the list changes, though all rows differ | The sentence is completed (design 8) |
| 4 | No test noticed `NEAR_THROUGH` loosened from 1.6 to 4 or 10, though round 1 said that each limit had one | A test (14114712), and round 1 corrected |
| 5 | `measure_shop_bar.py`: `--truth` mixed up two folders with the same file name, `--list` stopped at a name that the output cannot show, and it printed subfolders' names, which can be a shop's | Mended (c09e648e) |

Each of 1, 2 and 5 was first shown by a test that failed.

## Not mended here

- **One picture with page 1's bar and page 2's rows** (fault B) has its own item, `2026-12-25-market-analyzer-a-check-is-not-lost-to-one-misread-picture-…`.
- **Two sales confirmed by the same pictures** have one time, that of the earlier one. A part of the visit has one beginning.

## Weighed for the verdict

- With misread pictures, more is counted too many than before this item: 45 items of 259,430, against 34 with today's code and the bar read, and 8 with it hidden. This round's mends did not raise it.
- **Accepted:** these are 2 of 10,000 items, only with 2% of the rows misread, while 6,000 to 8,000 more true sales are counted and far fewer have a wrong time.
- The orchestrator read the code of 5847f664 in full: nothing is counted before two pictures agree on a row, and each waiting row has its own time.
- Windows still runs the full suite on the last code before the merge.

## The final version, 503662ac

All branches of 2026-12-25 together. **Windows:** 16,183 passed and 501 skipped, timing 139 passed and 5 skipped. A run before that had one failure, a browser test that got no answer in 180 s; alone it passed 6 of 6. **Mac:** 16,260 passed and 241 skipped, timing 141 passed and 4 skipped. The browser tests that were skipped there for want of the built library passed afterwards, the one that timed out 4 of 4.
