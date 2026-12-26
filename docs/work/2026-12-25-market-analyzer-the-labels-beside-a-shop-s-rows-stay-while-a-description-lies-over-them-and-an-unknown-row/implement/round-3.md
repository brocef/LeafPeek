# Implement, round 3: a row taken out while it is covered, and four smaller faults

Branch `labels-stay`, in the worktree `.claude/worktrees/agent-ae48353a798bea8f6`. Code: ca420feb. Not merged into main and not pushed.

It answers the findings in `review/round-1.md`.

## What was done

1. **Tests first,** for criteria 17 to 21. On round 2's code 45 tests fail, counted with the tests as they are now. Some of those that passed there say what must not go. Later each guard was taken out by itself, and tests fail for each.
2. **Rule 7 of `RememberedShop`:** an open description that surely names another item than the covered row remembered under the mouse takes that row, those below it and every other page out of the memory. So the web page and the Debugger have it too. `moved_from` tells the plugin, which takes the same rows from the overlay's own memory.
3. **`?` under the mouse:** a row whose description is open is surely there (`under_mouse`), and so are those above it.
4. **`_description_over_all`** allows for the line naming a piece's maker again, by the pointer's hand where it is found.
5. **`_there`** goes by the page's rows only while the scroll bar and the seller read.
6. **`_from_page`** lost two conditions that `None in key` covers already.
7. **`unknown_differs`** in `leafpeek/helpers/covered.py` wants the bar read in both pictures.

## The numbers

| | Round 2 | Round 3 |
|---|---|---|
| Stored pictures (2374 of a shop): labels beside covered places | 1169 | 1169, all the same |
| of these from the page's memory | 505 | 505 |
| places with `?` | 74 | 69 |
| Made-up shops (84,659 pictures): wrong labels | 6,819 | 3,012 |
| right labels | 81,465 | 79,983 |
| `?` where no row is | 128 | 23 |

299 of the right labels lost there went for a false contradiction. The spec says why, and what is still wrong.

## Test results

- `tests/test_market*.py`, `test_remembered*.py`, `test_covered.py`, `test_needed.py`, `test_debugger*.py`, `test_shop_slots.py`, the rules' tests, `test_official_web_app_apart.py` and `test_no_fixed_sleeps.py`, 4 workers: 3788 passed, 1 skipped.
- `test_build_reader.py`, `test_helpers.py`, `test_count_remembered.py`, `test_count_hovers.py`, `test_reader_in_browser.py`, `test_capture_names.py`: 198 passed, 2 skipped (one is for Windows, one wants the web library built).
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, and a warning that review round 1 has no verdict yet.
- Not run: the full suite, anything on Windows, and anything in the running game.

## What the plan or spec got wrong

- **The spec took a row that is taken out for a limit that cannot be mended.** The description often shows it.
- **The spec said that the overlay's own memory needs the bar.** It took two unread bars for the same place.
- **The first draft of this round never believed a description that was opened while the scroll bar was hidden.** The made-up shops showed wrong labels that stayed for as long as the mouse did. It now counts from the second picture of the page on.
- **Many older tests gave shops without the scroll bar's fields,** which the reader always gives, and covered a row in them. They have the fields now.

## Records

The spec, the plan, `plugins/market-analyzer` (known gaps), `docs/design.md`, `docs/plugins.md`, `docs/bundled-plugins.md`, the release note, and a comment on the item of 24 December.

## Left

The verdict of review round 1, a review of this round, the place of the labels over a description (the open decision), the full run and the run on Windows.
