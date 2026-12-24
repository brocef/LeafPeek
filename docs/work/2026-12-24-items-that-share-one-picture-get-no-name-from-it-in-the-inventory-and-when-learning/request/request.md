# Items that share one picture get no name from it, in the inventory and when learning

Some items of the game have the same picture. LeafPeek still names a slot by such a picture, so it can call an item by another one's name. This is a fault of today.

**Two ways it happens**

1. `leafpeek/tables/pictures.json` has pictures that several items share: "Torn Ledger Pages" is given to nine other Etc items too, among them the four Old Map Pieces, and "Apple" to Roger's Apple.
2. **Learning:** the first shop or description that shows such a picture gives its name to all that share it. The learned name stays until a second name is seen. The learner also passes over slots that have a name, so pointing at the item does not mend it.

**Asked for:** a picture that several items of the open tab share gives no name, unless something else says which one it is (a description under the mouse, a shop's text). A description that contradicts a slot's name takes that name away.

It matters more once the Progression Tracker counts the inventory: a wrong name is worse than none.

## Origin

Found on 24 December 2026 by the first review of 2026-12-06-name-every-inventory-item-by-its-picture-using-osms-data-explorer-s-item-icons. It does not wait for that item. Not checked with real pictures yet.

## References

- `leafpeek/engine/learning.py` (`Learner`, `name_learned`), `leafpeek/builtin/inventory.py`, `leafpeek/builtin/slots.py`
- `leafpeek/tables/shared-icons.json` lists only shared names that have one picture, not different names that share one
- 2026-12-24-progression-tracker-the-player-shows-their-inventory-… — counts by these names

No blockers.
