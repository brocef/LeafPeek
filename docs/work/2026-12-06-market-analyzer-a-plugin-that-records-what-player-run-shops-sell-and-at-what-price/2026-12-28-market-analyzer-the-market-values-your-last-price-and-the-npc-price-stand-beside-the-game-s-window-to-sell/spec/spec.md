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
- **`yours`** is the last price the player asked, in the words used beside other players' rows. It is from the shop before this one, since a shop being stocked has no record yet. Where the shop is open already, or nothing says that it is being stocked, the line is left out.
- **`NPC`** has the words of its own item: `NPC 60`, or `NPC 1,500+` for throwing stars.
- **What is not known has no line,** but for `market -`. With no line below the name, nothing is shown.
- **A name that different items share,** such as Leaf, has no market values and no `yours`, as beside a row, since they can be the other item's. The NPC price stands there where all items of the name have the same.

**Bundles.** With the box on, all prices say "each": `market sold 130, listed 150 each`, `yours 124 each`, `NPC 60 each`. With the box off, or where that does not read, they do not. Equipment and throwing stars never say it, though their box is always on: there one piece, or one stack, is sold.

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
| The item's picture in the description | The slot's own picture, exactly doubled, always at one place | Yes: it says whether the slot still holds the item that was described |
| The item drawn at the closed hand | Half item, half background, exactly; without its count and its shadow; always 4 pixels above and 5 left of the hand's picture | Yes: it says which slots it can come from |
| The hand on the slot | In 5 of 6 drags one picture shows the closed hand still over the slot | Yes, where more than one slot is possible |
| The box "SELL IN A BUNDLE" | On when the window opens for equipment and throwing stars, off for all else | Yes: if it disagrees, nothing is shown |
| A closed hand alone | The hand also opens and closes while it only points at an item | No |
| The slot that empties | Only after OK, too late | No |

### The item at the hand

Each pixel in the game's picture is the middle between the item's pixel and what lies behind. So for a slot's item one can work out what would have to lie behind it.

**An item fits when that is a possible colour at every pixel,** from 0 to 255, give or take one step for rounding. The hand, the slot's shadow and the rows of the count are left out. At least 30 pixels must be left.

**The item that is dragged always fits:** in all 42 pictures with one away from its slot.

**Others can fit too.** The 42 pictures hold only three different items, and among the 53 item pictures of the recordings no wrong one fitted. But of the 101 pictures that come with LeafPeek, a dragged Red Potion would fit Orange Potion in 37 of the 42 places, and Garnet Ore would fit Amethyst Ore in 36. In all 43 such pairs were found. So a fit alone never says which slot it was.

The slot itself still shows the item while it is dragged. So this is compared within one picture.

### The rule

The Market Analyzer goes from picture to picture.

1. **Noted.** A description reads, and the mouse's point is on a slot of the inventory. Noted are the slot, the tab, the name, the stats and the item's picture. Any other open description ends the note: one over no slot, or one that does not read.
2. **Dragged.** No description is open and the hand is closed.
   - The noted slot fits, and it shows the picture from the description: the item is confirmed.
   - The hand or the item covers the noted slot: nothing is said yet.
   - Anything else ends the note: the slot is empty, does not fit, shows another picture, or the tab is another one. For equipment also a tab that was scrolled since.
3. **Which slot.** The item is certain in one of two ways, for every kind of item:
   - The first picture after the description shows the closed hand with the mouse's point inside the noted slot.
   - Or every other slot of the inventory is ruled out: it is empty, or it did not fit in a picture in which nothing lay over it.
4. **Anything else ends the note at once:** the hand is not closed and no window opens, or the inventory is not in sight.
5. **The window opens.** The item is known if it was confirmed and is certain, and the box does not disagree. A box that does not read says nothing. The note is used up, so the next window needs a new drag.
6. **Two pictures more than 0.6 seconds apart end everything,** the known item of an open window too. In less time nobody presses CANCEL, brings another item and lets it go.

**The mouse's point** is where the hand points, not its picture's corner, which moves by 4 pixels when the hand closes. LeafPeek has the points already (`descriptions::TIPS`).

### What it did on the recordings

`resources/rule.py` plays the rule on `resources/facts.jsonl`, which `resources/pictures.py` made with LeafPeek 0.3. "Openings" counts how often the window opened; each rate was tried from every first picture.

| Pictures a second | Openings: right | none | wrong | Pictures: right | none | wrong |
|---|---|---|---|---|---|---|
| 4, as recorded | 6 | 0 | 0 | 205 | 0 | 0 |
| 2 | 11 | 1 | 0 | 186 | 19 | 0 |
| 1.3 | 0 | 18 | 0 | 0 | 205 | 0 |
| 1 | 0 | 24 | 0 | 0 | 205 | 0 |

- **Below 2 pictures a second it never works.** With 1 second in place of 0.6 it would know 11 of 18 openings at 1.3 a second, none at 1, and be wrong in none of the trials either. LeafPeek takes 4 a second, so the stricter number costs nothing there, and it alone rules out a drag that no picture shows.
- **One picture missed,** each of the 436 in turn: in 435 cases nothing changed. In one, the only picture of an item's description was gone, and that opening had no item.
- **Any one stretch of pictures missed:** 32,713 stretches, none wrong. The rule before this one was wrong in 2,227.
- **A quarter, half and three quarters missed** at random, 27,000 runs: none wrong.

**Sixteen made sequences,** put together from the recordings, each with the item it must name, or none. Named: a drag as it was, one after a cancelled one, both Bazluds, and a second slot that fits while the hand was seen on the noted one. Nothing: the tab changed, scrolled, sorted, the slot empty, a description that does not read, the inventory closed, let go before the window came, a second slot that fits while the hand was not seen, the clean Bazlud pointed at and the (+7) dragged, the box off for a piece, a window without a drag.

### The cases asked about

| Case | What happens |
|---|---|
| A slot never pointed at | The game always opens a description under the mouse. If no picture has it, nothing is shown |
| The inventory was moved | Slots are counted from its place in the same picture. In `to-sell-items` it was moved before the third drag: right |
| A scrolled list | Scrolled before the description: right, the Lupin Doll came from such a tab. Scrolled after it: the slot shows another picture, and nothing is shown |
| Two stacks of one item | The hand must be seen on the noted slot, though the prices would be the same. One rule for all is simpler |
| LeafPeek starts while the window is open | Nothing is shown |

## Design

- **A new panel `dragged_item`,** found with the inventory's window, with one value of that name:
  - the hand's form and the slot that the mouse points at;
  - the tab, and which part of it is in sight;
  - while the hand is closed, each slot that fits, with its item's picture, and each slot of which this is not known.
- **A slot is ruled out only in plain sight:** at least half of the frame round it has the frame's colour. Items that reach over their frame leave 72%.
- **A second reader of the panel `descriptions`,** with the value `described_picture`: the item's picture in the description, at normal size. A picture is a text of 3,024 letters: 18 rows of 28 colours. It is sent only while a description is open, or an item is dragged.
- **A panel of its own,** so that the Market Analyzer need not have the whole inventory read in each picture.
- **The rule** is code of its own without drawing or prices, so that a test can play it.
- **It does not depend on the shop's window being read.** In two of the 205 pictures the player had moved "To sell" over what LeafPeek finds the shop by. "To sell" opens only in the player's own shop. Where the shop does not read, the line `yours` is left out, unless the visit still says that the shop is being stocked.

## Acceptance criteria

1. The three recordings, played through the released reader and the rule: at every picture 6 of 6 openings are known, at every second picture at least 11 of 12, and nothing is wrong at any rate, with one picture missed, or with any one stretch missed.
2. `dragged_item` agrees with `resources/facts.jsonl` in each of the 436 pictures.
3. Each of the sixteen made sequences names its item, or none, as written there. So do sequences with a Red and an Orange Potion side by side, dragged with and without the hand seen on the slot.
4. An item with NPC price 60, sold value 130, listed value 150 and a last own price of 124 three days ago gives the four lines above, in this order, above the window.
5. The same with the box on: every price says "each". A throwing star and a piece of equipment do not. Where the box does not read, nothing says it.
6. A piece with a price group, a group with too few sales and one whose stats did not read give the lines of the spec. None has `yours`. Leaf has neither market values nor `yours`. In an open shop, and where no shop reads, nothing has `yours`.
7. With "Values" hidden only the name and `yours` are left. With "Own prices" hidden `yours` is gone and the rest stays. With both hidden there is nothing.
8. A window at the picture's top has the lines below it; one with no room above and below has them to its right, then to its left; one with no room at all has none. In no case does a line's box touch the window. Tried at text sizes 1 and 2, and at the doubled interface.
9. In the picture in which the window has moved no line is drawn.
10. After the window closes, the lines are gone in the next picture, and a window that opens without a new drag has none.
11. On the Windows PC, in its eight cuts, the only pictures from which the rule was not made: no item differs from the row that the shop has more afterwards. The counts are written in the implement round. If less than half of the openings are known, the rule goes back to the spec.
12. Reading `dragged_item` takes at most 1 ms for a picture of 1366 × 768 with an open hand, and 3 ms with a closed one, on the owner's Mac in the released program.

## Risks

- **The mouse goes from one item to another that also fits, and takes that one back over the first,** all within 0.6 seconds and with one picture just then. Then the first item's prices would show, with its name above them.
- **An item that looks like many others,** or stands in two slots, needs the picture of the hand on its slot. A quick drag has no prices then.
- **Another window over the inventory** hides slots. They are not ruled out, so the hand must be seen on the slot.
- **Not recorded:** throwing stars on the Mac, a drag at 2 pictures a second as they really come, a slow connection between letting go and the window. If the window comes later than the next picture, nothing is shown.
- **The Windows picture may round the half colours otherwise.** One step is allowed. Criterion 11 shows it.
- **While the player starts to move the window,** the lines can lie on it until the next picture, a quarter of a second at 4 a second.
