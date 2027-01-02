# Step 2: the planted faults, and why some cannot be noticed

Small changes, made one at a time by a script: a comparison turned, a part of a condition or a column left out, a number one higher or lower, a group or an order changed, `sum` for `max`. Lines are those of the files at the end of step 2.

| File | Planted | Left at first | Left now |
|---|---|---|---|
| `plugins/market_analyzer/store/days.ts` | 643 | 220 of the first 634 | 33 |
| `plugins/test/market-old-rows.ts` | 187 | 10 | 10 |

None of those left changes an answer.

## What the 220 led to

The cases by hand and the 3,000 stores by chance said too little: the latter look only whether a sum is too high. So `plugins/test/market-days-model.ts` reckons every sum a second time, with loops over plain objects and without SQL, from the words of the spec.
`market-days-second.test.ts` holds the tables against it row by row, after each day of 1,200 small stores made by chance. Both agreed from the first run, and in 12,000 stores too. It noticed 181 of the 220, and two more once its shops met more often. New cases by hand noticed the others that touch a rule:

| Place | Change | Noticed by |
|---|---|---|
| `due`, line 166 | many visits on one date count as many dates | "many visits on the newest date are one date" |
| line 140 | an opening in the next day's first moment is forgotten too | "an opening is forgotten up to the last second of the day" |
| line 91 | the lower of two numbers of rows counts | "three, of which a later look without the seller shows ..." |

**The rule for a wrong clock came after these** (a visit dated before a day that is summed up). Nine faults were planted in its condition by hand, among them each part left out, `<=` for `<`, and 39, 41 and 0 for 40 days. All were noticed by "a clock that was wrong" in `market-days.test.ts`, or by the cases before it.

## Left in `days.ts`

- **`select 1` is `select 2` or `select 0`** inside `exists` (lines 41, 65, 66, 125, 145, 151; twelve changes). Only whether there is a row counts.
- **`min` for `max` at the quarters** (line 44, two). One row alone has that place, and the others are null.
- **Where a day begins** (line 90, three). Days are done oldest first, so nothing older is there.
- **The day left out for sold rows** (lines 60 and 64, two). Later visits are then counted on both sides: what the day showed at most, less what later ones showed. Where a later one showed more, both give 0 or less, and nothing is written.
- **`rows > 0` of sold rows** (lines 60, 64, 70, six). A row that counts 0 adds 0, and what comes to 0 is not written.
- **`distinct`, and titles that are null** (line 71, two). The next part takes the highest of each group, and null is equal to nothing.
- **`union` for `union all`** (line 77, one). Shops with a seller and titles are never the same row.
- **`max` for `sum` of pieces** (line 92, one). Of a shop, item and price for one only the noticed sales have pieces, and they are one row.
- **Visits without a world** (line 130, one). No world has the number null.
- **The rule for a wrong clock** (line 180, two). A later day that may be the day itself is the same question, since the day itself stands beside it. And one such day is as good as two.
- **The order of the days** (line 157, one). SQLite sorts for `union` anyway. The order stays written, since nothing promises that.

## Left in `market-old-rows.ts`

- **The row's number and the visit's change places** (lines 13, 21, 22, 23, four). They are the same number.
- **An order left out or shortened** (lines 14, 19 to 23, six). SQLite reads these tables in that order anyway. The order stays written for the same reason.
