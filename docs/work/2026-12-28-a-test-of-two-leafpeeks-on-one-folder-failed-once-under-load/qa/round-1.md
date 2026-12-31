---
verdict: accepted
judges: 1
decided-by: the owner (standing rule, 2026-12-13)
---

# QA, round 1

The QA plan has nothing to try by hand: only tests change.

| What should not have changed | Result | Evidence |
|---|---|---|
| A second `leafpeek run` on the same folder is refused with its sentence | passed | The test compares the whole sentence and the end with 1. Run 30 times just now beside the tests of `run.rs` that start plugins, at a load of 22: 30 passed |
| A new start right after the first one has ended works | passed | The same test, the same runs |
| Windows | passed | Whole run on c263d6fd2: 1,608 passed, 0 failed. The one line added afterwards (5de596437) has not run there |

The request's two wishes hold: a start that ends early shows its errors, and the cause is found. It was the test, so a player who restarts LeafPeek does not meet it.
