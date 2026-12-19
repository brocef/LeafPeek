# Plan: Replace the kept picture of Torn Ledger Pages, which shows the pointer's hand

Written on 2026-12-19. The work is done on branch `ledger-count`, in the worktree of the same name.

## Steps

1. **Tests first.** `tests/test_items.py`: remove `REFUSED`, and test that the search finds no hand in any kept picture. New
   `tests/test_learn_pictures.py`, for the shop and the inventory:
   - with the hand over the first pictures of an item, a later one without it is kept, also where the hand only just reaches the slot;
   - a known item seen only under the hand gets no picture, and a line says so;
   - a new shop item seen only under the hand is not added, a line says so, and the tool does not stop with an error;
   - an item under the hand still shows that two items share one picture.

   Done when each fails without steps 2 and 3.
2. **The picture.** `leafpeek/tables/item-pictures/88249035e047f61c.png`: the slot from picture 478 of `auto-session-20261204-105026`.
   Done when the tests of `tests/test_items.py` pass.
3. **The tool.** `tools/learn_pictures.py`: find the hand once in each window (`pointer.hand_over`), and keep no picture it lies over.
   Done when `tests/test_learn_pictures.py` passes.

## Documentation Sync

- `docs/items.md` [Item-Pictures]: step 2 of the list for new items says that a picture under the hand is never kept.
- No release note: no reading changes. No other entry's trigger fires.

## Verification

- The test files of items, pointer hand, inventory, cooldown, browser cooldown, browser copies, learning, shortened shop names and
  curly apostrophes, in one process. The orchestrator runs the full suite.
- `check-rules leafpeek/` and `tcw validate`.
- `git diff --stat` against main: under `leafpeek/`, only the picture.
