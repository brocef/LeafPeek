# Implement round 1

On branch `selected-row`, worktree `.claude/worktrees/selected-row`, on top of `shop-row-cover`. Not merged.

## What was done

- **Step 1.** `tests/test_shop_selected_row.py` and the recorded row alone, `tests/fixtures/shop-selected/lemon.png`. In
  `tests/test_shop_row_covered.py` a white text that the font cannot read is now the example of an unreadable selected row.
- **Step 2.** `leafpeek/builtin/shop.py`: `_white_line` reads white text, only in the stock and only in the game's own pictures.
- **Step 3.** All recordings were read again (below).
- **Step 4.** `tasks/shop-selected-row-browser.yaml` asks for a browser's pictures of a selected row.
- **Step 5.** `docs/design.md`, `docs/compatibility.md`, the release note, and the record `reading/shops`.

## Results

- **Readings.** 2,155 shop windows were read before and after, and every field compared. 19 rows changed, in frames 639 to 645 and 668 to 679:
  each from unread to Lemon, 150 Mesos, no count, with `covered` None. All 19 were looked at by eye and are right. The other 31 pictures of that
  row have the hand or a dialog over its text and stay unread.
- **Time,** both versions in turns, eight pairs, four in each order. Medians in ms, before and after: some NPC rows unread 8.5 to 9.5 and 8.6 to 9.8; all
  rows read 17.6 to 19.9 and 18.0 to 20.0; the selected row 8.4 to 9.4 and 8.3 to 9.2. Player shops, whose code did not change, vary as
  much (17.0 to 19.6 and 17.0 to 19.8). The added look for white, measured alone, takes 0.07 ms for a window.
- **Tests.** The shop, shop row, player shop, inventory, learning, Debugger and description tests pass, and so do those that read the documents.
  `check-rules` and `tcw validate` pass. The whole suite was not run; the orchestrator runs it.
- **Seen failing.** The tests of what is now read failed before the change. For what must stay unread, each condition in the code was taken out in
  turn, and a test failed each time.

## What the plan or spec got wrong

- The spec's first rule for a line was not enough: a white line one pixel wide, reaching in from above, made an i an l. The rows of pixels above and
  below the line are now looked at too. The spec says so.
- Two tests, of the player's side and of a browser's picture, first passed even without the condition they are for. They were made stricter.

## Records

- `reading/shops`: the selected row is read; from a browser it is not.

## Left

- The browser's pictures (the task above). The task's own capture is the game's picture; the ones needed are in `browser-check/` in the data folder.
- No selected row of the shop's list was recorded on Windows, nor one that shows a count. The count is tested on a made picture.
