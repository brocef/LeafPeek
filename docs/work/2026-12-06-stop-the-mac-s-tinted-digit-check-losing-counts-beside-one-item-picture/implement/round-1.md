# Implement, round 1

Done: steps 1 to 5 of the plan, in one commit.

- Step 1: `tests/kept_pictures.py` with `recorded_digits`, `cleared`, `tinted_left` and `kept`, from the prototype; `kept`
  split into two lines for reading, no change in what it does.
- Step 2: `leafpeek/tables/item-pictures/67a0fe77a4d94b64.png` is now slot 1 of frame 474 of
  `auto-session-20261204-105026` (frame halved, window found by `inventory.InventoryWindow().locate`). Checked before
  writing: fingerprint `67a0fe77a4d94b64`, `slots.count` reads 689, 32 pixels differ from the old picture, all in rows 21
  to 31, columns 0 to 3. Of those 32, 21 are the new "689" (black outline or its row's fill colour). The other 11 were
  the pointer covering the old picture, 6 of them in the hand's colours, 4 black (its outline) and 1 (221, 204, 170); they
  are now the empty slot's colour or the frame's (190, 201, 206). No item art changes. `pictures.json` unchanged. The data folder was only read.
- Step 3: `tests/test_inventory.py` has no `kept` of its own and no `import json`; `with_items` writes `kept(name)` once.
- Step 4: two tests in `tests/test_items.py`. Torn Ledger Pages is asked 1 to 99 like every item, and its 100, 589 and 999
  are pinned as None (`REFUSED`), with a comment naming
  `2026-12-13-a-count-of-100-or-more-beside-torn-ledger-pages-is-never-read`. Force shown, then put back:
  - with the old Pumpkin Piece picture, both fail: "Pumpkin Piece", tinted pixels (26, 6) ... (29, 5) left; and
    ("Pumpkin Piece", 1) read as None (criterion 4);
  - with `cleared` left out of the second test, it fails: ("Magic Potion", 1) read as None (criterion 5).
- Step 5 / documentation: `docs/items.md` gains the sentence the plan names. `docs/design.md`, capabilities and taxonomy:
  no change.

Checks: whole suite (Python 3.14, Mac) 2408 passed, 45 skipped; `leafpeek check-rules leafpeek/` exits 0 when run with the
worktree's own code on the path; `tcw validate` 0 errors. `git diff --stat` against the branch point shows only the files the plan
names, this item's folder and the new Torn Ledger Pages item.

Deviations:
- The test modules import the helper and `write_count` in the third-party import group, as the other tests' sibling
  imports (`from test_status_bar import ...`) do, not in a group of their own.
- `slots.py:20`'s comment "Items have at most 14 there" is left as it is (spec review round 1): the shop rows branch
  rewrites that line.
