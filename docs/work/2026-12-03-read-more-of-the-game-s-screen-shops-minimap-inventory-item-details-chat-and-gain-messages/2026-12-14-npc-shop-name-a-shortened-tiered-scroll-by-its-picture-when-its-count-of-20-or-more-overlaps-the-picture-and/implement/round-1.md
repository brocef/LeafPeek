# Implement round 1

Branch `reader-fixes`, worktree `.claude/worktrees/reader-fixes`.

## What was done

1. Measured first (the spec's figures). The tiers are far apart without the count's rows, so part 1 was built as well as part 2.
2. Tests in `tests/test_shop_shortened.py`. The ones for the new behaviour fail without the change.
3. The ones that guard against a wrong tier were each seen failing with their rule taken out: using the upper rows whatever the
   count, accepting nearly the same rows, leaving out one row and not two, deciding among every category, not passing the tab, and
   ignoring names that are no tiered scroll.
4. Code, as the plan says.

## Measured

Replay of all 7,028 recorded frames: 195,716 values compared with the branch before this item and with main, none different. No
recording has a stack of 10 or more of such a scroll, so there was no difference to look at.

## Test results

The full suite on 9d71678f, the last commit that changes code (main merged in): 5,143 passed, 117 skipped, none failed, in
14 min 41 s. `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` has 0 errors.

## What the plan or spec got wrong

- The request expected the count to hide much of the picture. It can cover only 2 of the 16 rows.
- Part 2 changes nothing with today's table: only 12 very short beginnings, which the game never shows, are settled by it.

## Records changed

`leafpeek.capabilities/reading/shops` (the gap about stacks of 20 or more is gone), `docs/items.md`, `docs/design.md` and a release
note.

## Decided here

- The upper rows are used from a count of 10, not 20: any count of two digits or more may reach the part, whatever its digits.
- An existing test said that a count of 20 names no tier. It now expects the tier, which is this item's purpose.

## Rejections answered

None: first round.
