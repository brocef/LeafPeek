# Spec: read a player shop's scroll bar when part of it is covered, and know a list too short to scroll

Status: a proposal, waiting for the orchestrator's answer. No code has changed. Measured on 2026-12-19 with trial scripts outside the repository.

## Capability changes

- **Changed: `reading/player-shops`.** The place of the thumb is read while something covers the rest of the bar. A list too short to scroll is known. The gaps about a
  short list and about a shop with exactly six rows go.
- **Changed: `plugins/market-analyzer`.** The player's own shop with six rows or fewer is compared while it stays open, so its sales are recorded. The gap that names "a short
  list" goes.

## Problem

`_scrolled` (`leafpeek/builtin/player_shop.py:226`) gives the thumb's place only when every other line of the track is empty. A description or the mouse usually lies there.

A list with six rows or fewer has no thumb, so nothing is known of it. The Market Analyzer cuts the player's own shop into parts only when the first row is known to show
(`leafpeek/plugins/market_analyzer/visits.py:224`). Such a shop's sales are therefore not recorded while it is open.

### What the bar looks like

Every picture in the data folder was read: 1,890 show a player's shop, 1,395 of them LeafPeek's own captures and 495 from Chrome on Windows.

- **The thumb** stood at 0, 93 or 186 only, and never at two places at once.
- **The arrows are blue when the list can scroll,** also at its two ends. Each has one look in all own captures, and the same look, pixel for pixel, in the Windows pieces
  in `tests/fixtures/windows/covered`.
- **Both arrows are grey when the list is too short.** This was so in all 54 pictures with an empty track, with 0 to 6 rows. Exactly six rows is still a short list: the
  owner's own shop had grey arrows at six rows, and a thumb once it had a seventh.
- Blue and grey differ by about 65 of 255 in brightness.

| Arrows in sight, browser's pictures | Pictures |
|---|---|
| A whole thumb, and at least one blue arrow | 303 of 303 |
| A whole thumb and a grey arrow | 0 |
| An empty track and a blue arrow | 0 |
| No thumb in sight, at least one grey arrow, no blue one | 115 (54 of them with the whole track free) |
| No whole thumb, only blue arrows | 77 |

In own captures, every one of the 1,393 pictures with a whole thumb has the upper arrow in sight, blue.

## Goals

1. The thumb's place is read from one whole thumb, whatever covers the rest of the track.
2. A list too short to scroll is known, and never mistaken for one whose thumb is covered.
3. Every place read today stays the same. A wrong place is worse than none.
4. The sales of a short own shop are recorded while it is open, and no row is recorded more often than today because of this change.

## Non-goals

- Counting pages that show the same items (`2026-12-13-market-analyzer-count-every-page-…`). It uses the place, and waits for recordings.
- Keeping a covered row's label by the thumb alone (`2026-12-10-market-analyzer-keep-a-covered-row-s-deal-label-…`).
- Other windows' scroll bars, and a thumb of which only a part is in sight.

## Design

### 1. The reader's rule

The four questions are asked in this order. "Whole" means every pixel: equal in own capture, near in a browser's picture.

| What is in sight | Result |
|---|---|
| One whole thumb, and the rest of the track empty (today's rule) | its place |
| One whole thumb, at least one whole blue arrow, no grey arrow | its place |
| No whole thumb, at least one whole grey arrow, no blue arrow | a short list |
| Anything else: two thumbs, a thumb cut by a cover, an empty track with no grey arrow | not known |

**Why ask for an arrow as well.** Other windows of the game draw the same thumb, on another track. One lying over the bar could bring its own. The arrow costs nothing: no real
picture has a whole thumb without one.

**How a short list differs from a covered or missing thumb.** By the grey arrow, not by the empty track. A track that is empty because the thumb is not drawn yet, or because
a cover looks like the track, keeps blue arrows or shows none, so it is not known. No half-drawn bar was seen.

**In a browser's pictures** the thumb and track keep their limits (6 in brightness, 24 in colour). The arrows need wider ones, 10 and 60: a start that is a column off moves
them by up to 6.3 and 45, and the other colour of arrow is at least 64 and 112 away. With the thumb's limits, arrows at such a start are often not recognised.

### 2. What is said of a short list

| Value | Short list | Why |
|---|---|---|
| `first_row_visible` | True | the whole list is in sight |
| `last_row_visible` | True | the same, also with exactly six rows |
| `scroll_position` | **0** (advised) | the list stands at its start and cannot move |

The other choice for `scroll_position` is None, "there is no thumb". It is the more literal one. But the Market Analyzer reads None as "the bar was not read", and then does not use
a remembered row for its verdict (`main.py`, `strict`). With 0 no plugin needs a special case. The Debugger would say "start and end of the list shown, scroll bar at 0 of 186".

### 3. The Market Analyzer needs one change, in `visits.py`

Without it, knowing short lists does harm. Two things were seen when the real pictures were replayed:

- **A cover over the empty places looks like more rows.** The reader gives a covered empty place as an unread row. A list of two rows then seems to have four places, the visit
  is ended, and the next part is not compared. Sales are lost, and visits without rows are written.
- **Putting items into the own shop** ends a visit for each item. The owner did this on 2026-12-19.

The change, in how two pictures of the top of the own shop are compared (`change`, `news`, `confirmed`, `_at_top`):

1. A place past the list's end is known to be empty. An unread place is not known, and is compared with nothing.
2. Rows put in at the end join the visit and do not end it.

3. A change in place that a row taken out explains as well is a change of the list, and is not compared.

**Amended while it was built (2026-12-19).** Point 3 was not in the first spec, which said that lists of six places or more behave as today. Point 3 applies to them too. In 400 made-up long
shops every figure stayed the same when each item is at one price once. When several stacks show the same item at the same price and the owner also puts in and takes out, 4,791 items
are recorded where it was 5,177, of 9,868 sold, and 46 too many where it was 66. `verdict.py` is not touched.

### 4. The docstring

It says that no short list was recorded and that every bundle was 1. Both are corrected. Bundles over 1 are read right (the item's third comment); no code changes for them.

## What was counted

### The reader

| | Own capture | Browser |
|---|---|---|
| Pictures | 1,395 | 495 |
| Place read before | 1,380 | 124 |
| Place read after | 1,393 | 303 |
| at 0 | 1,378, then 1,390 | 39, then 152 |
| at 93 | 0, then 0 | 0, then 13 |
| at 186 | 2, then 3 | 85, then 138 |
| **Places that changed** | **0** | **0** |
| Short lists found | 0 (none recorded) | 115, of 17 sellers (54 by an empty track alone) |
| Still not known | 2 | 77 |

- All 158 different newly read bars were looked at: each thumb is where the reading says.
- In the 92 pairs of another player's shop and a place, no two pictures show different rows at the same place.
- `last_row_visible` becomes False where it was None in 138 pictures with six rows.

### What could be read wrongly

| Tried | Result |
|---|---|
| The thumb at each of its 187 places, a short list and an empty bar, sent as Chrome does from a Mac and from Windows, at the four starts | 1,512 of 1,512 right |
| 12,000 covers over the bar (the hand, a see-through box, the track's colours, the thumb's colours, pale), exact and sent by a browser | 7,576 right, 4,424 not known, **0 wrong** |
| The thumb with its track, searched in 758 recorded pictures | only in player shops and in 14 more pictures of recordings that show one |

What remains possible:

- a second window with exactly this bar, lying exactly over this one, with the real thumb hidden. None was seen;
- a picture taken while the list moves, with the thumb already at its new place and some rows still old. That is so today too. The own shop needs two pictures that agree.

### The Market Analyzer, over the real pictures

| | Visits | Listings | Sales | Covered rows that keep their label |
|---|---|---|---|---|
| Today | 85 | 682 | 1 | 65 |
| Thumb alone | 85 | 682 | 1 | 119 |
| Short lists too, `visits.py` as it is | 92 | 696 | 1 | 119 |
| Short lists too, `visits.py` changed | 85 | 682 | 1 | not counted again |

- The own shop's first row was known in 0 of its 161 browser pictures, and is in 57.
- Other players' shops are recorded as today: their visits do not use the bar. Only labels and the verdict do.

### Made-up own shops of one to six rows, 400 of each kind

| | Items sold | Recorded today | `visits.py` as it is | `visits.py` changed |
|---|---|---|---|---|
| Only sales | about 6,880 | 0 | 3,736 | 4,915 |
| The owner also puts items in and takes them out | about 8,400 | 0 | 4,010 | 5,646 |

"Today" is 0 because each shop stayed open to the end. No shop recorded more than it sold in these runs.

**With the code as built,** in new runs that also cover places and hide the bar more often: 4,046 of 5,632 items (only sales) and 5,452 of 8,429 (also put in and taken out). In 3 and 1 of the 400
shops, 4 items too many were recorded each time, all by the old fault below, which has an item of its own now.

### Is anything counted twice?

- **Records: yes, in two totals, as for long lists today.** Each sale ends a part, and the next part lists the rows again. "Shop visits" and "listings kept" grow, and the page's
  average listed price counts those rows again. The usual price and the current listings take a shop's newest record only.
- **Sales: an old fault can reach short lists.** When a count changes while the bar is not read, a part can hold both counts of one row, and a later sale is counted too high. It
  happened in 1 of 400 made-up shops with a long list, and in 1 of 400 short ones in an earlier run without the change to `visits.py`. Reading the bar more often makes it rarer.
  It deserves an item of its own.

## Acceptance criteria

1. Every place read today in the 1,890 pictures is the same after the change.
2. Over the same pictures: at least 1,393 places in own captures and 303 in the browser's, and 115 short lists there.
3. A whole thumb at 0, 93 and 186 is read with a cover elsewhere on the track, in own capture and at the four starts from both systems.
4. Not known: two thumbs; a thumb with one pixel changed; a whole thumb with other lines covered and no arrow in sight; an empty track with blue arrows or with covered ones;
   a thumb together with a grey arrow.
5. A short list with 0, 2 and 6 rows gives True, True and 0, also with one arrow and part of the track covered.
6. Random covers over the bar never give a wrong place or a wrong short list.
7. An own shop of two rows, left open: one of five is sold, and one sale of one item is recorded before the shop closes. The test fails today.
8. A cover over that shop's empty places ends no visit and records no sale. Six items put in one after another make one visit.
9. The existing tests of `visits.py` pass unchanged.
10. The time to read a shop's window is measured before and after, once the computer is quiet, and stated. It has not been measured yet.
11. The docstring, `docs/design.md`, `docs/compatibility.md` and the two capabilities say what is read now.

**Existing tests whose expected values change,** found by running five test files with the trial rule (33 failed, 549 passed, 33 skipped):

- `test_player_shop.py`: the bar under the pointer (6 of its 7 places), frame 304 in two tests, and an empty row with the bar covered;
- `test_player_shop_browser.py`: 16 of the sampled pictures, whose kept readings gain a place. Three recorded windows failed as well, at starts a column off, because the
  trial used the thumb's limits for the arrows. With the wider limits of design 1 these three passed unchanged in a second trial;
- `test_remembered_on_real_pictures.py`: 5 Windows pieces, which now read 0.

## Risks

- **The grey arrows' exact pixels are not on this computer.** Own capture compares exactly, and only a browser has shown them here. They must be cut on the Windows computer (below).
  Until then short lists can be built and tested for a browser only.
- **No exact short list was measured by me.** The request names three of them (12:33:04, 12:33:43 and 12:37:01).
- **An arrow under the pointer may light up or look pressed.** Then it counts as not in sight, and the other arrow decides.
- **The thumb has been seen at three places only.** Any other place rests on made pictures.

## For the Windows computer

**1. The grey arrows,** before the code is written. Run in the repository with a capture of a short list in plain view. It writes two small pieces without any name:

```python
import sys, cv2
from leafpeek.builtin import player_shop, status_bar
from leafpeek.engine.analysis import analyse, corner, interface
pixels, areas = cv2.imread(sys.argv[1]), {}
analyse(pixels, [status_bar.EXTENSION, player_shop.EXTENSION], areas, font_set="windows")
view, (x, y) = interface(pixels, areas["player_shop"]), corner(areas["player_shop"])
cv2.imwrite("arrow-up.png", view[y + 154:y + 167, x + 204:x + 229])
cv2.imwrite("arrow-down.png", view[y + 380:y + 393, x + 204:x + 229])
```

The pieces of two different short lists should be equal.

**2. The 279 captures,** on main and then on this branch:

    .venv\Scripts\python tools\measure_browser_player_shops.py FOLDER --own-capture --names PATTERN --out before.jsonl

`PATTERN` picks the exact captures. The tool is enough for the places. It does not write `first_row_visible` and `last_row_visible`, which tell a short list from a thumb at 0, so this
change adds both. Expected: the 53 places unchanged, up to 133 new ones (25 of them at 93), and the three short lists.

## Decisions needed

1. **Ask for a blue arrow beside the thumb?** Advised: yes. It loses no picture.
2. **Is one grey arrow enough for a short list?** Advised: yes. It finds 115 pictures; asking for an empty track as well finds 54.
3. **`scroll_position` of a short list: 0 or None?** Advised: 0.
4. **May this item change `visits.py`?** Advised: yes, in the same change. Without it, short lists should not be told to the Market Analyzer.
5. **The grey arrows from the Windows computer:** ask its session for the two pieces now.
6. **An item for the old fault** in which one part holds two counts of a row.

## QA plan (for the orchestrator to post as a comment)

- **Product change 1:** LeafPeek knows which part of a player's shop is shown while the mouse or a description covers part of the scroll bar. Open a shop with more than six
  rows, rest the mouse on a row so that its description lies over the bar but not over the thumb, and look at the Debugger's player shop line. It names the part shown. With the thumb
  itself covered, it says that the part is unknown.
- **Product change 2:** sales in your own shop with six items or fewer are recorded while it is open. Open such a shop and leave it open until something sells. The Market Analyzer's
  page shows the sale before the shop is closed, once, with the right number.
- **Also:** put several items into your shop one after another. The panel's number of shop visits rises by one, not by one for each item.
- **Should not change:** other players' shops are recorded as before.
- **Needed:** LeafPeek with the game open, and an own shop in the Free Market. Best on Windows, where short lists were recorded; then the same from Chrome at double size.
- **Not tested:** a list moved by the mouse wheel or the arrows, and a shop window partly outside the screen.
