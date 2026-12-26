# Spec: the button "Open Store" says when the player's own shop is open

## Capability changes

- Changed: `leafpeek.capabilities/reading/player-shops`. LeafPeek also reads whether the player's own shop is open or still being stocked.
- Changed: `leafpeek.capabilities/plugins/market-analyzer`. The own shop is recorded from its opening on, and a newly opened shop makes no sales
  out of what the last one had left.
- No taxonomy change: "stocking" and "opening" are plain words here.

## Problem

**What the owner gets.** Today, putting up fewer of an item than the last shop had left is recorded as a sale. Those sales never happened, and they
count in the item's sold value. With this change, nothing is recorded while the shop is being stocked, and the first record after the opening
counts no sales against the shop before it.

**How it works today.** All in `leafpeek/plugins/market_analyzer/`:

- A shop is the player's own when its seller is the character's name (`own`, `visits.py:90`). The button plays no part, and nothing reads it.
- The own shop's visit is cut into parts whenever the top of its list changes (`_at_top`, `visits.py:430`). A part whose rows changed in place is
  compared with the part before it. A visit's first part is compared with the shop's last finished record, however old (`main.py:355`,
  `store.py:516`).
- A drop in an item's stock at the same price is a sale (`compare`, `visits.py:517`). A sale gets the time at which its part began
  (`store.py:428`).
- Nothing keeps how long an item has been for sale, and nothing shows it.

**What goes wrong.** Run on this branch's code with made-up shops, the own shop's list in sight whole:

| What the player does | Sales recorded | Right |
|---|---|---|
| The last shop had 100 Opal left. The next day 60 are put up at the same price | 40 | 0 |
| The same, with the empty shop, or another item, seen first | 40 | 0 |
| The shop is closed and opened again within a minute, with 60 in place of 100 | 40 | 0 |
| While stocking, the last row of 100 is taken back and put up as 60, with the gap seen in one picture or none | 40 | 0 |
| The same, with the gap seen in several pictures | 0 | 0 |
| A shop that stayed open has 10 fewer after LeafPeek was started again | 10 | 10 |

Rows added, moved or taken back while stocking otherwise make no sales today: earlier work handles them (`rows_moved_up`, `visits.py`). They
do make records of a shop from which nobody could buy yet.

## Goals

1. The reader says of the own shop: open, being stocked, or not known.
2. While the shop is being stocked, the Market Analyzer stores no record and no sale of it.
3. The record begins with the opening, and its first part counts no sale against an earlier shop.
4. A shop whose button is never known is recorded exactly as today, and a shop being stocked is not left unrecorded because its button stopped reading.

## Non-goals

- **How long an item has been for sale.** Nothing keeps or shows it today, so there is nothing to correct. The record's start is the opening, so a later
  item can build on it.
- **Knowing the own shop by the button** instead of by the seller's name. The owner chose the name on 2026-12-08.
- **The price asked in the shop before this one**, shown while stocking: `2026-12-22-market-analyzer-in-the-own-shop-the-price-asked-for-an-item-the-last-time-from-before-this-opening-of-the`.
- **An event or a notice when the shop opens**, and anything new on the overlay.
- **Items dragged over the list while stocking**: `2026-12-26-the-own-shop-an-item-dragged-over-the-list-is-never-read-wrong`.
- **False sales already stored.** Nothing stored tells them from real ones.

## Design

### The button

The button is in the same window, at the place where another player's shop has "BUY ITEM". Measured from the window's corner (the origin of `COIN`,
`player_shop.py:99`), the cuts in `tests/fixtures/windows/own-shop/` begin at column 138, row 88. The button's face, inside its black edge, is columns
144 to 218 and rows 93 to 106.

The Windows recording `own-shop-stocking-20261226` (1,438 pictures, 6 a second) confirms the place, and says when each look is shown:

| Look | Pictures of that recording | Average colour of the face (red, green, blue) |
|---|---|---|
| Orange | 165 to 855, and 863 to 869 | 226, 145, 81 (cut 855) |
| Lit under the mouse | 856 to 861 | 241, 146, 69 (cut 856) |
| Pressed | 862 | 196, 129, 76 (cut 862) |
| Grey | from 870 on, 1.3 seconds after the press | 181, 173, 168 (cut 870) |

- **Grey does not mean "nothing to sell yet".** The button is orange in all 141 pictures with an empty list (165 to 305).
- **The Mac's grey is the same.** The 42 by 88 pixels of cut 870 equal those of the Mac's `m0-p2-1366-sharp-2026-12-03`, pixel for pixel.
- **The mouse on the grey button changes nothing but what the hand covers** (cut 892).
- **The seller reads while stocking**, in 646 of 691 pictures, and is always the character. After the opening it reads in all 569.

This is one shop, opened once.

### Reading it

`PlayerShop` gets a field `own_open`: `True` for grey, `False` for orange, `None` for not known.

- **Only two looks are compared: orange and grey.** Lit and pressed last for moments and give "not known", which changes nothing (below).
- **Only the telling pixels count**: those in which a look differs from the other one and from the orange "BUY ITEM". Orange has 416 of them, grey 1,050.
  "BUY ITEM" has the same orange behind its letters (60% of the face is equal: 416 of 1,050 pixels differ), so colour alone would take every other shop for one being stocked.
- **At least half of a look's telling pixels must be equal** to it. Anything else is "not known": a hand or a window over most of the button, another
  button, a look never seen.

Measured, as the share of telling pixels that are equal:

| Picture | Orange | Grey |
|---|---|---|
| Orange, the hand over its end (863) | 95% | 0% |
| Lit, pressed | 0%, 1% | 0% |
| Grey, all 1,387 pictures of the Mac's recordings | 0% | 99.9% or more |
| Grey, the hand on it (892) | 0% | 86% |
| Other shops with "BUY ITEM", 485 pictures, one lit | 0% | 0% |

**A browser's pictures** are never exact. There a pixel is equal when it is within 40 in each channel and within 8 in brightness. The pictures above, sent through
the tests' imitation of Chrome (Mac and Windows, four starts each), give:

| Picture | Orange | Grey |
|---|---|---|
| Orange, also with the hand | 94% to 100% | 0% |
| Grey | 0% | 100% |
| "BUY ITEM", also lit | 14% to 20% | 0% |
| Lit, pressed | 45% to 79% | 0% |

Lit and pressed can so read as orange there. That is right: the shop is not open yet. No real browser picture of the own shop exists, so this rests on the
imitation.

### What the Market Analyzer does with it

The button is ignored in a shop known to be another player's (`own` is False). Otherwise a visit is either **being stocked** or not.

**While being stocked** nothing is stored: not now and then, not when the window or LeafPeek closes. The visit is kept in memory with the stats read by a hover, so the overlay and the page
show the same as now. It is not cut into parts. The panel's line "Your shop" reads "Your shop, not open yet", or nobody could tell why the count of visits stands still.

**What each reading does:**

| The visit | The button reads | What happens |
|---|---|---|
| New | orange | It is being stocked |
| New | grey, or not known | Recorded as today |
| Being stocked | grey, once | **The opening** |
| Being stocked | not known for a minute | The record begins as at an opening |
| Not being stocked | orange, once | Nothing yet: that picture gives no rows, nor do pictures "not known" in the minute after it. Grey ends the wait |
| Not being stocked, grey was read before | orange a second time | A new shop: the visit so far ends and is stored, and a new one begins, being stocked |
| Not being stocked, grey never read | orange a second time | Probably the same shop, whose button was covered at first: the visit is being stocked from now on |

One grey reading is enough, since grey and orange share no pixel that counts. Orange is asked for twice only where a mistake would cut a record.

**The opening.** The visit starts anew at that picture:

- Its start is the time of that picture, and it is stored at once.
- Everything that later rows are compared with is emptied: the rows, the top view (`top`), what waits to be confirmed, and the rows of the picture before (`last`). A count read before the opening can be
  old, when the row was covered or out of sight while it was changed, and would look like a sale afterwards.
- **Its first part counts no sales.** It still notes a price that differs from the last shop's ("up from 800" on the page).
- **Its first part is stored as finished from the start**, so that after a crash the next visit is compared with it, not with the shop before.
- The stats read by a hover stay.

**Rows seen while stocking and not since**, such as those below the first six of a long list, are listed in the first part, so that "your last price" knows them. They are the rows that the list is known
to have at the opening (`Checks.slots`). Each is stored with 0 in the column `rows`, "how many such rows one picture showed": so it has a price and counts in no comparison, also after a crash. It is dropped once a
row of the same item is read after the opening. No table of the database changes.

**A minute of "not known"** guards against a button that never reads again: a shop open all evening would otherwise not be recorded at all. What sold in that minute is missed.

**A visit that began "not known" and then turns orange** may have been stored already, as today. That record is left as it is and gets nothing new. At the opening it is written over by the opening's
record, false sales included. If the shop is never opened, it stays.

**Out of sight.** A visit being stocked goes on when its window is seen again within a minute, however long ago it began. Any other visit that goes on so counts as one whose button read grey: orange then
means a new shop, and the record of the one before stays.

### What a wrong reading would cost

| Wrong answer | Cost | What prevents it |
|---|---|---|
| Another player's shop read as being stocked | It is never recorded | "BUY ITEM" has 0% of the telling pixels, at most 20% from a browser; the button is ignored where the seller is known to be another |
| The open own shop read as being stocked | Its record is cut, and sales are missed until it reads as open again | Half of the telling pixels, twice within a minute; grey and orange share none |
| A shop being stocked read as open | A record of rows not yet for sale, as today | Half of the telling pixels; no orange picture has any of grey's |
| Not known for long after the opening | Up to a minute is not recorded | The hand on the button leaves 86% of it; after a minute the record begins anyway |

A missed sale is accepted; a made-up one is not.

## Acceptance criteria

Reader, in `tests/test_player_shop.py` and `tests/test_player_shop_browser.py`:

1. With each picture laid into a drawn window at column 138, row 88, `own_open` is `False` for cuts 855 and 863, `None` for 856 and 862, and `True` for 870 and 892.
2. It is `None` for "BUY ITEM", plain and lit, and for the orange and the grey button with their left 60% covered by one colour.
3. As a browser sends them, from both systems and at all four starts: `False` for 855 and 863, `True` for 870, `None` for both looks of "BUY ITEM", and never
   `True` for 856 or 862.
4. Where the owner's recordings are present: `True` in every picture of `m0-p2-1366-sharp-2026-12-03`, and `None` in every one of `four-page-shop-2026-12-25`.

Market Analyzer, in `tests/test_market_analyzer.py`, own shop, made-up names, pictures half a second apart:

5. The last shop ended with 100 Opal at 800. A day later: orange with 60 Opal at 800, then grey. No sale. Two visits are stored, and the second starts at the first grey
   picture. Then 50 Opal while grey: one sale of 10.
6. The same with the new shop 20 seconds after the old one: no sale, two visits.
7. Orange throughout, with rows put up, lowered, taken back and put up as fewer, then the window closed, or LeafPeek closed: no visit and no sale is stored.
8. A new price is still noted: Opal at 800 in the last shop and 900 in the new one gives a listing whose earlier price is 800.
9. One orange picture in an open shop, then grey again: one visit. A sale made afterwards is counted. Orange twice: a second visit, being stocked.
10. **An old count at the opening makes no sale:**
    a. Garnet and 100 Opal are read; the Opal row goes unread while 60 replace the 100; the shop opens; the row reads again. The same where the row was never read before the opening.
    b. A list of 8 rows, 100 Opal in row 6. On its second page (a player's shop turns whole pages), that row is taken back, with a row of 60 Opal below it. The shop opens, and the list is scrolled up.
11. **Orange, then four hours of "not known"** while 100 Opal fall to 10: nothing is stored in the first minute, and the sales after it are counted.
12. **A crash after the opening:** the last shop had 100 Opal, 60 are put up and the shop is opened. The program is killed, at once or a minute later, and started again: no sale of 40. Then 50 Opal: a sale of 10, where
    the 60 were stored before the crash.
13. Rows 7 and 8 of a list, seen while stocking and never after, are in the record with their price, "your last price" gives it, and reading them later with a lower count makes no sale.
14. "Not known" at first, then orange: nothing more is stored, and the opening's record takes the place of the one that was. The number of visits stays one.
15. `own_open` missing, or `None` in every picture: the results of the table under "Problem" stay as they are today, the last row's sale of 10 included.
16. Another player's shop with `own_open` `False` is recorded as today.
17. Stats read by a hover while stocking are in the record made after the opening.
18. The panel says "Your shop, not open yet" while orange, and "Your shop" once open.

On the Windows computer, with `own-shop-stocking-20261226`:

19. No picture from 165 to 855 reads `True`, no picture from 870 on reads `False`, and at least 9 in 10 of each read `False` and `True`. The report gives the counts.

## Risks

- **Not known: whether the button turns grey when the last item is taken back**, or when an open shop is closed for a change. If it did while stocking, the record would begin too early, with no sales in its first
  part, and orange again would count as a new shop.
- **Not known: whether an open shop can turn orange again** without closing. It would count as a new shop, and sales between the two would be missed.
- **A crash while stocking** loses the stats read by a hover, since nothing is stored. They have to be hovered again.
- **The character's name is an old one for a moment**, after the player changed characters: the shop then counts as another player's, and the button is ignored until the new name reads. Then the visit is one that
  began "not known".
- **The button covered for over a minute while stocking**, by another window for example: the record begins too early, and rows changed under the cover can count as sales, as today.
- **LeafPeek not running at the opening**, or the window out of sight for over a minute before it: the first record is compared with the last shop, as today. Stats read by a hover
  before such a gap are lost.
- **LeafPeek started with something over the button of a half-stocked shop**: until the button reads, the shop is recorded as today. Of what was stored then, parts that had ended stay, with any false sale.
- **A shop that is stocked and never opened** leaves no record, so "your last price" does not know its prices. That is meant: nobody could buy there.
