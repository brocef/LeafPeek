# Spec: the prices stand beside the game's window "To sell"

Paths are in `rust/`. The change is for the Rust version alone and is merged after 0.4.0, and after the two items that block this one:

- **The window:** the item from 2026-12-22 gives the value `to_sell`: where the window is, and whether the item is sold in bundles.
- **The NPC price:** the item from 2026-12-28 brings it into the tables, with its words.

## Capability changes

- **Changed:** `plugins/market-analyzer` (the prices beside the window) and `reading/inventory` (a program is told which slots the item in the hand can come from).
- **New term:** `dragged-item`.

## Problem

In the window "To sell" the player decides on a price. At that moment LeafPeek shows nothing. The window itself does not say which item it is for.

## Goals

1. While the window is open, the prices of its item stand beside it.
2. Where the item is not certain, no prices stand there. Never those of another item.

## Non-goals

- **Typing into the game.** LeafPeek only shows.
- **Reading the price while it is typed.** It is not worth it. The player sees both numbers side by side, and the number is unfinished while it is typed: 1, 12, 124. It would need a reader for the fields and a rule for when a number is done.
- **Reading the size of the bundle.** For the same reason. All prices are for one item, and say "each".
- **Pictures from a browser.** The window is not read there, and the test of the dragged item needs exact colours.
- **Keeping anything.** Nothing of this is recorded.

## What the player sees

Above the window, dark on white, as beside a row:

```
Lupin Doll
market sold 130, listed 150
yours 124, 3d ago
NPC 60
```

- **The item's name comes first,** so that the player sees which item LeafPeek takes it for.
- **The market values** have the words that stand beside a row of the own shop, with their age where there is room. Where neither is known: `market -`.
- **`yours`** is the last price the player asked, in the words used beside other players' rows. It is from the shop before this one, since a shop being stocked has no record yet. In a shop that is open already the line is left out.
- **`NPC`** has the words of its own item: `NPC 60`, or `NPC 1,500+` for throwing stars.
- **What is not known has no line,** but for `market -`. With no line below the name, nothing is shown.

**Bundles.** With the box on, all prices say "each": `market sold 130, listed 150 each`, `yours 124 each`, `NPC 60 each`. They do not for equipment and throwing stars, whose box is always on: there one piece, or one stack, is sold.

**Equipment that can be scrolled** has the prices of its price group, as beside a row, and no line `yours`, as there:

```
Bazlud (+7): 71 attack, 0 left
2 shops sold 320K-410K
NPC 10,500
```

If the item is certain and its stats did not read, only the name and the NPC price stand there.

**Hiding.** The market values and the NPC price belong to the group "Values", and `yours` to "Own prices". The name goes with the last of them. No new setting.

### Where it stands

- **Above the window,** its left edge at the window's. Else below, else to its right, else to its left: the first place where all lines fit inside the game's picture. If none has room, nothing is drawn.
- **Never on the window.** The place is counted from the window's edges, with 2 pixels between.
- **A line wider than the window** goes on to the right. Where the picture ends, all lines move left.
- **Only while the window stands still:** once it was at the same place in two pictures. So the lines go while the player moves it.

In the recordings the window stood still in 181 of 205 pictures. Four lines had room above it in each of them, at text size 1 and at 2.

### The labels beside the rows

None are drawn while the window is open. The item that brings `to_sell` does that.

## Which item it is for

### The clues

| Clue | What the recordings show | Used |
|---|---|---|
| The description before the drag | In all six drags the last picture before the drag shows it, over the slot the item came from | Yes: it gives the name and the stats |
| The item drawn at the closed hand | Half item, half background, exactly; without its count and its shadow; always 4 pixels above and 5 left of the hand's picture | Yes: it says which slots it can come from |
| The hand on the slot | In 5 of 6 drags one picture shows the closed hand still over the slot | Yes, where two slots look alike |
| A closed hand alone | The hand also opens and closes while it only points at an item | No |
| The slot that empties | Only after OK, too late | No |
| The window | Neither name nor picture | No |

### The item at the hand

Each pixel in the game's picture is the middle between the item's pixel and what lies behind. So for a slot's item one can work out what would have to lie behind it. For the right item that is a possible colour at every pixel. For another item some pixels would need a colour below 0 or above 255.

**An item fits when every pixel does,** give or take one step for rounding. The rest is left out: the hand, the slot's shadow, the rows of the count. At least 30 pixels must be left.

**Tried** on the 42 pictures with a dragged item away from its slot, against all 53 different item pictures of the recordings: 2,226 comparisons. The right item fitted wholly in all 42. No other did; the nearest had 67% of its pixels.

The slot itself still shows the item while it is dragged. So the reader compares within one picture and remembers nothing.

### The rule

The Market Analyzer goes from picture to picture:

1. **Pointed at.** A description is read and the mouse is on a slot of the inventory. The slot, the name, the stats and the hand's place are noted. A newer description replaces it, and one that is over no slot ends it.
2. **Dragged.** The hand is closed, and no description is open.
   - The noted slot is among those that fit: the item is confirmed.
   - The noted slot is in sight and does not fit: the clues disagree, and the note is dropped.
   - The hand or the item covers the noted slot: nothing is said yet.
3. **Let go.** With any other hand and no window, an unconfirmed note is dropped at once, a confirmed one after 1 second.
4. **The window opens.** The item is known if it was confirmed at least once, at most 1 second ago. It stays known until the window is gone, or a new drag is seen.

**Two slots that look alike.** If another slot fitted too, the picture does not say which one it was:

- **Equipment that can be scrolled,** and an item whose picture belongs to several names, are known only if the first picture of the drag shows the closed hand within 8 pixels of where it was with the description open.
- **Any other item** has the same name and so the same prices.

**After CANCEL or OK** the note is gone. The next window needs a new drag.

### What it did on the recordings

A trial script with this rule, on what LeafPeek 0.3 reads: `resources/rule.py`, which plays `resources/facts.jsonl`; `resources/pictures.py` made that file. "Openings" counts how often the window opened; each rate was tried from every first picture.

| Pictures a second | Openings: right | none | wrong | Pictures: right | none | wrong |
|---|---|---|---|---|---|---|
| 4, as recorded | 6 | 0 | 0 | 205 | 0 | 0 |
| 2 | 11 | 1 | 0 | 186 | 19 | 0 |
| 1.3 | 11 | 7 | 0 | 123 | 82 | 0 |
| 1 | 0 | 24 | 0 | 0 | 205 | 0 |

- **One picture missed,** each of the 436 in turn: in 435 cases every opening after it was still right. In one the item of one opening was not known: the only picture of its description was gone.
- **A quarter, half and three quarters of the pictures missed** at random, 27,000 runs: never a wrong item.
- **The two Bazluds:** right both times, (+7) first. With the pictures joined so that the clean one is pointed at and the (+7) one dragged, nothing is shown.
- **After the cancelled Scimitar** the next window was known as the Lupin Doll's.

### The cases asked about

| Case | What happens |
|---|---|
| A slot never pointed at | The game always opens a description under the mouse. If no picture has it, nothing is shown |
| The inventory was moved | Slots are counted from its place in the same picture. In `to-sell-items` it was moved before the third drag: right |
| A scrolled list | The same, since the list stays while an item is dragged. The Lupin Doll came from a scrolled tab: right |
| A drag to another slot, or beside the shop | No window opens, and the note is dropped |
| LeafPeek starts while the window is open | Nothing is shown |

## Design

- **A new panel `dragged_item`,** with one value of that name. It is found with the inventory's window. It says which form the hand has and where it is, which slots fit the item at the hand, and which slots the hand or the item covers. A slot is a number from 0, row by row.
- **A panel of its own,** so that the Market Analyzer need not have the whole inventory read in each picture. It costs little when the hand is not closed.
- **The slot under the mouse** comes from the mouse's place that `equipment_numbers` gives already, and the inventory's place.
- **The rule** is code of its own without drawing or prices, so that a test can play it.
- **It does not depend on the shop's window being read.** In two of the 205 pictures the player had moved "To sell" over what LeafPeek finds the shop by. "To sell" opens only in the player's own shop.

## Acceptance criteria

1. The three recordings, played through the released reader and the rule, give the first row of the table above. At every second picture nothing is wrong, and at least 11 of 12 openings are right.
2. `dragged_item` names the right slot in the 42 pictures, and beside it only the other Bazlud's while both are there.
3. The joined pictures (clean Bazlud pointed at, (+7) dragged) show no prices.
4. An item with NPC price 60, sold value 130, listed value 150 and a last own price of 124 three days ago gives the four lines above, in this order, above the window.
5. The same with the box on: every price says "each". A throwing star and a piece of equipment do not.
6. A piece with a price group, a group with too few sales and one whose stats did not read give the lines of the spec. None has `yours`.
7. With "Values" hidden only the name and `yours` are left. With "Own prices" hidden `yours` is gone and the rest stays. With both hidden there is nothing.
8. A window at the picture's top has the lines below it; one with no room above and below has them to its right, then to its left; one with no room at all has none. In no case does a line's box touch the window. Tried at text sizes 1 and 2, and at the doubled interface.
9. In the picture in which the window has moved no line is drawn.
10. After the window closes, the lines are gone in the next picture, and a window that opens without a new drag has none.
11. On the Windows PC, in its eight cuts: no wrong item. The number of openings known is written in the implement round.
12. Reading `dragged_item` takes at most 1 ms for a picture of 1366 × 768 with an open hand, and 3 ms with a closed one, on the owner's Mac in the released program.

## Risks

- **Two slots of one picture, at few pictures a second.** The player would have to point at one, go to its neighbour, take that one, and be back within 8 pixels of the first place, all between two pictures. Then the wrong piece's prices would show, with its name above them.
- **Two different items whose pictures both fit.** Not seen. A very small or very grey item could do it. The description must name the slot all the same.
- **Not recorded:** throwing stars on the Mac, a drag at 2 pictures a second as they really come, a slow connection between letting go and the window. For the last, 1 second is allowed; the recordings needed one picture.
- **The Windows picture may round the half colours otherwise.** One step is allowed. Criterion 11 shows it.
- **While the player starts to move the window,** the lines can lie on it until the next picture, a quarter of a second at 4 a second.
