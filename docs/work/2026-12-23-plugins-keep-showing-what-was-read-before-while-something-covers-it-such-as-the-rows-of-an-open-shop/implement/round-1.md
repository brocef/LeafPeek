# Implement round 1: a player's shop on the web page

Branch `covered-rows`, worktree `.claude/worktrees/covered-rows`. Not merged. This is the first version of the corrected spec; its later steps are not built.

## Autonomous decisions

Decided by the orchestrator on 2026-12-24, after two reviews of the spec, and not by the owner:

1. **First the helper for a player's shop and the web page.** The overlay, the verdict and the panel stay as they are.
2. **In doubt nothing old is shown,** and a page's old rows come back only with a row that agrees.

Decided while building, open to a change:

3. **A row that agrees speaks only for itself and the rows above it.** `ABCDEF` can become `ACDEFG` while page 2 is open without any picture showing it. Then A still agrees. This costs about 40 of 301 covered rows, nearly all just after a page was turned back.
4. **With the bar covered, alike rows are no sign,** also where only one page is known: the other one may never have been seen.
5. **While a seller that was read is covered,** the title must read too, and what is read is not kept.
6. **The words stand below the recorded price,** not with the stats below the name, and they are short: "covered now", then "20 s ago". A bundle has its own words there, so its row has the tone, and the words when it is pointed at.
7. **The name and the price take the tone, not the row.** A row's tone would turn a chip without a colour of its own violet, as in the own shop.
8. **In doubt the rows read now keep their slot** as `ShopSlots` numbers them. Else a shop full of alike equipment would say "hover to check" under each description.
9. **The helper is called `RememberedShop`.** The other lists move by single rows, so they are another helper's work.

## What was built

1. **`leafpeek/helpers/remembered.py` (new):** the rule.
2. **`main.py`, `page.py`:** the web page's rows, slots, checks and count of pages come from the helper. `checks.py`, `hovers.py`, `visits.py`, `store.py` and `covered.py` are not touched.
3. **`tools/count_remembered.py` (new):** counts the covered rows that the page shows.

`leafpeek/platform/`, the dependencies and `web/` did not change.

## The 495 pictures

Covered rows that were read before, on the web page, as `tools/count_remembered.py --apart 3` counts them. It ran on the readings that the spec's measurements had stored, and on two of the three folders of pictures themselves.

| | Kept | Lost | Lost, seller never reads | Wrong | Cannot tell |
|---|---|---|---|---|---|
| Other shops (53), before | 109 | 23 | 13 | 0 | 5 |
| Other shops (53), now | 123 | 8 | 13 | 0 | 12 |
| Held apart (26), before | 63 | 61 | 0 | 0 | 2 |
| **Held apart (26), now** | **85** | **37** | **0** | **0** | **23** |
| Own shop, before | 44 | 77 | 0 | 0 | 0 |
| Own shop, now | 118 | 3 | 0 | 0 | 0 |

- **Held apart:** every third shop. The rule was settled on the others alone. But the spec's first measurements, which led to it, were of all.
- **All 37 lost there** wait for a row below the one that agreed, or for a first one, after a page was turned back. 26 of them are in one shop.
- **In the own shop 12 of the 118** read otherwise when they were next read: the list changed under the cover. They were marked as covered. It was so before too.

**Stored is the same:** visits 73, listings 556, sales 1, checks 1 and slots 550, equal row for row before, now, and with a helper that makes up a row for every covered place. So are what `tools/count_hovers.py` counts and all that is drawn on the game.

**Speed:** 9 microseconds a picture in the middle, 40 at most.

**Row heights:** measured in a browser without a window, with the page's own styles, at 380, 500, 700, 900 and 1,200 pixels wide, with and without a bundle. No row and no column changed its size.

## Tests

- **New:** `tests/test_remembered.py`, `tests/test_market_remembered.py`, `tests/test_count_remembered.py`.
- **Seen failing:** 16 of the 19 tests of the page fail with the plugin as it was; the other 3 guard what held before. For the rule, 28 behaviours were broken one at a time, and each time at least one test failed. One, a pause of which only one state comes, had no test at first and got one.
- **Result:** 6,483 passed and 89 skipped in the test files near the change, with 6 workers. One failed there, `test_the_browser_reads_what_the_desktop_reads`: the reader's package holds only files that Git tracks, and the new one was not committed yet. After the commit it passed, not skipped, with the 47 others of its kind.
- **No test was turned round.** One showed two pictures at the same instant and now has half a second between them.
- `check-rules` and `tcw validate` pass. No full run was made.

## What the plan or spec got wrong

- **"All 287 rows are kept, none wrong"** counted rules that bring back a list that had changed.
- **`ShopSlots` takes covered empty places for a changed list** and forgets. So the helper cannot go by the plugin's, and has one of its own that is not given them.
- **"covered now, read 20 s ago" is too long** for a place where it adds no line.

## Records changed

`plugins/market-analyzer`, `extensions/helpers`, `overlay/remembered-part`; `docs/plugins.md`, `docs/design.md` (7.3, 8.4, 12.5), `README.md`, a release note. `docs/compatibility.md` has no row that speaks of covered rows.

## Open

- **Whether waiting rows disturb in play** after a page is turned back.
- **The later steps:** the Debugger, the inventory and an NPC's shop, and the overlay's labels only if a count speaks for them.
