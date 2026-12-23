# Market Analyzer: two market values, sold and listed, in place of one

## What and why
The owner, 2026-12-22, in chat with the session on the Windows computer:

> Will do. Also we should show two market values for items: bid and ask, when opening your own shop and only show bid when browsing other shops. The reason being the bid price is what people are buying items at (when scanned the item had been sold) and the ask price is the price listed for unsold items.
>
> Actually, instead of "bid" and "ask", maybe we just refer to them as the "listed" market value (unsold/ask) and "sold" market value. Less confusing.

Today there is one market value (`prices.usual`): the median of noticed sales from 10 on, else the median of what 3 shops or more ask. So a player cannot tell what buyers pay from what sellers ask.

## Product changes
- Every item has a **sold** market value (what it went for) and a **listed** one (what it is offered for), each from its own prices and with its own count. Neither ever stands in for the other without saying so.
- In the player's own shop both stand beside each row. In other shops only the sold value does.

## A sale is more than today's code counts
By the owner's words an item that *was sold when scanned* is a sale. Today only a row seen for sale before and sold later counts (`visits._newly_sold`), and rows already sold are left out of every price. Those rows are stored, so the sold value can be made from the past too. Counted in copies of the owner's two records on this Mac:

| | LeafPeek's own capture | Shared from a browser |
|---|---|---|
| Sales that LeafPeek noticed | 1 | 0 |
| Rows recorded as sold | 97 | 359 |
| Items sold at least once, of all items | 79 of 274 | 230 of 464 |
| Items with 3 different sold rows or more | 1 | 26 |
| Items with 10 | 0 | 1 |
| Items listed by 3 shops or more | 14 | 49 |

## For the spec
- **When a sold value is shown at all.** Today's limit of 10 sales would leave nearly every item without one. Lean: show it from the first few on, with its count.
- **What a row in another shop shows without enough sales.** The owner is being asked. Lean: the listed value, plainly named "listed".
- **Counting one sale once:** the same sold row is seen again at each visit, and a noticed sale is also a sold row.
- **When it was sold is not known** for a row found sold. The time of the first scan is the latest it can be.
- **Asked and sold at the same price:** a sold row shows the price it was listed at, which is what the buyer paid.
- **The percent and its colour** in other shops compare with the sold value; what they compare with where there is none.
- **The words beside a sold row:** "880, sold 1,190" could be read as this row's own price. The item on sold rows writes "880, market 1,190" until this one is built.
- **The web page:** both, in the item's figures and in the shop's table. The price history has both already.
- **Own prices:** a shop's own listings and sales stay out of the values its rows are judged by, as today.
- **Equipment:** its groups (the pricing item) hold for both values. Until then equipment has neither.

## References
- `leafpeek/plugins/market_analyzer/prices.py`, `visits.py`, `store.py`, `main.py`, `page.py`
- `2026-12-08-market-analyzer-do-not-count-rows-as-newly-sold-when-the-previous-visit-never-saw-them`: why such rows are no *new* sale. That stays right for "sold since your last visit"; it is another question than what an item sells for.
