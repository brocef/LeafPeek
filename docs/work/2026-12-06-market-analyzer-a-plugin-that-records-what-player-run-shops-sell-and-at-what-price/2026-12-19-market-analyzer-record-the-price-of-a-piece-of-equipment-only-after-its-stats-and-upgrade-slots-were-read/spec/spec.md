# Spec: record the price of a piece of equipment only after its stats and upgrade slots were read under the mouse

**Accepted on 2026-12-19, except choices A, B and C**, which wait for the owner. D to H are decided as advised. The first part, the reader (section 5), is built first; nothing of the rule is built before the owner's answer.

Words used here:

- **Check:** LeafPeek read the stats and the remaining upgrade slots of a listing while the mouse was on it, and tied them to that listing for certain.
- **Clean:** no scroll was ever used on the piece. **Not clean:** at least one upgrade slot is used, whether the scroll worked or not.
- **Standard stats:** what the game's tables give for the item. A clean piece can differ from them a little.

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`. A price of equipment is recorded only after a check, in every player's shop and in the player's own. The usual price of equipment comes from clean pieces only. The game
  and the page say which listings were not checked.
- Changed: `leafpeek.capabilities/reading/item-descriptions`. The stats and remaining slots are given also when the item's name, its Type or its Attack Speed cannot be read.
- Changed: `leafpeek.capabilities/tools/price`. Its clean price comes from checked clean pieces where there are enough.
- New term: `leafpeek.taxonomy/equipment-check`, the check as described above.

## Problem

A shop row shows only an item's name. A clean and a scrolled piece look the same there, and the Market Analyzer records the price of both (`visits.py:52`, `store.py:18`).

**In the owner's records on this Mac** (a copy, read on 2026-12-19: 63 visits from 8 to 14 December):

| | Count |
|---|---|
| Rows of equipment that has stats, for sale | 202, of 112 names |
| Of the 41 of these names with several rows, those whose highest price is over twice the lowest | 20; in one, 233 times the lowest |
| Names for sale in 3 shops or more, which a usual price needs | 10 of the 112 |
| Rows for sale in one visit | 3 in the middle case, 16 at most |

- The game shows no percent beside equipment today, and no last own price (`main.py:324`, `main.py:338`).
- The page does show a usual price for it, from mixed pieces (`prices.py:54`). The verdict on a scrolled piece uses the lowest quarter of the mixed prices as the clean price (`prices.py:71`).
- The plugin already ties a description to the row under the mouse, for that verdict (`main.py:255`, `verdict.py:361`). It stores nothing of it, and does it only in other players' shops and only with `show_deals` on.

## Goals

- No price of a piece that can have stats is recorded without a check. This holds in the player's own shop too.
- A check is never tied to the wrong listing. Where that is not certain, there is no check.
- What was read is kept with the price, as read, so that the meaning of "clean" can be changed later without a new hover.
- The player sees which listings need a hover, and when one did not work.
- Nothing recorded so far is changed or deleted.

## Non-goals

- A usual price for pieces that are not clean. Hardly two of them are alike; the cost to make one stays the answer for them.
- Reading descriptions from a browser's pictures. It needs an item of its own.
- Learning more Windows letters, which is `2026-12-19-windows-learn-the-missing-words-after-type-…`. This rule does not need them.
- The item under the mouse in the inventory, and NPC shops.

## Design

### The choices

| | Choice | Advice | Not advised |
|---|---|---|---|
| **A, owner** | Cosmetic pieces, which have no stats or slots | record them without a hover, as today | never record them; 43 of the 172 equipment names in the records would lose their prices |
| **B, owner** | Clean pieces a little above or below the standard stats | they count for the usual price, and the page shows the difference | only exactly standard ones; 13 of 26 clean pieces seen would not count |
| **C, owner** | The same listing in a later visit | hover again, also in the own shop | keep the check for some days; fewer hovers, but a swapped piece would be recorded wrongly |
| D | A listing not hovered | keep that it was there, without its price, as the owner's words say | keep the price hidden; nothing would be lost if the rule changes, but it is a recorded price |
| E | Shops needed for a usual price of clean pieces | 3, as for every item | 2; 29 names instead of 10 had that many, but one joke price then decides half of it |
| F | The stats without the name or a word | a value of its own beside `descriptions` | loosen `descriptions`; its other users rely on it being whole |
| G | Turning the words on the game off | a setting of its own, `show_checks`, on at the start | `show_deals`, which does nothing in the own shop |
| H | Release | the reader first, then the rule and the words together | everything at once; on Windows most hovers would then fail |

A and B follow the sense of the owner's words, but the owner has not said them. C is the strict reading of "require a hover".

### 1. What is recorded

| A listing | In the records |
|---|---|
| not hovered | its name, whether it is sold, and that it was not checked. No price |
| hovered, and checked | its price as today; and the stats, the remaining slots, the (+N) where it was read, and the time |
| hovered, but not checked | as not hovered, with a mark that it was tried |
| not equipment, or cosmetic | as today |
| recorded before this rule | unchanged. It counts as not checked, because it has no check |

- **New tables.** `checks` holds what was read; `unchecked` holds the listings without a price. `sales` gets one column for what was read of the piece sold. `listings` does not change.
- **Why not a listing with an empty price:** the table does not allow one (`store.py:18`), and every sum over prices would have to leave it out. In a table of its own it cannot slip into a price.
- **During a visit** the plugin holds the asked price in memory, so that a hover later in the same visit can record it. It is dropped when the visit ends.
- **An older LeafPeek** opens the database and does not see the new tables. An older database gets them when it is opened. Opened for reading only, it is not changed and has no checks.
- **The class is not stored.** Clean or not is worked out from what was read, each time.

### 2. Which listing a hover belongs to

A check needs all of these. If one is missing, there is no check.

1. **Two different pictures** show the same description at the same place over the same row. A description follows the mouse one picture late, so one picture can pair it with the wrong row. A picture drawn again, or sent again
   by a browser, is not a second one (`State.looked_at`, from the branch `player-shop-browser`).
2. **The row was read in those pictures,** not remembered from an earlier one.
3. **No description in the picture is near its right or bottom edge,** the worn item's included. The game moves a box away from the edge, and then it no longer shows where the mouse is.
4. **`verdict.pair` gives one row.** It tries both points the mouse can be on, with and without the line naming the item's owner, and refuses when they disagree.
5. **The numbers fit the item in the tables:** each stat without its change is the standard one, no standard stat is missing unless it can have fallen to 0, and no more slots remain than the item has.
   All 31 different descriptions in the owner's recording of 4 December fit this.

**How often the pairing works.** Every height of the mouse in a row (36) was tried through `verdict.pair`. No height gave another price:

| The row above or below | Heights that work, without the owner's line | With it |
|---|---|---|
| another item, or none | 36 | 36 |
| above: the same name at another price, sold, or not read | 8, the lowest ones | 32 |
| below: the same name at another price, sold, or not read | 32 | 8, the highest ones |

So moving the mouse within the row helps, and the panel says so. Of 175 times that a name was for sale in a visit, 13 had several prices.

**Moved boxes are the real danger.** With the box moved up by 1 to 80 rows, and the same name at another price one or two rows above, 2,682 of 5,760 tries gave the wrong price. Each description already says whether it is near the
edge (`Description.at_edge`), but the verdict asks only the first one (`main.py:272`). Rule 3 asks both. Whether the game moves both boxes together is not known yet; the task `tasks/worn-item-taller-description.yaml` asks for it.

**A list that scrolls** between two pictures puts another row under the description, so the two pictures disagree and the wait begins again. Once made, a check belongs to the name and the price, not to a place, so it
stays right when the list scrolls.

**Two listings with the same name and price** (7 of the 175). Which of them was hovered does not matter for the price: a piece with these stats is offered at this price. So:

- The price is recorded once for each different piece read, up to the number of such listings.
- The rest stay not checked, and the game says `1 of 2 checked` beside both.
- Two that read exactly alike count as two only if both were hovered at different places while the list did not move.

**When the name does not read** (15 of 48 on Windows), rule 5 decides in its place: the row's item must fit the numbers. Two different names share their standard stats in 0.07% of all pairs; 616 of 1,221 names share them with none, and
at most 10 names are alike. If the rows at both points fit and their prices differ, there is no check.

### 3. How long a check holds

A recorded price stays true for good: at that time, this piece was offered at that price. The question is only when a new hover is needed.

| What happens | The check |
|---|---|
| The list is scrolled, or the mouse leaves | holds |
| The window is closed and opened again within a minute, as one visit today (`visits.py:22`) | holds |
| The price changes | gone; the new price needs a hover |
| A later visit, the own shop's included | gone; the older price stays, with its date |
| The own shop stays open and another row changes, which begins a new part of the visit (`visits.py:253`) | goes over to the new part |
| In the own shop the listing is missing from the top of the list in one part | gone, also when it comes back |
| A second hover reads something else on a single listing | the newer reading replaces the older |

A seller can swap a clean piece for a scrolled one at the same price. In a later visit that is caught, because a hover is needed again. Within one visit it is not, but the price recorded was true when it was read.

The cost for the player: a hover of two pictures, about half a second at four pictures a second, for 3 listings in the middle visit and 16 in the largest.

### 4. Clean, and which prices count

**A piece is clean when all its slots remain.** The table has the number for every item but 7. The (+N) is not needed: a piece with a scroll that worked has fewer slots left.

**Average stats.** A clean piece differs from the standard by at most a tenth of the stat, and by at most 5. That rule is assumed, as in the scrolled-item spec (`verdict.py:85`). In the owner's recording of 4 December 31 different
descriptions had stats and fit the tables: 26 clean, 5 not. Every clean one was within the rule:

| The 26 clean pieces | |
|---|---|
| exactly standard | 13 |
| above it in some stats, below in none | 10 |
| below it in some, above in none | 2 |
| both | 1 |

| The piece | Usual price | Last own price | On the page |
|---|---|---|---|
| clean, within the rule | counts | counts as "clean" | "clean", with the differences, such as "INT +1" |
| all slots left, but further from the standard than the rule allows (none seen) | does not count | shown apart | "all slots left, unusual stats" |
| not clean | does not count | shown apart, with its slots and stats | its stats and slots |
| one of the 3 items whose number of slots the table lacks | does not count | shown apart | its stats and slots |
| not checked | does not count | none | "not checked" |

- **The usual price** is worked out as today, from clean pieces only: each shop's newest checked ones, 3 shops, or 10 sales of checked clean pieces.
- **The clean price in the verdict and in `leafpeek price`** is that usual price. While there is none, the old figure from unchecked prices is used as long as they are within the look-back, and is called "not checked".
- **Expect few percents.** Only 10 of 112 names were in 3 shops within the 7 days. For most checked pieces the game can say "clean" and no more.
- **Last own price:** beside a checked clean listing stands the player's own last clean price. If the player listed the item again later and did not check it, the page says so beside the older price.
- **Blue Moon,** a top and an earring, keeps having no figure, as today.

### 5. A description that reads only in part

**The numbers and slots are enough.** Every stat's name and number, and the remaining slots, must read. The Type follows from the item's ID, and the Attack Speed does not matter here.

- **Today one unread word drops everything** (`descriptions.py:259`), and an unread name drops the whole description (`descriptions.py:520`).
- **Tried on 12 recorded descriptions** with every Type and speed word made unreadable: today none gives stats. With only the words left out, all 12 give the same numbers and slots as in full.
- **On Windows** numbers and slots read in 48 of 48 descriptions (the request's count). In full, 19 of 51 read today (`docs/compatibility.md:141`), none of them with a (+N).

`descriptions.py` gives a second value for each box: its stats, remaining slots, place, whether it is near the edge, and the name and (+N) where they read. `descriptions` stays as it is, because others rely on it being
whole: the Debugger joins the name into its text, and the collecting of letters takes "unreadable" as its sign to keep a sample (`samples.py:147`, `descriptions.py:407`).

The requirements and the jobs must still read. They show that nothing covers the box.

**Built as `equipment_numbers`.** Each description keeps its place in the value, the item under the mouse first, also when its numbers do not read. So a worn item's numbers are never taken for those of the item under the mouse.
**Not read on Windows: a bow's numbers.** Its "Knockback Chance: 20%" counts as a stat, and the "%" is not learned there.

### 6. Pieces without stats and slots

The tables tell them apart, not a missing line. `equipment.json` holds every piece that has stats, and the rest come only from the Cash Shop:

| Equipment names in the tables | Number | Needs a hover |
|---|---|---|
| all their IDs in `equipment.json` | 1,223 | yes |
| one ID there, and one in the Cash Shop (Red Headband, Blue Headband, Moon Bunny Hat, Black Cat Gloves, Lollipop) | 5 | yes |
| none there; every one is sold in the Cash Shop | 2,729 | no, if the owner agrees (A) |

- The rule is one question: does `equipment.of(name)` give anything. It also covers Hero's Gladius, which is equipment or an Etc item and has no stored category. Leaf and three others like it are cosmetic, and stay as today.
- In the owner's records 129 names need a hover and 43 are cosmetic. That is close to the 16 of 64 descriptions on Windows that show only a Type; that those 16 are all Cash Shop pieces was not compared.
- **If the tables are wrong:** a hover that reads stats on a piece called cosmetic makes that listing need a check from then on, and the log says so once.
- With A, cosmetic pieces also get a percent and a last own price on the game, like any other item. They have neither today.

### 7. What the player sees

On the game, in the chat box beside the row, where the percent stands for other items:

```
 | [o] Blue Avenger             |#|  hover to check
 | [o] Steel Shield             |#|  -12%  yours 1,050, 3d ago
 | [o] Work Gloves              |#|  not clean
 | [o] Blue Arten               |#|  could not read
 | [o] Opal                     |#|  -10%
```

| When | Words | Colours from the look | Contrast |
|---|---|---|---|
| not checked | `hover to check` | `canopy` on the tone `unknown` | 6.1 to 1 |
| some of several alike | `1 of 2 checked` | the same | 6.1 to 1 |
| hovered, not read | `could not read` | `canopy` on the tone `warning` | 9.8 to 1 |
| checked clean, no usual price yet | `clean` | `canopy` on `lichen`, the neutral chip | 7.6 to 1 |
| checked clean | the percent, then the last own price | as for other items | |
| checked, not clean | `not clean`; the verdict stays below the description | `canopy` on `lichen` | 7.6 to 1 |

- The longest is 14 letters. At the largest text size 18 fit.
- **In the player's own shop** the same words stand beside the rows, but no percent. Today nothing is drawn there (`main.py:219`).
- **Sold rows** get nothing. While a description shows, no such word is drawn where it would lie on it.
- `could not read` stays until a later hover works or the visit ends. A new hover tries again by itself.
- **The panel** says how many pieces of equipment on screen are checked, such as "Equipment: 2 of 5 checked". When a description shows but its row is not certain, it says why: "Move the mouse up or down within the row", or
  "The description is at the picture's edge: move the shop window up".

On the page:

- **Newest listings** show "not checked" in place of the price.
- **An item's view** lists checked pieces with their slots and differences, and says how many listings were seen but not checked.
- **Prices from before** stand apart, as "Before checks: clean and scrolled mixed", and do not make the usual price.
- **"Your last price"** gives the clean price and others apart. Where no own listing was checked: "Hold the mouse on it in your shop, so that LeafPeek can read its stats."

### 8. From a browser's pictures

**No equipment price is recorded from a browser until descriptions can be read there.** The same 12 descriptions, sent as Chrome on a Mac sends them (simulated), were not even found: 12 of 12 read as "not open", because the reader
asks for exact colours.

- Equipment is kept as not checked, without a price. Cosmetic pieces and all other items are recorded as usual. The database used with the browser is empty today, so no price is lost.
- The panel and the page must not ask for a hover that cannot work. They say "Equipment prices need LeafPeek's own capture for now".
- **What is missing:** a plugin cannot tell where the pictures come from. The sign is **part of this item's second part** (decided 2026-12-19). The item
  `2026-12-19-market-analyzer-its-page-says-when-it-cannot-see-player-shops-…`, which asked for it too, is discarded as no longer needed once `player-shop-browser` is merged.
- **Something better later:** an item for reading descriptions from a browser, with the method the branch `player-shop-browser` uses for rows. It is worth filing, since most players of a public server would come that way.

### 9. Sales

- **A checked listing that sells** is a sale at its price, with what was read of the piece. Only clean ones count for the usual price.
- **A listing never checked that sells** gives no sale and no price. The page counts it among the listings seen and not checked, as sold.
- It is too late to check it then: a sold listing is never paired, though the game still shows its description.

Tried with the plugin's own `compare`, giving it only the checked listings of the earlier visit:

| The earlier visit | Now | Sales |
|---|---|---|
| one, checked | sold | 1 |
| one, not checked | sold | none |
| two alike, one checked | one sold, not known which | none |
| two alike, one checked | both sold | 1 |
| two alike, both checked | one sold | 1 |
| one checked at 100, one not checked at 900 | the one at 900 sold | none |

Prices recorded before this rule are not compared either, so no sale of a mixed piece appears after the change.

### 10. The order

1. **The reader** (section 5). It changes no price and nothing the player sees. It is measured on the Windows captures: at least 45 of the 48 descriptions must give numbers that fit the item, and none may give a wrong number.
2. **The rule, the words and the page together.** Old prices stay visible, apart from the usual price.

**Waiting does not protect the old prices.** They leave the 7 days by themselves: on 14 December 10 names that need a hover had a usual price, on 19 December 9, and from 21 December none, unless new shops are recorded on this Mac. The
Windows computer's own records were not seen.

### Where this meets the branch `player-shop-browser`

This is planned on top of it and starts after it is merged.

- It changes `Analyzer.step` and, in `_verdict`, which picture is a new one. The pairing, with that rule, moves out of `_verdict` into a step of its own, which runs in every shop and with every setting. The verdict then uses its
  result, with rule 3 added.
- Its `Visits.still` keeps a visit open while a picture is sent again. Checks live in the visit, so they follow it.

## Acceptance criteria

Each is tested with invented shops and pictures run through `Analyzer`, `Visits` and `Store`.

1. A piece that needs a hover and got none: after the visit no price of it is in any table, in another player's shop and in the own shop. Its name is in `unchecked`.
2. After two different pictures that pair it, its price, stats and remaining slots are stored. After one picture, drawn or sent any number of times, they are not.
3. For all 36 heights of the mouse, with and without the owner's line, and each neighbour in section 2's table: the price stored is the hovered row's, or none.
4. No check when any description in the picture is near the edge, the worn item's included, nor when the row was remembered and not read.
5. No check when one number does not fit the tables, when more slots remain than the item has, or when a standard stat that cannot fall to 0 is missing.
6. Without the description's name a check is made when only one of the two rows fits, and none when both fit at different prices.
7. Two alike listings: one hover stores one price and leaves one not checked, and both rows say `1 of 2 checked`.
8. Each line of section 3's table, by whether the next picture asks for a hover.
9. The usual price comes from clean pieces only: with 3 shops of clean ones and any number of others or unchecked ones, it is the middle of the 3. With 2 shops there is none.
10. The last own price of equipment is the newest checked clean one. A later own listing without a check changes neither it nor its date, and the page's data says that there is one.
11. Every name in `equipment.json` needs a hover. No other name does, unless a hover read stats on it.
12. The words and colours of section 7's table; nothing beside sold rows; no percent in the own shop; nothing with `show_checks` off, while the rule itself still holds.
13. The reader gives the same numbers for the 12 recorded descriptions with every Type and speed word unread, and for a made one without a name. `descriptions` and the samples kept for learning letters are the same as before.
14. The sales of section 9's table.
15. A database made before this: every row of its tables is the same afterwards, no price in it makes a usual price of equipment, and the page shows those prices apart. Opened for reading only, its file does not change.
16. While the game comes from a browser, nothing asks for a hover, and no equipment price is stored.

## Risks

- **A moved box** can still show no edge, if the game moves boxes in a way not seen yet. Only a listing of the same name at another price near it would then be recorded wrongly. The captures of the open task settle it.
- **Prices not hovered are gone for good.** If the owner changes the rule later, they cannot be brought back. That is choice D.
- **Few checks.** If hovering is too much work, equipment will have almost no prices.
- **Pieces that read badly are missing more often.** On Windows those with a (+N) read worst. The usual price uses clean pieces only, so it is not bent by this.
- **The assumed rule for clean stats** decides only between "clean" and "unusual stats". What was read is kept, so it can be corrected later.
- **Assumed, not seen:** that the own shop shows descriptions in the same way; that the game hides a stat that fell to 0; and that nothing gives a piece more slots than the table says.

## For the QA plan

To be posted as a comment by the orchestrator.

- **Another player's shop:** beside equipment stands "hover to check". Hold the mouse on one: the words change to a percent, "clean" or "not clean". On the page its price, stats and slots are listed. A piece not hovered has no price.
- **Your own shop:** the same words, without percents. After a hover the page shows the piece's price as your last price.
- **Two pieces of the same name at different prices:** hover one. Only that price is recorded, or none.
- **A cosmetic piece:** its price is recorded without a hover.
- **Near the bottom of the screen:** the panel says why a hover does not count.
- **Needed:** LeafPeek's own capture, on the Mac and on Windows; a shop with equipment; your own shop with at least one piece.
- **Not tested:** descriptions from a browser.
