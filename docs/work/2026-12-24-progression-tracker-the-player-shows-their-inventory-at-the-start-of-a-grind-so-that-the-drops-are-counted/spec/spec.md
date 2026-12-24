# Spec: drops counted from the inventory the player shows

## Capability changes

`plugins/progression-tracker`: the inventory sets items right, and the tracker asks to see it. `reading/inventory`: tells which part of a tab is in sight.

## Problem

Items are the sum of the game's messages (`leafpeek/plugins/progression_tracker/main.py:124`), so a missed one is lost. The inventory's value holds 30 places
(`leafpeek/builtin/inventory.py:26`) and does not say which part of a tab they are.

**In the owner's recordings** nobody was asked to show anything. Equip fits the window: seen whole in 7 of 7 visits, after 0.2 to 20 seconds. Use and etc have 40 places:
seen whole in 1 of 19 visits, after 32 seconds. The 30 places in sight were read in 16 of the 19, mostly within 0.3 seconds.

## Goals

1. Inventory closed: each message adds at once. Open: a tab in sight sets its items right.
2. No gain counts twice, and what was not seen is never taken for gone.

## Non-goals

The quick slots, and the hint that compares EXP with its messages (each an item of its own). The storage, trades, and telling pieces of one name apart.

## Design

**A count is the messages plus a correction from the bag.** Each look at a tab is compared with the first one:

| What is seen | Gained | Used |
|---|---|---|
| etc or equip, whole tab | the rise in the bag, up or down, never below 0 | not said |
| use, whole tab | the larger of the messages and the rise | gained less the rise |
| a part of a larger tab | the larger of the messages and the rise | the fall in that part |

Messages from before the first look and after the newest one are added.

- **A look counts** when two pictures in a row agree on all 30 places. The first settles after 2 seconds, or when its tab goes out of sight.
- **A message** belongs to a look if it was told before its item's places were read, or within 2 seconds after the bag rose by it.
- **A new name** in a tab that had things without a name begins at its present count: LeafPeek may only just have learned it.
- **A covered place** keeps its item until something in the tab may have been moved.
- **Each part of a larger tab** is compared only with itself. A stack new to a part is not counted there: it may have been moved.
- **The top and the end,** read within 10 seconds, make a whole tab when they fit in exactly one way with 3 named things in common.
- **A shop, a pause, a restart or a new character** ends the comparing. What was found stays, and the next look is a first one.

**The model** (`../plan/model/`): 400 made-up grinds a case, 30% of messages missed, counts at the end of things only collected.

| Case | Right | Too high | Too low | Share of the truth |
|---|---|---|---|---|
| Messages alone, as today | 0% | 0% | 100% | 70% |
| 30 places, or 40 joined; also with 60% missed | 100% | 0% | 0% | 100% |
| 40 places, not joined | 34% | 0% | 66% | 89% |
| Hand and descriptions in the way | 51% | 0% | 49% | 95% |
| 5 things without a name, 3 named later | 48% | 0% | 52% | 91% |
| A shop, bag shown before and after | 83% | 0.2% | 16% | 99.6% |
| Everything at once, 40 places | 3% | 0.4% | 96% | 81% |

- **Too high** is by 2 at most, most often after a pause (4% of counts). Until the next look it can be a whole stack, in at most 4 of 1,000 counts where stacks are moved under the hand.
- **In the use tab** gained stays at the messages' 70%, and used reaches 75% of the truth. Used is a stack too high in about 3 of 1,000 counts of a 40-place tab in which stacks are moved.
- **Things thrown away or handed in** lower what is gained, or count as used in the use tab.

## What the player reads

The page and the overlay draw the same rows.

1. **After Start:** `Open your inventory and show equip, use and etc. Scroll each to its end, and show it again before you sell.` Below it `seen: equip, use (not its end)` and the
   button `Not now`. It goes once all are seen, on `Not now`, or after 5 minutes.
2. **Collected, seen since its last message:** `Horny Mushroom Cap: 20 (checked in your bag)`. After the next message: `Horny Mushroom Cap: at least 21`.
3. **A potion:** `Blue Potion: at least 12 gained, at least 50 used`.
4. **Things without a name:** `etc: 4 things have no name here, so their drops count only from messages`.
5. **After a shop or Resume:** `Show equip, use and etc again, so that new drops are checked`, with `Not now`.
6. **At End,** if a tab was seen: `Show equip, use and etc once more, or click Finish`, with `Finish`, for at most 60 seconds.

A session in which no tab was seen keeps today's rows, `20 × Horny Mushroom Cap`.

**`(checked in your bag)`** needs a whole tab first seen within 60 seconds of Start and before any message, and since then no shop, pause, restart, loss of that item or later message.
98 to 100% of such counts were right in the model; 85% if the hunt went on while the bag was first shown, 79% if things were often thrown away.

## Without names for all items

- **LeafPeek's own capture** names nearly all of the owner's bag, from what it learned.
- **The official site, double size,** names about 100 items: 115 of 390 things in the newest stored Chrome pictures, and 33 of the 47 kinds the owner's hunts gained. Those counts are
  set right. All others stay as today, and the player is told.
- **A browser at normal size** reads no inventory, so all stays as today.

## Decided

- **Joining is built, as the last step.** Whole tabs were hardly ever seen by chance, but Start asks for both ends. Without it the owner's own use and etc could never be set down.
- **Shared pictures are mended first** (2026-12-24-items-that-share-one-picture-get-no-name-from-it-…). Torn Ledger Pages' picture belongs to nine other items too, and a wrong name would show a drop that never was.
- **A name never seen in the bag is not corrected:** its slot may have no name.
- **After a shop the mark stays away:** drops just before it could be missed.
- **Events after End do not count;** the bag shown then does. A crash in the wait leaves an ended session with the time of the click.
- **An item is kept with its tab.** One saved without it keeps its count, and is compared once a message or the item table says its tab.

## Acceptance criteria

1. The made-up grinds stay within the limits of the plan's step 2.
2. A tab seen, 12 messages or none, then 20 more in the bag: `20 (checked in your bag)`.
3. One gain, told before, with or after the look that shows it: 1, also at the next look. One told 1 second after the last look before a shop counts too.
4. 100 potions, 12 messages, then 62: `at least 12 gained, at least 50 used`.
5. A slot of 87 that gains its name adds nothing. A stack moved or split under the hand changes no count.
6. The recording `gains-bright-2`, where the owner dropped two own pieces and picked them up again: 0, not 2.
7. The part in sight is right on made pictures, as a browser sends them, and on the owner's recordings.
8. Each sentence above shows and goes as said. With no look, the rows are as before.
9. Old sessions load, and a crash in the wait leaves an ended session.

## Risks

- **Joining rests on one real case.** A wrong fit makes a count wrong by a stack until the next look.
- **The model's hunting rates and its 100 in a stack** are assumptions.
- **A tab that gets more places** during a session makes its end look different until the next session.
