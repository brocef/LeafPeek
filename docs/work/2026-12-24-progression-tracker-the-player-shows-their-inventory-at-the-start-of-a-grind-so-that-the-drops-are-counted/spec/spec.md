# Spec: drops counted from the inventory the player shows

## Capability changes

`plugins/progression-tracker`: the inventory sets items right, and the tracker asks to see it. `reading/inventory`: tells which part of a tab is in sight.

## Problem

Items are the sum of the game's messages (`leafpeek/plugins/progression_tracker/main.py:124`), so a missed one is lost. The inventory's value holds 30 places
(`leafpeek/builtin/inventory.py:26`) and does not say which part of a tab they are.

**In the owner's recordings,** where nobody was asked to show anything, equip (30 places) was seen whole in 7 of 7 visits, use and etc (40 places) in 1 of 19.

## Goals

1. Inventory closed: each message adds at once. Open: a tab in sight sets its items right.
2. No gain counts twice, and what was not seen is never taken for gone.

## Non-goals

The quick slots; comparing EXP with its messages; the storage and trades; telling pieces of one name apart.

## Design

**A count is the messages plus a correction from the bag.** Each look at a tab is compared with the first one:

| What is seen | Gained | Used or gone |
|---|---|---|
| etc or equip, whole tab | the rise in the bag, up or down, never below 0 | not said |
| the same, for an item that was seen to fall | the larger of the messages and the rise | not said |
| use, whole tab | the larger of the messages and the rise | gained less the rise |
| a part of a larger tab | the larger of the messages and the rise | the fall in that part |

Messages from before the first look and after the newest one are added.

- **A look** needs all 30 places, each read alike in two pictures in a row. The first one settles for 2 seconds, or until its part goes out of sight.
  A change that only the newest picture shows waits for a second one. The look is then only as new as the last picture before that change, so a message after it still counts.
- **A message** belongs to a look if it was told before it, or comes within 4 seconds after it and the bag had already risen by it.
- **A new name** in a tab with unnamed things begins at its present count: it may only just have been learned.
- **No mark once anything in the tab had no name,** longer than for a moment, also if it has one by now: a stack that gets its name while it is moved looks like a new one, all of it gained.
- **A thing without a name that was moved** can be any that came. So when one left its place, what rose is no gain unless it is told. One that has its name again in the same place was not moved.
- **A covered place** keeps its item until something in the tab may have been moved, or that item's count changes.
- **Each part of a larger tab** is compared only with itself. A stack new to a part is not counted there, nor is a rise after some of that item left a place: it may have been carried.
  A rise there that is more than 5 above twice what was told is not counted either: a stack was put onto it from another part.
- **A piece of equipment that nobody told of** is no gain when it turns up while the tab stays in sight, or when another left in the same look: it was put on or taken off. One that turned up while the tab was closed
  counts, with `at least`: nothing on the screen tells it from a drop.
- **What was seen to go and is told within 3 minutes** was picked up again, and is no drop, also when the tab was closed or a shop was open in between. One picture that lacks it is enough until a look says
  otherwise. What lay on the ground at a first look is no gain when it is back.
- **In etc and equip the whole tab has the last word:** if it has fewer than were told since the last look, those told were only picked up again.
- **In the use tab** arrows, throwing stars and potions go several at a time, and arrows also drop by the bundle. So there only a stack was thrown down of which more left between two pictures
  than anybody uses in that time (10 a second, and never fewer than 5, as one shot takes several at once). The tab must have as many fewer, and the message must tell of as many, each give or take a tenth. All else that is told is a gain.
- **The top and the end,** read within 10 seconds, make a whole tab when they fit in exactly one way with 3 different names in common. That way is kept for the session, and must fit again.
  They are not joined when something was moved after the older of the two was read, when a new thing landed in a place of both, or when a stack in both changed by more than 5 beyond what was told.
- **What the parts had found** before the tab was first whole stays counted.
- **After End** what a resting hand covers is taken as it lay in the look before, unless something may have been moved since. The things under it are left alone; beside an empty place under it a look only raises counts.
- **A shortened name** in a message counts with the one thing in the bag that it fits. Where it fits several, only what the bag does not show stays under it.
- **A shop, the Pause button, a restart or a new character** ends the comparing. What was found stays, and the next look is a first one. End does not end it.
- **A shop is open** while its area is in `state.areas`, and for 5 seconds after: a covered coin looks like a closed shop.

**The model** (`../plan/model/`): 400 made-up grinds of 10 minutes a case, 30% of messages missed, counts at the end of things only collected.

| Case | Right | Too high | Too low | Share of the truth |
|---|---|---|---|---|
| Messages alone, as today | 0% | 0% | 100% | 70% |
| 30 places; also with 60% missed, or with stacks that run over | 100% | 0% | 0% | 100% |
| 40 places, joined | 99% | 0% | 1% | 100% |
| 40 places, not joined | 34% | 0% | 66% | 89% |
| Hand and descriptions in the way | 74% | 0% | 26% | 97% |
| The same, with stacks moved, 40 places | 45% | 0% | 55% | 89% |
| 40 places, stacks put onto others and split | 71% | 0.4% | 29% | 96% |
| 5 things without a name, 3 named later | 48% | 0% | 52% | 91% |
| The same, with stacks moved | 26% | 0% | 74% | 89% |
| One picture a second | 90% | 0% | 10% | 99% |
| 40 places, scrolled back up after the first showing | 99% | 0% | 1% | 100% |
| A shop, bag shown before and after; also with its coin covered | 65% | 0% | 35% | 99% |
| A pause, bag shown before and after | 72% | 3.2% | 25% | 100% |
| Never shown at Start | 12% | 0% | 88% | 93% |
| Handed in or thrown away, once in 8 minutes for each item | 30% | 0% | 70% | 81% |
| Thrown down and picked up again | 99% | 0.6% | 0% | 101% |
| The same, but only after 10 to 120 seconds | 95% | 0.3% | 5% | 99% |
| Thrown down, bag closed, picked up, then a shop | 48% | 0% | 52% | 94% |
| Equipment put on and taken off | 70% | 0.6% | 29% | 86% |
| Everything at once, 40 places | 2% | 0.1% | 98% | 81% |

**It takes for granted** that the bag is shown after Start and at End, that nobody hunts before the first showing or after End, two pictures a second, and 100 in a stack.

- **Too high** is by 1 or 2, but for a stack that was seen to move, or was thrown down, only in part: it can count whole.
  The most such counts came where stacks lie 10 to 120 seconds in a tab of 40 places: 2.2%.
- **An archer,** with bundles of 15 that go two or three at a time: gained is what the messages told in all nine cases, and used 45 to 78% of the truth. Neither was too high but used in 0.2% of the
  counts where stacks are moved. While they shoot on, their arrows are never read alike twice in a row. So who does not stop to show the tab has it seldom seen whole, and used stays lower.
- **In the use tab** gained stays at the messages' 70%, and is never below them but for what was picked up again. Where stacks are thrown down, 0.1 to 2.6% of the counts are too high, and 2.5% for arrows: no picture showed the stack before, or its empty place after.
  Used reaches 75% of the truth, 26% when everything comes at once. It is up to a stack too high in at most 2% of the counts where stacks are moved, and in up to 5% where they are thrown down.
- **A message counts as the same drop for 4 seconds after the bag showed it.** That is what lowers a shop and a pause: with 2 seconds they are right in 69% and 75%. A message that comes later than 2 seconds would then count twice, and the lower
  number was chosen.
- **The mark** was right in 99 to 100% of its counts, but in 83% if the hunt went on while the bag was first shown, and in 70 to 74% if things were handed in between two looks.

## What the player reads

The page and the overlay draw the same rows.

1. **After Start:** `Open your inventory and show equip, use and etc. Scroll each to its end, and show it again before you sell.` Below it `seen: equip, use (not its end)` and the
   button `Not now`. It goes once all are seen, on `Not now`, or after 5 minutes. Who clicked `Not now` and showed no tab is not asked again in this session.
   Nor is anybody asked inside a web page at the interface's normal size, as no inventory is read there. `leafpeek browser-app` asks there all the same: a plugin is not told where its pictures come from, and `Not now` is beside the line.
2. **Collected, seen since its last message:** `Horny Mushroom Cap: 20 (checked in your bag)`. After the next message: `Horny Mushroom Cap: at least 21`.
   The sum above says `at least` too, unless every count has the mark and all three tabs were seen whole soon after Start, before any message and without a shop or a pause since. A name that is a thing in two tabs has its tab behind it: `Leaf (etc): at least 2`.
3. **A potion:** `Blue Potion: at least 12 gained, at least 50 used or gone`.
4. **Things without a name:** `etc: 4 things have no name here, so their drops count only from messages`.
   With several such tabs: `Things without a name here: use 1, etc 4. Their drops count only from messages`.
5. **After a shop, Resume or another character:** `Show equip, use and etc again, so that new drops are checked`, with `Not now`. If no tab was seen yet, it is the sentence of the start.
6. **At End,** if a tab was seen since comparing last began: `Show use and etc once more, or click Finish`, naming only the tabs it waits for, with `Finish`, for at most 60 seconds. Another character ends the wait
   before anything of it counts.

A session in which no tab was seen keeps today's rows, `20 × Horny Mushroom Cap`.

**`(checked in your bag)`** is only for etc. It needs a whole tab first seen within 60 seconds of Start and before any message, with nothing coming or going while that look settled. Since
then: no shop, pause or restart, no fall or later message of that item, no more messages than the bag rose, and no hand over it for more than 10 seconds. Nor does it stand while anything in the tab has no name, as that
can be more of the same, or after a message that told of several, as what is collected drops one at a time.

It speaks of the difference in the bag, and README says so: what came and went between two looks cannot be told apart, and what was taken out of the storage or got in a trade looks like a drop.

## Without names for all items

LeafPeek's own capture names nearly all of the owner's bag, from what it learned. The official site at double size names about 100 items, 33 of the 47 kinds that the owner's hunts gained: those are
set right, the others stay as today, and the player is told. A browser at normal size reads no inventory, so all
stays as today, and a web page asks for nothing.

## Decided

- **Joining is built, as the last step:** Start asks for both ends.
- **Shared pictures are mended first** (2026-12-24-items-that-share-one-picture-get-no-name-from-it-…): a wrong name would show a drop that never was.
- **A name never seen in the bag is not corrected:** its slot may have no name.
- **Events after End do not count;** the bag shown then does. A crash in the wait leaves an ended session with the time of the click.
- **An item is kept with its tab.** One saved without it keeps its count, and is compared once a message or the item table says its tab.

## Acceptance criteria

1. The made-up grinds stay within the limits of the plan's step 2.
2. An etc tab seen, 12 messages or none, then 20 more in the bag: `20 (checked in your bag)`.
3. One gain, told before, with or after the look that shows it: 1, also at the next look and when a shop comes between. One told between the readings of a tab's top and end, or just after the second: 1.
4. 100 potions, 12 messages, then 62: `at least 12 gained, at least 50 used or gone`. An archer with the use tab open gains every bundle that was told.
5. A slot of 87 that gains its name adds nothing. A stack moved or split under the hand changes no count. 50 handed in do not hide 20 drops that were told.
   So does a stack put onto another between the readings of a tab's two ends, and one without a name that was moved and has a name in its new place.
6. The recording `gains-bright-2`, where the owner dropped two own pieces and picked them up again: 0, not 2. The same with a stack, with the bag closed or a shop open before it is told. A worn piece taken off in sight: 0.
7. The part in sight is right on made pictures, as a browser sends them, and on the owner's recordings.
8. Each sentence above shows and goes as said. With no look, the rows are as before.
9. Old sessions load, and a crash in the wait leaves an ended session. A line that was only half written spoils no other.
10. A drawing takes as long after three hours as after ten minutes.

## Risks

- **Joining rests on one real case.** A wrong fit makes counts wrong by a stack, for the session.
- **The model's rates** are assumptions.
- **A tab that gets more places** during a session makes its end look different until the next session.
