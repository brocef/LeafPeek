---
verdict: accepted
judges: 2
---

# Review round 1

**Who reviewed:** an independent, read-only agent that did not write the code judged round 1's code (94762b9d): DONE, nothing blocking. The orchestrator read all of the code, decided on the findings, checked round 2's changes, and wrote this round. It wrote none of the code.

## Checks run

- Full run on e92cdf38, the branch with main merged in (`tools/test.py`): 8552 passed, 154 skipped; the timing tests 23 passed, 2 skipped; exit 0.
- The reviewer's own trial: 3,500 made-up shops, measured with the Mac's font, at text sizes 0.6 to 2.5, scales 1 and 2, prices up to 2,147,483,647, descriptions open or not, and settings on or off. No label overlapped another, left the area or covered a row.
- From implement round 2, not run again here: `npm test`, 426 and 6 passed.

## Criteria

- **1 to 9, 11, 12: met.** Each has a test in `tests/test_market_row_values.py`. Those on places and widths rest on the plugin's counted widths, which criterion 10 checks against the real ones. The trial above covers overlaps and edges with the Mac's own widths.
- **10: met,** on the Mac. Windows widths were not measured; the spec names this as a risk.
- **13 to 16, 18: met,** by the tests of the page's data.
- **17: met.** In round 1 only the page's text was searched. Round 2 added 12 tests that run the page's real script, names holding HTML included.
- **19: met.** The difference to main for `leafpeek/platform/`, `pyproject.toml` and the two `package.json` files is empty.

**Not checkable here:** the running game, Windows, and the page in a real browser (the dedicated Claude browser was not connected). The QA plan covers the game and the page.

## Findings and decisions

1. **A second shop's rows can stand under the first one's name for up to 2 seconds.** Reproduced, and older than this change. Filed as an item of its own: `2026-12-21-market-analyzer-a-shop-opened-within-2-seconds-of-another-…`.
2. **A shown price is not always stored.** The spec said it was. Corrected in round 2, in the spec and everywhere else that said so.
3. **What the page draws had no test.** Added in round 2.
4. **The comment on `LETTER` was out of date.** Corrected in round 2.
5. **The rule "equipment or a shared name" is written in three places.** Left as it is: each needs a different answer, and the equipment item will change this code.

## Capabilities

`plugins/market-analyzer`: its description and gaps say what the code does, equipment and large text included. No taxonomy term changed.
