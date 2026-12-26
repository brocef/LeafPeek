---
verdict: rejected
judges: 3
---

# Review round 2: findings on implement round 3

The orchestrator did not accept round 3 until these were mended. The implementer wrote this file from the findings of the review of ca420feb, with what came of each in implement round 4 (b203db7f).

| Finding | What came of it |
|---|---|
| **1. A description at the picture's edge:** the reader takes any hand near the box there. With the box still on row 3 and the hand on row 4 already, rows 3 to 6 and all other pages were forgotten though nothing had changed. | **Mended.** There the same item and the same row must come in two different pictures running, for `moved_from` and `under_mouse` alike. |
| **1b. Does `_under_mouse`, which brings rows back, need the same?** | **Yes, and it has it.** A wrong row could follow: a page turned unseen, with B in its first row, and the hand on the second row already, where B was on the old page. All old rows came back. A test shows it. |
| **2. "No unread row well above":** a row in plain view that never reads turned rule 7 off for all rows below it. | **Mended.** A row whose `covered` is False counts there like one that reads. A row just above the mouse that does not read is still forgotten with it, also in plain view, since another one can stand there now. |
| **2b. With the mouse on the first two rows nothing above can be checked,** so another window over them, with its item under the mouse, takes right labels away. | **Not mended.** It is in the spec's known limits. |
| **3. Two tests in `tests/test_market_deals.py`** passed without the rule they are for, since the unread scroll bar alone refused. | **Mended.** The bar reads in both. The first fails without the rule of shifts, the second without the rule that some row must read both times. |
