---
verdict: accepted
judges: 4
---

# Review round 1

23 December 2026. A separate reviewer that did not write the code read ca14bc0e..3d8ccfa8 and ended with DONE. Its two findings were mended in dbf7829a, which the orchestrating session wrote itself: one line of code, a sharper test, and two descriptions. No one else has read dbf7829a. The orchestrating session wrote this round.

## Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| 1 and 2, what counts as a sold and a listed value | Met | `tests/test_market_two_values.py` |
| 3 to 5, both kinds of shop, and no deal without a sold value | Met | The same file, by the criteria's numbers. The reviewer drew six kinds of checked rows at 39 text sizes and 21 widths: no listed price in another player's shop, no overlap |
| 5, `-` takes no other label's room | Met since dbf7829a | It did not hold on 3d8ccfa8. The test now compares every word |
| 6 and 7, large text, sold rows, the settings | Met | The same file, `test_market_groups.py` |
| 8, the page | Met | `test_market_page.py`, `test_market_page_groups.py` |
| 9, the cost to make | Met | `test_market_scroll_overlay.py`, `test_price_command.py` |
| 10, older settings and databases | Met | Its tests; the store and the settings' names, defaults and limits did not change |
| 11 and 12, how often the store is asked, and the hovered row | Met | Their tests pass |

The reviewer broke eight rules in a copy, one at a time, and tests failed each time.

## Runs of the full tests, on dbf7829a

- **Mac:** 12,190 passed, 156 skipped; the timing tests, 141 passed, 2 skipped.
- **Windows:** 11,850 passed, 480 skipped; the timing tests, 139 passed, 5 skipped.
- **11 fewer than before:** the tests tried each choice of what the percent compares with, and that choice is gone.

## For the owner

- **The cost to make a scrolled piece** rests on what shops ask, also in another player's shop. "Only show bid when browsing other shops" names no exception, but the spec wants it so.
- **`-` beside `77, market -`:** the reviewer would keep it. It has a box of its own where other rows have the percent.

**Capability** `plugins/market-analyzer`: it says what the code does; where the cost to make stands was corrected in dbf7829a. **Term** `market-value`: it holds.
