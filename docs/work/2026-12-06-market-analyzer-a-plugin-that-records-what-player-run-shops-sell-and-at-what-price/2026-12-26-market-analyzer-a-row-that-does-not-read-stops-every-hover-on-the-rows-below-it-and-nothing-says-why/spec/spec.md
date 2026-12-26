# Spec: hovers below a row that does not read, and a reason for every refused hover

Written 2026-12-26 on the start 177d8cf4. "Rule 6" is the rule of `leafpeek/plugins/market_analyzer/hovers.py` that no row well above
the hovered one may be unread.

## Capability changes

- `plugins/market-analyzer`: a hover counts below a row that does not read, with the mouse on the row's text; every refused hover has a reason.
- `reading/player-shops`: "Moon and Sun Cape" reads its count; a program is told where an unread row's two lines are in plain view.
- `tools/development-reports`: a report holds what the plugins say of the hover.

## Problem

**The cape's count.** With the Windows letters, the real list (`tests/fixtures/windows/shop-list-with-an-unread-cape.png`) reads five of
its six rows. The fourth gives name `read`, price `read`, count `not_read`, and the code `perhaps_covered`.
After the 1, the cloud has four pixels of (255, 238, 221) in the digits' sixth fill row. `slots._tinted` (`leafpeek/builtin/slots.py:309`)
takes two such pixels for part of a hidden digit.

**The rows below.** `Hover.clear_above` (`hovers.py:145`) asks that no row that ends 24 pixels or more above both the description and the
hovered row is unread. The cape never reads, so no hover well below it can count.

**What rule 6 is for.** A window of the game over the list can hold a piece with the name of a row that it hides. The description is then
the window's, and the row reads once the window is gone. A row above that does not read is the only sign of such a window.

**No reason.** `Places._why` (`hovers.py:352`) leaves out the rows that rule 6 refuses, and says nothing. It also says nothing where the
row under the mouse, or the scroll bar, did not read without a description either, and where the description is an old one after a change
of the list.

**The report.** `readings_file` (`leafpeek/host/readings_file.py:25`) writes what the readers gave. Nothing of a plugin is in it.

## Goals

1. A hover below a row that does not read can count, and no check goes to a wrong piece because of it.
2. The cape's count reads, and no count reads short because of it.
3. Every refused hover has a reason: on the overlay, on the page, and in the report.

## Non-goals

- Naming a window that lies over the list. That is `2026-12-22-player-shop-reader-tell-when-a-window-of-the-game-lies-over-the-shop-such-as-to-sell`.
- The rows of the player's own shop under a dragged item, and the pointer's search: other agents work there.
- Any other change to `slots._tinted`, or to the counts in a browser's pictures, where that check is not asked.
- The rules for the row under the mouse, the edge, the page and the 3 seconds.

## Design

### 1. When a row above says nothing against the hover

A window is a rectangle, and the mouse is on it when the description is of an item in it. So if the mouse is in the columns of the rows'
text, a window that reaches up to a row above covers part of that row's text. If that text is wholly in plain view, no such window is there.

- **The reader says it.** `PlayerShop` gets `text_in_view`, one entry for each row: True for a row that was not read whose name line and
  price line are, over their whole width, only the row's own ink and background, whose price reads to its end, and whose name begins at
  the usual column. False for every other row, also for one that was read.
- **Rule 6 uses it.** In each picture, an unread row with its text in view does not count as unread for rule 6, if every point where the
  mouse can be is in the text's columns: 3 pixels or more inside window columns 42 to 202. Both pictures of the hover must allow it.
- **Else all is as before.** With the mouse on the row's picture (window columns 5 to 41) a window that hides only the pictures would
  leave the text in view, so the hover is refused, and the reason says to hold the mouse on the name.

This is as strong as a row that reads: what a read row shows against a window over the mouse's columns is its text too.

Options weighed:

| Option | Why not |
| ------ | ------- |
| The row was unread without a description too | A window can stay open while the mouse is on none of its items. Then the check goes to a wrong row. |
| Name and price read, with the mouse anywhere | A window left of the text hides the pictures of all rows and no text. |
| Name and price read, whatever covers their ends | A name can read with something over the empty end of its line, so a window can lie there. |
| Turn rule 6 off | The simulation shows wrong checks (criterion 2). |
| Ask the reader whether the row's picture is in plain view | Item pictures have dark edges and shadows that look like a window's border; not certain. |

### 2. The cape's count

The part of the cape's picture right of a 1 is kept as a small picture (`leafpeek/builtin/templates/count-art/`): the slot's rows 20 to 30,
columns 5 to 31, cut from the owner's lossless picture. Where `_tinted` or its neighbours would say that a digit is partly hidden after a count, and all 88
pixels of the next digit's place are exactly those of the kept picture at the same place, nothing is hidden there, and the count is read.

- **Why it is safe.** A further digit, a hand or a window changes at least one of the 88 pixels. The hand found by its pictures is still
  asked first, and so are the hand's colours.
- **Only the game's own pictures.** In a browser's pictures `_tinted` is not asked, so nothing changes there.

Options weighed:

| Option | Why not |
| ------ | ------- |
| Count only tinted pixels that fit one digit | The cloud's fit a 4 and a 9. It also misses real slivers (the spec of `2026-12-06-stop-the-mac-s-tinted-digit-check-losing-counts-beside-one-item-picture`). |
| Ask for more tinted pixels than 2 | A sliver of a digit beside a window can show 2 or 3. |
| Add the cape to `leafpeek/tables/item-pictures` | That names items in every inventory, for every reader. More than is needed, and its limits were measured with 100 pictures. |

### 3. A reason for every refused hover

New reasons, by the rules of `under_mouse.py` (the second picture, for its item only):

| When | Page | Overlay |
| ---- | ---- | ------- |
| Rule 6, and the mouse on the text would help | A row further up does not read, so another window could lie over the list. Hold the mouse on the row's name, not on its picture. | Hold the mouse on the name, not the picture |
| Rule 6 else | A row further up does not read, so another window could lie over the list. If one does, move it off the list. | A row further up does not read: nothing is kept |
| The row did not read without the mouse either | This row of the shop does not read, so nothing can be kept for it. | This row does not read, so nothing is kept |
| The bar did not read without the mouse either | The shop's scroll bar does not read, so the row is not certain. | The scroll bar does not read: row not certain |
| The list changed under an open description | The list changed under the mouse. Move the mouse off the list for a moment. | The list changed: move the mouse off it |

- **A refused hover** is one with an item that needs a check, seen in two pictures, over a row that can be that item's. Where every row in
  question is known to be another item, the piece is in the player's own inventory, and nothing is said, as today.
- **This changes a decision of 2026-12-24** ("nor where the advice would do nothing"): the reason is now said, without the advice.

### 4. The report

- **The plugin says it.** The Market Analyzer's `data` (docs/plugins.md) gets `report`: the hover in the newest picture, with `reason` (the
  code of the reason, `one_picture` after the first picture, or `no_row_can_be_it`), the page's words, the item's name, the rows in
  question, the rows not read, those of them with their text in view, the page, and when the picture was read. None without a hover.
- **The host writes it.** `readings.json` gets `plugins`, last: for each plugin that is on and whose `data` has a `report`, that report, with
  `seconds_old` against the saved picture. Nothing else of a plugin's data is written, so no seller's name can come in by it.

## Acceptance criteria

1. In a made shop whose first row never reads and has its text in view, a hover of two pictures on the third row, or further down, with the mouse in the text's
   columns makes one check, of that row. With the mouse on the picture it makes none and gives the first new reason.
2. In the simulation (3,000 random shops, with rows that never read and windows over the upper rows), the branch has no wrong check that
   the start 177d8cf4 does not have, more hovers kept below such rows, and rule 6 turned off has wrong checks.
3. With a window over a row above, wherever its sides are, no check is made for a description of the window's item, for every column of the mouse on it.
4. The real list reads six rows, the cape with count 1.
5. With each count 1, 11 to 19 and 21 drawn on the cape's picture, and each known form of the hand, and a plain box, at every place 1 pixel apart
   over the slot, every reading is None or the true count.
6. Every row of the table in section 3 has a test in which the page and the overlay say those words, and each overlay line has at most 47 letters.
7. For every refused hover of the simulation (as defined in section 3) a reason is given.
8. A `hover` report's `readings.json` has `plugins.market_analyzer.reason`, and no seller's name or title in it.
9. `text_in_view` is False for a row with anything over either line, tried with a box over each column of the text.

## Risks

- **A window whose colours are exactly a row's text and background** over a whole line would pass as the row's text. It passes as a read row today too.
- **An older host** gives no `text_in_view`; then rule 6 is as before.
- **More lines on the overlay** when the player's inventory lies over rows that never read. They can be hidden with Checks.
- **The whole report picture was not at hand**, only its list. The report's own hover is tested with a made description over the real list.
