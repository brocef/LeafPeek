# Spec: the prices stand beside the window "To sell" from a browser too

Paths are in `rust/` unless they begin with `docs/`, `tasks/` or `web/`. Lines are those of commit cb5c018c2. The numbers are in `resources/measures.md`; what is only assumed is said to be.

## Capability changes

- **Changed:** `plugins/market-analyzer` (the prices beside the window), `reading/player-shops` (the window "To sell") and `reading/inventory` (which slots the dragged item can come from): each from a browser's pictures too, with the interface at double size.

## Problem

While the player sets a price, LeafPeek shows what the item is worth. In a browser it does not:

- The window is not looked for (`reader/src/to_sell.rs:57`).
- The dragged item is not looked for (`reader/src/dragged_item.rs:55`). Its test wants exact colours.
- Two of its steps ask for exact colours by a fixed `false`: which tab is open (`reader/src/dragged_item.rs:98`) and whether a slot is empty (line 182).
- Nobody says whether the mouse is where the open description puts it (`reader/src/descriptions/edge.rs:210`). The rule needs that (`market/src/to_sell.rs:112`).

**The request asked for recordings first. For Windows they were there already.** 49 of the 495 real pictures of 19 December show the window, and 11 show an item on its way. So the readers can be built and tested on real pictures now.

## Goals

1. From a browser, with the interface at double size, the lines stand beside the window as they do in local development.
2. Where the item is not certain, no lines stand there. Never those of another item.
3. In LeafPeek's own captures nothing is read otherwise. Two faults that they have too are mended: the item's place in a description, by itself and before this item, and an item that outlives its window (below).

## Non-goals

- **The interface at normal size from a browser.** Shops and the inventory are not read there either.
- **Throwing the rule open for slower pictures.** Its 0.6 seconds stay. At 1 picture a second there are no lines, as today.
- **4 pictures a second as the usual number.** That is `2026-12-29-the-browser-reads-4-pictures-a-second-as-the-usual-number`.
- **The mouse's place for others.** `equipment_numbers.mouse` stays empty in a browser. The rules for hovers and for learning names depend on that.
- **The numbers typed into the window,** as before.

## Design

### The window

Found as in the game's own pictures: by its title, else by the words beside its box, but near and not exactly. Every near place is needed, since two of them are not this window. `Finder::places_or_near` gives one at most, so `picture/src/find.rs` gets a function that gives them all, those that overlap as one. The mean squared difference may be 100. The real title has 1.0, the words 18.1, and nothing else in 545 real pictures is under 4,000.

The words that tell the box fit when no pixel is more than 14 off in brightness or 40 in a channel. The right ones are at most 7.6 and 14 off.

### The item at the hand

The same question as today: could this slot's item, half see-through, be what is drawn here? In a browser it is asked **by brightness alone**, since brightness comes for every pixel and colour does not. What would have to lie behind may be up to 6 outside 0 to 255.

- The right slot was at most 2.1 outside, in real and in made pictures. Another item was at least 166 outside at its worst pixel.
- The limit is on the generous side on purpose. A slot that fits too much costs only an answer. One ruled out wrongly could give a wrong one.
- *Corrected after the review:* **with 1 to 4 pixels outside nobody knows it,** and the slot is neither fitting nor ruled out. Before, an Orihalcon Ingot whose own slot was ruled out was taken for a Silver Ingot that had been described before it.
- **Items that differ in colour alone now fit each other.** Then the hand must be seen on the slot, as with a Red and an Orange Potion today.

**What is left out:** the hand with one pixel round it, and pixels near the slot's empty colour or its shadow, within 20 in a channel.

*Corrected while building:* it was 14. Off the blocks of colour an item's strong colour runs into the empty ground beside it. Such a pixel passed for the item's own, and ruled the item's own slot out in 17 of 808 made drags of the shipped items. With 20 it is 4, at the price of one more look-alike that fits. Lined up, none was ruled out either way. With the correction above, those 4 are unknown and none is ruled out.

**A slot in plain sight:** its four corners, within 3 in brightness and 24 in a channel.

### The item's picture in the description

It says whether the slot still holds the item that was described.

- **The reader gives the description's picture as a slot would show it,** blurred in the same way (`as_sent`).
- **The two are the same item** when two things hold over the item's own pixels:
  - The mean difference in brightness is at most 2.4.
  - The mean of each channel differs by at most 10 in blue, 3 in green and 6 in red.

  Brightness alone took a Speed Potion for a Sniper Potion. They differ by 1.8 in brightness, and by 28 in the mean of blue. The same item reaches at most 2.11, and 5.4, 1.1 and 4.1 in the channels, where the picture is lined up with the blocks of colour or a row off. Off by a column some items reach 3.4. Those stay unknown there, which was never seen in real pictures.
- **Its column** is the one at which neighbours differ least, by the sum of squares, and not the one with most equal neighbours.
- **Its row** is counted from the hovered item's own box. The mend for that is made by itself, before this item. The fault: the panel's place is the smallest column and the smallest row of all dots, each by itself (`reader/src/descriptions/mod.rs:275`). Where the hovered item's box has a line naming the maker and the worn item's has none, the picture is cut 24 rows too high. The other way round it is right. It costs lines, and never gave a wrong item.

**At the picture's edge** the description can be of another moment than the hand. So in a browser a description there counts only when two pictures in a row say it, also where no other slot fits. In LeafPeek's own captures the exact picture guards against that, and the rule stays as it is.

**What this costs.** With an inventory in the lower right, as the owner has it, every description is at the edge. At 4 pictures a second the item is known in 96 of 100 made openings in place of 98. At 2 a second it is 52 in place of 85, and with pictures up to 0.1 seconds early or late 20 in place of 37.

### Whether the mouse is where the description puts it

`dragged_item` says it, from the one hand that it finds. The two places are those of `hovered_points`, within 2 pixels. At the picture's edge the box stays behind and any single hand counts. The corner is the hovered item's own, as above.

### What a program is told more

Two fields of `dragged_item`:

- `near`: the colours are only near the game's, so pictures are to be compared by brightness.
- `at_description`: whether the hand is where the description puts it. Nothing where no description is open, or no hand or several are found.

In LeafPeek's own captures `near` is false, and the plugin goes on asking `equipment_numbers`.

**Rejected:** leaving the comparison of the two pictures to the names that the inventory reads. It would need no new field, but fails for each item whose picture LeafPeek has not learned.

### An item that outlives its window

The rule forgets the known item when something is dragged while a window is open, since the next picture can show another window. It tells that by a slot that fits (`market/src/to_sell.rs:231`). But while a description is open, no slot is ever tried (`reader/src/dragged_item.rs:103`).

So this goes wrong: A's window is open; the player cancels it and picks up B, whose description still stands; B's window opens before a picture without a window came. Then A's prices stand beside B's window. **LeafPeek's own capture has this too.**

**The mend, for both:** a closed hand with a description in sight ends the known item as well. A closed hand with neither is a click, as on the window's own buttons, and ends nothing.

*Corrected after the review:* a closed hand on a slot of the inventory ends it too. Such a hand covers the slot that it picked from, so no slot fits, and a description need not stand. A hand on the window "To sell" is on no slot, since the window covers those under it. So a click on the window ends nothing, wherever it lies.

### Time

What counts is the time in a web page. It was measured there, in the reader built for the web. Where the hand is looked for decides it:

- **With a description open,** in the inventory first. Only without a hand there, in the rectangle round shop and inventory.
- **With none,** for the closed hand alone, in the whole picture. Where one is found, all forms are asked at that place, since another can look like it, and the closed one counts only at that very place. Any other hand means the same to the rule as none, so `hand` stays empty then.
- **In another player's shop,** seen by its buttons BUY ITEM or SELLER INFO, neither the window nor the hand is looked for. Nothing can be sold there.

*Corrected while building:* the closed hand was to be looked for in the rectangle alone, and one outside to count as none. In one of the 7 real openings of criterion 7, that of the Black Justice Cape, the hand passed left of the shop, and the item was lost. So that criterion and the rectangle could not both hold. The whole picture takes 4 ms more, and criterion 11 holds with it: 24 ms in half of the pictures and 30 in 95 of 100.

**Rejected:** not looking for the hand while "To sell" is open. The rule above needs it.

### Which browsers

Both systems are switched on together. For Chrome on Windows there are real pictures. For a Mac there are made ones alone, so all limits rest on those there. They read as well; `docs/compatibility.md` says "Untested" there until the collection task is in. A mistake here would show a wrong line for a moment. Nothing is recorded by it, unlike the seller's name from the window Character Info, which is therefore switched on for each system only after a real picture.

## Acceptance criteria

Made pictures are the owner's recordings or drawn windows, sent as Chrome on Windows and on a Mac, at the four starts. Tests on the owner's recordings are left out unless asked for, as `to_sell_recordings.rs` is today.

1. **The window, drawn:** found at its place, with the box told on and off, with the title covered, and not when there are two. Each in all eight ways. Test: `reader/tests/to_sell.rs`.
2. **The window, real:** in the 545 stored pictures from browsers it is found in exactly 49, and its box is told in all of them. Test: `reader/tests/to_sell.rs`, asked for.
3. **The dragged item, drawn:** an item at the hand fits its slot in all eight ways and at the four places; one of clearly other brightness does not. A slot under the hand, under a window or a cooldown's band is unknown and not ruled out. Test: `reader/tests/dragged_item.rs`.
4. **Never ruled out wrongly:** in the made recordings each slot that fits in LeafPeek's own capture fits too, or is unknown. Test: `market/tests/to_sell_recordings.rs`, asked for.
5. **The picture test:** for the 101 item pictures that come with LeafPeek, slot and description of the same item agree on both systems where the picture is lined up or a row off. In no way do those of two items agree whose pictures differ. The same over the owner's learned pictures, where they are present; those under a cooldown are left out, since such a slot is not in plain sight. Two vials that differ in colour alone are drawn for the test, with the drag at the edge that would mix them up. Test: `market/tests/to_sell.rs`.
6. **The rule on made recordings:** lined up, at every picture 6 of 6 openings are known and at every second at least 6 of 12; at the other starts at least 5 of 6 and 4 of 12. With uneven times, each up to 0.05 seconds early or late, at least 95 of 100 at 4 a second, and the count at 2 is written down. None is wrong, at any rate, with any one picture missed, or with any one stretch missed. Test: `to_sell_recordings.rs`, asked for.
7. **The rule on the real pictures,** given 0.25 seconds apart, and each description twice, since the real ones came only every 2 seconds: at least the 7 openings that `resources/measures.md` lists are known, by those names, and any further one has the name of the row that the shop got from it. Test: the same file, asked for.
8. **Two boxes, one with a maker's line:** the picture is that of the hovered item, in the game's own pictures and in a browser's. Test: `reader/tests/dragged_item.rs`.
9. **Nothing else moves:** the answer books agree as before, `equipment_numbers.mouse` is empty in a browser, and the three recordings read in LeafPeek's own capture as today (`to_sell_recordings.rs` unchanged, but for the new fields).
10. **The lines:** with values as a browser gives them, the lines are those that the test expects by itself: a piece of equipment with its name and both market values, and a stack sold in a bundle, with "each" and the price of one. None of them is empty. Test: `market/tests/to_sell_lines.rs`.
11. **Time in a web page,** on the owner's Mac, with all that the Market Analyzer needs, over the 160 real pictures of the own shop: at most 30 ms in half of them, and at most 70 ms in 95 of 100. In the 334 of other shops at most 1 ms more than without the two readers. A miss stops the merge. Measured in the lane for measurements, not a test that can fail by chance.
12. **An item does not outlive its window:** the sequence above gives no item, in both kinds of pictures. Test: `market/src/to_sell.rs`.

## Risks

- **Too few pictures.** At 2 a second, today's usual number, one late picture ends a drag, and half of the lines or more stay away. At 4 a second all 6 were there in the made recordings; no drag was followed in play. So this is worth little before `2026-12-29-the-browser-reads-4-pictures-a-second-as-the-usual-number`, unless the player raises the number. It is no blocker: nothing wrong is shown. The release note promises no more than this. How evenly real pictures come was not measured.
- **Chrome on a Mac was never seen with a player's shop.** If its pictures differ from the made ones, the likeliest result is no lines. A wrong item would need a wrong name too.
- **A slot that fits by brightness and not by colour.** Named above: it costs answers.
- **The limits come from one evening on one PC,** and from made pictures. They were set and proved on the same pictures, so how they do on others is not known.
- **A picture without a shop pays for the search too:** the window's title, and the words beside its box, are looked for in the whole picture there, 0.7 ms in half of the pictures.
- **A slower computer.** The limits leave room for one that is three times slower: 90 ms of the 250 between two pictures at 4 a second.
- **The Market Analyzer moves to TypeScript** (`2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit`). The comparison of the two pictures moves with it. It is one function, with criterion 5 as its test.
