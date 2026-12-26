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

- **The reader says it.** `PlayerShop` gets `text_in_view`, one entry for each row, read or not: True where its name line and price line are, over
  their whole width, only the row's own ink and background or the pointer's hand where that is found, and both read as text, the price to its end or to the hand.
- **Rule 6 uses it.** An unread row does not count as unread for rule 6, if in both pictures of the hover:
  1. every point where the mouse can be is in the text's columns: window columns 42 to 203, the row's last, where the hand is found; else 3 pixels or more inside 42 to 202;
  2. every row that the mouse can be on reads;
  3. from the unread row down to the lowest of those, every row has its text in view, whether it reads or not, but for the hovered row where the description itself lies over the end of its text (the mouse in the row's top 10 pixels);
  4. the unread row reads in neither picture. If it reads in one, a row may have been taken out, and the rows below it have moved up.
- **A row that reads, with something over its end, stops the hover,** also where every row reads: at the hovered row or any above it, where neither the hand nor the description lies. At the screen's edge the box may begin 24 pixels higher than its name says, by the line naming the maker, so rows that near are not asked. This closes a wrong check that the start makes too.
- **A last row that never reads is a row.** `ShopSlots` took one that was added at the end of a short list for an empty place under a cover, and the hover on it was of no row. Its text in view says that it is one.
- **Else all is as before.** The hover is refused, and the reason says to hold the mouse on the right end of the row where that would help. There the
  pointer hides nothing of the row, as the page's section already says.

**The conditions grew on 26 December 2026,** by the simulations and the safety review. The first draft had condition 1 alone, "as strong as a row that reads". But a window can begin below the unread row: the
inventory's first slots lie 44 pixels below its top.

**What condition 3 costs, measured:** the hand, in each of its forms, never covers the text of the row above (3,168 places). The description begins 23 pixels below the mouse. In the top 10 pixels of a row it covers the end of that row's own price,
which is why the hovered row is left out there. A window begins well above its items (the inventory's slots 44 pixels below its top), so it still shows over the row above. Where the screen's edge moved the box over a row between, the hover is refused, as on main.
**With the mouse on the piece's picture the hover stays refused,** with the advice. **In a browser's pictures** `text_in_view` is given, but the hand is found only beside the counts, so the hovered row never has it: refused, and without the advice.

Options weighed:

| Option | Why not |
| ------ | ------- |
| The row was unread without a description too | A window can stay open while the mouse is on none of its items. Then the check goes to a wrong row. |
| Name and price read, with the mouse anywhere | A window left of the text hides the pictures of all rows and no text. |
| Name and price read, whatever covers their ends | A name can read with something over the empty end of its line, so a window can lie there. |
| Turn rule 6 off | The simulation shows wrong checks (criterion 2). |
| Ask the reader whether the row's picture is in plain view | Item pictures have dark edges and shadows that look like a window's border; not certain. |

### 2. The cape's count

The part of the cape's picture right of a 1 is kept as a small picture (`leafpeek/builtin/templates/count-art-moon-and-sun-cape.png`): the slot's rows 20 to 30,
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
| Rule 6, and the right end of the row would help | A row further up does not read: another window may lie over the list. Hold the mouse on the right end of the row. | Hold the mouse on the right end of the row |
| Rule 6 else | A row further up does not read: another window may lie over the list. If one does, move it off the list. | A row further up does not read: nothing is kept |
| Something lies over the end of a row that reads | Something lies over the end of a row: it may be another window. If it is one, move it off the list. | Another window may lie over the list |
| The row did not read without the mouse either, and nothing lay over it then, nor lies over it now but the hand and the description | This row of the shop does not read, so nothing can be kept for it. | This row does not read, so nothing is kept |
| The bar did not read without the mouse either | The shop's scroll bar does not read, so the row is not certain. | The scroll bar does not read: row not certain |
| A row changed, or a page was turned, under an open description, from its third picture on until the mouse leaves | The list changed under the mouse. Move the mouse off the list for a moment. | The list changed: move the mouse off it |

- **The scroll bar alone** is no change of the list. Where it comes into view with the page it last had, as the mouse goes to the right end of a row that reads, the hover counts. Else the page is not known, and that is the reason.
- **A reason rests on the last two pictures,** so that a window's end seen in every other one is always called that.
- **A refused hover** is one with an item that needs a check, seen in two pictures, over a row that can be that item's. Nothing is said, as today, where the item is mostly one of the player's own inventory: where every row in question is
  known to be another item (`no_row_can_be_it` in a report), and where none reads, also with the mouse away, and nothing proves it uncovered (`row_never_seen`).
- **This changes a decision of 2026-12-24** ("nor where the advice would do nothing"): the reason is now said, without the advice.

### 4. The report

- **The plugin says it.** The Market Analyzer's `data` gets `report`: the hover in the newest picture, with `reason`, a code; whether the stats read; what tells where the mouse is; the page; and the numbers of the rows in question, not read, and with their
  text in view. None without a hover.
- **The host takes little of it.** `readings.json` gets `plugins`, last. Only LeafPeek's own plugins are asked (by their folder), and only those fields are taken, each only where its value is a known code, a yes or no, or row numbers from 1 to 6. No text of a
  plugin gets through, so no seller's name can, and it stays under 400 bytes. The item's name and the sentences are not in it: the readings beside it have the item.
- **Of that moment.** The report is taken when the picture is, before the writing thread starts, and `seconds_old` says how old it was.

## Acceptance criteria

1. In a made shop whose first row never reads and has its text in view, a hover of two pictures on the third row, or further down, with the mouse in the text's
   columns and the row read makes one check, of that row. With the mouse on the picture it makes none and gives the first new reason.
2. In the simulation (6,000 random shops, with rows that never read and windows over the list), the branch makes no check for a wrong piece that
   the start 177d8cf4 does not make, keeps more hovers below such rows, and rule 6 turned off makes more wrong ones.
3. With a window that begins at any height from above the list down to 44 pixels above the mouse, over all, the left or the right part of the rows, no check is made for a description of its item with the mouse on the text, whether the hovered row
   reads or not. Where the first row reads and the window hides the hovered row but none well above, it is as on the start (Risks).
4. The real list reads six rows, the cape with count 1.
5. With each count 1, 11 to 19 and 21 drawn on the cape's picture, and each known form of the hand at every place 1 pixel apart
   over the slot, every reading is None or the true count. A plain box, or another cape, can hide a digit wholly, of any item; there the kept picture gives no wrong count that
   the start does not give.
6. Every row of the table in section 3 has a test in which the page and the overlay say those words, and each overlay line has at most 47 letters.
7. For every refused hover of the simulation (as defined in section 3) a reason is given.
8. A `hover` report's `readings.json` has `plugins.market_analyzer.reason`. A seller's name that a plugin puts in any field is not in it.
9. `text_in_view` is False for a row with anything over either line, tried with a window up to and from each column of the text.
10. No hover that main checks is lost, in every height and column of a row, in shops of 1 to 24 rows and in the owner's stored recordings, but where the list's length changed.

## Risks

- **A row that does not read in one of the two pictures, with a window over its end in the other,** still stops the hover (round 3). With the row unread in both, and then read once the window is gone, main's check for a wrong row stays.
- **A window that leaves every row well above readable** can still make a wrong check, as on the start, where it hides the hovered row or the hand is not found: the hand and the description hide that row in ordinary hovering too.
- **A window whose colours are exactly a row's text and background** over a whole line would pass as the row's text. It passes as a read row today too.
- **An older host** gives no `text_in_view`; then rule 6 is as before.
- **The cape's mend alone cures the owner's own case.** The rule matters for other rows that do not read.
- **More lines on the overlay** when the player's inventory lies over rows that never read. They can be hidden with Checks.
- **The whole report picture was not at hand**, only its list. The report's own hover is tested with a made description over the real list.
