# Addition: the inventory and an NPC's shop

Written on 2026-12-24 on the Windows computer, for "Later steps" 2 of the plan. No code belongs to it. **Advice: build nothing now, and close the item.** The orchestrator or the owner decides.

## Who would show it

**Only the Debugger draws slots of the inventory or rows of an NPC's shop,** and it keeps covered ones already: violet, with their age. It is off until the player turns it on.

| Who | What it does with them | What the player sees while something covers them |
|---|---|---|
| Debugger | Outlines and names each | The remembered one, violet, "from 3 s ago" |
| Progression Tracker | Counts the slots of three tabs; draws none | Its counts, as they were |
| Market Analyzer | Uses neither list | Nothing of them |
| The web page's "What is read" | Says that the panel is open, never a slot or a row | The same |

So a helper for all plugins would have no user today. A plugin of somebody else can use `leafpeek.helpers.covered`, as the Debugger does; it is public and in `docs/plugins.md`.

**One planned item would show slots:** `2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-…` (at request, waiting for pictures from the owner). It wants a value beside each inventory item. The rules below are for it.

## How often it matters

All 5,022 whole pictures that this computer has: 608 show the inventory, 130 an NPC's shop. A place counts as covered if it held an item, was read before in the same list, and does not read now.

| | Inventory | Shop, stock | Shop, own side |
|---|---|---|---|
| Pictures with a covered place | 228 | 40 | 52 |
| Covered places, over all pictures: the Debugger shows them | 465 | 134 | 164 |
| ... and does not | 41 | 0 | 0 |
| Age of what it shows, in seconds: middle, 9 of 10 under, most | 0.8, 3.5, 12.3 | 1.0, 2.8, 4.3 | 1.0, 2.3, 4.0 |

- **Most come from collection tasks,** in which the owner moved the mouse over the slots on purpose. Of ordinary play there are 183 pictures with the inventory open; 13 have a covered place, and the Debugger shows all of them.
- **The 41 are hidden rightly by its rule:** another slot read otherwise, so the list could have moved. 14 of them read the same later.
- **The inventory's 465:** 350 read the same when next read, 36 otherwise, 79 never again. Of the 36, 35 had other slots changed too, by scrolling or use. One changed alone, under the cover.

## What differs from a player's shop

- **Both scroll by rows,** the inventory by five slots. So the test of `covered.py` against other shifts is needed, and `RememberedShop`, which knows whole pages, does not fit.
- **The inventory's place is known** from `inventory_part` while its bar reads. **An NPC's shop has no such value,** nor a name: only its rows can say that it is the same one.
- **An NPC's stock stays the same** while the shop is open, but for its tab to buy back. The own side and the inventory do: an item is used, moved, picked up or sold, also under the cover.

## When a remembered slot is no longer true

For whoever shows one. In doubt it is hidden.

1. **Forget all** when the list is out of sight, the tab changes, or `inventory_part` reads otherwise than when the slot was read.
2. **Hide all covered ones** when any slot reads otherwise than remembered, or another shift fits as well. That is the rule of `covered.py`.
3. **Hide one after 10 seconds.** Nothing shows that it was used under the cover.
4. **Show its age:** the look's tone `remembered`, and the seconds in words. What cannot show an age does not show an old slot.

The Debugger does 2 and 4, and 1 but for `inventory_part`. It has no 3, since it says the age. On these pictures it showed one slot that had changed under the cover, with its age.

## Counts stay honest

- **Today they are.** The Tracker (`looks.py`) takes slots from the reader's value alone, and one that is covered counts as not seen. The Market Analyzer records and compares rows of a player's shop only.
- **It stays a rule:** what is remembered is for showing. No sum, price, check or learned picture takes it.

## Advice

1. **Close the item.** What the owner missed, the rows of a player's shop, is built. The other two lists are shown by nobody else.
2. **Name this page** in the item of 2026-12-08, so that its spec begins with these rules.
3. **Not worth its work now:** `inventory_part` in the Debugger's memory, and the overlay's labels ("Later steps" 3), which the plan ties to a count.
