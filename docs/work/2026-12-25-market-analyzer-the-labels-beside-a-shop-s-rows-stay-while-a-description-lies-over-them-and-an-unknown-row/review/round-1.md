---
verdict: rejected
judges: 2
---

# Review round 1: findings on implement round 2

The orchestrator did not accept round 2 until these were mended. The implementer wrote this file from the findings of two reviews, with what came of each in implement round 3 (ca420feb).

Both reviews found the labels right in all stored pictures.

| Finding | What came of it |
|---|---|
| **1. A row taken out or put in while it is covered:** the rows below keep the labels of their old places until a row that moved reads, for 3 seconds in the middle and up to 26. Main hid most of these. | **Mended where the open description shows it,** for the labels and the web page in one place (`RememberedShop.moved_from`). In made-up shops 3,012 wrong labels are left of 6,819. What stays is in the spec's known limits. |
| **2. `_description_over_all`:** with the mouse on the first row's last three pixels and a line naming the maker, all six rows turn to `?`. | **Mended.** All labels stay at every height of the first row. |
| **3. `_there`:** `?` past the list's end where the bar or the seller does not read. | **Mended:** the page's rows count only while both read. It costs 5 of 74 `?` in the stored pictures, where a row was there. |
| **4. `shown.page != slots.page`:** no test fails without it. | **Taken out.** Both name the page from the same three fields of the same picture. `not self.slots.read` went too, since all three fields must be read there. |
| **5. `covered.remember`** takes two unread scroll bars for the same place. | **Mended.** It costs none of the 1169 labels in the stored pictures. |
