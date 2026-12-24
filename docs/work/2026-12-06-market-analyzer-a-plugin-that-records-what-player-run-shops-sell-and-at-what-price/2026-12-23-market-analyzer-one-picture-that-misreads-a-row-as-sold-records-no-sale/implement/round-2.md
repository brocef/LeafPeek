# Implement round 2: the mend is taken out again

The code of round 1 is taken back. The spec, the plan and the count stay as the record.

## Why

- **The fault was never seen:** 0 misreadings in 325 rows read as sold.
- **The mend lost real sales.** Its review played two orders of pictures, with several pages in the shop (a small letter is a sold row):
  - `ABCDEF`, `ABCDEf`, `ABCDEF`: the F in the last place sold and was cleared, and another F moved up from the next page.
  - `ABCDEE`, `ABCDeE`, `ABCDE` with the last row covered.

  In both, the sale was recorded before the mend and gone after it.
- With a hidden scroll bar the listing and the check could still disagree, which the mend was meant to end.

A real sale that is lost is worse than a false one that nobody has seen. So a row that is seen as sold stays a sale in the listings, as before.

## Checks

The tests of the Market Analyzer and the shops, 6 workers: 3,210 passed, 33 skipped.

## Autonomous decisions

- **Taken out and not mended further,** by the orchestrator after an independent review. The order `ABCDEF`, `ABCDEf`, `ABCDEF` looks the same for a misreading and for a real sale, so no rule can tell them apart.
- **The 24 rows in the owner's records stay as they are.** Nothing stored tells whether one of them is wrong.
