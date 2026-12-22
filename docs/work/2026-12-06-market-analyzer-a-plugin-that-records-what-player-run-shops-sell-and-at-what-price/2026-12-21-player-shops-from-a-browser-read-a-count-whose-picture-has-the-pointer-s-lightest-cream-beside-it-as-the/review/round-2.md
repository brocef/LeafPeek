---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed:** the orchestrator, who wrote none of the code, read round 2's change against round 1's points. Codex reviewed the rule itself in round 1; the rule has not changed since.

## Checks run

- Full run at e3a3dad6, main merged in: passed, exit 0 (the figures are in the merge's combined run).
- `leafpeek/platform/` and the dependencies: no difference to main.
- By the worker, not run again here: a sweep of 1,643,264 places of the hand over the whole icon; the old rule refused 89,744, and all stay refused.

## Round 1's points

1. **The hand's pixels joining the icon's cyan:** not seen at any of the 1,643,264 places. The hand's black outline lies between.
2. **The sweep as a test: answered.** 10,080 places, 2,155 of them refused by the old rule and all still refused. The test fails with rule 2 of the spec, which drops every joined area. Round 1 also asked that it fail with `HAND_LEFT` 0. It does, because the icon's "1" goes unread again: 0 restores the old rule and does not loosen it, as round 1 wrongly supposed.
3. **The comments: answered,** also in the design.

## Criteria

- **1, 2, 3, 5, 6: met,** by `tests/test_shop_in_stock_rows.py`, the unchanged tests of the game's own pictures, and the checks above.
- **4: met** by implement round 1's comparison of 545 real browser pictures: 3,149 counts, no difference. Not run again; the rule is the same.

**Not checked:** real Chrome. None of the real browser pictures shows these two items, and the check on the Windows PC needs the owner's click. If real Chrome blurs the icons more, their rows stay unread, as before.

**Capabilities:** the three gap sentences say what the code does, and that it rests on imitated pictures.
