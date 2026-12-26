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
3. The record begins with the opening, and its first part counts no sale against an earlier shop. A sale that is seen after the opening is counted.
4. A shop whose button never reads is recorded as today, but for its first minute.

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

Lit and pressed can so read as orange there. That is right: the shop is not open yet.

One real recording of the own shop exists, shared by Chrome on Windows: `browser-check/player-shops-20261219-123426` in the owner's data. All of its 160 pictures of the shop being stocked (240 to 399) read orange, and picture
400 reads grey. Lit and pressed from a browser rest on the imitation.

### What the Market Analyzer does with it

The button is ignored in a shop known to be another player's (`own` is False). Otherwise a visit is either **being stocked** or not.

**While being stocked** no record is stored: not now and then, not when the window or LeafPeek closes. Only that the shop is being stocked is (below). The visit is kept in memory with the stats read by a hover, so the overlay and the page
show the same as now. It is not cut into parts. The panel's line "Your shop" reads "Your shop, not open yet", or nobody could tell why the count of visits stands still.

**What each reading does:**

| The visit | The button reads | What happens |
|---|---|---|
| New, or its button has not read yet | orange | It is being stocked |
| New, or its button has not read yet | grey | Recorded as today, from the visit's beginning |
| Being stocked | grey, once | **The opening** |
| Recorded | orange, once | Nothing yet: that picture gives no rows. Grey ends the wait |
| Recorded | orange a second time | Another shop, whatever came before: the visit ends, its record stays as it is, and a new visit begins, being stocked |
| Any | not known | Its pictures give no rows for up to a minute. A new visit is not stored meanwhile |
| Any | not known for a minute | From then on recorded as today. For a shop that was being stocked, this is the opening |

One grey reading is enough, since grey and orange share no pixel that counts. Orange is asked for twice only where a mistake would cut a record.

**The wait of a minute** is for a shop that can be another one by now: closed, stocked anew, and its button covered. It begins with the first picture in which the button does not read, and anew when the shop was out of
sight. It ends, or a shop open all evening under a covered button would not be recorded at all. What it costs is up to a minute of records, when the button does not read.

**A stored record keeps its rows, its sales and its times** when another shop follows. Its `slots`, what each place of the list showed last, can take the new shop's rows: those of the pictures before orange was read twice. That is so on main too.

**An opening that was missed.** That a shop is being stocked is remembered until it is seen open. The next visit of that seller and world counts as being stocked from its first picture, so grey, or a minute in which the button does not read, is its opening. This holds however long the
gap was, and after LeafPeek was closed or killed:

- **What is stored:** the seller and the world, in a table of its own, `stocked (seller, server)`. It is written with the first picture that shows the shop being stocked, and deleted together with the writing of the first record since the opening, in one step.
- **It is no visit,** so it is in no list, count or price, and not in "your last price". It is no change of the records either, so nothing that is shown is worked out anew.
- **An older database** gets the table when it is opened, empty. One opened only for reading does without.
- **An older LeafPeek** leaves the table alone. If it records the shop meanwhile, the entry is out of date, and one later record counts no sales.
- **A world that is not known** can be any, so the entry then counts for the seller in each.
- **Turned down:** storing the stocking as a visit, as main does. Each list, count and price would have to leave it out, and an older LeafPeek would show it.

**The name.** While the character's name is not known, a button that does not read is most likely another player's "BUY ITEM", so such a shop is recorded at once, as today. So is one from a LeafPeek whose reader does not give
`own_open`.

**The opening.** The visit starts anew at that picture:

- Its start is the time of that picture, and it is stored at once.
- Everything that later rows are compared with is emptied: the rows, the top view (`top`), what waits to be confirmed, and the rows of the picture before (`last`). A count read before the opening can be
  old, when the row was covered or out of sight while it was changed, and would look like a sale afterwards.
- **Its first part counts no sales against an earlier shop**, but those that are seen in it (below). It still notes a price that differs from the last shop's ("up from 800" on the page).
- **Its first part is stored as finished from the start**, so that after a crash the next visit is compared with it, not with the shop before.
- The stats read by a hover stay.

**The whole list is followed while the shop is stocked** (`stocking.Listed`), page by page. A new row always goes to the list's end, and a row taken back moves the rows after it up by one. So one rule says what a picture of a page means for the others:

- A row that is the only one of its item and price, and stands where it stood on a later page, says that nothing before it was taken out. A row that is only put up after the others says the same, also while a carried item covers some of them.
- One new row on a page of its own, after a page that was full, begins a new page. The page before stays known, though the scroll bar never said where it is.
- One row taken back from the page in sight is recognised, where only one way of taking it back gives what is seen.
- Anything else, or 2 seconds out of sight, and the list is not known until each page was seen again.

A count is certain once two pictures that read the row show it, and no longer when the row is covered while the shop is stocked, since it can be changed under the cover.

**While the whole list is known, with every count**, the first part lists the shop as it is now, all pages, and counts itself what is seen to be sold: a row of the list whose count falls. The next part is compared with what was left. So a row that was read just before the opening
and not since is compared with what is seen of it later in the evening.

**While it is not known**, a sale is counted against the first part only for an item of which it surely read every row. For any other item one more row is stored, with 0 in the column `rows` ("how many such rows one picture showed") and 0 in stock, unless its place is gone or shows
another item since. That row does two things:

- **"Your last price" knows it.** Nothing else does: it is not for sale, in no listed value and in no count, neither on the page nor beside a row.
- **No sale of that item at that price is counted against this part** (`compare`), also after a crash or when the window was away. Comparing rests on having seen as many rows as before. With Opal 60 on the first page and
  100 on the second, a shop opened with the second page in sight shows the 100 first, and the 60 would then pass for what is left of them: 40 sold.

What is sold of such an item **in sight** counts all the same (`Watched`): a row whose count falls while its page stays as it is. It is no sale where a row taken out, with those below it moved up, explains the picture as well (`rows_moved_up`).

**No sale is counted twice.** The first part counts either all that it saw, and lists what is left; or, while the list is not known, only the sales of items by which the next part is not compared with it. A part that begins with the list's top begins with the counts down to which the
first one counted. A sold piece of equipment is listed as sold in the first part, and the next part, which shows it sold too, adds none. A sale seen in the first part has the time at which it was seen.

**Out of sight.** A visit being stocked goes on when its window is seen again within a minute, however long ago it began. After a longer gap a new one begins, being stocked too.

### What a wrong reading would cost

| Wrong answer | Cost | What prevents it |
|---|---|---|
| Another player's shop read as being stocked | It is never recorded | "BUY ITEM" has 0% of the telling pixels, at most 20% from a browser; the button is ignored where the seller is known to be another |
| The open own shop read as being stocked | Its record is cut, and sales are missed until it reads as open again | Half of the telling pixels, twice; grey and orange share none |
| A shop being stocked read as open | A record of rows not yet for sale, as today | Half of the telling pixels; no orange picture has any of grey's |
| Not known, at any time | Up to a minute is not recorded | The hand on the button leaves 86% of it; after a minute the record begins anyway |

A missed sale is accepted; a made-up one is not. A sale that is plainly seen is counted.

## Acceptance criteria

Reader, in `tests/test_own_shop_button.py`:

1. With each picture laid into a drawn window at column 138, row 88, `own_open` is `False` for cuts 855 and 863, `None` for 856 and 862, and `True` for 870 and 892.
2. It is `None` for "BUY ITEM", plain and lit, and for the orange and the grey button with their left 60% covered by one colour.
3. As a browser sends them, from both systems and at all four starts: `False` for 855 and 863, `True` for 870, `None` for both looks of "BUY ITEM", and never
   `True` for 856 or 862.
4. Where the owner's recordings are present: `True` in every picture of `m0-p2-1366-sharp-2026-12-03`, and `None` in every one of `four-page-shop-2026-12-25`.

Market Analyzer, in `tests/test_market_own_opening.py`, own shop, made-up names, pictures half a second apart:

5. The last shop ended with 100 Opal at 800. A day later: orange with 60 Opal at 800, then grey. No sale. Two visits are stored, and the second starts at the first grey
   picture. Then 50 Opal while grey: one sale of 10.
6. The same with the new shop 20 seconds after the old one: no sale, two visits. Also when the button does not read in the new shop's first pictures.
7. Orange throughout, with rows put up, lowered, taken back and put up as fewer, then the window closed, or LeafPeek closed: no visit and no sale is stored.
8. A new price is still noted: Opal at 800 in the last shop and 900 in the new one gives a listing whose earlier price is 800.
9. One orange picture in an open shop, then grey again: one visit. A sale made afterwards is counted. Orange twice: a second visit, being stocked.
10. **An old count at the opening makes no sale:**
    a. Garnet and 100 Opal are read; the Opal row goes unread while 60 replace the 100; the shop opens; the row reads again. The same where the row was never read before the opening.
    b. A list of 8 rows, 100 Opal in row 6. On its second page (a player's shop turns whole pages), that row is taken back, with a row of 60 Opal below it. The shop opens, and the list is scrolled up.
11. **Orange, then four hours of "not known"** while 100 Opal fall to 10: nothing is stored in the first minute, and the sales after it are counted.
12. **A crash after the opening:** the last shop had 100 Opal, 60 are put up and the shop is opened. The program is killed, at once or a minute later, and started again: no sale of 40. Then 50 Opal: a sale of 10, where
    the 60 were stored before the crash.
13. Rows 7 and 8 of a list, seen while stocking and never after, where the window was away before the opening: they are in the record with their price, "your last price" gives it, and reading them later with a lower count makes no sale. They are not among the item's
    listings, in no listed value and in no count. A row whose place is gone or reads as another item after the opening is not in the record.
14. "Not known" at first: nothing is stored until the button reads, for up to a minute. Then grey is recorded as today, and orange is being stocked. A shop whose button did not read for over a minute, with a real sale
    of 20, keeps its records and that sale when orange follows, at once or after 5 or 20 seconds out of sight; the first pictures after that, unread, make no sale.
15. `own_open` missing, or `None` in every picture and each shop in sight for over a minute: the results of the table under "Problem" stay as they are today, the last row's sale of 10 included.
16. Another player's shop with `own_open` `False` is recorded as today. So is one with `None` while the character's name is not known, from its first picture on.
17. Stats read by a hover while stocking are in the record made after the opening.
18. The panel says "Your shop, not open yet" while orange, and "Your shop" once open.

20. **Two stacks on two pages:** Opal 60 in row 2 and Opal 100 in row 8 at one price, both read while stocking. The shop opens with the list's end in sight, the list is scrolled up, and one of row 1 sells: one sale, of row
    1. The same with the window away for two minutes after the opening, with the two stacks the other way round, and with two alike. The same with the eight rows put up one by one, and where the first page changed unseen. After a restart while stocking, with one page seen since: no sale either.
21. **An opening that was missed.** The last shop had 100 Opal. The new one is seen being stocked, empty, with another item, or with Opal at 60 or at another price. Then the window is away for 70 seconds or an hour, or LeafPeek is killed, after one picture or many. Next the shop is
    open with 60 Opal at 800, its button grey or not reading for a minute: no sale. Then 50: one sale of 10. The table `stocked` is empty once the opening's record is stored, counts nowhere, and is made in an older database. A shop stocked in one world says nothing of the
    other; one stocked while the world is not known, and opened once it is, or the other way round, is the same shop. A database that is locked meanwhile loses nothing.
22. **A list of several pages, each followed while stocking:** every sale on the page in sight counts, with 8, 12 and 17 rows, and with the window away 0, 1 or 4 times. A row of the first page, not seen between the opening and the evening's end, is compared then. A second stack of an item on the
    last page, and a row after it, change nothing in that. In 800 made-up stockings with alike rows and covered ones, the list is never said to be known with a row missing.
23. **The window was away while stocking, so the first page is not known:** a row of the last page that falls from 100 to 90 in sight is one sale of 10, dated when it was seen. Another stack, seen later, is none. A row that moved up is none. No sale is counted twice, also where rows are covered now and then; a
    piece of equipment that was sold is one piece.

On the Windows computer, with `own-shop-stocking-20261226`:

19. No picture from 165 to 855 reads `True`, no picture from 870 on reads `False`, and at least 9 in 10 of each read `False` and `True`. The report gives the counts.

## Risks

- **Not known: whether the button turns grey when the last item is taken back**, or when an open shop is closed for a change. If it did while stocking, the record would begin too early, with no sales in its first
  part, and orange again would count as a new shop.
- **Not known: whether an open shop can turn orange again** without closing. It would count as a new shop, and sales between the two would be missed.
- **A crash while stocking** loses the stats read by a hover, since only that the shop is being stocked is stored. They have to be hovered again.
- **The character's name is an old one for a moment**, after the player changed characters: the shop then counts as another player's, and the button is ignored until the new name reads. Then orange,
  read twice, is a new shop.
- **The button covered for over a minute while stocking**, by another window for example: the record begins too early, and rows changed under the cover can count as sales, as today.
- **LeafPeek not running at the opening**, or the window out of sight for over a minute before it: stats read by a hover before such a gap are lost, and the rows that are not read again after it have no "last price".
- **The last row taken back just as the shop opens**, on a page that is not seen again: its row with 0 stays, and "your last price" gives its price, as on main.
- **Records of an open shop that saw different pages**, of an item with several stacks at one price: they can still make a false sale, as on main. In 3,604 played evenings, 45 have more sold than true (1,758 items); main has 1,509 (71,094 items), 42 of these 45 among them. It comes from comparing the parts of an open shop, not from stocking. A mend was measured and not taken: `2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not` has it.
- **A row put up on a page out of sight.** A new row is taken to go to the list's end, where it is seen as soon as that page is. The game was seen to turn to that page by itself; where it did not, and nobody looked, the row would be missing from the list that counts as known.
- **A count changed where the row stands.** A stack put up is taken to change only by being taken back and put up again at the end. If the game let a player change a count in its place, on a page that is not seen again before the opening, that would count as a sale.
- **A list of three pages or more of which the middle was not seen since a gap or a restart**, where nothing says that there is one, counts as known whole.
- **Two LeafPeeks that write to one database**, both watching the own shop: their first records of one opening have each sale once together (`Store._not_counted_yet`). Two such records are of one opening when they began within 5 seconds of each other. A sale can still count twice where
  only one of the two is sure of every count of the list: one counts the sale in its first record, the other by comparing its next one. And a sale in a later record can be missed, where that is compared with
  the other LeafPeek's record of the same moment, as on main.
- **All of the stocking out of sight, and grey read first**, with LeafPeek running or not: the first record is compared with the last shop, so a smaller stack is a false sale, as today.
- **LeafPeek started with something over the button of a half-stocked shop** for over a minute: it is recorded as today, and a false sale stored then stays.
- **A button that never reads, with the window out of sight again and again**, more than once a minute: each return waits anew, so the shop is not recorded.
- **Sales missed after the opening.** The list is not known where LeafPeek was started, or the window was out of sight, during the stocking, and not every page was seen since. Then a sale on a page that was not in sight, or while the window was away for over a minute, is missed once for each item, up to the second record; those in sight count.
  A stack of throwing stars sold then is missed too. Later in the evening the rules are those of an open shop, as on main: an item with several stacks, of which a record saw fewer than the one before, is not compared.
- **A shop that is stocked and never opened** leaves no record, so "your last price" does not know its prices. That is meant: nobody could buy there.
