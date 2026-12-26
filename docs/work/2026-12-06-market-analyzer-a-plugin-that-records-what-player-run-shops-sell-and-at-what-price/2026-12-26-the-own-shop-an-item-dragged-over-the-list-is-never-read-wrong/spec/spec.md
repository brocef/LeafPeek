# The own shop: an item dragged over the list is never read wrong

## Capability changes

- **Changed:** `reading/player-shops`. Its gaps say that a count which a dragged item can lie over is left unread, and that an empty slot under a dragged item
  is known to be empty where enough of the row's price line is in sight.
- **Changed:** `plugins/market-analyzer`. Its gaps name the case under "Problem", point 1, as mended.
- No taxonomy term is new, changed or removed.

## Problem

The owner stocks their own shop by dragging items from the inventory onto the shop's list. The game draws the carried item at half strength beside the closed
hand, 5 columns left of the hand's picture and 4 or 5 rows above it (`pointer.DRAGGED`, `leafpeek/builtin/pointer.py:71`). The inventory's reader counts that place
as covered (`leafpeek/builtin/inventory.py:169`). The player shop's reader asks for the hand alone (`leafpeek/builtin/player_shop.py:369-378`).

**How it was measured (26 December 2026, commit 177d8cf4).** The 100 item pictures that come with LeafPeek were drawn at half strength beside both closed hands,
over drawn shops, and read as the game's own pictures, and as Chrome sends them from a Mac and from Windows at the four starts.

| What the item was over | Pictures | Read wrong | List read too long |
|---|---|---|---|
| Anywhere over the list, the game's own pictures | 3,000 | 3 counts | 43 |
| Anywhere over the list, a browser's pictures | 3,000 | 4 counts | 52 |
| A count, or near it, all kinds of picture | 600 | 3 counts | - |
| The place of an empty slot's picture | 600 | 1 count (of a row beside it) | 171 |
| An empty slot, its picture or its text | 600 | 0 | 23 |
| The list's four edges | 600 | 1 count | 10 |
| The rows' text | 600 | 0 | 2 |
| A scroll of any tier over a shortened scroll name's picture | 600 | 0 | 0 |

1. **A count is read short.** 23 becomes 2, 100 becomes 1, 200 becomes 20. Every wrong reading was a count. No name, price, bundle, sold mark, title or seller
   was wrong in any of the 9,600 pictures.
2. **A short count becomes a sale.** Two pictures in a row are enough (`visits.py`, `confirmed`). With a dagger held over the 3 of 23 bundles of 3 Safety Charms, the
   Market Analyzer recorded a sale of 63 of them; over the end of 100 Dragon Skins, a sale of 99. Nothing was sold.
3. **An empty slot looks like a row that does not read.** `_empty_under` (`player_shop.py:530-548`) asks for the whole place of the slot's picture in its empty
   colour, so an item over it, even in part, makes the list one or two rows longer. Over the text of an empty slot this happens only in a browser's pictures: there the
   hand is looked for beside the counts alone (`COUNTS`), so its black outline is taken for a letter.
   One row too many ends no check, since `ShopSlots.length` keeps a page as long as it was seen to be. Two too many can: on a last page of two rows that was only seen so,
   the hovered piece's check ended once the item was gone.
4. **In a browser's pictures a pale box over a row's text ends the list there** (found by the spec's review). A box of the inventory's frame colour passes for the colour behind a sold row, the
   row for a sold one without a word, and so for the end: one row in place of six, with the last row said to be in sight. It is so without any dragging.

**The twelve real cuts today.** No count or price is wrong in any. In the game's own pictures none is too long. As a browser's pictures, eight of them (537, 627, 685,
753, 754, 790, 792 and 833) are too long at some start, by one row or two.

## Goals

1. No count is read short or wrong under a dragged item, in every player's shop, in the game's own pictures and in a browser's at its four starts, also at the
   list's four edges. Names, prices, bundles and sold marks stay as right as they are.
2. A count or price that a dragged item covers makes up no sale, in the own shop and in others', but for the two cases named under Risks.
3. An item over an empty slot does not make the list look longer, and the checks and labels of its page stay.
4. No row that has an item is ever taken for an empty one.

## Non-goals

- **NPC shops.** Nobody knows whether items are dragged there. That they are not stays an assumption.
- **Working out a count through the half-strength item.** It is left unread.
- **The window itself.** With the item or the hand over the coin beside the mesos, the window is not found, as today with the hand alone.
- **A closed hand under the small mouse picture**, which the game's own pictures do not know (`reading/inventory` says so too).
- **`slots._tinted` and `hovers.py`**, which another item changes now.
- **What the owner does to their own stock.** A stack that they lower, or take out and put up again with fewer, is recorded as a sale also when every count reads right. Whether the shop is open would tell, and that
  is the item `2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open`.
- **Sales recorded before.** False sales from short counts may be stored. They stay, and count in the sold values. Nothing looks for them or repairs them, since a stored sale does not say how it was read.

## Design

**What counts as covered.** The player shop's reader asks for the hand together with the place where a closed hand draws the item it drags, whether or not one is
there, as the inventory does. A count whose next digit can lie in that place is not read. A closed hand is also drawn for a click, so a count beside a click is unread
for that moment too.

**Where the hand is looked for.** The item reaches up and left from the hand, so the hand can be below the window's area while the item is over the last row. The area
ends 9 rows below the last slot, and the closed hand begins about 11 rows down its own picture: with nothing added, no pixel of it is in the area in the worst place; with 12
rows more, at least 61 are. On the left nothing is needed, since the list begins 5 columns inside the window: at least 68 of the hand's pixels are in it whenever its item touches a slot.
Above and on the right the hand is always inside.

In a browser's pictures only a part of the window is searched, as the whole takes too long. That part grows from the counts' 48 columns to every place where a hand's item
can touch a slot's picture.

**When a row counts as sold.** Unchanged for reading: when any pixel of its name line has the colour behind a sold row, exactly in the game's own pictures and nearly in a browser's. There a light pixel of the hand
can have it too. The row is then read by a sold row's colours, in which the text of a row for sale is no text at all, so it is left unread, never read as sold. Two things follow, both new:

- A row that counts as sold and shows no text is one that does not read, never the end of the list: the game draws an empty slot in the colours of a row for sale. That mends point 4.
- Whether a slot is empty is always asked in the colours of a row for sale, whatever the row counts as. So the hand's light pixels cannot hide an empty slot, and a sold row, whose background fits nowhere then, is never empty.

**When a slot is empty.** Two rules, and either is enough. Where the hand or its item touches the slot, both are asked.

- *The place of its picture is in sight*, as today: all of the empty colour, with the shop's darker line from three rows above the slot, which an inventory's equal slot lacks. New: a line of text whose first columns show only the row's
  own colour has no text, since every name and price begins at the same column (`ROW_PEN`). So the hand's outline further right is no letter.
- *The hand or a dragged item lies over that place.* Then what is left of it and of that line in sight must be empty, both lines must show nothing but the row's own colour outside the
  covered place, and the price line must show more than 7 columns together that are in sight and of that colour in all 11 of its rows, where even the shortest price, "1 for 1 mesos", has letters. No price has so wide a gap: its widest is
  7 columns. The hand and its item are at most 41 columns wide and that price is 72, so some such part is always in sight.

**The Market Analyzer.** An unread row says nothing about its place in `visits.change`, `news` and `confirmed`, and an item seen in fewer rows than before is not compared
(`visits.compare`). So nothing is changed there unless a test over a sequence of pictures shows a need.

**Choices not taken.** Leaving a count unread only when mixed colours are seen would keep more counts, but a dark or pale item leaves none to see. Reading the empty slot
through the half-strength item was left out for the same reason.

## Acceptance criteria

1. **Counts.** For both closed hands, item pictures of `leafpeek/tables/item-pictures/` at half strength, and rows with counts of two and three digits, at places all over the counts of all six
   rows: the row's true count or no reading. In the game's own pictures, and from both kinds of Chrome at the four starts. The test fails on commit 177d8cf4.
2. **Edges.** The same with the hand above, left of, right of and below the list, also where fewer than 8 of its pixels are inside the reader's area.
3. **Names, prices, bundles, sold marks.** The same sweep over the rows' text gives the true value or none, for prices of one to seven digits, bundles above 1, shortened scroll names under a scroll of each tier, and sold rows. Under the hand's light pixels a row for sale is never read as sold, nor a sold one as for sale.
4. **Empty slots.** With no other window over the list, and with the hand and an item over any empty slot, over its picture's place, its text or both, the reader gives exactly as many rows as the list has, and says that its last row is visible.
5. **No row is lost.** In every picture of criteria 1 to 4 the reader never gives fewer rows than the list has. Nor does it with another window over the rows' text, in the inventory's frame colour, a pale grey, a description's blue and the colour behind a sold row, with and without an item held there, and with the inventory's empty slots, drawn with their real dark line, where the shop's pictures are.
6. **The twelve cuts.** Each gives the list's true number of rows, and each row's true values or none, as the game's own picture and as both kinds of Chrome's at the four starts. The implement round has a table of what each gives.
7. **No sale.** Pictures of the own shop are read and given to the Market Analyzer in order: a list in plain view, an item held over a count, a price or an empty slot for two pictures, the plain list, the item for eight, the plain list. No sale is recorded. An item
   over the 3 of 23 and one over 100 are among them, and record a sale on commit 177d8cf4. A bundle that really sells meanwhile is recorded once, when its count is in sight again. In another player's shop there are two visits, of which one shows the count only under the item.
8. **Checks and labels.** With a check on a row of the page, an item held over the empty slot below the last row, also from the first picture of the page on, ends no check, and the rows in sight keep their labels. An item over two empty slots of a last page of
   two rows, from its first picture on, ends no check either; that one fails on commit 177d8cf4.
9. **Time.** The reader's time for a picture grows by at most 3 ms in the game's own pictures and 10 ms in a browser's: with nothing changed since the picture before, with the 12 rows below the area changing, and with the list changing, each with and without a hand.
   The old and the new code are measured in turns, on a quiet computer, or the implement round says that it was not.
10. The near tests pass, `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` has no errors.

## Risks

- **Two rare false sales stay**, as they are today. In the own shop: two stacks of one item at one price, of which the second was never read; the first is taken out, and the second is then taken for it, sold from. And two visits that each read only the other one of two such stacks. Both need a stack
  that is never read before the other goes, so they are not mended here; the capability names them.
- **A hand over an empty slot with a description beside it** can still make the list too long, as today: too little of the row is in sight then.
- **Counts unread more often** in every player's shop while a closed hand is near them. The Market Analyzer and the Debugger keep the last reading.
- **Time.** The area searched is wider, and its 12 rows below the window's area can show the moving game, so the search is done anew more often. Criterion 9 bounds it.
- **A window at the picture's lower end**, with fewer than 12 rows below its area: the hand is then cut off there too, and may not be found. The older checks for part of a digit remain.
- **Real pictures.** None of the owner's cuts has an item straight over a count of two digits. Those are made up from real item pictures and from the place that was measured in 32 pictures of a recording.
