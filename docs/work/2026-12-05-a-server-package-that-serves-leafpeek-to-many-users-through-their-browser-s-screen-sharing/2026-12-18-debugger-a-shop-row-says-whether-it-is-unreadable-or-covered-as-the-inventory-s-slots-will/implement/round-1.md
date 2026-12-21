# Implement round 1

On branch `shop-row-cover`, worktree `.claude/worktrees/shop-row-cover`, from d032c8b5. Not merged.

## What was done

- **Step 1.** The inventory's test for plain view moved to `slots.in_plain_view`. `tests/test_inventory.py` is unchanged and passes.
- **Step 2.** `leafpeek/builtin/shop_rows.py` holds the rule. `Shop` and `PlayerShop` have the field `covered`. In a player shop the text of a
  row is read once and used for both the row and `covered`.
- **Step 3.** The Debugger writes "covered", "unreadable" or "unreadable or covered".
- **Step 4.** All recordings were read again (below).
- **Step 5.** `docs/plugins.md`, `docs/design.md`, the release note, and the records `reading/shops`, `reading/player-shops` and
  `tools/overlay`.

## Results

- **Readings.** 2,155 shop windows (16 of them from a browser) were read before and after. Apart from `covered`, no value differs.
- **Unread rows.** Of 1,806, 1,787 are True, 19 False and none is None. Nothing is said of any row that was read.
- **Time,** both versions in turns on 89 pictures, three times. With every row read: no measurable difference (about 18 ms). With unread
  rows: NPC shops about 0.4 to 0.8 ms longer (8 ms), player shops about 1.5 to 2 ms longer (16 ms).
- **Tests.** Seen failing first: all 90 tests for the new field and the new words failed before the change. The last run of the tests is in
  the report to the orchestrator, who runs the whole suite.

## What the plan or spec got wrong

- The reader's own test for text in a browser's pictures takes a dark description box for text. `covered` uses a narrower one.
- "Unreadable" for a selected row with white text holds only in the game's own pictures. The tolerance a browser needs was never measured.
- Criterion 7 asked for no measurable difference at all. The first version read the text of unread player shop rows twice (10 ms); now once.
- The plan did not name `tests/test_reading_privacy.py`, where each new field must be sorted. `covered` holds no name.
- A sold row in plain view gets None, since the faded frame of its picture was not measured.

## Left for items of their own

- A selected row on the shop's side has white text and is never read (auto-session-20261204-105026, frames 639 to 645 and 668 to 679).
