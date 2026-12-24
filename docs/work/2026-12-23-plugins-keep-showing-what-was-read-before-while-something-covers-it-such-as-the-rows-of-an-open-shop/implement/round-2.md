# Implement round 2: a page comes back with one row

Branch `covered-rows`, worktree `.claude/worktrees/covered-rows`. Not merged. It mends the findings of a code review of round 1, and loosens one rule.

## Autonomous decisions

Decided by the orchestrator on 2026-12-24, after measuring, and not by the owner:

1. **One row that agrees, and none that differs, brings back the whole page** for 60 seconds after the page's newest reading. After that it speaks only for itself and the rows above it, as before. Some wrong rows are accepted for it, since they are marked.

Decided while building, open to a change:

2. **A gap is time in which the helper was told nothing,** not time between two new pictures. The host tells of a state every tenth of a second, also while no new picture comes. So this meets a plugin that asks only while a shop is open, and costs the Market Analyzer nothing. Going by new pictures loses 39 more rows on the stored pictures.
3. **`tools/count_remembered.py` tells the plugin of the last picture again** until the next one, as the host does. Before, it told of nothing between two pictures, which now looks like a gap.
4. **"Left" is wide:** another page or no shop in sight, a picture in doubt, a gap, or a covered seller. `RememberedRow.left` says it, and the web page marks such a row at once.
5. **The minute counts from the rows that wait,** not from one that was read again since. Else a row read a second ago would vouch for the others, last read much earlier.
6. **With the seller covered** a page that was left comes back by the same rule. Before, all its rows were shown, however old.
7. **Rows read without the bar** wait too, if they were left before the bar names their page.

## What was built

- **`leafpeek/helpers/remembered.py`:** the rules above, and the item under the mouse is a sign only where it stands once on the page.
- **`main.py`:** `_covered` marks a row with `left` at once. Nothing else of the plugin changed, and `checks.py` was not touched.
- **`tools/count_remembered.py`:** decision 3.

## The 495 pictures

Counted by `tools/count_remembered.py --apart 3` on the pictures themselves.

| | Kept | Lost | Lost, seller never reads | Wrong | Cannot tell |
|---|---|---|---|---|---|
| Other shops (53), round 1 | 123 | 8 | 13 | 0 | 12 |
| Other shops (53), now | 129 | 2 | 13 | 0 | 11 |
| Held apart (26), round 1 | 85 | 37 | 0 | 0 | 23 |
| **Held apart (26), now** | **119** | **0** | **0** | **0** | **26** |
| Own shop, round 1 and now | 118 | 3 | 0 | 0 | 0 |

- **Together:** 248 kept and 2 lost, instead of 208 and 45.
- **One row less in "cannot tell"** is the price of the rule for the item under the mouse.
- **If a gap went by new pictures:** 236 kept and 14 lost, and in the own shop 91 and 30.

**Stored and drawn are the same,** before and after, and with a helper that makes rows up: visits 73, listings 556, sales 1, checks 1 and slots 550, equal row for row, all that is drawn on the game, and what `tools/count_hovers.py` counts. This ran on the stored readings of the pictures.

**Speed:** 9 microseconds a picture in the middle, 55 at most.

## Tests

- **Rules:** a minute and just over it, with and without the bar; a row read again that does not vouch for the others; each way to leave a page; the gap at 2 and at 2.1 seconds; the seller covered.
- **The item under the mouse:** an older picture, a box at the edge, a shortened name, a page that was left, rows that wait, an item that stands twice.
- **Joined pages:** where the list ends, and rows without a name that are dropped once another page fits.
- **The page:** a row of a page that was left is marked at once, and a row's number goes by the helper's count of pages.
- **Stored and decided:** the helper that makes rows up now runs through the verdict on a scrolled item and through sales in the own shop too. It gives known rows another price, count and sale.
- **Seen failing:** the tests of the changed rules failed before the change. Besides, 38 behaviours, old and new, were broken one at a time, and each made at least one test fail. Six of them hand the helper's rows to what stores or decides, and the test of what is stored fails for each by itself.
- **Turned round, because the rule changed:** five expectations in `test_remembered.py` and one in `test_count_remembered.py`. One in `test_market_remembered.py` waited 2.5 seconds between two pictures, and waits 1.5 now.
- **Result:** 4,325 passed and 35 skipped in the test files near the change, with 6 workers. `tests/test_reader_in_browser.py` ran and was not skipped.
- `check-rules` and `tcw validate` pass. No full run was made.

## Records changed

The spec (the same page, criteria 2, 4, 7 and 12, "Decided" 5 and 8 to 10, risks), `docs/design.md` 8.4 and 12.5, `docs/plugins.md`, the release note, `plugins/market-analyzer`, `extensions/helpers` and `overlay/remembered-part`.

## Open

- **Wrong rows for up to a minute:** a row taken out while another page was open. Play must tell whether that disturbs.
- **Not marked for up to a second:** a row that changes under the cover while its page is in sight, and a page turned unseen where the item under the mouse fits. Both were so before.
