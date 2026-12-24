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

- A to G are closed: in doubt the check ends, and the row asks for a hover.
- No wrong check in shops where no two pieces are alike, as before.

## Non-goals

- What no picture showed. Checks of earlier visits (`later.py`). What is stored, and its form.

## Design

- **A, B:** a check without a slot is doubted for good once any picture shows two rows of its kind, and ends when the bar shows that one such row is left. A row on an unknown page gets no check while its picture shows two alike.
- **C:** `moves` also thinks of rows taken out with others put up after the last one, on a page that is not full, but only of the fewest that explain the picture.
- **D:** when rows went, or can have gone, a check without a slot of such a row ends too.
- **E:** a picture without the bar is compared with the page before. A check there ends unless every explanation leaves its piece in its slot. The only piece of its kind keeps it while the row seen can be that piece;
  rows only ever move up. If the bar next shows another page, all this is undone, as before.
- **G:** a sale that one picture alone showed is not taken back where every row from there on can be the one that stood below it, and other pages follow. The first row of the next page counts where it is known.
- **F:** when rows went from the top of a page, a full page before it can have lost one, if the row that left stands at that page's end now.

**Since the review: nothing ends where nothing changed**

- **A sold row and one for sale are not one piece.** Where both were seen at the hover, a check without a slot is in doubt only once one more has sold, or once the other is no more for sale if the hovered one was sold.
- **What a picture without the bar speaks against waits for the bar.** Until then the check counts for no row, and is stored as ended. When the bar shows the same page just as it was, and to become so would have taken more than two
  changes there and back, the page was turned and turned back, and the check counts again. In a shop of one page it ends.
- **A picture without the bar that more than two changes would have to explain is of another page,** and says nothing of this one.

## Acceptance criteria

1. A test for each of A to G fails before and passes after.
2. On fresh made-up shops, not looked at while building, at least 8 of 10 wrong pairs that a picture spoke against are gone, and none is wrong where no two pieces are alike.
3. The right checks fall by less than 1 of 100.

4. In made-up shops where nothing changes (`resources/still_shops.py`), at most 1 of 500 checks ends with two kinds of item or more. All alike: at most 1 of 100.

## Risks

- Some hovers are asked for again: that is the price that the request accepts.
- A few rare sequences stay, such as two changes while the bar is hidden twice.

## QA plan (for the orchestrator to post)

QA plan

- **Product change:** in a shop with several pieces of one item at one price, a hovered row asks again more readily after the shop changed.
- **How to check:** in a shop with two alike pieces of equipment, hover one. Only that row loses its mark, and it stays so while you turn pages and hover others.
- **Needs:** the Free Market, a shop with alike equipment.
- **Not tested:** a shop that changes while it is open, since nobody can make one do so on request.
