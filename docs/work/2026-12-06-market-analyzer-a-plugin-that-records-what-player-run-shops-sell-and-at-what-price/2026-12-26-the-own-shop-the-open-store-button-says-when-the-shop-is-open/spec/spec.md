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
4. A shop whose button is not known is recorded exactly as today.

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

That place comes from laying the cuts on the Mac's pictures: the grey surround and the frame fit exactly there. The Windows recording should
confirm it.

| Look | Seen in | Average colour of the face (red, green, blue), a hand over it included |
|---|---|---|
| Orange | cuts 855 and 863 | 221, 142, 80 |
| Lit under the mouse | cut 856 | 239, 143, 66 |
| Pressed | cut 862 | 198, 130, 75 |
| Grey | 1,387 pictures in six of the Mac's recordings | 177, 169, 164 |

No cut in the repository shows the grey look. The Mac's recording `own-shop-open` shows the shop blurred, and the reader does not find it there. But
`m0-p2-1366-sharp-2026-12-03` and five others show the grey button sharply, so its template can be cut from them.

### Reading it

`PlayerShop` gets a field `own_open`: `True` for grey, `False` for orange, `None` for not known.

- **Only two looks are compared: orange and grey.** Lit and pressed last for moments and give "not known", which changes nothing (below).
- **Only the telling pixels count**: those in which a look differs from the other one and from the orange "BUY ITEM". Orange has 416 of them, grey 1,050.
  "BUY ITEM" has the same orange behind its letters (53% of the face is equal), so colour alone would take every other shop for one being stocked.
- **At least half of a look's telling pixels must be equal** to it. Anything else is "not known": a hand or a window over most of the button, another
  button, a look never seen.

Measured, as the share of telling pixels that are equal:

| Picture | Orange | Grey |
|---|---|---|
| Orange, the hand over its end (863) | 95% | 0% |
| Lit, pressed | 0%, 1% | 0% |
| Grey, all 1,387 pictures | 0% | 99.9% or more |
| Other shops with "BUY ITEM", 485 pictures, one lit | 0% | 0% |

**A browser's pictures** are never exact. There a pixel is equal when it is within 40 in each channel and within 8 in brightness. The pictures above, sent through
the tests' imitation of Chrome (Mac and Windows, four starts each), give:

| Picture | Orange | Grey |
|---|---|---|
| Orange, also with the hand | 94% to 100% | 0% |
| Grey | 0% | 100% |
| "BUY ITEM", also lit | 14% to 19% | 0% |
| Lit, pressed | 46% to 79% | 0% |

Lit and pressed can so read as orange there. That is right: the shop is not open yet. No real browser picture of the own shop exists, so this rests on the
imitation.

### What the Market Analyzer does with it

The button is ignored in a shop known to be another player's (`own` is False). Otherwise a visit is either **being stocked** or not.

1. **The first picture of a visit** decides at once: orange means being stocked. Grey or not known means recorded as today.
2. **After that a change takes two readings** that say the same, with no opposite one between them. Pictures that say "not known" in between do not matter. A picture whose
   button says otherwise than the visit gives no rows until that is settled.
3. **While being stocked**, the visit is kept in memory as today, with its parts and the stats read by a hover, so the overlay and the page show the same as now.
   Nothing of it is stored: not now and then, not at a cut, not when the window or LeafPeek closes.
4. **Orange to grey is the opening.** The visit starts anew: its start is the time of the first grey reading, and its rows are those in the top view.
   The hovers' stats stay. Its first part counts no sales. It still notes a price that differs from the last shop's ("up from 800" on the page).
5. **Grey, or not known, to orange is a new shop.** The visit so far ends and is stored. A new one begins, being stocked, and does not go on with the old one,
   also within a minute.
6. **A visit being stocked goes on** when its window is seen again within a minute, however long ago it began.

The panel's line "Your shop" reads "Your shop, not open yet" meanwhile. Otherwise nobody could tell why the count of visits stands still.

No table of the database changes.

### What a wrong reading would cost

| Wrong answer | Cost | What prevents it |
|---|---|---|
| Another player's shop read as being stocked | It is never recorded | "BUY ITEM" has 0% of the telling pixels, at most 19% from a browser; the button is ignored where the seller is known to be another |
| The open own shop read as being stocked | Its record is cut, and sales are missed until it reads as open again | Half of the telling pixels, twice; grey and orange share none |
| A shop being stocked read as open | A record of rows not yet for sale, as today | The same |
| Not known for long after the opening | Nothing is recorded meanwhile, and the panel says so | A hand over a third of the button still leaves enough; the first clear pictures settle it |

A missed sale is accepted; a made-up one is not.

## Acceptance criteria

Reader, in `tests/test_player_shop.py` and `tests/test_player_shop_browser.py`:

1. With each picture laid into a drawn window at column 138, row 88, `own_open` is `False` for cuts 855 and 863, `None` for 856 and 862, and `True` for a cut of the grey
   look taken from `m0-p2-1366-sharp-2026-12-03`.
2. It is `None` for "BUY ITEM", plain and lit, and for the orange and the grey button with their left 60% covered by one colour.
3. As a browser sends them, from both systems and at all four starts: `False` for 855 and 863, `True` for grey, `None` for both looks of "BUY ITEM", and never
   `True` for 856 or 862.
4. Where the owner's recordings are present: `True` in every picture of `m0-p2-1366-sharp-2026-12-03`, and `None` in every one of `four-page-shop-2026-12-25`.

Market Analyzer, in `tests/test_market_analyzer.py`, own shop, made-up names, pictures half a second apart:

5. The last shop ended with 100 Opal at 800. A day later: orange with 60 Opal at 800, then grey. No sale. Two visits are stored, and the second starts at the first grey
   picture. Then 50 Opal while grey: one sale of 10.
6. The same with the new shop 20 seconds after the old one: no sale, two visits.
7. Orange throughout, with rows put up, lowered, taken back and put up as fewer, then the window closed, or LeafPeek closed: no visit and no sale is stored.
8. A new price is still noted: Opal at 800 in the last shop and 900 in the new one gives a listing whose earlier price is 800.
9. One orange picture in an open shop, then grey again: one visit. A sale made afterwards is counted.
10. Orange, then "not known" for 10 pictures: nothing stored. Then grey twice: stored from the first of the two.
11. `own_open` missing, or `None` in every picture: the results of the table under "Problem" stay as they are today, the last row's sale of 10 included.
12. Another player's shop with `own_open` `False` is recorded as today.
13. Stats read by a hover while stocking are in the record made after the opening.
14. The panel says "Your shop, not open yet" while orange, and "Your shop" once open.

On the Windows computer, with `own-shop-stocking-20261226`:

15. No picture from 165 to 855 reads `True`, no picture from 870 on reads `False`, and at least 9 in 10 of each read `False` and `True`. The report gives the counts.

## Risks

- **Assumed: the seller's name reads while the shop is being stocked.** Without a seller no visit exists, today as well. Criterion 15's run also counts the sellers read.
- **Not known: the grey button with the mouse on it.** If it looks different it reads as "not known", which changes nothing in an open shop. Straight after the press,
  the record waits until the mouse has moved away.
- **Not known: whether an open shop can turn orange again** without closing. It would count as a new shop, and sales between the two would be missed.
- **LeafPeek not running at the opening**, or the window out of sight for over a minute before it: the first record is compared with the last shop, as today. Stats read by a hover
  before such a gap are lost.
- **LeafPeek started with the mouse on the button of a half-stocked shop**: until the button reads, the shop is recorded as today, and a false sale stored then stays.
- **A shop that is stocked and never opened** leaves no record, so "your last price" does not know its prices. That is meant: nobody could buy there.
