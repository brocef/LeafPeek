The owner, 2026-12-22, in chat with the session on the Windows computer:

> Another thought, when we revisit a shop and are looking for sold items, we should also consider that some but not all of an item stack might be sold. For example, we may have seen 100 white potions the first time and the second time we see 75 and so we can infer 25 was sold.

**What happens today:** this is recorded, as 25 sold (`visits.compare`), when the item stands at the same price and at least as many of its rows at that price were seen as before. Rows are known by what they show and not by where they are. So nothing is counted when the player did not page to every stack of the item, and two visits that each missed another row can count a sale that did not happen.

**Wanted:** once a row is known by its true place in the shop's list (the slot), compare the two visits slot by slot:
- The same item at the same price in the same slot with a smaller count: the difference was sold.
- The same row, now shown as sold: the rest was sold.
- A slot that was not seen in both visits says nothing, and does not keep the others from counting.

**To settle in the spec:** a shop set up anew between the visits, a stack the seller added to or took from, a row taken out so that the rows below move up, a changed price, a slot that is not certain, and records from before the slots.
