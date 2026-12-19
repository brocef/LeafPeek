# Spec: the last price the player listed an item for, on the web page and on the game

**Decided (2026-12-19, by the orchestrator):** all seven choices in the table at the start of "Design", as advised there.

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`. The item's view on the web page shows the last price the player listed the item for, and since when. On the game the same price stands beside that item's rows in
  other players' shops. Equipment shows no such price yet, and the page says why.

No taxonomy term changes.

## Problem

The owner asked that the Market Analyzer, once it has seen the player's own shop, remembers the last price of each item listed there, and shows it on the web page and on the game.

- The prices are stored already. A visit to the player's own shop has `visits.own` = 1 (`store.py:28`, `visits.py:160`), with its listings.
- Nothing shows them as the player's last price. The page lists the player's own rows only among the current listings, and only from the last 7 days (`prices.py:104`).
- On the game, a row in another player's shop gets a percent, or nothing (`main.py:303`). In the player's own shop the panel says "Your shop" and no more (`main.py:205`).

**In the owner's records** (a copy, read on 2026-12-19): 63 visits. One is marked as the own shop. It lists two pieces of equipment, and Mokbi Throwing Stars at 700 for 299,999. 10 older visits are not marked either way;
8 of them have the same seller as the marked one. The database used with the browser is still empty.

## Goals

- One rule for "the last price you listed it for", worked out from what is stored today.
- The price is shown on the page and on the game, with its age, and cannot be taken for the market price.
- Where LeafPeek does not know, it claims nothing. On the page it says why.

## Non-goals

- **Equipment prices.** They wait for `2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read`.
- **The item under the mouse while the player sets up the shop.** It waits for `2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-while-the-player-sets-up-…`.
- Reading player shops from a browser's picture, which another item builds. Until then this works with LeafPeek's own capture only.
- Changing what is recorded, the usual price, the percent, or the page's current listings. Own equipment listings stay visible among those as today, until the equipment item decides about them.

## Design

### The choices

| | Choice | Decided | Not taken |
|---|---|---|---|
| 1 | Several prices at once | show the lowest and highest, "900-1,200" | the lowest alone; shorter, but it hides that there were two |
| 2 | Several characters | all the player's characters count, the newest wins | only the character being played; a second character would then see nothing |
| 3 | Visits not marked as the own shop | never count | count them when the seller is marked as the player in another visit; adds the 8 old visits, but a guess |
| 4 | A bundle on the game | the price of one item, with the word "each" | the price for as many as the other shop's bundle holds; easier to compare, but a number the player never typed |
| 5 | In the player's own shop | nothing new: the row shows its price already | the price before this one beside each row; needs a rule for which parts belong to one opening of the shop |
| 6 | Turning it off | a setting of its own, `show_own_prices`, on at the start | `show_deals` turns off both |
| 7 | A list of all the player's last prices on the page | not here; the orchestrator offers it to the owner apart | a table under the search; useful while filling a shop, until the item under the mouse can be read |

### What "the last price" is

**The price for one item in the newest record of the player's own shop that lists the item.** It has no age limit, and stays after the item sold or the shop closed.

1. Only visits marked as the own shop count (`own` = 1), of any of the player's characters.
2. Of those that list the item, the one seen last counts; of two seen at the same moment, the one recorded later.
3. Of its rows of the item, those for sale count. Only when all are sold do the sold ones count.
4. If those rows have different prices for one item, the answer is the lowest and the highest.
5. Its time is when that visit, or that part of a long visit, was last seen.

Each case below was tried with the plugin's own code and invented shops:

| Case | What is stored | Answer |
|---|---|---|
| Price changed while the shop is open, among the first six rows of the list | a new part of the visit begins (`visits.py:252`) | the new price |
| Price changed further down the list | old and new price in one part, with nothing that says which came first | both, "100-120", until the shop is recorded again |
| Two prices at the same time | both in one part | both |
| One of the two sold | a new part, one row sold | the one still for sale |
| Sold out | the row marked as sold | its price |
| Taken out again without a sale | the last part lists it no more | the price it had |
| 700 for 299,999 | price and bundle | 429 each; the page also shows "700 for 299,999" |
| The character's name is read late in the visit | the whole record is marked when it is written again | counts from then on |
| The name is never read in that visit | not marked | the visit before it, with its date; nothing if there is none |
| A single picture of the own shop | no row, as a row there must be read twice | the visit before it |

**Servers.** LeafPeek reads no server today: all 63 visits have none. So the last price is not kept apart by server, like every other price of the plugin. The item that reads the server
(`2026-12-06-detect-the-server-and-channel-…`) has to settle it for all of them.

### On the web page

A box of its own across the full width, above the six boxes of the item's view, with the price in the blue that marks the player's own shop on this page (`web/index.html:16`). The market's prices in the drawing are invented.

```
Mokbi Throwing Stars #2070…
+--------------------------------------------------------------+
| Your last price                                              |
| 429 each                                      (blue, large)  |
| 700 for 299,999 · 10d ago, 8 Dec 2026                        |
+--------------------------------------------------------------+
| Usual, last 7 days |  Average listed    |  Average sold      |
| 435                |  441               |  –                 |
```

The box is always there, so that an empty one explains itself:

| When | Large | Below it |
|---|---|---|
| one price | `429 each` | the bundle when it holds more than one, the age and the date |
| several prices | `900-1,200 each` | "Listed at more than one price", the age and the date |
| never seen | `–` | "Not seen in your own shop yet. LeafPeek knows your shop once it has read your character's name." |
| equipment the player listed | `–` | "No price for equipment yet: a shop's list does not show its stats, so a clean and a scrolled one look the same." |

A name that several items share keeps the sentence the page shows today, that the prices can be of different items. It stands below the boxes and then covers this price too.

### On the game

In another player's shop, in the white chat box, to the right of the percent. The percent keeps its place, colour and size. Where a row has no percent, the own price takes its place.

```
 | [o] Opal                     |#|  -10%  yours 1,050, 3d ago
 |     1 for 945 mesos          |#|
 | [o] Mokbi Throwing Stars     |#|  yours 429 each, 10d ago
 |     700 for 280,000 mesos    |#|
 | [o] Blood Avarice            |#|
 |     1 for 399,999 mesos      |#|
```

- **Useful from the first day.** A percent needs 3 other shops or 10 sales; in the owner's records only 5 names that are not equipment had 3 shops. The own price needs one visit to the own shop.
- **Words:** "yours" and the price. "each" only where the row sells a bundle of more than one. The age in whole days, left out below one day.
- **Small prices:** below 100 the price keeps up to two decimals, so that 45 for 100 reads 0.45 and not 0. The page shows the same.
- **Colour:** dark letters (`canopy`) on the light blue that the look keeps for the player's own (`lantern`), taken from `leafpeek.look`, not copied. Its contrast is 8.4 to 1. Today's own-shop blue on white would be 2.0 to 1.
  The percent stays on white, so the two are not mixed up.
- **Room:** from the label's left edge to the window's edge are 273 interface pixels: 45 letters at the usual text size, 22 at twice, 18 at the largest (2.5). When the text does not fit, the age goes first, then the whole own price.
  The percent never gives way.
- **What it covers:** more of the chat beside the rows, which the percent already covers in part. That is why it has a setting (choice 6).
- **Covered rows** keep it by the same rule as the percent (`main.py:218-221`).

### What must not mislead

| Row in another player's shop | On the game | On the page |
|---|---|---|
| Equipment | nothing | no price, and the sentence above |
| A name that may be equipment or something else (5: Free Spirit, Hero's Gladius, Leaf, Maplemas Wreath, Pepe Beak) | nothing | as equipment |
| Another name of different items (7, Snowman among them) | nothing, as with the percent | the price, and the sentence that several items have this name |
| A shared name whose items the tables do not show to differ (Red Potion, Lemon) | the own price, as with the percent | the price; the sentence where the page shows it today |

Whether a name may be equipment is asked of the item table, not of the stored category: the reader stores no category for a name that is in two.

### What other items find ready

- **The item under the mouse:** one function, `prices.own_last(store, name)`, which knows nothing of shops or rows, and the function that makes its words.
- **Equipment:** the same function answers "listed, but its stats were not checked" for equipment. That item adds the checked stats to what is stored and gives the price there. It also puts "hover to check" beside the rows,
  where this item leaves the place free. Nothing recorded so far is changed, so prices without a hover stay known as unchecked.

### Old databases

No table, column or index changes, and nothing is written that is not written today. An older database, whose visits have no mark, opens as before and claims no own price.

### Cost

One query for each name, asked only for rows in view. The answer is kept like the usual price: until the next write, and a minute at most (`main.py:147`). An open shop is written every 10 seconds (`visits.py:21`), so
that is one query for each row in view every 10 seconds, and one for each new name while the player scrolls. A picture in between costs a look in a dictionary, below a thousandth of a millisecond.

| Records | The new query | The usual price, asked already |
|---|---|---|
| A copy of the owner's: 63 visits, 457 listings | 0.005 ms | 0.021 ms |
| Made up: 20,000 visits, 190,800 listings; a name with 73 listings | 0.015 ms | 0.029 ms |
| The same; a name with 10,800 listings | 3.0 ms | 3.9 ms |

Medians of 200 runs (50 for the usual price in the made-up records), on the owner's Mac on 2026-12-19 at 13:20. LeafPeek ran for the owner meanwhile, and two of the system's own indexing programs kept more than one processor busy.

### Where this meets the branch `player-shop-browser`

That branch changes `Analyzer.step` and, in `Analyzer._verdict`, the lines that decide whether a picture is new. It adds `Visits.still`. This item touches none of those lines.

- **In `main.py`** this item adds a method after `low`, one after `_label`, and changes the loop over the rows and the `show_deals` test in `rows` (`main.py:208-225`).
- **Tests** go in a new file, `tests/test_market_own_price.py`, since that branch adds to `tests/test_market_analyzer.py`.
- **They will meet in text:** the record `docs/capabilities/plugins/market-analyzer`, whose description is one long line. Whoever merges second puts both sentences in.
- **In meaning:** that branch keeps a visit open while the same picture is sent again, and moves the time it was last seen. The age shown here follows it, which is right.

## Acceptance criteria

1. Each case in the table under "What 'the last price' is" gives the answer named there. The test runs pictures through `Visits` and `Store`, not rows written by hand.
2. Two characters: the newest of the two own shops counts, whichever is played now.
3. A visit with `own` 0 or empty never gives a last price, even when its seller is marked as the player in another visit.
4. A listing 60 days old is still the last price, on the page's data and on the game.
5. On the game: with a market price, the percent is drawn exactly as today (place, text, colour, size), and the own price to its right. Without one, the own price stands at the percent's place.
6. The words: `yours 1,050`, `yours 1,050, 3d ago`, `yours 429 each, 10d ago`, `yours 900-1,200`. The colours are those `leafpeek.look` gives for `canopy` and `lantern`.
7. In an area too narrow for the whole text the age is left out; narrower still, the own price; the percent stays.
8. Nothing is drawn beside equipment, beside the 12 names of different items, beside sold rows, or in the player's own shop. The panel's count of good and bad deals is as before in every case.
9. `show_own_prices` off: no own price on the game, percents as before. `show_deals` off and `show_own_prices` on: own prices and no percents. The page shows the price either way.
10. The page's data holds the price, the bundle, the time, or the reason for none, for all four rows of the page's table; and the page's text holds the four wordings.
11. For all names that may be equipment by the item table, no price is given, with or without a stored category.
12. An older database without the `own` column opens, claims nothing, and its tables are the same afterwards except for that column, which is added today already. Opened for reading only, it claims nothing either, and nothing in it changes.
13. With the same shop in view for 100 drawings and no write in between, each name is asked once.

## Risks

- **A price changed below the first six rows shows as two prices** until the shop is recorded again. Nothing stored says which is newer. Showing both is true, but the player may wonder.
- **An old price looks like advice.** The age beside it is the guard. At large text sizes the age is the first thing left out; the page always has it.
- **Two of one name.** Where the tables do not show that items differ (19 names that are not equipment), the player's price could be of the other one. The percent accepts the same.
- **The own shop is known by the name alone.** Another character whose name differs only by a capital I and a lowercase l would count as the player, as today.
- **The page and the overlay will both be redrawn** by the redesign items. The box and the label then become their parts; the rule and the words stay.
- **Not tried on the running game.** The pictures of the owner's own shop are on the Windows computer, so this spec rests on the one own visit recorded here and on invented shops.

## For the QA plan

To be posted as a comment by the orchestrator.

- **On the web page:** list an item that is not equipment in your own shop and open the shop, with your character's name in view. Look the item up on the Market Analyzer's page: "Your last price" shows what you asked for one, and when.
- **On the game:** open another player's shop that sells the same item. Beside its row stands "yours" and your price, on light blue.
- **Equipment:** look up a piece you listed. The page shows no price and says why.
- **Off:** turn `show_own_prices` off. The percents stay.
- **Needed:** LeafPeek's own capture, not a browser's share; one own shop and one other shop with the same item.
- **Not tested:** several servers, since LeafPeek does not read the server yet.
