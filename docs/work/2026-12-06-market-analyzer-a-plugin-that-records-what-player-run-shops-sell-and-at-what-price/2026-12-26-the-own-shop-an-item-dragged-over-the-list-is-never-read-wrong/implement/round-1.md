# Implement, round 1

Branch `own-shop-drag`, worktree `.claude/worktrees/own-shop-drag`. Not merged.

## What was done

| Step of the plan | Where |
|---|---|
| 1. Tests for the reader | `tests/test_player_shop_dragged.py` |
| 2. The hand looked for below a window | `pointer.hand_dragging` (`beside`, `below`) |
| 3. A dragged item's place counts as covered | `player_shop._hand_over`, `COUNTS` (80 columns, was 48), `BELOW` (12 rows) |
| 4. Empty slots under the hand and its item | `player_shop._empty_under`, `_empty_beside` |
| 5. Tests for the Market Analyzer | `tests/test_market_dragged.py`; no code of the plugin changed |
| 6. Sweep and time | below |
| Documents and records | `docs/design.md`, `docs/compatibility.md`, both capabilities, a release note |

## The sweep, before and after

Made-up pictures with the 100 real item pictures at half strength. After: other places than before.

| | Pictures | Counts read wrong | List too long | Any other fault |
|---|---|---|---|---|
| Before | 9,600 | 12 | 301 | none |
| After, final code | 3,960 | 0 | 0 | none, and no list too short |

An earlier state of this change was swept over 5,460 more pictures, with the same result.

## The twelve real cuts

As the game's own picture and as both kinds of Chrome's at the four starts, each now gives the same.

| Cut | Rows | Left unread |
|---|---|---|
| 388 | 2 | none |
| 537 | 3 | row 3 (the item lies on its shortened name) |
| 578 | 4 | rows 3 and 4 (over the name of 3) |
| 579 | 4 | row 4 (over its price) |
| 627 | 5 | row 5 (over its price) |
| 656 | 6 | none |
| 685 | 1 | none |
| 753, 754 | 3 | none |
| 790, 792 | 4 | none |
| 833 | 5 | none |

Every other row reads right. Before, eight cuts were one or two rows too long as a browser's picture.

## Time

The old and the new reader in turns, three times each, one new picture after the other, on the Mac. Middle values in milliseconds, the range over the six cases.

| | Old | New |
|---|---|---|
| The game's own pictures | 5.5 to 9.4 | 5.2 to 8.9 |
| A browser's pictures | 15.2 to 34.5 | 11.1 to 15.3 |

So criterion 9 holds. Why a browser's pictures take less, though a wider part is searched, was not looked into. Other programs were running, so single values vary. The rule for the three rows above a slot came after this measurement.

## Tests

- On the final code: `test_player_shop_dragged`, `test_market_dragged`, `test_shop_empty_slots`, `test_player_shop`, `test_shop_row_covered`, `test_player_shop_browser`, `test_market_empty_places`: 1,365 passed, 1 failed, 33 skipped.
- Before the last small change (the slot's line, below), all near tests, 6,166 passed, 1 failed, 35 skipped: shops, Market Analyzer, pointer, inventory, learning and `test_reader_in_browser.py`, which ran (13 passed, 2 skipped: one for a library that is not built here, one for Windows).
- **The one that fails** is `test_chrome_s_own_pictures_of_player_shops` for `player-shops-20261219-123305/001.png`. It fails in the same way on the code from before this item, and `main` has since changed the value it expects to what is read here. It is left as it is.
- Seen to fail first: counts, empty slots and cuts on the old code; the sales on the old code; names and prices with a price read without its "m"; the inventory's slots without the rule for the rows above; the checks as said below.

## What the spec and the plan got wrong

- **Checks were safe already.** `ShopSlots.length` keeps a page as long as it was seen to be. The test of criterion 8 passes on the old code. It fails there, on a last page, once that is taken away. The spec now says so.
- **A light pixel of the hand makes a browser's row look sold.** Then its line was restored in a sold row's colours, and an empty slot was not known. The question whether a slot is empty now has its own copy, in the colours of a row for sale. Reading rows was left alone: deciding "sold" by the larger part of the line would read more
  rows under a cover (two of the owner's stored pictures gave three more), but nobody has checked those by eye. That is a change of its own.
- **The slot's dark line** is up to 9 off in made-up pictures that start a column off, so its limit went from 8 to 14.
- **The inventory's empty slots have the same dark line.** `main` learned that meanwhile (32b28780). Its rule, the line from three rows above the slot, is taken over here in both checks, with a test.

## For the merge

`main` changed the same lines: `docs/design.md`, `leafpeek/builtin/player_shop.py` and `tests/test_player_shop.py` conflict. In the reader, this branch has main's rule already, and `NEAR_EDGE` must stay 14. `main` also took the case "304, rows, 3" out of `tests/test_shop_row_covered.py`, as here.

## Not verified

- No real picture shows an item straight over a count of two digits.
- The tests did not run on Windows, and the full suite did not run.
- The owner's stored pictures were read only by the project's own tests, not all of them.
- The spec's review had not arrived when this was written.
