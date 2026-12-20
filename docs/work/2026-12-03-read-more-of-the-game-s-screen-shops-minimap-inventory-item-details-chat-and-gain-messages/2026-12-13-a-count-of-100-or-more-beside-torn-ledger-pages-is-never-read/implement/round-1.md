# Implement round 1

Branch `ledger-count`, worktree `.claude/worktrees/ledger-count`, with main merged in (e2345c81 or newer). Not merged into main.

## What was done

1. **Tests first.** `REFUSED` is gone from `tests/test_items.py`, a test there says that no kept picture shows the hand, and
   `tests/test_learn_pictures.py` is new. Without the change, 10 tests failed: 2 in `test_items.py` and 8 of the 9 new ones for the tool.
   The ninth only checks that the tests put the item where the tool cuts it.
2. **The picture.** `88249035e047f61c.png` is now the slot from picture 478 of `auto-session-20261204-105026`. Its fingerprint is the same.
3. **The tool.** `tools/learn_pictures.py` searches for the hand once in each window, and keeps no picture it lies over.
4. **The guide.** `docs/items.md` says so in its list for new items.

An item whose every picture is under the hand:

- A known item keeps its name, gets no picture, and is printed as "picture left out, the pointer's hand is in every one".
- A new shop item is not added, and is printed as "left out, the pointer's hand is in every picture".
- The KeyError is real: with only the kept pictures changed and the old line left in `main`, 3 of the new tests stop with it.

## Test results

- Items, the tool, pointer hand, one pointer finder, inventory, cooldown, browser cooldown, browser copies, learning, shortened shop
  names, curly apostrophes and own tree: 588 passed, in one process.
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- The full suite was not run here; the orchestrator runs it.

## What the plan or spec got wrong

- The spec searched for the hand in each slot alone. That misses a hand that shows fewer than 8 of its own pixels there, so the tool
  searches the whole window. A test covers it, and the spec is corrected.
- The spec did not say what happens to an item seen only under the hand. It does now.

## Records

- The request has a section `## Added 2026-12-19`, and the title says what was done. The id is unchanged.
- No capability or taxonomy record changes, and no release note: no reading changes.
- The QA plan is in the spec, not in a comment.

## Autonomous decisions

- **A new shop item seen only under the hand is not added, not even by name.** The hand may lie over the part the fingerprint covers. The
  table would then hold a fingerprint that is not the item's. The check for pictures that all scrolls of a tier share needs the whole picture too.
- **Two items that share a picture are still found under the hand.** The fingerprint is then already in the table, so it is right.
- **Unknown inventory pictures are still listed when the hand is over them**, as before. The list names nothing by itself.

## For a new item (the orchestrator files it)

Title: In a browser's pictures, counts beside Processed Cloth and White Dye are not read

> In simulated browser copies, `slots.count` leaves counts beside two items unread, because the items' own colours are near those of the
> pointer's hand. No hand is over them.
>
> - Processed Cloth (`d581e990149320f3`): 10 to 99 except 11, and counts of three digits with two or three "1"s. 116 of the counts from 1 to
>   999 are lost. `hand_hides` refuses them.
> - White Dye (`3104ce3008e56865`): 10 to 19, and 21, 31 and so on to 91, 18 counts. `_beside_hand` refuses them.
>
> In the game's own colours all of these are read, and no count was read wrong. Measured on 2026-12-19 over the owner's learned pictures,
> in simulated browser copies only (`tests/browser_like.py`). Neither item is in a recording, and neither picture is shipped.
>
> Needed first: a lossless picture of the inventory's Etc tab from Chrome's screen sharing, with either item in plain view (Processed Cloth with 12 or
> more, White Dye with 10 to 19). If Chrome's own colours read it, close the item. The colour checks must not become looser for other items:
> beside a clean slot they alone already read 92 of 142,884 placed hands short.
