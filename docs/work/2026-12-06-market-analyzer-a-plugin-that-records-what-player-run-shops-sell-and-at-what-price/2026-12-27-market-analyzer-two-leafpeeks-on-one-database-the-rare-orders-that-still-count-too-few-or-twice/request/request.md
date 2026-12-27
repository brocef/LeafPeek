With two LeafPeeks on one database, the total can still be wrong in two rare cases, found by random orders while `2026-12-26-market-analyzer-two-leafpeeks-on-one-database-never-lose-a-sale-of-the-own-shop-s-opening` was finished (its implement round 2).

**Too few.** In 22 of 2,400 random orders the two together have less than one of them alone would. Five were taken apart, with this cause: one LeafPeek alone would have seen the opening, and counts what sells in sight. Beside another one that recorded the opening before, or after a restart, its look is a later visit. That is only compared with the record of the opening, and where that does not surely list every row of the item (`Visit.list_stocked`), nothing is counted. The version before this work had 46 of the same 2,400 orders with too few.

Shortest case: A and B see the shop being stocked with 60. A sees it open for 1 second, and both stop. B starts again, sees 58 for 1.5 seconds and then 54 for 1 second. Recorded: 0. B alone: 4.

**Counted twice.** A program holds the database locked while B sees the opening. The lock ends, and A starts within the 10 seconds before B tries to write again. A finds in the database that the shop is still being stocked, and takes its first look for an opening of its own. 2 of 1,200 random orders with a lock.

Wanted: neither, if there is a small and sound way. One LeafPeek alone must record what it does now.

## Added 2026-12-27

From the last review of the item that this one follows. A part of an old shop that began within 5 seconds of a new opening counts to the new evening (`store.py`, `SAME_OPENING`), so a later sale can be missed: 6 sold in 1 of 4,500 random evenings of one LeafPeek whose clock was set back. It needs a new shop within 5 seconds, or a clock set back to just there.
