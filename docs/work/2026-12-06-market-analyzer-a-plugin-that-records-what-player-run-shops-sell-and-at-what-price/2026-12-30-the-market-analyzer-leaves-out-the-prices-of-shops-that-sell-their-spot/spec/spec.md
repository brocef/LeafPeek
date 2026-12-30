# Spec: the Market Analyzer leaves out the prices of shops that sell their spot

A **spot price** is what a player asks for the place where their shop stands. They put up one cheap thing for a very high price. Once it is bought, the shop closes and the buyer can open one there.

**The rule:** the price for one of an Etc item, a potion or another thing to use is a spot price if it is 100,000 mesos or more, and 1,000 times or more what an NPC shop pays for it.

## Capability changes

- **Changed:** `plugins/market-analyzer`. Spot prices count for no value, and their rows say "spot?".
- **New term:** `spot-price`. **Changed term:** `market-value`, whose 3 shops are counted after prices were left out.

## Problem

A value needs 3 shops (`ENOUGH_SHOPS`, `rust/market/src/prices.rs:43`). It is the middle of their prices, without those over 10 times above or below the first middle (`middle`, line 237).

- The shops are counted before anything is left out (lines 437-454). So a value can rest on two shops, or one.
- Where spot prices are half of the prices or more, the middle is a spot price, and the real prices are left out.

## Goals

1. A spot price that the rule knows moves no value and no other figure of the item.
2. Every value rests on 3 shops that are left after the leaving out.
3. No scroll, throwing star or piece of equipment is ever called a spot.
4. The row says "spot?" on the overlay and on the page.
5. It holds for what is stored already. Nothing stored changes.

## Non-goals

- Equipment, Setup and Cash items. Nothing in the records tells a dear piece from a spot (below).
- A shop's title, though it may say "spot". It is a player's text, and many spot shops do not say it.
- A setting for the two numbers of the rule.
- The Market Analyzer in TypeScript. This spec says only what it has to take over.

## Design

### 1. What the records show

The owner's records of 30 December 2026 have 83 visits and 610 listings. 163 of these are a single piece at 100,000 or more: 131 of equipment, 21 scrolls and throwing items, 9 Etc, 1 Setup, 1 Cash.

Three spot prices are known or as good as known. The owner named the first two:

| Item | Asked | An NPC pays | Times |
| --- | --- | --- | --- |
| Silver Ore | 500,000 | 80 | 6,250 |
| Opal Ore (two visits of one shop) | 9,999,999 | 160 | 62,500 |
| Amethyst Ore (another shop sold it for 240) | 999,999 | 200 | 5,000 |

What an NPC pays sets them apart from all other Etc items and potions:

| Others, by the same measure | Times |
| --- | --- |
| Most Etc items and all potions but one listing | up to 25 |
| Catalysts, at 25,000 to 120,000 | 25 to 120 |
| Slime Bubble, 200 pieces at 9,999 | 200 |
| White Potion, 100 pieces at 31,000 | 886 |
| Mushmom Spore, sold at 315,000 | 788 |

So 1,000 lies between the highest doubtful price (886) and the lowest spot (5,000).

### 2. The rule in full

A price is a spot price when all of this holds:

- **The item:** every item of that name is of the category Etc or Use, and none is sold as a whole stack (`stacks::whole_stack`).
- **What an NPC pays:** it is known, the same for all items of the name (`items::npc_price`), and 2 mesos or more. **1 meso says nothing:** all 218 scrolls have it, and so do Flaming Feather and other things for quests. This keeps scrolls out.
- **The price for one:** the row's price, divided by its bundle. It is a finite number, 100,000 or more, and 1,000 times or more what an NPC pays. The first number protects things of which an NPC pays 2 to 99 mesos.

**The number of pieces does not matter.** A sold row does not tell how many there were, so a rule for single pieces would change its mind when a row sells. In the records it makes no difference: with and without it the same 4 listings are taken. The dearest stack by this measure is White Potion, at 886 times and 31,000. The markets of section 5 are the same too, since they have prices only.

It needs the row and the item table, and no other shop. So it holds for an item that was seen only as a spot, and says the same everywhere.

### 3. The candidates on the records

| Candidate, from the third line on for a single piece at 100,000 or more | Listings taken | Of the 4 listings of known spots | Taken wrongly or in doubt |
| --- | --- | --- | --- |
| **The rule,** for any number of pieces | 4 | 4 | 0 |
| The same for a single piece | 4 | 4 | 0 |
| The same with 100 times | 8 | 4 | 4: three catalysts, Mushmom Spore |
| The same with 500 times | 5 | 4 | 1: Mushmom Spore |
| The same with 5,000 times | 3 | 3 | 0 |
| The rule for every category | 10 | 4 | 6: Work Gloves, whose price depends on their stats |
| Any Etc item | 9 | 4 | 5 |
| A round or 9-filled price | 44 | 4 | 40: 32 of equipment, 6 of scrolls and the like, 2 Etc |
| The shop's only unsold row | 2 | 1 | 1: a Cash item |
| 100 times the lowest price of another shop, no equipment | 1 | 1 | 0 |
| 20 times the middle of other shops, from 50,000 | 12 | 1 | 11 of equipment |

**Signs that are not taken:** a round price, since real sellers write 399,999 too. The only unsold row, since the Opal Ore stood beside ordinary wares. Other shops' prices, since most items were seen in one shop, and one price that is far too low would make real ones look like spots.

### 4. What it says of other dear pieces

- **Scrolls** up to 2,300,000 and **throwing items** (Kumbi 730,000, Wooden Top 180,000): never a spot.
- **Equipment:** never, as was decided. Work Gloves stand at 2,000 and at 8,300,000, Sai at 239,999 and 10,999,999. Some may be spots. They count as before.
- **Catalysts** (100 to 120 times) and **Mushmom Spore:** not a spot.
- **Flaming Feather** at 299,999: not a spot, since an NPC pays 1 meso. It may be one.
- **A thing for a quest** that an NPC buys cheaply and players truly pay 100,000 for would be taken wrongly. None is in the records. Candidates from the item table are Zombie's Lost Gold Tooth (an NPC pays 58) and Arwen's Glass Shoe (250). There is no list of exceptions. The owner is asked, and it comes only if they name an item.

### 5. Made-up markets

Real prices are near 400. "None" means that no value is told.

| Market | Today | 3 shops counted after | The rule and that |
| --- | --- | --- | --- |
| 1 real, 2 spots | 500,000 | none | none |
| 2 real, 3 spots | 750,000 | none | none |
| only 3 spots | 750,000 | none | none |
| 3 real, 1 spot | 400 | 400 | 400 |
| 3 real, 3 spots | 750,000 | none | 400 |
| 3 real, 5 spots | 500,000 | 500,000 | 400 |
| 1, 400, 450 | 425 | none | none |
| 1, 380, 400, 450 | 400 | 400 | 400 |
| 100, 400, 1,000 | 400 | 400 | 400 |
| 100, 300, 4,000 | 200 | none | none |

20,000 random markets of 5 shops, where each shop is a spot by a chance of one half:

| Way | Wrong value | No value though 3 prices were real |
| --- | --- | --- |
| Today | 49.5% | 0% |
| 3 shops counted after | 31.9% | 0.3% |
| Leave out what is 10 times over the low quarter | 15.6% | 0% |
| Two thirds of the shops must agree | 8.4% | 31.4% |
| The rule, and 3 shops counted after | 0% | 0% |

The last line is 0% because the rule knows every spot in these markets. For an item of which an NPC price says nothing, the second line holds.

### 6. Three shops after the leaving out

**Yes: 3 shops must be left,** after spot prices and after prices over 10 times off. Else there is no value.

- **In the records** no value that is shown today goes. For items without scroll slots, 34 values came out over all visits, and none had a price left out. For equipment with slots only price groups have values, and none was seen in 3 shops yet.
- **The words** "sold in 5 shops" name the shops that are left.
- **A price group without a value** shows its few prices, as today. With 3 or more shops it says for example "3 shops list 59,800-1.3M". `middle` itself stays as it is.

### 7. Where a price comes in

**What was really paid stays.** A shop's earlier sale at an ordinary price still counts in the sold value, whether the shop then lists the item for its spot or sells it so. Only what a shop asks is of its newest visit.

| Place | Does a spot count? | What the player sees |
| --- | --- | --- |
| Listed and sold value, noticed sales | No | The value of the others, or none |
| Which visit of a shop is the newest | Yes | A shop that now has the item only as a spot has no listed price. Its older one does not come back |
| Price groups of equipment | Never a spot | Only section 6 changes |
| Chart, its highest and lowest line, its edges | No | No point |
| 7 days in the list, lowest and highest now, averages | No | The figure of the others, or "–" |
| "Seen listed", "Seen sold" | No | They tell how well the item sells |
| Deals, and their count on the panel | No | "spot?" and no colour |
| Last own price | No | The one before it. If there is none: "only for your spot" on the page, nothing on the overlay |
| Beside the window "To sell" | No | The values and the last own price without spots |
| The search and the list of items | The item stays | "–" where nothing else is known |
| Who lists an item now, and what was recorded last | The row stays | "spot?" in its line |
| Cost to make a scrolled piece, `leafpeek price` | Never a spot | Only section 6 changes, for the scrolls' listed values |
| The web app | The same code | The same. It gives no market prices to others today |

An item's details say in one line how many prices were left out: "2 prices are left out: shops that sell their spot." Else a sold one would vanish without a word.

### 8. The words

**"spot?"**, with the question mark, since it is a guess.

- **On the overlay** it stands where the percent stands, black on white, also in place of "-". It is as wide as a percent and gives way as a percent does. The rest of the line stays: `500,000, market sold 400`.
- **A sold row** has it too, or `500,000, market sold 400` would puzzle.
- **On the page** it is a chip without a colour. A sold row keeps its chip "SOLD", with "spot?" below. Pointing at it says: "One cheap thing for a very high price: this shop probably sells its spot."
- **In the player's own shop** it stands too, and shows that the price will not count.
- The switch "Deals" hides it on the overlay, with the percent.

### 9. The answer books, and the version in TypeScript

- **Python's books** stay as they are. Each difference that is wanted is named in `rust/dev/src/otherwise.jsonl`: the lines of the book, the place in the answer, what Python has there and what Rust gives now. Only exactly these are let through, and each must be there. All else in the same evenings and runs is compared as before. It names 319 differences in 5 evenings of `market` and 441 in 9 runs of `market-store`, 14 cases in all, each with its reason.
- **`market-played`** is not Python's. It is written anew by `cargo dev write-played market`, after a look at each difference.
- **How many differ** is known only once the code is there. A search found Topaz and Opal at such prices in 6 lines of `market`, 4 of `market-store` and 9 of `market-played`. The lines that only counting after the leaving out changes were not counted.
- **The version in TypeScript** is compared with `market-played`. So the situations of this spec are played there: that carries the rule over. The kit has what the rule needs: `npcPrice` and `allNamed` (`web/plugin-kit/src/items.ts`). The situations use names that the item table has, or the rule would never say yes there.

### 10. The cost

The rule looks up a name in the item table, a search by halves among some 5,000 names, and compares a few numbers. An item's name is looked up once for all its records. It asks the database nothing new. The values are kept for up to a minute already (`analyzer.rs`, `values`). A row on screen is judged once for each picture, 6 rows at most. Measured as criterion 12 says, before and after in turns: 0.71 to 0.74 ms for a call before, 0.71 to 0.72 ms after.

## Acceptance criteria

1. Silver Ore, one piece at 500,000, is a spot. So it is with 100 in stock, sold, and in a bundle of 2 for 1,000,000. At 99,999 it is not, nor in a bundle of 10 for 500,000.
2. At the limit: Amethyst Ore (an NPC pays 200) is a spot at 200,000 and not at 199,999.
3. No scroll, throwing item, piece of equipment, Setup or Cash item of the table is a spot at 2,000,000,000. A test goes through the whole table. Flaming Feather and an unknown name are none either.
4. Each market of section 5 gives the value in its last column, from rows for sale and from sold rows.
5. A noticed sale of one Silver Ore at 500,000 changes no value and no count.
6. A shop that had Silver Ore at 400 and now has it only at 500,000 gives no listed price. If it sold one at 400 before, that sale still counts in the sold value: when the shop lists its spot later, and when it has sold it.
7. A row that is a spot says "spot?" on the overlay in place of the percent and of "-", in another's shop, in the own one, and sold. It is counted as no deal. With "Deals" off it is gone.
8. The page says it in the open shop, on the Overview, in who lists the item, and in what was recorded last.
9. Of an item seen only as a spot the list shows "–" for all prices. Its chart is empty, and the line on left-out prices stands there.
10. The last own price passes over a visit that had the item only as a spot, on the page, beside a row and beside "To sell".
11. No row of the database changes, and no line of Python's books. All comparisons pass, and each case that differs is named with its reason.
12. The cost, on a fixed made-up set in memory: 1,000 visits of 200 sellers with one Silver Ore each, every tenth a spot, every third sold. `prices::values` is called 200 times in a row, which takes nothing from the analyzer's kept values, and the middle of 5 such runs counts. After the change it is less than 5% higher than before, on the same computer.
13. The owner's records as they were on 30 December 2026 (610 listings) have exactly 4 spots. Only counts are told.
14. With the rule taken out, the comparison with `market-played` fails.

## Risks

- **A truly dear thing is called a spot** (section 4). Its value then stays unknown, and its rows say "spot?". The question mark and the line on left-out prices show it.
- **A spot that the rule does not know** still counts: equipment, a thing of which an NPC pays 1 meso, a price below 100,000, or a dearer thing such as Black Crystal Ore at 499,999 (an NPC pays 500). With 3 such shops a value can still be wrong. **The request's "never a wrong one" is narrowed so:** no value is wrong through a spot that the rule knows, and every value rests on 3 shops near each other. More cannot be promised, since nothing in the records tells these spots from dear wares.
- **Few examples:** the numbers rest on three spots in one player's records of three weeks. If prices rise, 100,000 may become usual for cheap things; the 1,000 times then still holds them apart.
- **An NPC price changes** with an update of the item table. A test names the few items on which the criteria rest.
