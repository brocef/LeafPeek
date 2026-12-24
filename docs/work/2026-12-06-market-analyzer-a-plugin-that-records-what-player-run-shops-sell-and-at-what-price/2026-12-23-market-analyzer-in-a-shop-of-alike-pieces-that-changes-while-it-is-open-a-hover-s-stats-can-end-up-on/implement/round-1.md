# Implement round 1

Branch `market-truth`, worktree `.claude/worktrees/market-truth`, after the item on misread sales. Not merged.

## What was done

1. **`resources/made_up_shops.py`**: the made-up shops, built again, with the cause of each wrong check.
2. **`tests/test_market_alike_pieces.py`**: 20 cases, one or more for each cause A to F. G has its test in `tests/test_market_misread_sale.py`.
3. **`leafpeek/plugins/market_analyzer/checks.py`**: the rules of the spec. `leafpeek/helpers/shop_slots.py` needed no change.
4. **`docs/design.md`** (12.5) and a release note.

## Before and after

6,000 made-up shops, the same for both, not looked at while building. Before: main without either item.

| Items in a shop | Rows | With another piece's check | With their own check | Lost / gained |
|---|---|---|---|---|
| No two alike | 101,616 | 0, 0 | 33,280, 33,565 | 129 / 414 |
| Four kinds | 102,580 | 206, 38 | 31,106, 30,956 | 383 / 233 |
| Two kinds | 102,580 | 395, 175 | 30,487, 30,180 | 444 / 136 |
| All alike | 102,580 | 1,674, 1,368 | 30,852, 30,392 | 460 / 0 |

- **Wrong pairs that a picture spoke against:** 154, now 17. That nothing seen spoke against: 693, now 573.
- **Right checks:** 1,416 rows lost theirs and 783 got theirs back, which is 632 of 125,725 less. The gain is from cause C: a piece is now followed when another was put up in the same moment.

**By cause.** Each rule switched off by itself, in 4,500 other shops with alike pieces (27 wrong pairs that a picture spoke against are left there with every rule). The rules overlap, so the numbers do not add up:

| Without the rule for | Wrong rows more | Wrong pairs more | Of them seen | Right rows more or less |
|---|---|---|---|---|
| A: two alike rows seen, no slot | 94 | 64 | 5 | +287 |
| C: taken out and put up in one moment | 342 | 101 | 86 | -293 |
| D: its row went, no slot | 6 | 2 | 2 | +13 |
| E: rows changed while the bar was hidden | 145 | 65 | 39 | +652 |
| F: a row went from a later page | 172 | 49 | 28 | +318 |
| G: a sale taken back where a row can have moved up | 15 | 10 | 5 | +26 |

A stands for A and B, which one rule closes.

## Checks

- Before the change 14 of the first 19 cases failed; the 20th failed before its own mend.
- Each of 18 parts of the rules was broken by itself in a copy, and a test fails for each.
- The tests of the Market Analyzer, the shops and the player-shop reader, 6 workers: 3,246 passed, 33 skipped.
- `check-rules leafpeek/`: nothing found. `tcw validate`: 0 errors.
- Not run: the full suite, the timing tests, Windows, the running game. Real shops that change while open were not at hand.

## What the request got wrong

- "About 400 of 40,000 rows" depends on how the shops are made up: here it is 0.2 to 1.6 of 100 rows.
- The known limit is not one cause among others but most of what is wrong: 693 of 847 wrong pairs were never to be seen.

## Autonomous decisions

- **In doubt the check ends,** as the request says, and is stored as ended, so no later visit takes it over.
- **Of several explanations only the fewest changes count,** as `later.ways` does. Thinking of any number of changes cost more right checks and closed no more wrong ones.
- **The only piece of its kind is still taken for itself,** also while the bar is hidden. Else shops without alike pieces would lose hovers for nothing.
- **Two older tests changed.** `test_a_check_that_counts_for_no_row_is_not_shown_in_the_open_shop` gave the check of a hover on one of two alike rows to the one that was left; now it asks. A helper in
  `test_market_checks.py` put two rows into slots 1 and 3 of a page of two, which cannot be; they are 1 and 2 now.
- **17 are left** that a picture spoke against: rare sequences, such as a change while the bar is hidden twice. Closing them would need every hidden picture kept.
- **The script stays with the item,** not in `tools/`: it reaches into the plugin and is needed only when these rules change.
- **The QA plan is at the end of the spec** and not posted, since the orchestrator posts comments.

## Open question

**Is what is left small enough for prices to use checks?** In a shop where every row is alike, 1.3 of 100 rows still get another piece's stats when it changes this often. The made-up shops change far more than a real one:
in 5 to 30 of 100 pictures. How often real shops change while somebody looks is not known.

## Records

No capability or taxonomy term changed. Nothing about what is stored changed.

## After the review: open before the merge

The review found no wrong check where no two pieces are alike. It found checks that end though nothing in the shop changed (made-up shops, hovered only while the scroll bar was hidden: 66 of 3,000 shops with two kinds of item, none before):

1. Bar hidden, `Bb` with B hovered, then `Bb` with the bar: ended, though the other row was sold already. `_doubt_alike` counts sold rows and rows for sale together.
2. `AABBAA` with row 1 hovered, the bar hidden on page 2 (`ABBAAA`), then `AABBAA` again: ended. `_doubt_page` is undone only when the bar next shows another page.
3. A check on the last row of a full page is taken back (`_take_back`) when an alike row can have moved up from the next page. That is older than this item.
4. No test fails when `_came` is no longer dropped in `_loosen`, or when `_doubt_before` no longer goes on to the earlier pages.
