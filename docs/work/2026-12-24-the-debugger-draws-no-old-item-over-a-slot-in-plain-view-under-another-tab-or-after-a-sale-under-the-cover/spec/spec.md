# Spec

The Debugger's memory of the inventory and an NPC's shop (`Remembered.keep`) gets rules 1 to 4 of `spec/inventory-and-npc-shop.md`, in the item on covered rows. `covered.py`, `RememberedShop` and what the Debugger draws of a player's shop stay as they are.

1. **Tab or `inventory_part` reads otherwise** than when it was last read: all old places are forgotten. While the tab does not read, none is drawn, and the memory waits; what the picture shows against it still counts. While `inventory_part` does not read, the slots decide:
   the box that covers slots often covers the bar too, and then every old one would go.
2. **Only empty slots agree:** nothing old is drawn. With no item read at all the memory waits for one.
3. **A slot or row in plain view that does not read** (`covered` False) is drawn as not read, and what was there is forgotten.
4. **The mesos read otherwise** than when they were last read: the own side of an NPC's shop is forgotten. Its stock is not.

**Known and accepted:** without its tab a picture names a few items otherwise, those that share their picture with an item of another tab, and some shortened names. That counts as a change, so a covered place can then stay hidden
until it is read again.

**Too strict** would be a rule that hides many true ones. Counted on the stored pictures before and after.
