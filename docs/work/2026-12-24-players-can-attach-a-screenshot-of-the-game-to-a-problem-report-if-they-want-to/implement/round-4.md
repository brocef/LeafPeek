# Implement round 4

This answers a review of 4b5969bf, which came as a message. Nothing was deployed or pushed.

## What was done

1. **The chosen slot is told by its whole frame** (`_chosen_frame` in `leafpeek/host/plain_view.py`). Before, a blue line round the slot was enough, and the game's dialogs have a ground of that blue.
   - **Now asked too:** the light line on all four sides, and the dark one above, left and right, each over the 23 pixels that the frame's badge and corners leave free.
   - **Not asked:** the dark line below. The yellow frame of a slot that the mouse points at lies over it.
2. **The scroll track of a player's shop** is shown only in parts of more than 11 lines. A plain window of nearly its grey, with a white letter at the right place, looked like it in single lines.
3. **Tests** for the dialog, for each line of the frame, for the track, for other ink in the box with the mesos, and for the ground beside the level. Each was seen failing without its rule.
4. **The page** asks the player to look at the picture in its real size, and links the privacy notice for when it is kept longer than 28 days.
5. **`docs/design.md`, 12.5,** names text without a plate, which can show across several slots.

## The counts

| What | Old rule | New rule |
|---|---|---|
| Real chosen slots in 754 of the owner's pictures: 546 of Chrome's, 208 made of captures | 131 | 131 |
| 27 different cuts of real chosen slots, sent in all ways | 230 | 230 |
| Places of a slot on and round the drawn dialog, in four ways: shown, of 171,696 | 8,909 | 0 |

- All other pieces in the 754 pictures are the same, but for 250 parts of the scroll track with 11 lines or fewer. 242 of them were single lines.
- All real chosen slots that we have hold throwing stars. A frame round another item was only drawn.
- The dialog that asks for a number has a field in its blue, so no slot has room there: 0 of 206,064 with the old rule too. The fault needs a dialog of that blue without a field. The test draws one.

## Tests

| Command | Result |
|---|---|
| `pytest -n 2 -rs` on six files near the change, with the owner's pictures | 489 passed |
| `pytest -n 2 -rs tests/test_reader_in_browser.py` | 14 passed, 1 skipped (Windows alone) |
| `npm test` in `official-web-app` | 879 passed |
| Its browser test of the report page, after `npm run build` | 8 passed |
| `check-rules leafpeek/`, `tcw validate` | nothing found; 0 errors, 0 warnings |

**Not run:** the full suites, `npm test` at the root (nothing under `web/` changed, so nothing was rebuilt there either), and anything on Windows.
