# Implement round 1

Branch `price-start`, worktree `.claude/worktrees/price-start`. There is no earlier round and no rejection to answer.

## What was done

1. **Made rows are drawn at the game's column.** `drawn` in `tests/test_player_shop_browser.py`, `players` in `tests/test_shop_row_covered.py` and `shop_frame` in
   `tests/test_descriptions.py` begin a row's lines at column 4. With the product code unchanged the three files passed: 732 passed, 33 skipped.
2. **The rule.** `leafpeek/builtin/player_shop.py` has `ROW_PEN = 4`. `_row_text` checks it for a line in plain view, `_complete` for the part before a cover.
3. **The real pictures were compared** (below).
4. **Records and documents** (below).

## The new tests

- 104 cases: a strip over the first digit or the first word, in three shades, every way; the same in the game's own pictures; and with a visible cover further right.
- All 104 failed before the change, reading "90 for 49 mesos" and "Elixir". All pass with it.
- With the comparison in `_complete` taken out again, the 4 cases with a visible cover fail and the rest pass. So each of the two places has its own test.

## Why the changed helpers do not weaken a test

- **`drawn`:** the tests of readings in plain view still ask for every row's exact values, now at the game's own column. In the test of a nearly invisible box over "Pants", the
  box moved with the text, and the same test asks that the uncovered row beside it is read.
- **`players`:** the tests of covered rows ask that every other row is read (`second`). The covers stay where they were and still lie over the text or past its end, and each test still
  asks for the same answer, True, False or None.
- **`draw_row`:** its new argument is 0 by default, so the NPC shop's rows are drawn as before.
- **`shop_frame`:** the tests ask for the row's text as before. In the test of a pointer over a letter the box still lies over the name.

If the helpers still drew rows at column 0, every such row would be unread, and these tests would fail.

## The real pictures, before and after

| Pictures | Rows read before | After | Compared by |
|---|---|---|---|
| 495 of Chrome's, three folders | 1,701 | 1,701 | the output files of `tools/measure_browser_player_shops.py`: identical. 490 titles, 479 sellers |
| 7,028 recorded frames on the Mac, 1,393 with a shop | 8,314 | 8,314 | a checksum of every row read: identical |

In the recordings all 8,327 name lines and 8,314 price lines begin at column 4.

## Checks

- The 28 test files that name the player's shop, `-n 2`: 2,198 passed, 80 skipped.
- `tests/test_shop_selected_row.py`, which draws with the same helper, and the timing tests of those files: 60 passed; 8 passed, 2 skipped.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- Not run: the full suite, and anything in the game.

## What the spec or plan got wrong

- The spec counts 29 files that name the player's shop; 28 test programs do.
- Nothing else in the plan had to change. The random strips of the spec were not tried again; its figures come from a copy of the code with the same rule.

## Records

- Changed: `leafpeek.capabilities/reading/player-shops` (Gaps only). No taxonomy term.
- `docs/design.md`, `docs/compatibility.md` and a release note. No other documentation entry fires.

## Left to do before merging

LeafPeek's own capture on Windows is not measured. A script outside the repository prints the columns, the rows read and the checksum for the Windows PC's recordings; it is run once
without the change and once with it. If the lines begin at another column there, this rule would leave those rows unread.
