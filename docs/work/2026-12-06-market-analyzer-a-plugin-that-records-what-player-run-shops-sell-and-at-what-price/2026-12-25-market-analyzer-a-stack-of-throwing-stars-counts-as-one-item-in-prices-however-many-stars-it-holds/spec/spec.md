# Spec: the price of throwing stars is the price of a stack

## Capability changes

`plugins/market-analyzer` changes: for throwing stars, every price is for a whole stack. The term `market-value` says so too.

## Problem

Throwing stars are always sold as an entire stack (the owner, 2026-12-25). The Market Analyzer divides a row's price by its number of stars:

- `visits.Row.each` (visits.py:54), `Store.listings` and `Store.sold` (store.py), and `prices.own_last`.

So a stack of 700 at 644,444 counts as 921. In the owner's records a sold row of stars can stand as `1 for 730,000`, with no stock, so it counts as 730,000. The two never meet. Most sold rows keep the number of stars; `Risks` has the counts.

More follows from it:

- **A sale is not noticed.** `visits.compare` finds a row again by its name and its price for one, which differ between the stack for sale and the sold one.
- **In the player's own shop** the sale also looks like another row (`visits.change` compares the bundle), so the part of the visit after it is not compared at all.
- **"Down from" is wrong.** Two stacks of 700 and of 650 at one price look like a price that changed, and that old price is stored (`listings.was`).
- **Stock is multiplied:** 700 × 700 stars for one stack.

## Goals

1. **One rule in one place**, `leafpeek/plugins/market_analyzer/stacks.py`: an item with a number from 2070000 to 2079999 is sold as a whole stack, and its price is divided by 1. Every other item, and a row whose item has no number, is divided by its bundle as today.
2. **Stored records count right as they are.** Tables keep their columns, and nothing stored is rewritten.
3. **A stack for sale that is then sold** is one row, and one sale at its whole price, in another player's shop and in the player's own.
4. **A stack with fewer stars than before** is another stack or was used. It is no sale.
5. **The player reads no "each" for a stack.** The number of stars is told as a fact.

## Non-goals

- Arrows, potions and all other goods sold in bundles stay exactly as they are. What the number on their picture means is item `2026-12-19-player-shops-the-number-on-a-row-s-picture-…`.
- `ShopSlots`, `RememberedShop` and `Checks` go by what a row shows, not by its price. When a stack of stars sells before the player's eyes, its slot shows another row, as today.
- The reader and the Debugger, which tell what a row says.
- Sales that an older LeafPeek did not notice are not made up afterwards. The sold rows themselves are stored and give the sold value.

## Design

**The number of stars stays in `per_bundle`**, in a row and in the database. Only what is worked out from it changes. So an older LeafPeek opens the database, and reads it as it always did.

**`Row`** has `bundle` (what the price is divided by) and `items` (what is in stock: 1 for a stack). `change`, `compare`, `Stack` and `Rows.unsure` use them.

**A stack in the own shop** (`Visit.match`) is known again only with the same number of stars, or as sold. With another number it is a stack of its own. If such rows were never in one picture, `unsure` keeps a sale from being counted, as it does for all goods.

**Two stored numbers were worked out from the old price for one**, so the store corrects them for throwing stars while it reads:

- `listings.was`: worked out again from the shop's visit before, by the rule of `compare`. Empty stays empty.
- `sales`: a sale of stars stands only where its visit has a sold row at that price, whole or divided. It gets the whole price, and no more stacks than there are such rows. By the price of a single star, only the rows with that number of stars count, since the others have a sale of their own. The old rule could count a stack that shrank.

**Words:**

| Where | Other goods | A stack |
|---|---|---|
| Beside a row on the game | `429 each, market sold 435` | `644K, market sold 730K` |
| Note below a price on the page | `700 for 299,999` | `a stack of 700`, or `a whole stack` where the row says 1 |
| Title of the prices in a table of several items (the card on the Overview, "Newest listings") | `Price, each` | with stars in it: `Price, each or stack` |
| In stock | `4 × 10` | `1 stack of 700` |
| An item in full | "for one", "Price, each", "Price of one" | "for a stack", "Price of a stack" |
| Below the open shop | "Prices are for one item." | with stars in it: "Prices are for one item, and for throwing stars for a whole stack." |

## Acceptance criteria

1. For every number from 2070000 to 2079999 the price of a row is its whole price. For 2069999, 2080000 and no number it is divided by the bundle.
2. A row `700 for 730,000`, and in the shop's next visit `1 for 730,000` sold, make one sale of 1 at 730,000. The same in the player's own shop while it stays open.
3. A stack of 700 and then of 650 at the same price make no sale and no old price, in both kinds of shop.
4. A database written by the old rule gives whole prices for listings, sales, old prices, market values and the own last price. Its rows are the same after it was read.
5. The words are those of the table above.
6. On a copy of the owner's database every value for other items is the same before and after. A list tells each value of throwing stars that differs.

## Risks

- **How a sold stack looks** is known from the 50 sold stacks recorded on the owner's Windows PC: 40 say a full stack, 7 say 1 and 3 another number. The count is 0 in all. Every form works, since the number does not count.
- **Two stacks alike in price** are told apart only by their number of stars, and a sold one says none. Which of them was sold is not known, and does not matter for a price.

## Known limits

- **Two stacks at one price with different numbers of stars, on different pages of the player's own shop:** when one of them sells, no sale is counted. The sold one can be either, and no picture shows both (`Visit.match`, `Rows.unsure`).
- **A stack that sold, and another put up at the same price between two visits,** makes no sale, as with single items.
- **A row whose item has no number** stays priced by the star, since nothing says that it is a stack.
- **Two old sales whose price for a single star is the same though their stacks had different prices** were stored as one. Only the stacks at one of these prices are counted.
