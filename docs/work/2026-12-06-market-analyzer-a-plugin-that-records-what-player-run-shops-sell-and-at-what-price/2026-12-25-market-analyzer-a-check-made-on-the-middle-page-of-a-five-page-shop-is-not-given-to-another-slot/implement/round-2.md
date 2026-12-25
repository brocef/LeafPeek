# Implement, round 2

It answers review round 1. Branch `keep-checks`, code in 460bbd71. Not merged.

## What was done

1. **Finding 1** (`later._first_page`): where two visits count the pages differently, a row of the first page keeps its check only if the first pages alone and all slots together give it the same piece.
2. **Finding 2** (`Checks.see`, `Analyzer._check`): no place is kept once the shop was out of sight, another shop was looked at, or no picture came for 2 seconds.
3. **Finding 3** (`Checks._numbered`): what the visit showed before gets the new numbers when places are kept.

The played shops of the review were made failing tests first, in `tests/test_market_number_of_pages.py`. Each new condition was broken one at a time, and a test fails for each.

## Measured

The spec's section 6, piece by piece against main (cc49f767). Shops that keep up to four pages ask and err exactly as on main.

## Tests

`tools/test.py` on 460bbd71 with these documents: 15,893 passed and 241 skipped in the parallel part; 141 passed and 4 skipped in the timing part; none failed. `check-rules leafpeek/` finds nothing, and `tcw validate` has no errors.

## Known limits

Those of the spec's Risks.

## Not tried

The game itself, Windows, and this branch together with `bar-through-box`. The made-up shops had the bar read in every picture, as that branch will do.
