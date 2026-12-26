---
verdict: rejected
judges: 1
---

# Review round 1

Two reviews read round 1's code. The author of the change wrote down their findings here, and what was done about them in `implement/round-2.md`. The orchestrator did not accept the change until these were mended.

## Findings and what was done

1. **The rule was slow for a row without an item number.** `None in range(...)` compares it with all 10,000 numbers, about 0.09 ms each time. 9,000 rows took 1,051 ms where they took 20 ms. **Had to be mended, and is.** A test counts the comparisons.
2. **"Price, each" stood above stacks** on the card on the Overview and in "Newest listings", and a sold row that says 1 had no note (goal 5). **Mended:** `Price, each or stack` when stars are in the table, and the note `a whole stack`.
3. **Two old sales at one price counted twice** (`Store._stacks_sold`): sold stacks of 700 and of 500 gave 4. No figure uses this number. **Mended:** they give 2.
4. **Rules without a test:** `Rows.unsure`, the server and the finished visit in `_stack_was`, and the "SOLD" cell of a sold stack. **Tests added.** Each was seen to fail with its rule broken in a copy.
5. **A comment said that a sold stack never tells how many it held.** Of 50 sold stacks recorded on the owner's Windows PC, 40 show a full stack, 7 show 1 and 3 another number. **Corrected** in the code, the design and the spec, and every form is tested.
6. **Limits that the spec did not name:** two stacks on different pages of the own shop, a stack sold and replaced between two visits, and a row without an item number. **Written down** under "Known limits". The code stays as it is.

## Checked on the owner's Windows PC

1,197 names and 50,144 values, before and after round 1's change. 579 values differ, all of the 8 throwing stars there.
