# Implement, round 4: three small faults

Branch `labels-stay`, in the worktree `.claude/worktrees/agent-ae48353a798bea8f6`. Code: b203db7f. Not merged into main and not pushed.

It answers the findings in `review/round-2.md`.

## What was done

1. **Tests first.** On round 3's code 6 tests of `tests/test_remembered.py` fail. Each guard was then taken out by itself, and at least one test fails for each.
2. **`RememberedShop._hovered`** is asked once for each picture and keeps what the last one said. At the picture's edge it tells the row only when the picture before had the same item and row. A picture without the shop or the description, or a pause of more than 2 seconds, begins anew. So `_hear` and `_under_mouse` have the rule from one place.
3. **`_hear`** counts a row in plain view that does not read like one that reads, when it looks for another window above the mouse.
4. **Two tests in `tests/test_market_deals.py`** have a scroll bar that reads. They empty the web page's memory between their pictures, since that would give the covered rows their labels by another rule.

## The numbers

| | Round 3 | Round 4 |
|---|---|---|
| Stored pictures (3064, 2374 of a shop): labels beside covered places | 1169 | 1169 |
| places with `?` | 69 | 69 |
| Made-up shops of round 3, a third of the runs (480, 28,132 pictures): right labels | 26,452 | 26,452 |
| wrong labels | 982 | 982 |
| All descriptions at the edge, the box one row behind 143 times (180 runs, 10,705 pictures): right labels | 9,615 | 10,860 |
| wrong labels | 0 | 0 |

In the stored pictures everything drawn, and every row remembered for the web page, is the same picture by picture. The stored readings of round 3 were played again; the pictures were not read anew, since no reader changed.

## Test results

- `tests/test_market*.py`, `test_remembered*.py`, `test_covered.py`, `test_needed.py`, `test_debugger*.py`, `test_shop_slots.py`, `test_helpers.py`, `test_count_remembered.py`, `test_official_web_app_apart.py`, `test_no_fixed_sleeps.py`, `test_progression_bag.py` and the rules' tests, 3 workers: 4271 passed, 1 skipped.
- `test_reader_in_browser.py` and `test_build_reader.py`: 48 passed, 2 skipped (one is for Windows, one wants the web library built).
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, and a warning that review round 2 has no verdict yet.
- Not run: the full suite, anything on Windows, and anything in the running game.

## What the plan or spec got wrong

- **The spec took the pointer's hand for certain everywhere.** At the picture's edge the reader itself says that it is not.
- **It took every unread row above the mouse for a sign of another window.** The reader says which ones are in plain view.
- **Round 3 gave two tests an unread scroll bar** to keep them passing, and so took their meaning away.

## Records

The spec (known limits, criterion 18), the plan, `docs/design.md`, `docs/plugins.md`, and the release note, which now names the Debugger too. The capability record says nothing that changed.

## Left

The verdicts of both reviews, the place of the labels over a description (the open decision), the full run and the run on Windows.
