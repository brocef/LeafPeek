---
verdict: accepted
judges: 5
---

# Review round 3

23 December 2026. Two separate reviewers that did not write the code, one after the other. The orchestrating session read all of the last change itself and wrote this round.

## Who reviewed

| What | Result |
|---|---|
| 7e904e82, the answer to review round 2 | NOT DONE: a visit dated too far in the past made one sale count twice. Two smaller findings. All three mended in 465d3ab2 |
| 465d3ab2 | DONE. Three remarks on wrong clocks and very old databases, now among the limits in implement round 5 |

## What round 2 asked for

1. **A locked database: mended.** Tried with real locks, shared, write-only and exclusive: in 415 random runs visits, listings, sales and slots were those of the runs without a lock, and no drawing failed. In 232 more, no label said anything untrue. When the lock was gone, all came back.
2. **A visit dated later than now: mended.** It speaks against an old check and gives none.
3. **`hurry()`:** it is in `Store._ask` now, and a test fails without it.

## Nothing else changed

- **For dates that never step back,** `Store.sold`, `Store.earlier` and `Store.previous` give the same as before in 6,000 made-up histories.
- **The owner's records on the Mac:** the same sales for all 274 names.
- **Time:** the same with 1,000 visits of 200 sellers.

## Acceptance criteria

1 to 20: their tests pass, as in round 1. The words of criterion 1 were changed since by the item on the two market values: `market -` stands where `market ?` did.

## Runs of the full tests, on 4b75f9b2

- **Mac:** 12,292 passed, 156 skipped; the timing tests, 141 passed, 2 skipped.
- **Windows:** 11,952 passed, 480 skipped; the timing tests, 139 passed, 5 skipped. On a copy of the live database, `Store.sold` gives the same as before for all 1,197 items.

## Known limits

In implement round 5. Two more have items or need none: a lock at the plugin's start (2026-12-23-market-analyzer-records-again-once-a-database-that-was-locked-at-its-start-is-free), and a lock over a whole later visit, which can cost a sale its stats, not its price.

**Capability** `plugins/market-analyzer`: it holds as it is.
