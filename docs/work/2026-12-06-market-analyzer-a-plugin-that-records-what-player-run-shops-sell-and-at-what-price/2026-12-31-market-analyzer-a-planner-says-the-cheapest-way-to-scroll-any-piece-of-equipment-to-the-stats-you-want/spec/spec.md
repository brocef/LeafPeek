# Spec: a planner for scrolling, on the Market Analyzer's page

Paths without a folder are in `rust/market/src/`. Line numbers are of commit `f7e8cdb90`. "The kit" is LeafPeek's plugin kit, `web/plugin-kit/`.

## Capability changes

- **New:** `plugins/market-analyzer/scrolling-plan`. A player names a piece of equipment and the stats they want, and sees the cheapest way there on average, its cost, and which pieces for sale are a better start.
- **Changed:** `plugins/market-analyzer`. Its text names the planner and links to it.
- **Taxonomy, new:** `scrolling-plan`, the rule that says for every situation which scroll to use next, or to start again with a clean piece, so that the wanted stats cost the least on average.
- `cost-to-make` keeps its meaning: the figure for a piece that exists. The planner's figure is called "average cost" and never "cost to make", since typed prices can be in it.

## Problem

### What the plugin has today

- **It works the whole plan out and shows little of it.** `cost` finds the best choice for every situation (`Policy`, `scrolling.rs:119`) and the chance that one clean piece gets there (`Way`, `scrolling.rs:110`). It gives back the average cost and the first scroll alone (`Cost`, `scrolling.rs:43`).
- **It answers only for a piece that is there.** The overlay needs a piece under the mouse. The command `leafpeek price` takes any stats, but it is a developers' command (`docs/capabilities/tools/price/`).
- **A missing price ends it.** Without the price of one Lesser, Intermediate or Greater scroll there is no figure at all. Only a Chaos scroll may be missing (`verdict.rs`, `Asked::look_up`).
- **The page shows stats that were seen.** An item's details can be set only to numbers that some recorded piece had.

### What a player cannot find out

Which scroll comes after a failure. When to give up. What bad luck costs. Whether 79 is worth it over 78. Whether the half-scrolled piece in a shop is a better start than a clean one.

### The calculation works for all equipment

Tried on 31 December 2026 over the whole table `leafpeek/tables/equipment.json`, with made-up prices. `resources/figures.mjs` in this item's folder does it again: `node figures.mjs`, about half a minute.

It holds two calculations that share no code. The second one is for one wanted stat.

| | Result |
|---|---|
| The dagger of the criteria, ten goals from 75 to 87 | both give the same average, chance, and scroll and cost in every situation; the numbers of scrolls used and the plays for "9 of 10" are the second one's own |
| One stat at +3, +10 and +20, for every piece and stat: 12,417 plans | the same average in both (plans above 10^13 mesos were not compared); median 0.05 ms, longest 1.4 ms |
| An overall with 10 slots, at +8 each | two stats 8 ms, three 100 ms, four 650 ms |

**What the second one does not check:** plans for two stats (Red Kendo Robe in criterion 2), and the made-up scrolls of section 9. A reviewer's own script gave the same figures for the robe.

The script is written to be read and not to be fast. An earlier version with plain arrays took 17 ms for the four stats; it was not kept. The averages of criterion 1, of the gloves and of a Blue Avenger were compared with the plugin's own `cost` too and were the same; that test was not kept either.

## Goals

**Step 1: the plan.** It can be used alone.

1. For every piece of equipment with slots and fitting scrolls, the cheapest way on average to stats that the player names.
2. The way itself, for every situation, and not only its first step. Also for a piece that the player has already.
3. The average cost, what 9 of 10 pay at most, and what is used up.
4. A useful answer when prices are missing: the player can type them.

**Step 2: the plan and the market.** It builds on step 1.

5. The cost of a point more or less.
6. For each checked piece for sale, what the goal costs in all from there.

## Non-goals

- **Anything on the overlay.** What stands there stays. A line about the player's goal beside a hovered piece is a good next item, once the planner has been used (Open for the owner, 3).
- **A command.** `leafpeek price` stays as it is.
- **Prices from anywhere else.** They come from the shops that the player opened and from what they type. Nothing is fetched, from no market site and no other (`docs/design.md`, section 2).
- **Typed prices as market values.** They count in the planner and nowhere else.
- **Scrolls that the player owns.** A price holds for as many as the plan uses. "I have three of these" needs another calculation and is a later item.
- **What a given-up piece still sells for.** It counts as nothing, as in the cost to make.
- **Changing which stats are primary** (Risks, "Gloves").
- **New elements for drawing.** Every element of the kit that this needs exists.

## Design

### 1. It is built in TypeScript, after the move

The planner is written for the Market Analyzer that uses the kit. The spec of that work says that a plugin "gets no new features" while it is moved (its section 14). Written in Rust now, it would be written twice, and the answer books would have to be recorded again.

So the item is blocked by `2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit`. If the fallback there is chosen (the Rust version as WebAssembly for a time), this item waits for the TypeScript version all the same.

### 2. Where it stands

**A section of its own, "Scrolling plan",** on the Market Analyzer's page, after "Items recorded". It cannot stand inside an item's details: parts go three levels deep at most, and the details use them up. And an item that was never seen in a shop has no details.

**Two ways in:**

- An input, "Item to scroll", takes a name.
- A button "Plan scrolling" in the details of an item that takes scrolls. The section then has that item, and a line beside the button says that the plan stands below.

**Names.** The whole name wins. Else every piece of equipment whose name has the words counts: one is taken, several stand as buttons, at most 8, and "and N more" after them.

**Several pieces of one name** count as one where the kit's `equipment.sameBuild` says that they have the same stats, slots and kind. So the version for men and the one for women of Red Cloth Vest are one item here. In today's table that holds for 11 of the 12 names that several pieces have. The twelfth is Blue Moon, a top and an earring: there a button for each names its type.

**With no item chosen** the section is the input and one line. An item without slots or scrolls gets a line that says so.

### 3. The goal

**The goal is stats as the game's description writes them,** so "Weapon Attack 79" and not "+11". Beside it stands what a clean, average piece has.

- **Only stats that a scroll for this kind can add** can be wanted. The kit's `equipment.scrollsFor` says which. The choice does not come from the price groups' list of primary stats, which lacks some of them (Risks).
- **An input takes them all at once:** `Weapon Attack 79`, `STR 11, INT 5`, or `STR +7` for that much above the standard. `79` alone is enough where only one stat can be scrolled. The short forms of `leafpeek price` count too (`WATT`, `MATT`).
- **A line for each stat** has its wanted number with buttons `−1` and `+1`.
- **Words that are not understood** change nothing, and a line says what can be written.
- **More than the goal is fine.** A piece counts as finished with at least the wanted number of each stat.

**When an item is chosen** the goal starts where one Intermediate scroll of its first stat would bring it, so that there is a plan to look at.

**A goal that cannot be reached** from a clean, average piece, even if every scroll works, gets a line with the most that can be reached.

### 4. Prices

| | Where it comes from |
|---|---|
| A clean piece | the price that the overlay's cost to make takes (`prices.rs:594`, `low`), with no shop left out |
| A scroll | its listed value, as there |
| Either | what the player typed or took, which goes before both |

So a better price of clean pieces (the item of 23 December) reaches the planner by itself.

**A table "Prices used"** has a line for the clean piece and one for each scroll that can add a wanted stat: the price, where it is from, what the scroll does ("60%, +2"; "10%, +5, half of the failures destroy the piece"), and a button "Set".

**Where a price is from** is one of these:

- "5 shops", for a scroll's listed value.
- "all listings, stats not read", for the clean piece. That price is a low figure of clean and scrolled pieces mixed. Where the pieces known to be clean and average have a listed value of their own, it stands beside it, with a button "Take". An item's details on the same page show that second price, so without this the page would have two clean prices and no word on why.
- "seen in 2 shops, lowest 95,000", where too few shops had it for a value, with a button "Take". It does not count until the player takes it.
- "typed 3 d ago" or "taken 3 d ago".
- "not seen".

**"Take"** does the same as typing that price.

**"Set" names the item in the one input for prices** below the table. It takes `120000`, `120,000`, `120k` or `1.2m`. An empty text takes the typed price away again. A price is at least 1. 0 is refused with a line that says why: it would mean that there is no end of free scrolls.

**A missing price never stops the plan if it can go on:**

- **A scroll without a price is left out,** of whatever tier. "Type the price of …" then stands above the figures and names each.
- **The average cost then says "at most".** With all other prices as they stand here, one more choice could only lower the average. It says nothing of what prices are today: a clean price that is too low still makes the figure too low. The line says "at most, with these prices".
- **"9 of 10" does not say "at most",** since another plan can have a lower average and a worse unlucky case. It is marked as "without these scrolls".
- **No percent is shown, and "For sale now" is in the order of its prices,** as long as a scroll is left out. Both compare figures of which each could still fall by another amount.
- **Without the price of a clean piece** there is no figure. One line asks for it.
- **If the goal can be reached only with a scroll that has no price,** one line names it.

This differs from the overlay's verdict on purpose. There a missing price ends it, since the player cannot type one there.

**A name that different items share** gets no recorded price, since a shop's row shows only the name. "Different" is meant as under Names: not of the same build, or one of them no equipment. The overlay's verdict is stricter (`verdict.rs:181`, `items::several`): it also refuses the 11 names whose versions for men and women are alike. That stays.

#### Where typed things are kept

**In one small file of the plugin,** through the kit's `leafpeek.files`, and not in the database of the records. A database that is full takes no new records, and the small files are still saved then (section 6 of the kit's spec).

It holds the typed and taken prices with their time, the item, the goal, and the player's own piece. A price never ends by itself; its age stands beside it.

**Prices are kept by item and world:**

| The page's world | A typed price goes to | Which counts |
|---|---|---|
| known | that world | that world's; else one typed with no world |
| assumed, the last one known | that world; the line says "(assumed)" | the same |
| not known, as for a new player | "no world" | the one typed with no world |

So a new player, who has no recorded prices, can plan at once, and loses nothing when the world becomes known. A price that was typed with no world says so.

### 5. The plan

**The calculation is the one that exists:** a clean, average piece at its price, all its slots, every order of all scrolls, and starting again whenever that is cheaper. It moves to TypeScript with the plugin. This item makes it give back the whole rule, the chance, and what is used. Its average cost is called C below.

**The rules on scrolls** come from the bundled table (`leafpeek/tables/equipment.json`, from OSMS Data Explorer): what a scroll adds, its chance, and the chance that a failure destroys the piece. For daggers a Lesser scroll adds 1 and always works. Nothing of it is written into the planner.

**One rule is not in the table: a failed scroll uses up its slot.** The present calculation has it too. It is settled before the plan stage (Risks).

**What the section shows, in this order:**

| | | Step |
|---|---|---|
| 1 | **The figures:** average cost; "9 of 10 pay at most"; clean pieces used on average; the chance of one clean piece | 1 |
| 2 | **"Where you are":** the player's piece and the next step | 1 |
| 3 | **"Prices used"** | 1 |
| 4 | **"What next",** folded: the whole rule | 1 |
| 5 | **"Used on average",** folded: each scroll with its number and mesos; with the clean pieces they add up to the average cost | 1 |
| 6 | **"A point more or less"** (section 7) | 2 |
| 7 | **"For sale now"** (section 8) | 2 |

**"What next"** is there where one stat is wanted. It has a line for each number of slots left, from all down to 1, and names every number of the stat from the clean, average one to the last below the goal. For the dagger of criterion 1 and the goal 79:

| Slots left | |
|---|---|
| 7 | 68–71 Intermediate · 72–78 Lesser |
| 2 | 68–73 new one · 74 Greater · 75–76 Intermediate · 77–78 Lesser |

With two or more wanted stats a line points to "Where you are".

**Too much to work out.** The present limit stays (`LIMIT`, `scrolling.rs:17`: situations times scrolls). Beyond it a line says "too many stats to work out".

### 6. Where you are

**It works for any number of stats, and for a piece that the player has already.** It says the piece's stats, its slots left, what to use next, and what the goal costs on average from there.

**An input takes the player's own piece:** `Weapon Attack 72, 4 left`.

- A wanted stat that is not named counts as that of a clean, average piece, and the line says so.
- Without "left" nothing changes, and a line asks for it. More slots than the item has are refused.
- Its clean roll may have been higher or lower than the average. A piece that rolled low needs more than the goal does from an average one; the calculation covers that.

**Buttons:** "It worked", "It failed", for a Chaos scroll also "It was destroyed", and "Start again".

**A new piece has to be bought first.** After "It was destroyed" and "Start again", and when an item was just chosen, there is no piece yet. The next step is then "Buy a clean one", and what is still to be paid is C, with the price of that piece in it. A button "I have it" makes it the player's: a clean, average piece with all slots, which costs from here C less the clean price.

So a piece counts as bought when the player clicked "I have it", typed it, or took it with "Start with this".

**The value of any start,** the player's own piece or one for sale:

- **C is held fixed.** It is the average cost from a clean, average piece at the clean price. Every new start on the way costs C, whatever piece it began with.
- **From here** = what the best way on costs on average, where giving up costs C.
- **A finished piece** costs 0 from here.
- **A piece that the rule gives up at once** costs C from here, and the next step is "Start with a new one". That is so where the piece cannot reach the goal even if every scroll works, and also where it could but a new one is cheaper. The line says which of the two. "Cannot reach the goal" speaks of this piece alone, and never of the pieces after it.
- **In all** = the price of the piece and "from here". The player's own piece is paid already, so it has only "from here".

`cost` with that piece's need and slots would be wrong: it would make every new start a piece like this one. It is one more pass of the present calculation, with C fixed and over as many situations as the piece needs.

**An example by hand.** A clean piece costs 10,000, the only scroll 6,000 (60%, +2). The goal is +2, with two slots. C is 21,905. A failed piece with one slot left costs from here 6,000 + 0.4 × 21,905 = 14,762. For sale at 5,000 it is 19,762 in all, 10% less than C.

### 7. A point more or less (step 2)

For one wanted stat, a table of the goal, up to three points below and up to three above:

| Column | |
|---|---|
| The stat | with a button that makes it the goal |
| Average cost | |
| More than the one before | what this last point costs |
| Cheapest for sale | the lowest price of a checked piece with at least this number, whatever its slots left, or `–` |

So the player sees where a further point becomes dear, and where buying a finished piece is cheaper than making one.

**It is a table and not a chart.** The points of a chart have a time on the level axis (`rust/types/src/ui/elements.json:224`), so prices by attack cannot be drawn with what there is.

### 8. For sale now (step 2)

**Every checked piece of the item for sale** can be a start: a clean one that rolled high, one that is half scrolled, or a finished one. Each has "in all" (section 6), and **"against the plan"**: how far that is from C, in percent.

**Which pieces.** Those of each shop's newest visit in the last 30 days, in the world of the page, whose stats were read under the mouse. That is what an item's details list today. Left out are:

- the player's own shop, prices for a spot, and pieces whose numbers do not fit the item;
- pieces that the rule would give up at once. A line below says how many these are.

**The table** has the seller, price, stats and slots left, "in all", "against the plan", where, and when it was seen, the lowest "in all" first, 8 lines at most. A button "Start with this" makes the piece the one of "Where you are". Below it a line says how many more there are.

**No price is called a good deal.** The rule of the cost to make holds here too: known errors make the plan's figure too high. So the table says "10% less than the plan", with no colour.

### 9. What 9 of 10 pay

**The plugin plays the plan 10,000 times** with numbers from a fixed start, so that the same plan always shows the same figure. The figure is the lowest cost that at least 9,000 of them do not pass. It is marked as approximate.

**Every piece is played, scroll by scroll,** down to a chance of 0.1% for one clean piece. In the trial 10,000 plays took 0.06 s at a chance of 6.7%, 0.3 s at 0.84%, and 1.6 to 1.9 s at 0.14%. In steps of 10 ms that is a few seconds at most, in which the other figures are there already.

**Below 0.1%** it would take too long. Then each of the 10,000 plays has two parts:

- **The failed pieces:** their number is drawn from its distribution, and each counts at the average cost of a failed piece.
- **The piece that succeeds** is played scroll by scroll, with the chances that hold for a piece of which it is known that it succeeds.

The figure then says "roughly".

**Its limit.** An average is wrong where a few of the failed pieces cost very much, however many failed ones there are. An example with a clean piece at 1: a scroll for 1 that works in 2%, then one for 1,000,000 that works in half of the cases. The chance is 1%. Four of the dear scrolls are needed so that 9 of 10 get there, so the right figure is 4 million. The average gives 3.3 million, which only 87.5% do not pass. At 1% every piece is played, so the planner is right there. Below 0.1% a plan of this kind would be shown too low. A very dear Chaos scroll could lead to one; how often that happens with real prices is not known. For the dagger at 88 (0.08%), with the prices of the criteria, 89.9% of 20,000 full plays cost no more than the rough figure.

### 10. It never makes the labels late

The Market Analyzer draws the labels beside a shop's rows in the same worker. So:

- **The plan is worked out when something it rests on changes,** and kept until then: the item, goal, prices, world, and for section 8 the pieces for sale. A drawing never works one out.
- **All of the work goes in steps of at most 10 ms,** with a pause after each in which a new state is answered first. That holds for the plan itself, the values of section 6, the table of section 7, and the playing of section 9. The largest plan that the limit lets through takes many passes, so its passes are divided too.
- **Until a figure is there it says "…".** A change ends the work that it makes pointless.

### 11. Room on the page

The page may have 17,200 letters and 1,410 entries (`page.rs:55`), which its other sections use up when an item is open.

- **The section** takes at most 3,500 letters, 260 entries, 60 ids and 12 buttons in rows. A drawing may have 200 ids and 30 such buttons in all; a button in a table's cell counts as an id only.
- **The planner gives way first.** Where the page is too full, its own tables are cut: "For sale now" to 3 lines, then the two folded ones to a line that says so.
- **The item opened last keeps its details,** with at least 3 lines in each of its tables that has as many (`LINES`, `page/room.rs`: never below its fourth pair because of the planner). Today's rule can go down to "No room to show this item".
- **While no item is chosen** the section takes under 300 letters.

The plan stage measures this on the page as it is after the move. If both cannot be had, it comes back to the lead before anything is built.

### 12. What it says about itself

Lines under the plan:

- A given-up piece counts as worth nothing. Prices are of the shops that you opened, or typed. A plan starts with a clean piece of average stats.
- **"The cost to make beside an item in the game can be another one: it counts only the slots that the piece has used. This plan may use them all."**

The second is needed, since the difference can be large. For the dagger of criterion 1 with 79 attack and 2 slots left, the cost to make is 7,113,714, since 11 attack came from 5 scrolls. The plan for 79 costs 1,587,219. Both are right: the first piece has two slots left.

`docs/bundled-plugins.md` gets a part about the planner, and `docs/release-notes/upcoming/` its note. `docs/design.md` gets a paragraph beside the cost to make (line 2803). `docs/privacy.md` names typed prices, the goal and the own piece among what is kept.

### 13. Planning while the game is closed

That is when a player plans. Two things decide whether it works, and only one of them is there today.

**The drawing comes.** A plugin draws in answer to a message, and never by itself (`web/plugin-kit/src/kit.ts:189`). What a timer changed is seen at the next one. Without a picture the reader takes a step each second (`QUIET` and `rest`, `web/library/src/reader/reading.ts:59` and 365; tested in `web/library/test/reader/reading.test.ts:259`), and each step sends every plugin a state (`rust/host/src/plugins/running.rs:637`). So a finished figure is on the page within about a second, and "…" does not stay. A click or a typed text is answered at once.

The planner therefore works on timers, needs no value of the game, and takes a state without pictures as any other.

**The page does not show it.** Until a game was shared since the page was opened, the library's `App` puts "Here you see a plugin's own page, while a game is shared." in the place of every plugin's page (`web/library/src/pages/App.tsx:94`, `NotShared.tsx`), and the reader gives no view (`web/library/src/reader/reader.ts:401`). The official site makes a reader only for a share, and starts no plugin before the player presses Start (`official-web-app/app/(player)/sharing.ts`, its first lines). It does so on purpose: no page is to draw the game or a plugin before.

**So planning with the game closed needs a change outside this plugin:** the library and the site show a plugin's page without a share, from what the plugin has kept. That concerns every plugin, and the site's rule about Start. It is an item of its own, `leafpeek.work/2026-12-31-a-plugin-s-page-is-there-without-a-shared-game-in-the-library-and-on-the-official-site`, and waits for the owner's yes (Open for the owner, 2). It does not block this one: step 1 can be built without it. Until it is there, the planner works from the first share on. In the library it goes on after a share has ended, as long as the page is open (`shared`, `reader.ts:108`).

## Acceptance criteria

**What they rest on.** Made-up prices: clean 50,000; Lesser 60,000; Intermediate 90,000; Greater 120,000; Chaos 900,000. "The dagger" is the Shinkita, with 68 attack and 7 slots. "Shows" means in the drawing that the plugin sends. Costs are right to 1 mesos.

**"The separate calculation"** is one that stands in the tests alone and shares no code with the plugin's. It finds C by halving an interval, and works out each situation by itself.

### Step 1

1. **The dagger** at 78, 79 and 80 costs 1,039,469, 1,587,219 and 2,318,447 on average, each beginning with the Intermediate scroll. For 79 one clean piece has a chance of 23.95%, and 4.18 are used.
2. **Other kinds:** Work Gloves with Weapon Attack 10 cost 3,311,523, with 7.78% for one piece. Red Kendo Robe (STR 4, 10 slots) with STR 11 and INT 5 costs 949,475, with 47.71%, beginning with the Intermediate scroll for STR.
3. **By hand:** the example of section 6 has C 21,905, a chance of 84%, 1.19 clean pieces and 1.67 scrolls used. 9 of 10 pay at most 38,000.
4. **Every item:** for each piece of the table with slots and fitting scrolls, and each stat that these can add, the average cost and the first step for one point above the standard, and for the most that can be reached, are those of the separate calculation. Where two first steps cost the same, either counts.
5. **The same as the cost to make.** This tests the inner function and not the overlay, which gives it only the slots that the piece used (`verdict.rs:185`). For the stats, slots and prices of every case of the answer books that has a figure, the planner's calculation gives that figure.
6. **What is used adds up** to the average cost for the plans of criteria 1 and 2. For the dagger at 79 it is 13.02 Intermediate, 2.06 Lesser and 0.69 Greater scrolls, as the separate calculation has them too.
7. **"What next"** has for the dagger at 79 the two lines of section 5, and every other entry is that of the separate calculation.
8. **9 of 10.** The figure is compared with plays of every piece by the separate calculation, with its own rule and begun with another number than the plugin's.

    - For the dagger at 75, 79, 81, 84 (200,000 plays) and 87 (60,000): at least 88.7% of these cost no more than the figure, and at most 91.3% cost less. That is four times the spread at 90%: 0.3 points from the plugin's 10,000 plays, and up to 0.12 from the reference's.
    - **Dear failures:** the example of section 9, at a chance of 1%, gives between 4,000,000 and 4,001,000. It is a test of its own.
    - For the dagger at 88 the figure says "roughly", and lies between 88.5% and 91.5% of 20,000 plays.
9. **The ways to write a goal:** each of section 3 gives the goal that it says, and words that are not understood leave it as it was.
10. **"Plan scrolling"** in an item's details sets the section to that item.
11. **Where you are.** Each is shown with the next step and "from here", for the dagger at 79:

    | Piece | Next | From here |
    |---|---|---|
    | 72, 4 left | Intermediate | 1,420,310 |
    | 76, 1 left | Greater | 1,548,497 |
    | 78, 1 left | Lesser | 60,000 |
    | 80, 0 left | finished | 0 |
    | 70, 4 left | start with a new one, since that is cheaper | 1,587,219 |
    | 74, 0 left | start with a new one, since this one cannot reach it | 1,587,219 |

    With a clean price of 500,000, C is 3,292,530, and a piece that rolled low, 67 with 7 left, goes on with Intermediate and costs 3,083,796 from here.
12. **The buttons:** from 72 with 4 left, "It worked" leads to 74 with 3 left and "It failed" to 72 with 3 left. "It was destroyed" is there for Chaos scrolls only. It and "Start again" lead to "Buy a clean one", with 1,587,219 still to be paid. "I have it" then leads to 68 with 7 left, 1,537,219 from here, and Intermediate next.
13. **After a restart** the item, goal, own piece and typed prices are there again, also when the database is full or cannot be opened.
14. **A missing price.** Without the Greater scroll the average is "at most" 1,613,244, "Type the price of …" names it above the figures, "9 of 10" does not say "at most", and no percent is shown. The same is tested without the Lesser one, and without the Intermediate one. Without the clean price one line asks for it, and once it is typed the plan is there.
15. **Few shops:** a scroll seen in two shops says so with the lowest price, and does not count until "Take" was clicked.
16. **The clean piece** names its source, and shows the listed value of the clean, average pieces beside it where there is one. "Take" makes that the price used.
17. **0 is refused** with its reason, and the price stays as it was.
18. **Worlds:** a price typed with no world counts until one is typed for the world that became known. A price of one world never counts in the other.
19. **Typed prices touch nothing else:** with and without them, every market value on the page, and every label, percent and line on the overlay, is the same.
20. **A goal beyond reach** (the dagger at 104) says that 103 is the most.
21. **Names:** Red Cloth Vest is one item and takes recorded prices. Blue Moon offers both by type, takes no recorded price for either, and keeps the typed prices of the two apart.
22. **The overlay's other figure:** for a hovered dagger with 79 attack and 2 slots left the cost to make is 7,113,714, the plan for 79 is 1,587,219, and the line of section 12 stands under the plan.
23. **Speed.** While the largest plan that the limit lets through is worked out (an overall with 10 slots, +9 on each of STR, DEX, INT and LUK) and a full shop is open, the time from a state to its labels is within 50 ms at 95 of 100. It is measured on the computer and in the way of the Market Analyzer's trial, from the choice of the goal to the last figure. The last figure is there within 10 seconds. That limit is chosen and not measured.

### Step 1, without the game

These have the numbers 31 and 32, so that the others keep theirs.

31. **No picture at all:** the plugin gets only states without a picture, one a second (`picture_time` is null, no world, no values). An item, a goal and all prices are typed. Within a second after the work is done every figure of section 5 that belongs to the step that is built is in its drawing, "9 of 10" among them, and nothing says "…". The same runs once in the library's reader, begun without a share.
32. **On the page:** a browser opens the page and shares nothing. The player opens the Market Analyzer's page, types item, goal and prices, and sees the same figures. This one can be met only after the change of section 13; until then it is said to be open, and not passed over.

### Step 2

24. **For sale now,** for the dagger at 79:

    | Piece | In all | Against the plan |
    |---|---|---|
    | unfinished: 72, 4 left, 300,000 | 1,720,310 | 8% more |
    | finished: 80, 0 left, 1,200,000 | 1,200,000 | 24% less |
    | rolled high: 70, 7 left, 200,000 | 1,246,777 | 21% less |
    | 70, 4 left, 100,000 | not listed, and counted in the line below | |

    They stand in the order of "in all". With a clean price of 500,000, one that rolled low (67, 7 left, for 450,000) is 3,533,796 in all, 7% more. The example by hand is 19,762 in all, 10% less.
25. **What is left out,** each shown by a test: the player's own shop, spots, unread pieces, shops of the other world, a piece that a shop's newest visit no longer has, and visits older than 30 days.
26. **"Start with this"** makes the piece the one of "Where you are".
27. **A point more or less:** around 79 the dagger's table has 593,333, 774,187, 1,039,469, 1,587,219, 2,318,447, 4,659,304 and 7,473,505 for 76 to 82, with their differences. "Cheapest for sale" for 79 is the finished piece of criterion 24. A click on 80 makes it the goal.
28. **While a scroll has no price,** "For sale now" has no percent and stands in the order of its prices.

### Each step

29. **Room:** with an overall that has a long name, four wanted stats (from step 2 on also one wanted stat with 8 pieces for sale), and an item with 10 listings opened in "Items recorded", the page is within the kit's limits and the section within section 11. Of the opened item its figures, its chart and at least 3 lines of each table are there.
30. **On a phone's width** (390 pixels) a person looks at the section with the dagger at 79 and with four wanted stats. They can read every figure, each step of "Where you are", and each price with its source, and can reach every button.

## Risks

- **A failed scroll and its slot.** Every figure here, and the cost to make that is built already, takes a failed scroll to use up its slot. The table does not say it. If it is not so, the figures are too high and the rule is another one. **It is settled before the plan stage:** the owner is asked whether they saw it in the game.
- **Few prices.** The planner is as good as the shops that the player opened. Typed prices, "at most" and the ages of prices answer this. Shared market records would help most.
- **The clean price can be too high.** It is a low figure of all listings of the name, clean and scrolled mixed. The table names that, shows the price of the clean, average pieces beside it, and takes a typed one.
- **The kit's files.** What the player types is kept through `leafpeek.files`, which is step 5a of the kit's plan (`2026-12-29-leafpeek-s-own-plugins-…`, plan). The Market Analyzer's move waits for the kit's storage anyway, so this adds no blocker. If the files came later than the move, this item would wait for them.
- **Gloves, and what the price groups leave out.** The planner shows a gap of today's market values. Scrolls add Weapon Attack to gloves, but the list of primary stats for gloves (`groups.rs:25`) does not have it. So gloves with 10 attack and with none count as the same piece, once their other primary stats and slots left agree. The same holds for Magic Attack and Accuracy on gloves, Evasion on shoes and earrings, and the defences, HP and MP that some scrolls add. "For sale now" compares the stats that were read, so it is not wrong by this. But the listed value of clean, average pieces takes only pieces with all slots left, so scrolled gloves are not in it either.
- **The page hides plugins until a game is shared** (section 13). Without the change there, the planner cannot be used when it is wanted most.
- **A long section.** Two parts are folded, and the second step comes only when the first one works.
- **The move changes what this rests on.** Its spec is not written yet. Before the plan stage, this spec is held against the plugin as it then is, above all sections 10 and 11.

## Open for the owner

What is assumed stands with each. The first two are settled before the plan stage, and the others hold nothing up.

1. **Does a failed scroll use up its slot in the game?** Assumed: yes.
2. **Should a plugin's page be there without a shared game?** Proposed: yes, as the item named in section 13, done before step 1 is given to players. It changes the site's rule that no plugin is drawn before Start.
3. **Should the overlay say, beside a hovered piece, what it costs in all to your goal?** Assumed: not in this item, but as the next one.
4. **Should the planner wait for the move to TypeScript?** Assumed: yes. The price of not waiting is writing it twice.
5. **Should Weapon Attack and Magic Attack count for the price of gloves?** Proposed: yes, as a small item of its own. Not part of this one.
