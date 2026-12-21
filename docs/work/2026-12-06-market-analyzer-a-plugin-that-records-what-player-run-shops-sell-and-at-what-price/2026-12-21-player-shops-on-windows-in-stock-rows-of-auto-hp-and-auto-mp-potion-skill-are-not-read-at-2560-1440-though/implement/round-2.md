# Implement round 2

Branch `in-stock-rows`, worktree `.claude/worktrees/in-stock-rows`. It answers `review/round-1.md` (rejected), findings A, B
and C. Nothing else was changed.

## What was done

1. **Finding A: the ten Windows inventory crops.**
   - Measured first: every crop in `tests/fixtures/windows/covered/` was read and compared field by field with `crops.json`.
     The only difference, in inv-t1 to t11 (no t7), was slot 11's `covered`: false now, None recorded. Nothing else moved:
     no name, count, ID, `not_read`, row or bar field.
   - Checked slot 11 by eye on inv-t1, t5 and t11, enlarged 8 times: a red potion with a count of 2, nothing over it.
   - Slot 11's potion has 52 pixels of the hand's colours, and only 14 of them are beside black, white or the hand's own
     colours (measured just now). So `hand_hides`, through `in_plain_view`, no longer takes it for the hand, and false is right.
   - `crops.json`: slot 11's `covered` set to false in those ten crops. The "about" text says why it changed, when, and that
     it was checked by eye. The file is written in its own format (indent 1), so only those lines changed.
   - The tests that use these crops: `tests/test_remembered_on_real_pictures.py` (its KEPT pairs and Debugger tests are in
     it) and `tests/test_tier_icons.py`, which imports it. No other file under `tests/` reads `covered/crops.json` or the
     inv-t crops. `tests/test_debugger.py` was run as well.
   - Spec goal 3 and plan step 3 now say what changed and why it is right: the sweep in round 1 missed these files.
2. **Finding B: the wording.**
   - `docs/design.md` (the inventory paragraph, near line 862) now names the check: whether the hand hides a digit or an
     item (`hand_hides`, used for the count and for `covered`). It says the check under a cooldown's band and the check for a
     digit beside the hand still count every pixel of the hand's colours.
   - The gap sentence in `reading/inventory`, `reading/shops` and `reading/player-shops` says the same, more briefly.
3. **Finding C: the docstring.** `test_the_hand_s_colours_touch_only_black_white_or_its_own` now says each pixel of the
   hand's colours has only black, white or one of the hand's colours beside it, and that a see-through neighbour, or the
   picture's edge, fails. That is what the test checks.

## Test results (run just now, in the worktree)

`pytest -q -p no:cacheprovider`, one file at a time:
- `test_remembered_on_real_pictures.py`: 94 passed (10 failed before the `crops.json` change).
- `test_tier_icons.py`: 47 passed, 46 skipped (real pictures not on this machine).
- `test_debugger.py`: 93 passed.
- `test_shop_in_stock_rows.py`: 20 passed.
- `test_shop_covers.py`: 91 passed.
- `test_inventory.py`: 233 passed.
- `test_no_fixed_sleeps.py`: 39 passed.

Together in one run: 617 passed, 46 skipped. `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- **The sweep was not complete.** Spec goal 3 said every reading the tests make stays the same, and the plan's step 3 named
  the files to run as the whole sweep. `in_plain_view` also decides `covered` in the Debugger's Windows crops, and ten of them
  changed. Both documents are corrected.
- **The wording of the rule was too wide.** The design and the three capabilities described it as covering every check for
  the hand's colours. It covers `hand_hides` only.

## Records changed

The gap sentence of `reading/inventory`, `reading/shops` and `reading/player-shops`, as `capabilities.yaml` declares. No
taxonomy change.
