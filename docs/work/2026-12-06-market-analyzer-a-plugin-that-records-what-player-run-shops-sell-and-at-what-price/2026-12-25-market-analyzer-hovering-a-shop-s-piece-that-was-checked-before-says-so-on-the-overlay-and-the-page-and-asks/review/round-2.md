---
verdict: rejected
judges: 2
---

# Review round 2

**Why "rejected":** the form needs a verdict, and the author of the last mend does not accept its own work. No fault is known to be open. The orchestrator decides, in a review round 3 that judges implement round 2.
The second reviewer read the code up to a184da84. The mend of finding 1 (dd6e90ef) came after, and only the agent that wrote it has checked it. That agent also wrote this round.

## What the second reviewer found

- **The four mends of round 1 hold.**
- **900 random games with swapped pieces and 900 without** gave the same database.

### 1. "Checked already" of a piece whose stats had just read as different: fixed

Only the newest picture was asked (`MA/main.py`, `_checked_already`; `MA/hovers.py`, `Numbers.agree`). Fixed in dd6e90ef; implement round 2 tells how.

### 2. An old description in a shop opened again within a minute: a limit

After a page turned with the bar hidden, the sentence can stay while the old description does, though rows of the other page are in sight (`MA/hovers.py`, `_follow` and `_note`). It is in the spec's risks. No code changed.

## The criteria

By the author of dd6e90ef, from `tests/test_market_under_mouse.py` and `tests/test_market_checks.py`, which pass.

| Criterion | Result | Evidence new in this round |
|---|---|---|
| 1 to 7, 9, 12, 13, 15, 16, 18 | met | their tests pass unchanged |
| 8 | met | also when the numbers do not read any more later in the hover, with the row read or covered, and with a check made without a name |
| 10 | met | its tests pass; and an old description does not silence the new page's row. Finding 2 is the known exception |
| 11 | met | also where the row reads later than the stats |
| 14 | met | its test passes: the same pictures with and without what is told. The reviewer's 1,800 games were played before dd6e90ef and not again |
| 17 | met | also once the row reads, after numbers that spoke against the earlier visit's check |

## Tests

`tools/test.py` on the code of dd6e90ef: 15,860 passed and 241 skipped; then 141 passed and 4 skipped; none failed. `check-rules leafpeek/` finds nothing.

Not tried: the game itself, Windows, and pictures from a browser.

## Records

`plugins/market-analyzer` is there and says what the code does. It did not change.
