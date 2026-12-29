# Spec: a shop whose seller cannot be read still gives its prices

Paths are in `rust/` unless they begin with `docs/`. The change is for the Rust version alone, after 0.4.0.

Two words are used throughout. A **shop without a name** is another player's shop whose seller did not read. A **look** is one such shop window, from its first picture until it is closed.

## Capability changes

- **Changed:** `plugins/market-analyzer`. The prices of a shop without a name are recorded and count towards the market values.
- **New term:** `shop-without-a-name`. **Changed term:** `market-value`, which says what counts as a shop.

## Problem

`Visits::see` (`market/src/visits.rs:312`) takes a picture without a seller as a picture without a shop. `Analyzer::unnamed` (`market/src/analyzer/shop.rs:298`) then shows the rows and stores nothing. The owner wants the prices kept, without a player's name.

The seller does three jobs today, and each needs an answer without one:

- **Which visits are of one shop** (`Store::previous`, `same_shop`), from which sales are found.
- **One price for each shop** in the market values (`newest_by_shop` and `paid_in_shops`, `market/src/prices.rs:301` and `:338`).
- **Whose shop it is**, the player's own or another's (`own`, `market/src/visit.rs:17`).

## Goals

1. The rows that read in a shop without a name are recorded and count towards both market values.
2. One true shop never has two prices for an item in a market value, as far as its title and its prices tell.
3. No price is ever counted for a seller it does not belong to, and no sale is made up.
4. When the name comes while the shop is open, or within a minute, all that was recorded goes to that seller, once.

## Non-goals

- **Sales between two looks.** None are recorded (below).
- **Hovers and checks** in such a shop. Equipment that needs a hover is recorded with its rows, but gives no price, as any piece that was not checked.
- **Colours and deals** beside its rows. They stay black and uncounted, as decided on 24 December.
- **Giving an older look to a seller who is read later.** It stays without a name, and gives way in the prices (below).
- **A channel that is read only later.** It is not added to such a shop.
- **Reading the name.** That is the item on the window Character Info.

## Design

### Where it is stored: apart from the visits

In two new tables: one for the looks (world, channel, map, title, first and last seen) and one for their rows, with the columns of `listings`. No seller and nothing of the name is stored.

A visit with an empty seller was turned down. Every question that finds a shop by its seller would take all such shops for one seller's: it would compare them with each other and make up sales. In tables of their own, nothing that exists can do that. The table `stocked` was made apart for the same reason (`docs/design.md`, "That a shop is being stocked is stored").

An older database gets the tables when it is opened. One that is opened only for reading has none, and is read as before.

### When a look is recorded

All four must hold:

1. **The name has not read for 2 seconds** since the shop came into sight. So a name that is covered for a moment, or that reads a little later, makes no record.
2. **The title reads.** Without it a second look cannot be recognised. It did not read in 7 of 78 and 8 of 126 recorded visits; as many looks will be missed.
3. **The shop is surely another player's:** its button "BUY ITEM" was seen. The player's own shop has "Open Store" there (`reader/src/player_shop.rs:312`), so this works without any name. The reader compares with that picture already, but does not say what it finds; it gets a new field for it.
4. **It did not begin as the shop of a visit** that was open or had ended less than a minute before, by the same title and a row in common. Then only the name got covered, and the shop is recorded with its seller already. This is asked once and holds as long as the look lasts.

Otherwise nothing is stored, as today. While the window "To sell" is open, nothing is taken either.

### What belongs to one look

- **Every picture must have the same title.** One whose title does not read adds nothing. Another title begins another look.
- **Where the list stands at the same place and no row is the same,** it is another shop.
- **Another world,** where both are known, is another shop.
- **Closed and opened again within a minute,** it is the same look if the title is the same and a row is too. In 10,845 pairs of different sellers' visits, none had both.

As in every other player's shop, each kind of row is kept as many times as one picture showed it at most. So scrolling up and down adds nothing.

### Which looks count as one shop

This is worked out while reading, for each item by itself, among the records that count for the wanted world and days. Nothing stored is changed by it.

Two records **say the same** when they have the same title, or ask the same price for one of the item.

- **A look that says the same as a seller's record of the item does not count.** The seller's own record stands.
- **Looks that say the same are one shop.** For the listed value it has the price of its newest look that had the item, as a seller has. For the sold value it has the middle of its different prices.
- **Every shop that is left counts as one** of the three that a value needs.
- **Listed and sold:** a price of a row for sale is compared with all records of the item, a sold one with sold ones and noticed sales only. A seller who was seen only offering the item has no sold price that could count twice.
- **Then the open shop is left out.** In a shop without a name that is its look and those that say the same.

What is not asked, since it proves nothing: the map, the channel and the time. A seller can move, and 338 of 1,978 pairs of different sellers stood on the same map and channel.

### Which error is the lesser one

**Counting too few.** If two shops are taken for one, a market value has one price fewer, often one equal to another. If one shop is taken for two, a single seller has two votes of three, and a value can come out of two sellers.

Counted on the owner's records with `resources/same_shop.py`, as if each visit had lost its name:

| | Records from the Mac, 78 visits | Records from a browser, 126 visits |
|---|---|---|
| Prices that the same seller had in another visit: recognised | 80 of 80 | none there |
| Prices of a seller seen once: left out all the same | 6 of 457 | 65 of 874 |

So the rule costs 1 to 7 of 100 prices. What it can still count twice is a shop set up anew with another title **and** another price for the item, within the days that count. No case of it is in the records, but they have only 33 pairs of visits to one seller.

### Sales

None are found by comparing two looks. A sale is what a list lost since the last look, so taking two shops for one would make sales up, and the rule above is meant to err that way.

A row that **stands there as sold** is no comparison. It was sold at that price, whoever the seller is, and counts for the sold value.

### When the name comes

**While the look lasts, or within a minute after it closed,** the look becomes a visit of that seller:

- **Its rows and its beginning go to the visit.** That is the visit which would have been begun, or gone on with, had the name read at once.
- **The look is deleted in the same change of the database** that first writes the visit. So neither both nor none of them can be left, also after a crash or while another program holds the database.
- **Sales are found from then on as in any visit,** by what was seen since the name read. So some can be missed, and none is added.
- **If the name is the player's own,** the look is deleted and its rows are dropped.

**Later,** nothing goes over. The title and the prices are good enough to leave a price out, but not to say whose it is: 5 pairs of different sellers had one title. The look gives way to the seller wherever both have the item.

This is narrower than "everything goes to that seller" for looks closed more than a minute before.

### The world

A look has the world that is known, or becomes known while it lasts. Without one it counts in both worlds, as the visit of a seller who was never seen in either (`Worlds::within`, `market/src/worlds.rs:52`).

### Two LeafPeeks on one database

Both record the look, and both records have the same title, so they count as one shop. If one of the two reads the name, the other's look gives way.

### What is said

| Where | Recorded without a name | Not recorded |
|---|---|---|
| The panel on the game | "Seller's name not read: kept without a seller" | "Seller's name not read, so nothing is recorded", as today |
| The page, below the rows | "The seller's name is not read. The prices are kept without a seller." | as today |
| The card on the Overview | "Its seller is not known: its prices are kept without one, and no deal is marked" | as today |

- **In the first 2 seconds** the panel and the page show the rows and say none of this.
- **For a shop whose name only got covered** (point 4 above) they say "Seller's name covered: recorded until then".
- **"Under the mouse"** says that a piece's stats are not kept there, as now.
- **In the lists of the page** such a shop has "Not read" in the seller's place, with its title. An item seen only in such shops is found by the search.
- **The numbers of shop visits and listings** count these too.

### Privacy

Less is stored of such a shop than of others: no name, but the title, which another player wrote, with the prices, map, channel and time. It stays on the player's computer or in their browser, like all visits.

`docs/privacy.md` and the official site's Privacy Policy say today that shops are kept "with the sellers' names". Both must say that a shop is also kept where its seller's name was not read. The site's text is one of the drafts that wait for the owner's specialist.

## Acceptance criteria

All with made-up shops, on a database in a temporary folder.

1. **Recorded:** three shops without a name that ask 90, 100 and 110 for an item give the listed value 100. The same with sold rows gives the sold value 100.
2. **Never too early:** a name unread for 1.9 seconds makes no record. At 2 seconds there is one.
3. **All four conditions:** without the title, without "BUY ITEM", or with a visit of the same title and a row in common less than a minute old, both new tables stay empty.
4. **One look:** 100 pictures, scrolled down and up, store each row once. Closed for 59 seconds and opened again, there is still one look.
5. **A later look** at the same shop, with the same price or with another one under the same title, leaves both values and their number of shops as they were, or with the newest price.
6. **A seller's record** of the item, for sale in both or sold in both, with the same title, before or after the look, leaves the values as if the look were not there. So does one with the same price and another title. Where the seller only offers the item and the look has it sold, the sold price counts once, and under no seller.
7. **The name comes** after 5 seconds, 59 seconds after closing, and while the database is locked: the table `listings` is as if the name had read from the first picture, both new tables are empty, and there are no more sales than in a visit that began when the name read.
8. **The own shop** with its name unread stores nothing, open or being stocked. If the player's own name comes in a look, its rows are nowhere.
9. **No sale:** in 2,000 made-up evenings of shops with and without names, in which rows sell, are taken out and are put up, the table `sales` has never more than the same evening played with only the named pictures. None of the prices recorded under a seller was asked by another one.
10. **Two shops one after the other** without a picture between them, both unread, with other titles, or with one title and other rows at the same place of the list: two looks, and neither has a row of the other.
11. **Existing records:** a database of 0.4.0 opens with every table as it was, and the prices of a database without looks are equal to the number.
12. **The words** are those of the table, each once, and no line on the panel is longer than 47 letters.
13. **A program that is killed** between any two writes leaves the shop once.

## Risks

- **"BUY ITEM" may read too seldom.** That it shows in every state of the button is an assumption. The plan counts it in the stored pictures first. If it is missing in more than 1 of 20 shops, the spec is opened again.
- **A shop set up anew** with another title and other prices counts twice for a week (above).
- **Many shops with one common price** lose votes. The value moves little, since the price that is left is the same.
- **A title that says little,** such as one used by many sellers, makes looks one shop. It is the lesser error.
