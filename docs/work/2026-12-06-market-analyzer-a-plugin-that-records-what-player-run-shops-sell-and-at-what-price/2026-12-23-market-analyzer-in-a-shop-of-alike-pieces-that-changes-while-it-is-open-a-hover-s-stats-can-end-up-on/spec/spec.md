# Spec: a check does not end up on another of several alike pieces where a picture speaks against it

## Capability changes

None. The Market Analyzer already says that a piece asks again when LeafPeek cannot tell it from another one of the same item and price. The code did not always keep to that.

## Problem

In a shop with rows alike in item, price and bundle, a check could count for another piece after the shop changed during the visit (`leafpeek/plugins/market_analyzer/checks.py`).

The review's script was not kept, so it was built again (`resources/made_up_shops.py`): shops of 2 to 20 rows that sell, lose and gain pieces while pages are turned and rows hovered, some
pictures with the scroll bar or a row covered. Each piece has a number that the code does not see. 6,000 shops, 1,500 of each sort, gave 409,356 rows, 2,275 of them with another piece's check: none where no two
pieces are alike, 0.2 to 0.4 of 100 rows with four or two kinds of item, and 1.6 of 100 where all are alike.

**Sorted by cause,** by what the pictures showed between the hover and the first wrong row (one wrong pair is one check on one other piece):

| What the pictures showed | Wrong pairs |
|---|---|
| Nothing: a piece went and an alike one stood in its place in the next picture | 544 |
| A page turned while the bar was hidden, to one that looks alike | 149 |
| A difference on that page | 127 |
| A difference on another page only | 27 |

The first two cannot be closed. The second is put right when the bar is read again. The last two, 154, are these faults:

- **A. A check without a slot** (hovered while the bar was hidden and the page not known) counted for the one alike row left for sale, though two had been seen.
- **B. The page is not known, and the picture itself shows two alike rows.** Both got the check of the one that was known.
- **C. A piece taken out and another put up between two pictures:** the list stays as long, and only "one row is another piece now" was thought of.
- **D. A check without a slot stayed** when the row that it could be of went.
- **E. The rows changed while the bar was hidden:** such a picture was not compared with the page before.
- **F. A row went from a later page:** an alike one can have moved up out of the page before it, which kept its checks.
- **G. A sale taken back** where the sold row can have been cleared and an alike one moved up. It was first mended with the item on misread sales. That mend was taken out again, and this item has its own since the review.

## Goals

- In doubt a check ends, and the row asks for a hover, for the causes that the design below names.
- **What is stored as listings, sales and slots stays as it was,** in any order of pictures. This came first since round 3: a mend had lost a sale.
- No wrong check in shops where no two pieces are alike, as before.

## Non-goals

- What no picture showed. Checks of earlier visits (`later.py`). What is stored, and its form.
- D, E and G (round 3). The rules for them ended more right checks than they were worth, or ended checks in shops where nothing changed.

## Design

`Checks` goes on as before for the rows, the pages and its own list of checks. Beside it stands which checks are **left out** (`_out`): they count for no row and are told as ended, or as sold where the piece sold. Nothing that is stored of
the rows asks for it.

- **A, B:** a check without a slot is doubted for good once any picture shows two rows of its kind, and is left out when the bar shows that one such row is left. A row on an unknown page gets no check while its picture shows two alike.
- **A sold row and one for sale** are not one piece. Where both were seen at the hover, a check without a slot is in doubt only once one more has sold, or once the other is no more for sale if the hovered one was sold.
- **C:** on a page that is not full, one row can have been taken out and another put up between two pictures. `moves` says so only when it is asked for a check (`put_up`).
- **F:** when a row went from the top of a later page, a full page before it can have lost one, if the row that left stands at that page's end now (`one`, `_came`).
- **Hovered again,** a check left out counts again. One told as ended stays so in the records, and the new hover is a check of its own.

## Acceptance criteria

1. A test for each rule fails before and passes after, and each part of the rules, broken by itself, makes one fail.
2. In at least 20,000 made-up shops played through the whole plugin, listings, sales and what the slots show are as on `main`. `Store.sold` differs only where a check that tells of a sale was left out.
3. On fresh made-up shops, at least half of the wrong pairs that a picture spoke against are gone, and none is wrong where no two pieces are alike. (Rounds 1 and 2 asked for 8 of 10 and reached it, at the price of the faults that round 3 took out.)
4. The right checks fall by less than 1 of 100.
5. In made-up shops where nothing changes (`resources/still_shops.py`), at most 1 of 500 checks ends with two kinds of item or more. All alike: at most 1 of 100.

## Risks

- Some hovers are asked for again: that is the price that the request accepts.
- A sale that nothing but a check tells of is not counted when that check is left out.

## QA plan (for the orchestrator to post)

QA plan

- **Product change:** in a shop with several pieces of one item at one price, a hovered row asks again more readily after the shop changed.
- **How to check:** in a shop with two alike pieces of equipment, hover one. Only that row loses its mark, and it stays so while you turn pages and hover others.
- **Needs:** the Free Market, a shop with alike equipment.
- **Not tested:** a shop that changes while it is open, since nobody can make one do so on request.
