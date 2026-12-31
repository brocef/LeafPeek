# Spec: the prices stand beside the window "To sell" from a browser too

Paths are in `rust/` unless they begin with `docs/`, `tasks/` or `web/`. Lines are those of commit cb5c018c2. The numbers are in `resources/measures.md`; what is only assumed is said to be.

## Capability changes

- **Changed:** `plugins/market-analyzer` (the prices beside the window), `reading/player-shops` (the window "To sell") and `reading/inventory` (which slots the dragged item can come from): each from a browser's pictures too, with the interface at double size.

## Problem

While the player sets a price, LeafPeek shows what the item is worth. In a browser it does not:

- The window is not looked for (`reader/src/to_sell.rs:57`).
- The dragged item is not looked for (`reader/src/dragged_item.rs:55`). Its test wants exact colours.
- Nobody says whether the mouse is where the open description puts it (`reader/src/descriptions/edge.rs:210`). The rule needs that (`market/src/to_sell.rs:112`).

**The request asked for recordings first. For Windows they were there already.** 49 of the 495 real pictures of 19 December show the window, and 11 show an item on its way. So the readers can be built and tested on real pictures now.

## Goals

1. From a browser, with the interface at double size, the lines stand beside the window as they do in local development.
2. Where the item is not certain, no lines stand there. Never those of another item.
3. In LeafPeek's own captures nothing is read otherwise, but for the fault under "The item's picture in the description".

## Non-goals

- **The interface at normal size from a browser.** Shops and the inventory are not read there either.
- **Throwing the rule open for slower pictures.** Its 0.6 seconds stay. At 1 picture a second there are no lines, as today.
- **4 pictures a second as the usual number.** That is `2026-12-29-the-browser-reads-4-pictures-a-second-as-the-usual-number`.
- **The mouse's place for others.** `equipment_numbers.mouse` stays empty in a browser. The rules for hovers and for learning names depend on that.
- **The numbers typed into the window,** as before.

## Design

### The window

Found as in the game's own pictures: by its title, else by the words beside its box, but near and not exactly. The mean squared difference may be 100. The real title has 1.0, the words 18.1, and nothing else in 545 real pictures is under 4,000.

The words that tell the box fit when no pixel is more than 14 off in brightness or 40 in a channel. The right ones are at most 7.6 and 14 off.

### The item at the hand

The same question as today: could this slot's item, half see-through, be what is drawn here? In a browser it is asked **by brightness alone**, since brightness comes for every pixel and colour does not. What would have to lie behind may be up to 6 outside 0 to 255.

- The right slot was at most 2.1 outside, in real and in made pictures. Another item was at least 166 outside at its worst pixel.
- The limit is on the generous side on purpose. A slot that fits too much costs only an answer. One ruled out wrongly could give a wrong one.
- **Items that differ in colour alone now fit each other.** Then the hand must be seen on the slot, as with a Red and an Orange Potion today.

**What is left out:** the hand with one pixel round it, and pixels near the slot's empty colour or its shadow, within 14 in a channel.

**A slot in plain sight:** its four corners, within 3 in brightness and 24 in a channel.

### The item's picture in the description

It says whether the slot still holds the item that was described.

- **The reader gives the description's picture as a slot would show it,** blurred in the same way (`as_sent`).
- **The two are the same item** when their brightness differs by at most 2.4 in the mean of the item's own pixels. The same item had at most 2.20, another at least 2.5.
- **Its column** is the one at which neighbours differ least, by the sum of squares, and not the one with most equal neighbours.
- **Its row** is counted from the hovered item's own box, the one farthest left. Today it is the highest of all boxes, 24 rows wrong where only one of two has a line naming its maker. **This is mended for LeafPeek's own captures too:** it is the same line of code.

**What a mistake would do.** The rule asks this only of the same slot, in the same tab, scrolled to the same place. So two look-alikes can be mixed up only when the slot got another item within 0.6 seconds.

### Whether the mouse is where the description puts it

`dragged_item` says it, from the one hand that it finds. The two places are those of `hovered_points`, within 2 pixels. At the picture's edge the box stays behind and any single hand counts, and the rule then wants two pictures, as today.

### What a program is told more

Two fields of `dragged_item`:

- `near`: the colours are only near the game's, so pictures are to be compared by brightness.
- `at_description`: whether the hand is where the description puts it. Nothing where no description is open, or no hand or several are found.

In LeafPeek's own captures `near` is false, and the plugin goes on asking `equipment_numbers`.

**Rejected:** leaving the comparison of the two pictures to the names that the inventory reads. It would need no new field, but fails for each item whose picture LeafPeek has not learned.

### Time

The search for the hand costs nearly all: 17.5 ms in a whole picture on the Mac. So it is made smaller:

- **With a description open,** the hand is looked for in the inventory alone.
- **With none,** in the rectangle round the shop and the inventory: 9.3 ms. A hand outside of it is no hand: the note of the drag ends, and nothing is shown.

**Rejected:** not looking for the hand while "To sell" is open. The rule drops a known item when it sees a new drag then. Without that, a second window could get the first one's prices.

It runs only while a player's shop and the inventory are both in sight.

### Which browsers

Both systems are switched on together. For Chrome on Windows there are real pictures. For a Mac there are made ones alone, which read as well; `docs/compatibility.md` says "Untested" there until the collection task is in. A mistake here would show a wrong line for a moment. Nothing is recorded by it, unlike the seller's name from the window Character Info, which is therefore switched on for each system only after a real picture.

## Acceptance criteria

Made pictures are the owner's recordings or drawn windows, sent as Chrome on Windows and on a Mac, at the four starts. Tests on the owner's recordings are left out unless asked for, as `to_sell_recordings.rs` is today.

1. **The window, drawn:** found at its place, with the box told on and off, with the title covered, and not when there are two. Each in all eight ways. Test: `reader/tests/to_sell.rs`.
2. **The window, real:** in the 545 stored pictures from browsers it is found in exactly 49, and its box is told in all of them. Test: `reader/tests/to_sell.rs`, asked for.
3. **The dragged item, drawn:** an item at the hand fits its slot in all eight ways and at the four places; one of clearly other brightness does not. A slot under the hand, under a window or a cooldown's band is unknown and not ruled out. Test: `reader/tests/dragged_item.rs`.
4. **Never ruled out wrongly:** in the made recordings each slot that fits in LeafPeek's own capture fits too, or is unknown. Test: `market/tests/to_sell_recordings.rs`, asked for.
5. **The picture test:** for the 101 item pictures that come with LeafPeek, the slot and the description of the same item agree in all eight ways, and those of two items with other pictures do not. Test: `market/tests/to_sell.rs`.
6. **The rule on made recordings:** lined up, at every picture 6 of 6 openings are known and at every second at least 10 of 12; at the other starts at least 5 of 6 and 8 of 12. None is wrong, at any rate, with any one picture missed, or with any one stretch missed. Test: `to_sell_recordings.rs`, asked for.
7. **The rule on the real pictures,** given 0.25 seconds apart: at least the 7 openings that `resources/measures.md` lists are known, by those names, and any further one has the name of the row that the shop got from it. Test: the same file, asked for.
8. **Two boxes, one with a maker's line:** the picture is that of the hovered item, in the game's own pictures and in a browser's. Test: `reader/tests/dragged_item.rs`.
9. **Nothing else moves:** the answer books agree as before, `equipment_numbers.mouse` is empty in a browser, and the three recordings read in LeafPeek's own capture as today (`to_sell_recordings.rs` unchanged, but for the new fields).
10. **The lines:** with values as a browser gives them, the lines are those that the same drag gives in LeafPeek's own capture. Test: `market/tests/to_sell_lines.rs`.
11. **Time:** in the 160 real pictures of the own shop, reading takes at most 12 ms more in half of them than without the two readers, in the released program on the owner's Mac. Measured, not a test that can fail by chance.

## Risks

- **Too few pictures.** At 2 a second one late picture ends a drag, and the lines stay away. At 4 a second there is room. So this is worth much more after the item on 4 pictures a second; it does not depend on it.
- **Chrome on a Mac was never seen with a player's shop.** If its pictures differ from the made ones, the likeliest result is no lines. A wrong item would need a wrong name too.
- **A slot that fits by brightness and not by colour.** Named above: it costs answers.
- **The limits come from one evening on one PC,** and from made pictures.
- **A slower computer.** The time in WebAssembly was not measured. The plan measures it.
- **The Market Analyzer moves to TypeScript** (`2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit`). The comparison of the two pictures moves with it. It is one function, with criterion 5 as its test.
