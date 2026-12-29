# Spec: a shop whose seller cannot be read still gives its prices

Paths are in `rust/` unless they begin with `docs/`. The change is for the Rust version alone, after 0.4.0. Revised on 28 December 2026 after two reviews, and once more after two reviews of that text; comments on the item say what became of each finding.

Two words are used throughout. A **shop without a name** is another player's shop whose seller did not read. A **look** is one such shop window for as long as it stays in sight under one title, with all pages of its list.

## Capability changes

- **Changed:** `plugins/market-analyzer`. The prices of a shop without a name are recorded and count towards the market values.
- **New term:** `shop-without-a-name`. **Changed term:** `market-value`, which says what counts as a shop.

## Problem

`Visits::see` (`market/src/visits.rs:312`) takes a picture without a seller as a picture without a shop. `Analyzer::unnamed` (`market/src/analyzer/shop.rs:298`) then shows the rows and stores nothing. The owner wants the prices kept, without a player's name.

The seller does three jobs today, and each needs an answer without one:

- **One price for each shop** in the market values (`newest_by_shop` and `paid_in_shops`, `market/src/prices.rs:301` and `:338`).
- **Which visits are of one shop,** from which sales are found (`Store::previous`, `sold_since`).
- **Whose shop it is,** the player's own or another's (`own`, `market/src/visit.rs:17`).

## Goals

1. The rows that read in a shop without a name are recorded and count towards both market values.
2. One shop has one price for an item, as far as its title tells.
3. No row is ever given to a seller in whose shop it was not read with the name in sight. No sale is made up, and none that is found today is lost.
4. The player's own shop never counts as a shop without a name.

## Non-goals

- **Giving a look's rows to a seller,** also when the name comes later. See "When the name comes".
- **Sales between two looks.**
- **Telling a shop again by its prices, map, channel or time.** See "Which looks are one shop".
- **Hovers and checks,** colours and deals in such a shop. They stay as decided on 24 December.
- **"Newest listings" and the numbers of shop visits and listings** on the page. They stay those of shops with a seller, so that no shop stands there twice.
- **Reading the name.** That is the item on the window Character Info. Neither item waits for the other.

## Design

### Where it is stored

In two new tables, apart from the visits: one for the looks (world, channel, map, title, first and last seen), and one for their rows, with the columns of `listings`. Nothing of the name is stored.

A visit with an empty seller was turned down. Every question that finds a shop by its seller would take all such shops for one seller's, and make up sales between them.

An older database gets the tables when it is opened. One that is only read, and lacks either table, is read as if it had no looks.

A disk that is full can refuse the new tables. Then the database is open all the same and every old price is in view. The tables are tried again when the first look is to be written.

### What a look holds

- **It begins** with the first picture of a player's shop that has a title and no seller. After the player's own shop none begins until the shop was out of sight.
- **It ends** with a picture in which no shop is in sight, or another title, another known world, a seller, or the sign of the player's own shop. Nothing goes on over a time in which the shop was out of sight.
- **Its rows** are those that read, each kind as many times as one picture showed it at most, as in every other player's shop. So turning the pages up and down adds nothing.
- **A picture whose title does not read** adds nothing and ends nothing. A shop whose title never reads is not recorded: 7 of 80 and 8 of 130 recorded visits have no title.
- **It is written** 2 seconds after it began, then every 10 seconds, and when it ends. One that ends with a name within those 2 seconds is not kept: the name was only covered for a moment.

### Surely another player's shop

The player's own shop has the button "Open Store" where another's has "BUY ITEM" (`reader/src/player_shop.rs:312`). The reader compares with both pictures already, but does not say when it finds "BUY ITEM"; it gets a field for that.

**A row counts only where the picture that shows it shows "BUY ITEM" too.** The button belongs to the page in sight, not to the look. So whichever of two shops comes first, the own one or another's, no row of the own one gets in, with one title and no picture between them as well.

A sighting in an earlier or a later picture says nothing: the own shop can have stood there meanwhile. For this reason, too, no look begins after the sign of the own shop, or after its seller's name, until the shop was out of sight.

**What that costs** was counted in the Mac's stored pictures (`market/tests/buy_item_recordings.rs`), those of the game itself and those from a browser:

| | With "BUY ITEM" |
|---|---|
| Shops of other players | 79 of 81 |
| Their pictures | 821 of 823 |
| Pages of their lists | 169 of 171 |
| Different rows | 641 of 651 |
| Pictures of the own shop | 0 of 1,983 |

To let the picture directly before or after count as well, where it shows the same page, would save none of the 10 rows. The recordings on the Windows computer are not in these counts.

### Which looks are one shop

**Those with the same title.** Nothing stored is changed by it; it is worked out for each item, among the records that count for the wanted world and days.

- **Looks with one title are one shop.** It has the price of its newest look that had the item, as a seller has.
- **Where a seller's record of the item has that title,** the looks give way, and the seller's own price stands. This holds for any of the seller's visits that count, also where the look is the newer one: a changed price then counts once the seller's name reads again.
- **For all that is said of what was sold** the same holds with one rule more: only a seller of whom a sold row or a noticed sale of the item counts takes looks away. Such a seller does so by the title of each of their records of the item, also of those that only offer it. This is one rule, for the sold value, the history, the averages and "Seen sold".
- **The player's own shop takes no look away.** Its own listings count as they do today.
- **Then the open shop is left out:** in another player's shop the seller and the looks with its title, in the player's own shop the seller alone, and in a shop without a name the looks with its title. Without the title, a look in which something was sold would judge the rows of its own shop as soon as the name reads.
- **A seller and a title are never the same shop,** also where one seller is called what another's title says. Both are told apart wherever shops are counted or left out.

Titles that are equal make groups without chains, so it does not matter which look is compared first, and a group with several sellers' title just gives way.

### Why the title alone

`resources/replay.py` plays the owner's records again with sellers hidden at random, and compares each item's values with those of all names known. Here every fourth visit is hidden. The first records are from the Mac (80 visits, 5 values), the second from a browser (130 visits, 39 values).

| Of 1000 values | Mac: lost | made up | Browser: lost | changed | Items ever lost or made up (Mac, browser) |
|---|---|---|---|---|---|
| Nothing is kept, as today | 554 | 0 | 356 | 233 | 5, 37 |
| Kept, no two joined | 35 | 350 | 19 | 43 | 5, 3 |
| The first draft: title or price | 103 | 0 | 85 | 127 | 2, 10 |
| Title, or price and map | 35 | 0 | 19 | 43 | 1, 3 |
| **Title alone** | **35** | **0** | **19** | **43** | **1, 3** |

- **What is still lost** is lost without any joining too: those are the shops whose title does not read.
- **Price and map add nothing.** The only seller who changed the title did so in visits that do not say whether the shop is the player's own (7 pairs).
- **They could do harm:** three honest shops on one map that all ask 100 would be one. By title they are three, with the map known or not.
- **Where the map is unknown,** nothing changes, since it is not asked. It was known in 11 of the 130 visits from a browser.
- **Two sellers with one title** are 5 of 1,978 pairs and 6 of 7,875. None of them has a price in common.

**What the script does not show:**

- It leaves out equipment, since its prices go by its stats. That is over half of the rows: 346 of 589, and 502 of 965.
- The records from a browser have only 3 visits to a shop that was seen before. So whether joining by title is right rests on the 5 values of the Mac.

### Sales

Visits are not touched: neither their rows, their beginning, nor what they are compared with. So the sales are exactly those of today.

For example, a seller had 10 potions in an earlier visit. A look sees 8. Then the name reads, with 8 there: the visit that begins now is compared with the earlier one and finds 2 sold, as today. What sold on a page that was never seen with the name is not found, as today.

A row that **stands there as sold** is no comparison. It was sold at that price, whoever the seller is, and counts for the sold value.

### When the name comes

The look ends, and a visit begins or goes on, as today. The rows of the look stay without a name and give way to the seller wherever both have the item. So each price counts once.

**Why nothing goes over.** The list turns whole pages (`docs/design.md`, "The true place of a row in a player's shop"), and two pages have no row in common that would prove them to be of one shop. So at most the page in sight could safely go to the seller, and the visit reads that page itself.

The script compares both ways, in 1 visit of 4 with the name read first on a page chosen at random, and one row of that page covered for good. Of 200 values on the Mac none differs, and of 7,800 from a browser 24 do.

**What the player gives up:** on an item's page, rows from pages that were turned before the name read say "Not read" and not the seller. Turning back to such a page gives them the seller.

### The world

A look has the world that is known, or becomes known while it lasts. Without one it counts in both worlds, as the visit of a seller who was never seen in either (`Worlds::within`, `market/src/worlds.rs:52`).

### What is said

- **On the game and below the page's table,** once the look is recorded: "Seller's name not read: prices kept without it". Until then, and where nothing is recorded, the sentences of today.
- **On an item's page** such a shop has "Not read" in the seller's place, with its title.
- **An item seen only in such shops** is found by the search.

### Privacy

Less is stored of such a shop than of others: no name, but the title, which another player wrote. It stays on the player's computer or in their browser, like all visits.

`docs/privacy.md` and the official site's Privacy Policy say today that shops are kept "with the sellers' names". Both must say that a shop is also kept where its seller's name was not read. The site's text is one of the drafts that wait for the owner's specialist.

## Acceptance criteria

All with made-up shops, on a database in a temporary folder.

1. **Recorded:** three shops without a name and with three titles that ask 90, 100 and 110 give the listed value 100. The same with sold rows gives the sold value 100.
2. **One price for all:** nine such shops at 100, one at 1,000 and one at 10,000, each with its own title and all on one map, give 100. Three at 100 give 100.
3. **One shop looked at again:** three looks with one title count as one shop, with the newest look's price.
4. **A seller with that title** who has the item takes the looks away, before or after them. If the seller only offers the item and the look has it sold, the sold price counts once. If something of the seller was sold under one title, a look with another title of theirs gives way too.
   - **Then the seller's own shop is open:** the look's sold price does not count beside its rows, though it counts elsewhere.
   - **A seller called like the title of a look** is another shop than that look, also where one of the two is left out.
5. **The own shop beside looks:** looks at 100, 110 and 120, and the player's own shop with the title and price of the first. The three looks still count.
6. **The own shop without a name,** open or being stocked, stores nothing. Another's shop and the own one, in either order, with the same title and a row in common and no picture between: no row that only the own shop had is stored, also when its button reads only in its third picture, or never.
7. **Not recorded:** a shop without a title, or in which "BUY ITEM" is never seen; and of a list of two pages the one that was in sight without the button. A name covered for 1.9 seconds leaves no look, and one covered for 2.1 seconds does.
8. **Out of sight:** one picture without the shop ends the look. With the same title afterwards there are two looks, and one shop in the values.
9. **Sales, from both sides:** in 2,000 made-up evenings in which names are covered and come back, and rows sell, are taken out and are put up, all tables of today are equal, row for row, to those of the same evening with the looks switched off. The example under "Sales" gives exactly 2.
10. **Two shops with one title,** without a picture between them, the first without a name and the second with one: the seller's visit has no row that only the first shop had.
11. **Existing records:** a database of 0.4.0 opens with every table as it was, and without looks every price is as before. A file that is only read and lacks one of the two tables, or both, gives the prices of its visits. On a disk that is full, a database of 0.4.0 opens with all its prices.
12. **The words** are those above. The line on the panel has at most 47 letters.
13. **A program that is killed,** or a database that is locked, between any two writes: the shop counts once in the values.

## Risks

- **"BUY ITEM" may be out of sight for as long as a page stands,** for example when the mouse rests on it, which lights the button and lays the hand over it. Then that page is not recorded. It was so in 2 of 171 pages.
- **A shop set up anew under another title** counts twice for as long as both looks are looked back on. No surely foreign shop in the records did that, but only 6 sellers there were seen more than once. Where the seller's name reads in one of the two, the same holds.
- **A title that many sellers use** makes their looks one shop, so a value can miss a vote. That is the lesser error.
- **The records are few:** 5 values on the Mac and 39 from a browser. They show that joining by price does harm, and do not show how often titles change.
