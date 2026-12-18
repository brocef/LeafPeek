# Implement round 1

Branch `reader-fixes`, worktree `.claude/worktrees/reader-fixes`.

## What was done

1. Tests first: `tests/test_shop_capital_i.py`. Run with main's program, every test of the new behaviour fails. The two that pass
   there (a name the table lacks, in each font set) guard what must not change.
2. Code, as the plan says: `shop._name_line` decides a row's name with `gain_messages.item_name`, and `descriptions._row_text` uses
   it too.

## Measured

Every name of the table the font can draw, as a row on both sides, shortened at every length that fits:

| Font set | Rows | Unread before | Wrong before | Unread after | Wrong after |
|---|---|---|---|---|---|
| crossover | 18,528 | 54 | 2 | 0 | 0 |
| windows | 18,570 | 54 | 2 | 0 | 0 |

Replay of all 7,028 recorded frames (744 with an NPC shop open, 7,017 rows read): 195,716 values compared with main, none
different. No recording shows one of the affected names, so there was no difference to look at.

## Test results

The full suite on 9d71678f, the last commit that changes code (main merged in): 5,143 passed, 117 skipped, none failed, in
14 min 41 s. `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` has 0 errors.

## What the plan or spec got wrong

Nothing found.

## Records changed

`leafpeek.capabilities/reading/shops` (gaps), `docs/design.md` (NPC shop) and a release note.

## Decided here

- The player's side looks only in the chosen tab's category. A name found only in another category gets the old guess, not the
  other category's spelling, since the tab holds no such item.
- The QA plan is in the spec, as agents in this run do not post comments.

## Rejections answered

None: first round.
