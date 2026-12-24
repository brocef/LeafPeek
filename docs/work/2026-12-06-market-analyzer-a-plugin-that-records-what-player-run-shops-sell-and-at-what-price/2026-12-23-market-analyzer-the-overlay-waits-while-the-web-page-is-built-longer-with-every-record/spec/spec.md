# Spec: the web page reads only what a write changed

`MA` stands for `leafpeek/plugins/market_analyzer`.

## Measured

On the Windows PC, 24 December 2026, on a copy of the owner's real records (1,084 visits, 8,579 listings, 1,197 names), and on the same records 34 times over a year with other sellers' names
(36,856 visits, 291,686 listings). Middle of 7 drawings, each after one write:

| Page | now | of it the database | a year | of it the database |
|---|---|---|---|---|
| nothing opened | 16 ms | 10 ms | 1,017 ms | 1,010 ms |
| an item searched | 11 to 12 ms | 8 to 9 ms | 975 ms | 970 ms |
| two rows opened | 20 ms | 10 ms | 1,042 ms | about 1,040 ms |

- **With the records of now nothing can be felt.** The time grows with every record, though, and after a year it is a second on this PC, each time an open shop is written (every 10 seconds).
- **Building the page is not what grows:** it stays at 5 to 10 ms. Only reading grows.
- One query is 900 ms of it: `Store.items`, which reads every listing there ever was to tell each name's ID, category and last sight. The rest: the 15 items' listings 56 ms, `written_of` 27 ms, the newest listings 23 ms,
  the counts 14 ms.
- **`Store.counts` is asked by the panel at every drawing**, also without a write: 13 ms after a year.
- A write itself looks for the visit's listings through the whole table: 10 ms after a year.
- With nothing new, the page takes no time already.

## Decision: read less, and build where it is built now

No thread and no building in the background. A thread does not exist in the browser's reader, and it would need a second connection, a page that is behind the overlay, and a rule for what the player does meanwhile. Since only
reading grows, it is enough to read what a write changed. Whether anybody has the page open is not asked either: the plugin cannot know it, and it is no longer needed.

### 1. The names are kept in memory

The store keeps for each name what `items`, `counts` and `listing_count` need of all visits: the lowest and the highest item ID, the category, when it was last seen, how many records and how many rows. New: `MA/names.py`, without a database.

- Two parts: the **older** visits summed up in one entry for each name, and the **newest 100** each by itself. A visit is written again and again while it is open, and once more, though it had ended, when its shop is
  seen again within a minute. Its part is then replaced, and nothing has to be taken out of a sum (which a highest and a lowest do not allow). Nobody opens 100 shops in the 5 minutes in which a visit can go on.
- The number of visits is kept beside it.
- They are read from the database once, when the plugin starts, before anything is drawn (about 160 ms after a year; opening reads the whole file already for its check). If the database refuses just then, the next drawing asks.
- They change only after a write has succeeded, so a write that is taken back changes nothing. What a write put there is read back from the database, so that both always hold the same.
- They are read anew when they could be wrong: when a visit is written that is summed up already, and when **another program wrote to the database**. SQLite tells that by `pragma data_version`, asked at each read (0.02 ms) through the
  same function as every read, and before the visits are read, so that a write meanwhile is seen the next time. It also refuses while another program holds the database, exactly when the query it replaces did (tried), so "The records
  cannot be read at the moment" comes and goes as before.
- An ID or a category of a wrong kind in the file (a text for a number) is ordered as SQLite orders it, so it raises nothing.
- Reading all visits sorts them. SQLite writes a large sort to a temporary file, and with no room for that it refused every read (tried: 20,000 listings still worked, 40,000 did not). So each connection sorts in memory
  (`pragma temp_store = memory`), the one for reading only too. It takes about 20 MB for a moment after a year (294,400 listings), and 58 MB after three.
- How often a name was listed in the last 7 days depends on the time, so it is still asked, but only of the visits of these days (2 ms, however many years there are).

### 2. Three indexes, one of them in place of an old one

| Index | For |
|---|---|
| `listings_by_item` on `listings(name, visit)`, in place of `listings_by_name` | one item's listings of the last days, without its older ones; whether a seller had an item |
| `listings_by_visit` on `listings(visit)` | a write; what an earlier visit saw; the week's listings; the newest listings |
| `visits_by_seen` on `visits(seen)` | the last days' visits; the newest; when a shop was last seen |

They are made when the database is opened, once: 200 ms after a year. `listings_by_name` is dropped as soon as `listings_by_item`, which does its work, is there. **Where there is no room for them, or another program holds
the database, all goes on without them,** only slower: a full disk must not end the recording.

**The file grows by about half** (28.9 to 43.2 MB for a made year). In the browser that counts more: the whole file is copied at each save, and `keeping.ts` stops keeping at 200 MB, which so comes sooner.

An older LeafPeek that opens the file makes it again and works as before.
A database opened for reading only gets no index, and every query still gives the same there, only slower.

### 3. Queries that use them

- `listings(name, since)`: only from the first visit seen since then on. A visit seen since then has at least that number, so nothing is missed, whatever the clock did.
- `listings(newest=…)`, and the week's rows of each name: from the visits (`cross join`, or SQLite still begins at the listings).
- `_had`: from the seller's visits.
- `identity` says now what it did by chance: the item's first record.

The order of what each gives does not change, also where two visits have the same time.

## Criteria

1. The page is the same, letter for letter: `tests/data/market-page.json` and `market-drawings.json` do not change. For made-up records in a random order of writes (new, again, finished, going on after that, taken back, another program's), `items`, `counts`,
   `listing_count` and `listings` give what the queries of before give, in the same order.
2. After one write, `items`, `counts` and `listing_count` ask the database nothing that reads visits older than 7 days. A test looks at the questions asked and at SQLite's plan for them, not at the clock.
3. A database that is held by another program is told of, and forgiven, as before.
4. A write that fails changes no count, and none of the names.
5. An old database gets the indexes when opened; one with no room for them is used without; one for reading only is not changed.
6. Measured as above after a year: after a write at most 50 ms on this PC in each row of the table, and a drawing without a write under 1 ms.

## What still grows

- The first page after a start reads the 15 items' records anew.
- Of one item, read only when one of its sellers was written: what was sold (all visits of the sellers who had it), its `checks`, and its noticed `sales`. Of an item opened: `own_last` and `identity` read all of its listings, 1.2 and 0.2 ms
  for the most listed one after a year.
- Of the shop just opened: all its seller's earlier visits (`earlier`).
- The start itself, which checks the whole file, about 50 ms and now 160 ms more after a year. Nothing is drawn then.

## Measured after

The same records and the same PC, new against old. After a real write of a shop with 16 rows, which are often those on the page, the page took 30 ms after a year (before: 1,039), the write itself 5 ms (before: 17).

| Page after a write | now | before | a year | before |
|---|---|---|---|---|
| nothing opened | 12 ms | 16 ms | 22 ms | 1,010 ms |
| an item searched | 7 to 8 ms | 12 to 14 ms | 9 to 11 ms | 941 to 949 ms |
| two rows opened | 15 ms | 19 ms | 30 ms | 1,046 ms |
| the counts, at every drawing | 0.02 ms | 0.3 ms | 0.02 ms | 13 ms |
| the first page after a start | 26 ms | 31 ms | 283 ms | 1,315 ms |
| the start | 15 ms | 3 ms | 201 ms | 64 ms |

The owner's database had no table for shop slots yet, so these records have none.

## Not part of this

What the page shows, `under_mouse.py`, `hovers.py`, and how the panel is built.
