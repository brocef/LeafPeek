# Implement round 4

This answers two reviews of 4b5969bf, one on the Mac and one on Windows, which came as messages. Nothing was deployed or pushed.

## What was done

1. **The chosen slot is told by its whole frame** (`_chosen_frame` in `leafpeek/host/plain_view.py`). Before, a blue line round the slot was enough, and the game's dialogs have a ground of that blue.
   - **Now asked too:** the light line on all four sides, and the dark one above, left and right, each over the 23 pixels that the frame's badge and corners leave free.
   - **Not asked:** the dark line below. The yellow frame of a slot that the mouse points at lies over it.
2. **The scroll track of a player's shop** is shown only in parts of more than 11 lines. A plain window of nearly its grey, with a white letter at the right place, looked like it in single lines.
3. **Tests** for the dialog, for each line of the frame, for the track, for other ink in the box with the mesos, and for the ground beside the level. Each was seen failing without its rule.
4. **A border may be broken over 4 pixels, not 10** (`BREAK`), as the Windows review asked.
5. **The whole gap round a slot and beside a row** is looked at, not one line of it, with its breaks counted together. A break of 4 alone was not enough for names without a plate, since one line can fall between two letters. The gap is wider than that.
6. **More tests:** the grounds that the Windows review named, a list of friends with its blue bar, plain colours over the whole range, names without a plate and on a tight one with a fixed limit, and a name across the side of a row. The test of a large item now lets 4 pixels reach over a border, and not 5.
7. **The page** asks the player to look at the picture in its real size, links the privacy notice for when it is kept longer than 28 days, and says when the covered picture shows nothing and what the player can do then.
8. **`docs/design.md`, 12.5,** says what is left.

## The counts

| What | Old rule | New rule |
|---|---|---|
| Real chosen slots in 754 of the owner's pictures: 546 of Chrome's, 208 made of captures | 131 | 131 |
| 27 different cuts of real chosen slots, sent in all ways | 230 | 230 |
| Places of a slot on and round the drawn dialog, in four ways: shown, of 171,696 | 8,909 | 0 |

**What points 4 and 5 cost,** in the same 754 pictures:

| Piece | Before | After | With a break of 3 |
|---|---|---|---|
| Slots | 8,137 | 7,791 (4.3% fewer) | 7,691 (5.5% fewer) |
| Rows of a player's shop | 1,761 | 1,739 (1.2% fewer) | 1,690 |
| Rows of the game's shop | 1,101 | 1,092 (0.8% fewer) | 1,074 |
| Chosen slots | 131 | 131 | 131 |

**What they gain:** made-up names over a gap of the inventory, 400 of each height, more than half of whose letters showed.

| Letters | 6 high | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|
| Black, before | 318 | 299 | 305 | 281 | 259 | 253 |
| Black, after | 199 | 126 | 10 | 4 | 2 | 2 |
| White, after | 176 | 102 | 5 | 1 | 1 | 0 |
| On a tight plate, before | 283 | 272 | 279 | 262 | 239 | 0 |
| On a tight plate, after | 0 | 0 | 0 | 0 | 0 | 0 |

- **A name that lies wholly in one slot** still shows, up to about 30 pixels wide. Nothing tells it from an item's picture.
- **The scroll track** lost 250 parts of 11 lines or fewer. 242 of them were single lines.
- All real chosen slots that we have hold throwing stars. A frame round another item was only drawn.
- The dialog that asks for a number has a field in its blue, so no slot has room there: 0 of 206,064 with the old rule too. The fault needs a dialog of that blue without a field. The test draws one.

## Tests

| Command | Result |
|---|---|
| `pytest -n 2 -rs` on six files near the change, with the owner's pictures | 512 passed |
| `pytest -n 2 -rs tests/test_reader_in_browser.py` | 14 passed, 1 skipped (Windows alone) |
| `npm test` in `official-web-app` | 880 passed |
| Its browser test of the report page, after `npm run build` | 8 passed |
| `check-rules leafpeek/`, `tcw validate` | nothing found; 0 errors, 0 warnings |

**Not run:** the full suites, `npm test` at the root (nothing under `web/` changed, so nothing was rebuilt there either), and anything on Windows.
