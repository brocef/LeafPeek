---
verdict: accepted
judges: 1
---

# Review round 1

23 December 2026, after the merge. A separate reviewer that did not write the code read 627948df, and judged it as it stands in dbf7829a, with the later items on top. The orchestrating session wrote this round.

## Acceptance criteria

- **1 to 9: met,** by `tests/test_market_row_values.py`. The labels' words were changed since by the item on the two market values, and the tests with them.
- **10: met.** `look.json` is not in the commit.

The reviewer broke four rules in a copy: a sold row passed over, counted as a deal, given the own last price, or drawn in the plain colours. A test failed each time.

## Findings

1. **Small, a known limit** of `leafpeek/helpers/covered.py`: the scroll bar is unread in two pictures, five alike sold rows are covered, and the list moves by one. The row that is now for sale then keeps the dark label. With the bar read once in between, the label goes. Left as it
   is: Codex had named the same limit when it read the spec.
2. **One picture misread as sold** turns a label dark for that picture only.

**Codex's other point on the spec,** a seller's older listing that counts again once their newest visit shows only a sold one, is settled by the item on the two market values: its criterion 2 says what counts then.

**Capability** `plugins/market-analyzer`: it says that a sold row has its label.
