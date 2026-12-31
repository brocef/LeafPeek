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

Tried on 31 December 2026 with a general version in JavaScript, over the whole table `leafpeek/tables/equipment.json`, with made-up prices:

| | Result |
|---|---|
| Against a calculation written separately, for a dagger with 7 slots, +1 to +23 | the same |
| Against the plugin's own `cost`, the five plans of criteria 1 and 2 | the same to the last digit |
| One stat, goals +3, +10 and +20: 12,417 plans | median 0.01 ms, longest 0.4 ms |
| Overall with 10 slots, two stats at +8 each | 0.3 ms |
| Three stats at +8 each | 2 ms |
| Four stats at +8 each | 17 ms |

## Goals

1. For every piece of equipment with slots and fitting scrolls, the cheapest way on average to stats that the player names.
2. The way itself, for every situation, and not only its first step.
3. The average cost, what 9 of 10 pay at most, and what is used up.
4. The cost of a point more or less.
5. The pieces for sale from which the goal costs less than from a clean one.
6. A useful answer when prices are missing: the player can type them.

## Non-goals

- **Anything on the overlay.** What stands there stays. A line about the player's goal beside a hovered piece is a good next item, once the planner has been used (Open for the owner, 2).
- **A command.** `leafpeek price` stays as it is.
- **Prices from anywhere else.** They come from the shops that the player opened and from what they type. Nothing is fetched, from no market site and no other (`docs/design.md`, section 2).
- **Typed prices as market values.** They count in the planner and nowhere else.
- **What a given-up piece still sells for.** It counts as nothing, as in the cost to make. So the figures are a little high and never low for that reason.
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

**Names.** The whole name wins. Else every piece of equipment whose name has the words counts: one is taken, several stand as buttons, at most 8, and "and N more" after them. Where pieces of one name differ (a top and an earring called Blue Moon), each button names its type.

**With no item chosen** the section is the input and one line. An item without slots or scrolls gets a line that says so.

### 3. The goal

**The goal is stats as the game's description writes them,** so "Weapon Attack 78" and not "+11". Beside it stands what a clean, average piece has.

- **Only stats that a scroll for this kind can add** can be wanted. The kit's `equipment.scrollsFor` says which. The choice does not come from the price groups' list of primary stats, which lacks some of them (Risks).
- **An input takes them all at once:** `Weapon Attack 78`, `LUK 10, DEX 9`, or `LUK +10` for that much above the standard. `78` alone is enough where only one stat can be scrolled. The short forms of `leafpeek price` count too (`WATT`, `MATT`).
- **A line for each stat** has its wanted number with buttons `−1` and `+1`.
- **Words that are not understood** change nothing, and a line says what can be written.
- **More than the goal is fine.** A piece counts as finished with at least the wanted number of each stat.

**When an item is chosen** the goal starts where one Intermediate scroll of its first stat would bring it, so that there is a plan to look at.

**A goal that cannot be reached** even if every scroll works gets a line with the most that can be reached.

### 4. Prices

| | Where it comes from |
|---|---|
| A clean piece | the price that the overlay's cost to make takes (`prices.rs:594`, `low`), with no shop left out |
| A scroll | its listed value, as there |
| Either | what the player typed, which goes before both |

So a better price of clean pieces (the item of 23 December) reaches the planner by itself.

**A table "Prices used"** has a line for the clean piece and one for each scroll that can add a wanted stat: the price, where it is from ("5 shops", "typed 3 d ago", "not seen"), what the scroll does ("60%, +2"; "10%, +5, half of the failures destroy the piece"), and a button "Set".

**"Set" names the item in the one input for prices** below the table. It takes `120000`, `120,000`, `120k` or `1.2m`. An empty text takes the typed price away again. 0 is a price: the player has the scroll already.

**Typed prices** are kept in the plugin's database, by world and item, with their time. They never end by themselves; their age stands beside them.

**A missing price never stops the plan if it can go on:**

- **A scroll without a price is left out,** of whatever tier, and a warning names it: "Left out, no price: …". Leaving a choice out can only raise the average cost. So the figure is then marked as "at most".
- **Without the price of a clean piece** there is no figure. One line asks for it.
- **If the goal can be reached only with a scroll that has no price,** one line names it.

This differs from the overlay's verdict on purpose. There a missing price ends it, since the player cannot type one there.

**A name that different items share** gets no recorded price, as in the verdict (`verdict.rs:183`). A typed one works.

### 5. The plan

**The calculation is the one that exists:** a clean piece at its price, all its slots, every order of all scrolls, and starting again whenever that is cheaper. It moves to TypeScript with the plugin. This item makes it give back the whole rule, the chance, and what is used.

**The rules on scrolls** come from the bundled table (`leafpeek/tables/equipment.json`, from OSMS Data Explorer): what a scroll adds, its chance, and the chance that a failure destroys the piece. For daggers a Lesser scroll adds 1 and always works. Nothing of it is written into the planner.

**One rule is not in the table: a failed scroll uses up its slot.** The present calculation has it too, from the request of the cost to make. It is an assumption until it was seen in the game (Risks).

**What the section shows, in this order:**

1. **Four figures:** the average cost; "9 of 10 pay at most"; clean pieces used on average; the chance of one clean piece.
2. **"Used on average":** each scroll with its number and mesos. With the clean pieces they add up to the average cost.
3. **"What next":** the rule as a table, where one stat is wanted (below).
4. **"Where you are":** the next step, with buttons.
5. **"A point more or less":** where one stat is wanted (section 6).
6. **"For sale now":** section 7.

**"What next" for one stat** has a line for each number of slots left, from all down to 1, and says it in ranges: "67–69 Greater · 70–73 Intermediate · 74–77 Lesser". "New one" stands where the piece is to be given up. Situations that cannot come up when one follows the plan are left out.

**"Where you are" works for any number of stats.** It says the piece's stats, its slots left, and what to use next. Buttons: "It worked", "It failed", for a Chaos scroll also "It was destroyed", and "Start again". It begins with a clean, average piece, or with one chosen in "For sale now".

**What is kept.** The item and the goal stay after LeafPeek was closed. "Where you are" does not.

**Too much to work out.** The present limit stays (`LIMIT`, `scrolling.rs:17`: situations times scrolls). Beyond it a line says "too many stats to work out".

### 6. A point more or less

For one wanted stat, a table of the goal, up to three points below and up to three above:

| Column | |
|---|---|
| The stat | with a button that makes it the goal |
| Average cost | |
| More than the one before | what this last point costs |
| Cheapest for sale | the lowest price of a checked piece with at least this number, whatever its slots left, or `–` |

So the player sees where a further point becomes dear, and where buying a finished piece is cheaper than making one.

**It is a table and not a chart.** The points of a chart have a time on the level axis (`rust/types/src/ui/elements.json:224`), so prices by attack cannot be drawn with what there is.

### 7. For sale now

**Every checked piece of the item for sale** can be a start: a clean one that rolled high, one that is half scrolled, or a finished one. For each:

- **In all** = its price, and what it costs on average from there to the goal. If that fails, the way goes on with a new clean one, as in the plan.
- **Against the plan** = how far "in all" is from the plan's average cost, in percent.

An example, with a clean piece at 10,000 and one scroll (60%, +2, at 6,000), goal +2, two slots. The plan costs 21,905. A failed piece with one slot left for 5,000 costs 5,000 + 6,000 + 0.4 × 21,905 = 19,762 in all, 10% less.

**Which pieces.** Those of each shop's newest visit in the last 30 days, in the world of the page, whose stats were read under the mouse. That is what an item's details list today. Left out are the player's own shop, prices for a spot, and pieces whose numbers do not fit the item.

**The table** has the seller, price, stats and slots left, "in all", "against the plan", where, and when it was seen, the lowest "in all" first, 8 lines at most. A button "Start with this" sets "Where you are". Below it a line says how many more there are, and how many from which the goal cannot be reached.

**No price is called a good deal.** The rule of the cost to make holds here too: known errors make the plan's figure too high. So the table says "10% less than the plan", with no colour.

### 8. What 9 of 10 pay

The plugin plays the plan 10,000 times with numbers from a fixed start, so that the same plan always shows the same figure. The figure is the cost that 9,000 of them do not pass. It is marked as approximate.

**Where one clean piece has a chance below 3%** that would take too long. Then the number of pieces that 9 of 10 need at most is worked out from the chance, and multiplied by what a failed piece costs on average. In a trial this was within 1.5% of playing it.

### 9. It never makes the labels late

The Market Analyzer draws the labels beside a shop's rows in the same worker. So:

- The plan is worked out when the item, goal, prices or world change, and kept until then. A drawing never works one out.
- The playing for section 8 goes on in steps of at most 10 ms, with a pause after each. Until it is done the figure is "…". A new goal ends it.

### 10. Room on the page

The page may have 17,200 letters and 1,410 entries (`page.rs:55`), which its other sections use up when an item is open. The section takes at most 3,500 letters and 260 entries, and the others get what is left by the page's present rule, which shortens tables. While no item is chosen it takes under 300 letters.

### 11. What it says about itself

Three lines stand under the plan: a given-up piece counts as worth nothing; prices are of the shops that you opened; and the start is a clean piece of average stats.

`docs/bundled-plugins.md` gets a part about the planner, and `docs/release-notes/upcoming/` its note. `docs/design.md` gets a paragraph beside the cost to make (line 2803). `docs/privacy.md` names typed prices among what is kept.

## Acceptance criteria

Figures below have these made-up prices: clean 50,000; Lesser 60,000; Intermediate 90,000; Greater 120,000; Chaos 900,000. "Shows" means in the drawing that the plugin sends.

1. **The Shinkita** (a dagger with 68 attack and 7 slots) at 78, 79 and 80 costs 1,039,469, 1,587,219 and 2,318,447 on average (to 1 mesos), each beginning with the Intermediate scroll. For 79 one clean piece has a chance of 23.95%, and 4.18 are used.
2. **Other kinds:** Work Gloves with Weapon Attack 10 cost 3,311,523, with 7.78% for one piece. Blue Avenger with LUK 10 and DEX 9 costs 1,185,998, with 39.33%.
3. **By hand:** the example of section 7 costs 21,905 (to 1 mesos), with a chance of 84%, 1.19 clean pieces and 1.67 scrolls used. 9 of 10 pay at most 38,000. The piece for 5,000 with one slot left is 19,762 in all, "10% less than the plan". The same piece for 8,000 is 22,762, "4% more than the plan".
4. **Every item:** for each record with slots and fitting scrolls, and each stat that these can add, the goal of one point above the standard gives a plan. A test runs through the whole table.
5. **The same as the cost to make:** where all prices are known, the average cost is the one that the overlay's verdict works out for the same stats and slots, in every case of the answer books that has a figure.
6. **What is used adds up:** clean pieces and scrolls, times their prices, are the average cost to 1 mesos, for the plans of criteria 1 and 2.
7. **"What next" is the rule:** a test that follows only the table's text, 40,000 times with a fixed start, pays the average cost of the Shinkita at 79 to within 2%.
8. **9 of 10:** for the Shinkita at 75, 79, 81 and 87 the figure is within 3% of what 200,000 plays give.
9. **A missing Greater scroll** leaves a plan, marked "at most", with the scroll named. A missing clean price leaves one line that asks for it. When it is typed, the plan is there in the next drawing.
10. **Typed prices** are there after a restart, only in their world. No market value, percent, label or line of the overlay changes by one.
11. **A goal beyond reach** (Shinkita 104) says that 103 is the most.
12. **A name of two items** (Blue Moon) offers both by type, and takes no recorded price for either.
13. **"For sale now"** leaves out the player's own shop, spots, unread pieces, and shops of the other world, each shown by a test.
14. **Room:** with the longest item name, four stats, 8 pieces for sale and an item opened in "Items recorded", the page is within the kit's limits, and the section within section 10.
15. **Speed:** with a plan of 2 stats being worked out and a shop open, the time from a state to its labels stays within the limit of the move's spec (50 ms at 95 of 100).
16. **On a phone's width** (390 pixels) nothing of the section is cut off so that it cannot be read. A person looks at it.

## Risks

- **Few prices.** The planner is as good as the shops that the player opened. Typed prices, "at most" and the ages of prices answer this. Shared market records would help most.
- **The clean price can be too high.** It is a low figure of all listings of the name, clean and scrolled mixed. The table shows it first, with its source, and it can be typed.
- **Gloves, and what the price groups leave out.** The planner shows a gap of today's market values. Scrolls add Weapon Attack to gloves, but the list of primary stats for gloves (`groups.rs:25`) does not have it. So gloves with 10 attack and with none count as the same piece, once their other stats and slots left agree. The same holds for Magic Attack and Accuracy on gloves, Evasion on shoes and earrings, and the defences, HP and MP that some scrolls add. The planner compares the stats that were read and not the groups, so it is not wrong by this. Section 6 of the hover item left Accuracy and Evasion for the owner; Weapon Attack on gloves was never asked (Open for the owner, 1).
- **A failed scroll and its slot.** If a failure did not use up the slot, every figure here and in the cost to make would be too high. The QA plan has a step for it: use one scroll that can fail, and look at the slots left after a failure.
- **A long section.** Many tables on one page. If it is too much in use, "Used on average" and "A point more or less" can be folded.
- **The move changes what this rests on.** Its spec is not written yet. Before the plan stage, this spec is held against the plugin as it then is, above all sections 9 and 10.

## Open for the owner

None of these holds up the review. What is assumed stands with each.

1. **Should Weapon Attack and Magic Attack count for the price of gloves?** Proposed: yes, as a small item of its own, now. Not part of this one.
2. **Should the overlay say, beside a hovered piece, what it costs in all to your goal?** Assumed: not in this item, but as the next one.
3. **Should the planner wait for the move to TypeScript?** Assumed: yes. The price of not waiting is writing it twice.
