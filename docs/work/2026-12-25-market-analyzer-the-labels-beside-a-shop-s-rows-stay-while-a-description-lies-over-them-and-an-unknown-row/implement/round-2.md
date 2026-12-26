# Implement, round 2: rows that the web page still knows keep their labels

Branch `labels-stay`, with main merged in, in the worktree `.claude/worktrees/agent-ae48353a798bea8f6`. Code: 05f485dd. Not merged into main and not pushed.

It answers round 1's first open decision: `?` stood beside rows that LeafPeek had read a moment before.

## What was done

1. **Tests first,** for criteria 10 to 16. Five failed on round 1's code. The others say where no label may stand, so they passed there. Each of the three guards (`left`, `by_bar`, the scroll bar read) was then taken out by itself, and tests failed each time.
2. **`RememberedRow.by_bar`** (`leafpeek/helpers/remembered.py`): whether the scroll bar named the row's page when it was read.
3. **`_from_page`** in the plugin puts the page's row in the place of an unknown one, for the labels and the shop's line of deals alone. The rules are in the spec, "Rows that the web page still knows".
4. **All stored pictures** were played through round 1 and round 2.

## The numbers

2374 pictures show a player's shop.

- **Places with a `?`:** 526 before, 74 after. Of the 74, 36 rows were never read, 30 are of a page left since, and for 8 the scroll bar does not read.
- **Places with labels from the page's memory:** 505. None is wrong. 440 read the same just before and just after. The other 65 never read again on that page, so each was looked at, and what is in sight of the row agrees.
- **The item of 24 December** is done by this. Of 1327 covered places whose row the page knows, 664 had labels before and 1169 have them now. The other 158 are meant; the spec says why. The item is left open for whoever accepts this change to close.

## Test results

- `tests/test_market*.py`, the tests of the remembered rows, `test_covered.py`, `test_needed.py`, `test_debugger*.py`, the rules' tests, `test_official_web_app_apart.py` and `test_no_fixed_sleeps.py`, 4 workers: 3699 passed, 1 skipped (it measures with Windows' font).
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- Not run: the full suite, anything on Windows, and anything in the running game.

## What the plan or spec got wrong

- **The spec of round 1 said that taking the page's rows leaves no `?` in the Mac recording.** It leaves 8, since labels are not taken while the scroll bar does not read. For up to 0.3 seconds nothing stands there then, and after that `?`.
- **The page's memory alone was not sure enough.** A row read while the bar was hidden can be of a page not seen before, so `by_bar` was added. No stored picture shows this; a made-up shop in the tests does.
- **The first draft took rows with no row read and nothing to explain it.** Tests of the older rule caught that. Now an open description must explain it.
- `test_what_is_stored_and_what_is_drawn_on_the_game_never_come_from_a_remembered_row` said what is no longer wanted. It now holds everything but the labels and the line of deals to it.

## Seen, and not changed

The overlay's own memory (`covered.remember`) takes two pictures in a row without the scroll bar for the same place of the list, if the rows in sight agree. The text in `covered.py` says that the bar must be read in both. None of its 664 labels in the stored pictures was wrong.

## Records

`plugins/market-analyzer` (description and known gaps), the spec, the plan, `docs/design.md`, `docs/plugins.md`, `docs/bundled-plugins.md`, the release note.

## Left

A review of the spec and the code, the place of the labels over a description (the open decision that is left), the full run and the run on Windows.
