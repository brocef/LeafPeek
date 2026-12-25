# Addition: the inventory and an NPC's shop

Written on 2026-12-24 on the Windows computer, for "Later steps" 2 of the plan, and corrected after a review. No code belongs to it. **Advice: build less.** No helper for all plugins, a small mend of the Debugger, then close.

## Who would show it

**Only the Debugger draws these two lists,** and it keeps covered places already: violet, with their age. It is off until the player turns it on.

| Who | What it does with them | While something covers them |
|---|---|---|
| Debugger | Outlines and names each place | Shows what it remembers, "from 3 s ago" |
| Progression Tracker | Counts three tabs of the inventory; draws no slot | Its counting has its own memory of a covered slot (below) |
| Market Analyzer, the web page's "What is read" | Neither shows a slot or a row | Nothing changes |

`examples/inventory.py` and `examples/shop.py` print each place, and "covered" for a covered one. **Two planned items would show the inventory,** both at request: market values beside its items (2026-12-08, web page and overlay), and the Party Quester (2026-12-13), which counts an item for the whole party.

## How often it matters

Of this computer's whole pictures, copies left out, 608 show the inventory and 130 an NPC's shop. Counted are places that held an item, were read before, and do not read now: covered, or perhaps covered.

| | Inventory | Shop, stock | Shop, own side |
|---|---|---|---|
| Pictures with such a place | 228 | 40 | 52 |
| Places the Debugger shows, over all pictures | 465 | 134 | 164 |
| Places it hides | 41 | 3 | 0 |
| Age of what it shows, in seconds: middle, 9 of 10 under, most | 0.8, 3.5, 12.3 | 1.0, 2.8, 4.3 | 1.0, 2.3, 4.0 |
| Times a place was covered | 149 | 22 | 32 |
| ... then read the same, otherwise, never again | 127, 18, 4 | 20, 2, 0 | 27, 0, 5 |

- **Most come from collection tasks,** with the mouse moved over the places on purpose. In 183 pictures of ordinary play with the inventory open, 13 have a covered item, all in one recording; the Debugger shows them all.
- **The count alone** was covered for 100 more slots, in 72 pictures, 17 of them ordinary play. The Debugger fills these in too.
- **The 41 are hidden in doubt:** another slot read otherwise. 14 read the same later, so they were lost for nothing.
- **At least one slot was shown that had changed under the cover.** For the others that read otherwise, the list had changed or scrolled too, and nothing tells when.

## What differs from a player's shop

- **Both scroll by rows,** the inventory by five slots. `RememberedShop` knows whole pages and does not fit; `covered.py`, which tests other shifts, does.
- **The inventory's place is known** from `inventory_part` while its bar reads. **An NPC's shop has no such value,** nor a name.
- **The stock stays the same** while the shop is open, but for its tab to buy back. The own side and the inventory change, also under the cover.

## When a remembered place is no longer true

For whoever shows one, a remembered count included. In doubt it is hidden.

1. **Forget all** when the list is out of sight, or its tab or `inventory_part` reads otherwise. While one of them does not read, hide.
2. **Hide all** when a place reads otherwise than remembered, when another shift fits as well, or when only empty slots agree.
3. **Never show an old item** where the reader says that the slot is not covered (`covered` False).
4. **On an NPC's own side, forget** when the mesos read otherwise: something was bought or sold, and the rows below it moved up.
5. **Hide after 10 seconds,** and show the age before: the tone `remembered`, and the seconds.

**What stays possible, for at most those 10 seconds:** a use, move or sale under the cover, and another NPC's shop opened between two pictures with the same rows in sight.

**Mended on 2026-12-24** by the item `2026-12-24-the-debugger-draws-no-old-item-…`: the Debugger goes by rules 1 to 4, but while `inventory_part` or the mesos do not read it lets the places that agree decide, since what covers
those often covers slots too. The next lines say how it was.

**The Debugger does less.** It keeps old items while the tab or the part does not read, takes an empty slot as a sign, does not look at the mesos, and has no limit in time. It breaks rule 3 on 11 slots of these pictures: an item without a name lies there in plain view, and the old one is drawn.

## Counts stay honest

- **The Tracker reads the state alone** (`looks.py`), but its counting (`bag.py`) keeps what it last read of a covered slot, with the time, until something shows that it may have changed. Only what was read within 10 seconds is called checked. That is its own rule, made for counting, and stays as it is.
- **The rule for all else:** what `covered.py` or a display remembers goes into no sum, price, check or learned picture. That is so today. The Party Quester would show a covered count with its age, and not add it as if it were new.

## Advice

1. **No helper for all plugins now.** Nobody would use it, and the two planned items want different things. The first one that is built should take these rules out of its own code into a helper. So "a way for all plugins" is met for a player's shop alone, and the item should say so.
2. **Mend the Debugger** by rules 1 to 4, as one small item. It is a tool for finding faults, and it shows an old item over one in plain view. It needs no limit in time, since it says the age.
3. **Give the overlay's labels ("Later steps" 3) an item of their own** before this one is closed. The owner asked for the overlay too, and no other item has it.
4. **Name this page** in the items of 2026-12-08 and 2026-12-13.
5. **The status bar,** which the request names, needs nothing: the game state keeps its last accepted values, with their age.
