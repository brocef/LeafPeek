---
verdict: accepted
judges: 3
---

# Review round 1

Written on 23 December 2026, after the merge, from the reviews' records. Nobody reviewed anything anew for it.

**The verdict is the orchestrator's of that night,** who answered the last review, wrote "No further round is planned" and merged. The last reviewer itself ended with NOT DONE. Its two accepted findings were then mended in
17020e1d, with tests, and no reviewer has read that commit.

## Who reviewed

| What | Where its trace is |
|---|---|
| The first part's code | d88ad935 names it; the reviewer's scripts were kept, its report was not |
| The slots, twice | f7038796 and 353031f3 name them; scripts kept, reports not |
| Later visits, 92c2e0d7 | `spec/review-round-8.md`: seven findings, two blocked |
| The web page and the sold rule, 6f613a3e | `spec/review-round-8-page.md`: nine findings, four blocked |
| Both halves together, b9f56988, by Codex, reading only | `spec/review-round-8.md`, last part: three findings, one blocked |

Rounds 1 to 7 in `spec/` are of the spec and the plan.

## Acceptance criteria

No report goes through them one at a time. This is what the records say:

| Criterion | Evidence |
|---|---|
| 1 to 12, the first part | `tests/test_market_checks.py` and `tests/test_shop_slots.py`, by the plan |
| 13 to 18, later visits | `tests/test_market_later.py`, `tests/test_market_checks.py`, `tests/test_market_seen_before.py` |
| 19 and 20, the web page | `tests/test_market_page.py` |

- Round 1 took out 64 rules one by one, and a test failed each time. The answer to the later visits' review did the same with 48.
- **Made-up shops only:** no real later visit with a hover was in the records.

## Runs of the full tests

87bccb84 on the Mac: 12,201 passed, 156 skipped; the timing tests, 141 passed, 2 skipped.

**Capabilities:** `plugins/market-analyzer` says that a row asks for a hover, that a later visit does not ask again, and that the page shows the stats.
