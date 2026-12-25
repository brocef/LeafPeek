# Implement, round 2

Branch `checked-before`, worktree `.claude/worktrees/agent-a7b864d7e183c38e0`. Not merged. It answers review round 1 (`review/round-1.md`), whose four mends are in a184da84, and the two findings of the second reviewer (`review/round-2.md`).

## What was done

1. **The four faults of review round 1** were mended in a184da84. That round tells how.
2. **Finding 1 of the second reviewer** (dd6e90ef): the sentence was said of a piece whose stats had just read as others than the check's, once they did not read any more. Only the newest picture was asked.
   - `UnderMouse` now remembers the item's name, the slot and the check that a number of this hover spoke against. `This row is checked already` and `Checked on an earlier visit` are not said of that check.
   - It is forgotten with another item or another row, 2 seconds after the box has closed, and once `Kept for this row.` is said. A check made since is another one.
   - Where the name does not read, numbers that fit no such piece count too. The description of a page that was turned does not.
3. **A check made late in the hover** (dd6e90ef): where the row read only in a picture whose stats did not, the next picture said "checked already" of the check that this very hover had made. It says `Kept for this row.` now. This was so before without another piece's check too.
4. **Finding 2** is a limit: one sentence in the spec's risks.

## Tests

The tests of finding 1 failed before the code was written. The late check was first seen failing in a trial by hand, and its test was written with the mend.
Each new condition was broken by itself. Those that no test noticed got a test, and were tried again: a test notices each now.

`tools/test.py` on the code of dd6e90ef: 15,860 passed and 241 skipped in the parallel part; 141 passed and 4 skipped in the timing part; none failed. `check-rules leafpeek/` finds nothing.

## What the spec and plan had wrong

- Rule 5 of section 2 asked the newest picture alone. It, section 2a and criterion 8 are corrected.
- Section 1 did not say that a row can read later than the stats. It does now.

## Decided here

- **"The description closes" means 2 seconds after its box has closed,** as for `Kept for this row.` A picture in which the box was only missed looks the same as a closed one, and would bring the fault back.
- **Two pictures that agree with the check, with the row read, end the silence:** they give `Kept for this row.`, as they did before this item.
- **While the sentence is silenced over a row that has a check,** the Market Analyzer says nothing and LeafPeek's own line says what does not read, as before this item.

## Not tried

The game itself, Windows, and pictures from a browser.

## Records changed

The spec and `docs/design.md`. The capability `plugins/market-analyzer` still says what the code does.
