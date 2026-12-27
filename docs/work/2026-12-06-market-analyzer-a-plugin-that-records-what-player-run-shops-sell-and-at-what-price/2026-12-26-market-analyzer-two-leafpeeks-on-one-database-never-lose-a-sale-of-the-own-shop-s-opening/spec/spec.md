# Two LeafPeeks on one database never lose a sale of the own shop's opening

## Capability changes

`plugins/market-analyzer`: with two LeafPeeks on one database, each sale since the opening of the player's own shop counts once.

## Problem

Two LeafPeeks on one database each write a record of the same opening. `Store._not_counted_yet` (`leafpeek/plugins/market_analyzer/store.py`, line 470 of 3b51b9b1) takes off a record's sales what the other one has stored.

- **Lost.** What the other stored can itself be reduced. One knows of 10 sold and stores 10. The other knows of 55 and stores 45. When the first writes again it takes 45 off its 10 and stores nothing: 45 instead of 55.
- **Counted twice.** The next visit is compared with the last finished record (`Store.previous`). When that is the one that missed the sale of 45, the visit counts it again: 100 for 55.
- The same happens when one LeafPeek is started again while the other's first record goes on: its new visit counts a sale that the other's record then counts too.

Played through 3,600 orders, 1,186 went wrong: 1,058 counted a sale twice, 128 lost one that one LeafPeek alone would have counted.

## Goals

- All records since an opening have together what the LeafPeek that knows most would have stored alone, in every order of writing, closing, starting again and looking again.
- One LeafPeek alone stores exactly what it did.

## Non-goals

- Other players' shops, and visits before an opening was seen. While both LeafPeeks have such a visit open, a sale stands in both until the one that closes last is compared with the other.
- Better comparison of an open shop's visits (`2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-...`).

## Design

What a record stores as its sales cannot also say what it knows of, since it leaves out what the other has. So what it knows is kept beside it, in a new table: `counted (visit, opened, sold)`. `opened` is when the shop opened, and `sold` all that had sold since
then as this record knows it, those of earlier records included. The table is made when a database is opened, like `stocked` was; no table or column that exists changes.

- **The first record since the opening** stores what it knows less what the others since that opening have stored, but never less than it stored before: the other one has left that out.
- **A later record** is compared with the last finished record, as before, and also with each LeafPeek's first record where there are two. What it knows is the most of what each of them knew plus what sold since. It stores that less what all others have.
- **Two records of the same time.** When the other record went on after this visit began, what it saw sold since is taken off what this visit takes over from it, or the next visit would find it once more.
- **One opening, seen at different times** (added in round 2). Two openings within 5 seconds are the same. So is one that the other recorded since this LeafPeek last knew the shop to be stocked, unless the shop was seen being stocked again since. The later record then begins when the shop opened, and takes over what the other had seen sold until its own first look.
- **A record without rows** (added in round 2), which the other LeafPeek had only just begun when a start marked it as finished, is not compared with. The last record with rows that saw the shop at the same time is.
- All of it happens inside the write's transaction, when no other program can write.
- For one LeafPeek alone, what the others have is what the last record knows, so the comparison's own result is left.

A flag in the record, or giving all sales to one of the two records, was turned down: each would change rows that the other LeafPeek writes again.

## Acceptance criteria

1. In every tried order the total is at least what either LeafPeek alone counts. The request's case gives 55, also after the next look. Known exceptions: 22 of 2,400 random orders with late looks and restarts. In the five that were taken apart, the opening's record does not surely list every row of the item.
2. In no order is it more than was truly sold. Known exception: a lock keeps the opening from being written, and the other LeafPeek starts in the 10 seconds between the lock's end and the next try.
3. No write of one of the two first records lowers their total.
4. One LeafPeek alone stores the same visits, listings, sales, checks, slots and stocked shops as before.
5. A database of the version before opens, keeps its records, and counts the next sales, also when its last shop was still open.

## Risks

- The two exceptions above are left to `2026-12-27-market-analyzer-two-leafpeeks-on-one-database-the-rare-orders-that-still-count-too-few-or-twice`.
- When the shop is closed, stocked and opened again and neither LeafPeek sees it being stocked, the new shop passes for the old one, as it does for one LeafPeek alone.
- When only one of them sees it being stocked again, the other goes on with the old shop, as it would alone, and both count what sells.
- An older LeafPeek beside a new one keeps nothing in the table. Then the old one's fault can still show.
- The time of a write grows with the records since an opening: measured in the implement round.
