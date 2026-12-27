The owner, 2026-12-22, in chat with the session on the Windows computer:

> Another thought, when we revisit a shop and are looking for sold items, we should also consider that some but not all of an item stack might be sold. For example, we may have seen 100 white potions the first time and the second time we see 75 and so we can infer 25 was sold.

**What happens today:** this is recorded, as 25 sold (`visits.compare`), when the item stands at the same price and at least as many of its rows at that price were seen as before. Rows are known by what they show and not by where they are. So nothing is counted when the player did not page to every stack of the item, and two visits that each missed another row can count a sale that did not happen.

**Wanted:** once a row is known by its true place in the shop's list (the slot), compare the two visits slot by slot:
- The same item at the same price in the same slot with a smaller count: the difference was sold.
- The same row, now shown as sold: the rest was sold.
- A slot that was not seen in both visits says nothing, and does not keep the others from counting.

**To settle in the spec:** a shop set up anew between the visits, a stack the seller added to or took from, a row taken out so that the rows below move up, a changed price, a slot that is not certain, and records from before the slots.

## Added 2026-12-26

From the review of `2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open`. That item solved the false sales that came from stocking. What is left is the fault named above, "two visits that each missed another row can count a sale that did not happen", in the player's own open shop: 45 of 3,604 played
evenings have more sold than true, 1,758 items in all. Comparing slot by slot would end it, and would also find many true sales that are missed now: with 10 rows, three of them second stacks, and a look at any one page every 9 minutes, 59% are found, and 400 items are made up in 8 evenings.

**Three cases** (made-up shops, two pages; "started again" means that LeafPeek was):

1. The last page has G 100 at 800, and the first page has G 60 at the same price. LeafPeek is started again, sees the last page for a moment, then the first one, and is started again on the first page. That visit shows one row of G, as the one before did: 40 sold. None was.
2. The first page has J 80 and A 60, the last page J 20 and A 20. The first page is seen, then the last one. LeafPeek is started again with the last page in sight: 60 J and 40 A sold. Of A none was, and of J none then.
3. One page with Opal 100, 40 and 20. The 40 fall to 26, once with the row covered in the first picture that shows it: 34 sold in place of 14, since the covered row was taken for another one. Solved for the first record after the opening since 26 December 2026. A later record of the same shop still takes its rows by their counts and not by their places.

**It needs no restart.** The parts of one open shop are compared in the same way, so two that saw different pages make up sales too. A second reviewer measured it on 26 December 2026, 6 evenings for each shop, one page at each look, taken at random: with 10 rows, three of them second stacks, 316 items made up in 3 of the 6
evenings and 58% of the true sales found; with 16 rows, four of them second stacks, 400 items in 4 of the 6, and 25% found. With the other five habits, and in shops without second stacks, none was made up.

**A mend that was measured and not taken:** remember for each item and price the most rows that any record since the opening saw, also over a restart, and compare with no record that saw fewer. In 750 played evenings the wrong ones fell from 8 to 1 and the items made up from 216 to 40, and about 1% fewer of the true sales were found. But in
shops with 10 rows, three of them second stacks, it cost much more: 27% of the true sales found in place of 51% with the first page in sight at each look, and 11% in place of 57% with any page. A place in the list says the same without that loss.

**Already there to build on:** `stocking.Listed` follows the whole list page by page while the shop is stocked, and `visits.Watched` counts by place within one record. `slots` keeps what each place showed last, but not what it showed first in a visit, which a comparison needs.

## Pictures of the own shop being stocked, 2026-12-27

Eight recordings on the Windows computer, category `own-shop`, cut from one evening's recording and keeping its picture numbers. The shop is a themed one with 12 rows on two pages:

- `own-shop-1-opened-empty`, `own-shop-2-first-item` to `own-shop-5-items-6-to-9-page-turns`: every change of the list, one item a stack of 7, and the scroll bar's step from page 1 to page 2 (0, then 186).
- `own-shop-6-items-10-to-12-open-store`: the full second page, and Open Store pressed.
- `own-shop-7-open-back-to-page-1`: the open shop, from page 2 back to page 1.
- `own-shop-8-open-row-covered`: a row of the open shop covered for a moment.

Nothing was sold in them.
