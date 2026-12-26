# Implement, round 2: the findings of the first review

Branch `star-stacks`, in the worktree `.claude/worktrees/agent-ab1aefedc94b2326c`. Not merged. It answers `review/round-1.md`.

## What was done

1. **Speed** (`stacks.py`): the rule compares the item's number with the first and the last one, and lets out first what is no number: a missing one, or a text in a damaged record. 9,000 questions about a row without a number take 0.3 ms.
2. **Words** (`page.py`, `prices.py`): the card on the Overview and "Newest listings" name their prices `Price, each or stack` when a stack of stars is in the table, and `Price, each` otherwise. A stack whose row says 1 has the note `a whole stack`.
3. **Two old sales at one price** (`Store._stacks_sold`): each counts only the sold rows with its own number of stars.
4. **Comment on a sold stack** (`visits._kind`), and the same in the design and the spec: it can still say how many it held.
5. **Known limits** are written in the spec.

## Tests

`tests/test_market_star_stacks.py` has 43 tests, 18 more than before. New are: the number of comparisons the rule makes, `Rows.unsure`, the server and the finished visit in `_stack_was`, two old sales at one price, the "SOLD" cell, the titles, and every form of a sold stack.

Ten rules were broken one at a time in a copy of the tree. Each time the tests meant for it failed.

- All `tests/test_market_*.py` and `tests/test_price*.py`: 2,774 passed, none skipped.
- The tests that read the documents (`test_official_web_app_apart`, `test_web_library`, `test_look`, `test_task_folders`, `test_tasks`, `test_version`): 194 passed.
- `check-rules leafpeek/` and `tcw validate` find nothing.

## The records on the owner's Windows PC

The comparison of round 1 was made there too: 1,197 names and 50,144 values. 579 values differ, all of the 8 throwing stars there. Now there are market values for stacks:

| Item | Sold | Listed |
|---|---|---|
| Kumbi Throwing Stars | 651,999 | 699,999 |
| Icicle | 842,500 | 889,444 |

The sold value stands 3.6 to 7.5% below the listed one. The comparison ran on round 1's code, not on this round's.

## Left as it is

The full suite did not run in this round. The branch is joined with another one first, and tested then.
