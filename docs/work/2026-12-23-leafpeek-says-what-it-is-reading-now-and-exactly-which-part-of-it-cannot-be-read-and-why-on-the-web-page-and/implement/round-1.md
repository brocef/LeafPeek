# Implement round 1: step 1, the item under the mouse

Branch `say-why`, worktree `.claude/worktrees/say-why`, built on f601c64c. Not merged. Steps 2 to 4 of the plan are not built.

## Autonomous decisions

Decided by the orchestrator on 2026-12-24, after the review of the spec, and not by the owner:

1. **A row remembered from before the hover does not count.** The review made five shops in which it stores a wrong price. The spec's section 1 has the conditions for a later item.
2. **The overlay has a line only when something is missing.**
3. **Steps 2 to 4 are smaller.** Plugins get nothing new to send, and the Progression Tracker stays as it is.

Decided while building, open to a change:

4. **The section always has its place,** also without a shop. The spec had let it come and go. The web page closes every row that the player opened when a part changes its place (`docs/plugins.md`).
5. **`page_unknown` says to hold the mouse on the right end of the row.** The spec has the counts.
6. **Some sentences are worded more carefully** than the first draft's, so that they stay true after the box has closed, and over the player's own inventory.
7. **"Can't price …: its stats were not read" is gone;** the new section says it. "Its description was not read in full" stays, since it says why there is no verdict.

## What was built

1. **`hovers.py`:** `Places` says beside its ties `why` there is none, the row `found`, and whether it is `sure`. Its ties are worked out as before.
2. **`under_mouse.py` (new):** the words, and what stays or goes from picture to picture.
3. **`main.py`, `page.py`:** the section on the page, and the overlay's line in the group `checks`.
4. **`tools/count_hovers.py` (new):** counts the reasons in a folder of a browser's pictures.

`visits.py` and `checks.py` are not touched.

## The 495 pictures

**Checks and storage are the same before and after,** compared between a copy of 97fb5bc6 and this branch: every tie, and every row of the five tables.

| | As recorded | Each picture twice |
|---|---|---|
| Hovers that made a check | 1 | 39 |
| Rows stored in `checks` (a piece hovered again is one) | 1 | 26 |

**The reasons,** as `tools/count_hovers.py` counts them. A hover is one item over the same rows.

| In other players' shops | As recorded | Each picture twice |
|---|---|---|
| `kept` | 1 | 18 |
| `row_covered` | 4 | 22 |
| `row_unsure` | 0 | 10 |
| `edge` | 0 | 8 |
| `page_unknown` | 0 | 8 |
| `stats_unread` | 0 | 2 |
| `mouse_moved` | 12 | 0 |
| no reason | 61 | 10 |
| **All** | **78** | **78** |

- **As recorded, most hovers have one picture only,** so nothing is said.
- **The 10 without a reason, seen twice:** in 6 the row was checked already, 3 are descriptions that stood there before the rows changed under them, and 1 is over rows of other items.
- **Of the 39 checks** 25 are told as kept with the picture that makes them, some of them twice for one hover. 9 came while the next item was under the mouse, and 1 after the mouse had moved on to other rows. 4 are of no slot, since the page was not known, and give `page_unknown`.
- **In the player's own shop** 41 of 43 hovers have no reason. Most are over the own inventory.

**Speed:** the plugin's drawing takes 0.46 to 0.50 ms a picture (median of 990), and took 0.45 to 0.49 before.

## Tests

| Command | Result |
|---|---|
| `pytest -n 6` on the Market Analyzer's files, the new ones, and those of the web panel, picture rate, privacy, Debugger, rules, slots, sleeps, and the built app | 2,283 passed |
| `npm test` at the root | 978 and 14 passed |
| `check-rules leafpeek/`, `tcw validate` | nothing found |

- **Seen failing:** 38 rules of `hovers.py`, `under_mouse.py` and `main.py` were broken one after another. The new tests noticed 37. The one left is the guard that `kept` goes when the row counts as checked no more: no shop was found that reaches it, since the whole list is forgotten first.
- The full suite was not run.

## What the spec and the plan got wrong

- **`edge` over the inventory beside the shop.** The first rule gave it for any row of the same name. The pictures showed two such hovers in the player's own shop. An edge moves a box only up and to the left, so now only rows level with the box or below count.
- **`steady.py`** is not needed: with no wait of a second, nothing is left that another plugin could use.
- **`web/library` changes after all:** its test of this page counts the sections, and `built-from.json` holds that test's sum. The app itself is the same.

## Records changed

`docs/capabilities/plugins/market-analyzer`. The others in `capabilities.yaml`, and the term `unread-part`, belong to steps 2 to 4.

## Open

- **A row that was never read can still be the item's,** as far as anybody knows. So over the player's own inventory on such a row the section can ask to move the mouse, for nothing.
- **A better first hint:** the right end of the row reads the row at once in most pictures. "Hold the mouse on an item" could say so from the start. It rests on one evening in Chrome.
- **The words were not seen in play.** The QA plan is in the spec.
- For items of their own: the two mends.
