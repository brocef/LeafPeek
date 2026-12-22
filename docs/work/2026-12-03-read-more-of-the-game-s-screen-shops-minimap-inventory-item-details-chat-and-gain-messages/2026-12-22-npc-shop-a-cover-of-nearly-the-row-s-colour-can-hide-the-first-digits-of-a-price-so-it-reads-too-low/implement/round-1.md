# Implement round 1

Branch `npc-price`, worktree `.claude/worktrees/npc-price`. There is no earlier round and no rejection to answer.

## What was done

1. **Made rows are drawn at the game's column**, in the five test files of the plan. With the product code unchanged, these and the three files that borrow their helpers
   passed: 525 passed.
2. **The rule.** `leafpeek/builtin/shop.py` has `ROW_PEN = 1`, and `_text` reads only a text that begins there. It also refuses one that begins with a space (below).
3. **The real pictures were compared** (below).
4. **Records and documents** (below).

## The new tests

- **138 cases with a hidden beginning:** strips over "24," and "Mana " in four shades, both sides, every way; the game's own pictures, plain and chosen; "1," of a rechargeable star; and
  the white text of the row chosen in the stock. All 138 failed before the rule, reading 500 and "Elixir". All pass now.
- **2 cases, one for each set of letters:** a name drawn at every column from 0 to 99 is read only at column 1. Both failed with the plan's rule alone.

## What the spec or plan got wrong

- **The rule alone was not enough for names.** The font has a space, 3 columns wide, so a beginning hidden over a multiple of 3 columns was explained as spaces: "Mana Elixir" gave
  "           Elixir". 32 of the 138 cases still failed so, all with the Windows letters; with the Mac's it needs a beginning of another width.
- The spec's trial missed it because it counted only names that an item has. A price with spaces before it was never accepted.
- `_text` now refuses a text that begins with a space. The spec and the plan say so.
- The spec's tables of made strips were not measured again. They count nothing that this second check changes, since no item's name begins with a space.

## Why the changed helpers do not weaken a test

- **`write` in `test_shop.py`:** the tests of plain readings ask for the same exact values. The tests that accept "unread" under a cover still see rows read: the recharge sweep reads 35 positions and
  the cut-off names 26, the same numbers with the old helpers and the old code.
- **`npc` and `draw_row`:** the tests ask that every row but the covered one is read (`second`), and for the same answer, True, False or None. `start` has no default now, so no caller can forget it.
- **`rewrite` in `test_shop_selected_row.py`:** the tests ask for exact prices, and the sweeps ask that some places read. With the open hand 216 places read, before and after.
- **`window_of` and `fits` in `test_shop_capital_i.py`:** every drawn name must still read as itself. Where a name is shortened is now measured from the game's own column, so 68 of 2,953 names with the
  Mac's letters and 54 with Windows' are shown shortened differently. "Dagger Attack Scroll: Grea..." now ends at the measured last column, 153, and the comment says so.
- **`test_font_sets.py`:** the same ink must still read "dd" with one set and nothing with the other.

A row drawn one column off would now be unread, and these tests would fail.

## The real pictures, before and after

All 7,078 pictures (7,028 recorded frames, 50 from browsers; 760 with an NPC shop) give the same `shop` value: 7,228 rows read before and after, and 0 pictures differ.

## Checks

- The 13 files that read the NPC shop directly, `-n 2`: 1,270 passed.
- Player shop, debugger, colours, tier icons and other files near it were run too, in one run of 18 files: 1,748 passed, 79 skipped.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- Not run: the full suite and the rest of the files that name the shop (left to the orchestrator), and anything in the game.

## Records

- Changed: `leafpeek.capabilities/reading/shops` (Gaps only). No taxonomy term.
- `docs/design.md`, `docs/compatibility.md` and a release note. No other documentation entry fires.

## Left to do before merging

LeafPeek's own capture on Windows rests on five kept rows. A script outside the repository prints the columns, the rows read and a checksum for the Windows PC's pictures. It is run once without the change
and once with it. If there are no pictures of an NPC shop there, the merge waits, as the orchestrator's comment says.
