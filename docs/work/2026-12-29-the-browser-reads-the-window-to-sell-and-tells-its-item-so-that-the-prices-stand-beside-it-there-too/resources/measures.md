# "To sell" and the dragged item in a browser's pictures: what was measured

On 30 December 2026, on the owner's Mac, at commit cb5c018c2. The readers were changed for the trial in a scratch copy of `rust/`; nothing of it is in the repository. "Brightness" is 0.114 blue + 0.587 green + 0.299 red.

## The pictures

**Real ones.** `browser-check/player-shops-20261219-*` in the data folder: 495 pictures from Chrome 159 on Windows, 2560 x 1440, the interface doubled, all starting at the browser's blocks of colour. The last 161 show the owner stocking their own shop. Nobody had looked in them for "To sell". They hold:

- 49 pictures with the window, in 22 openings;
- 18 pictures with the closed hand, 14 of them without a description;
- an item away from its slot in 11 of the 14, and still over its slot in 3.

They are about 2 seconds apart, so the rule that follows a drag cannot run on them as they are: it ends after 0.6 seconds without a picture (`market/src/to_sell.rs:16`). For the trial they were given times 0.25 seconds apart.

**50 more real ones** from Chrome 158 on a Mac. None shows a player's shop.

**Made ones.** The 436 pictures of `to-sell-items`, `to-sell-bundle` and `to-sell-equipment`, made on the Mac at 1366 x 768, doubled and sent as Chrome on Windows and on a Mac would, at the four starts (rows and columns off the blocks of colour). Eight sets.

- **As Windows:** BT.601, a block's colour is the middle of its four pixels, cut down to a whole number.
- **As a Mac:** BT.709, the middle of the two pixels of its left column, rounded.
- Both turned back into pixels by `picture::video` with the smoothing of the graphics chip.

## The window

| | Real | Made, eight sets |
|---|---|---|
| Found | 49 of 49 | 205 of 205 in each |
| Found where it is not | 0 of 496 | 0 of 231 in each |
| Title, mean squared difference | 1.0 | |
| Words beside the box | 18.1, and over 3,000 where the hand lies on them | |
| Its box told | 49 of 49 | 205 of 205 in each |

In the pictures without the window no place came under 4,000 for either.

**The words that tell the box:** where they are the right ones, no pixel is more than 7.6 off in brightness, or 14 in a channel. Of the wrong words, at least 114 pixels are more than 8 off in brightness.

**Time of both searches:** 0.3 ms for the title and 0.4 ms for the words in half of the pictures; 2.5 ms for the words in 5 of 100.

## The item at the hand

For each pixel: what would have to lie behind the item, and how far its brightness is outside 0 to 255.

| | The slot's item is the dragged one | It is another one |
|---|---|---|
| Real, 11 pictures | at most 2.1 | none came near |
| Made, 8 sets, 54 to 60 slots each | at most 2.1 | at least 166 at the worst pixel (627 to 653 slots each) |

**Colour must not be asked.** In single channels the right item is up to 65 outside. With a limit of 40 the right slot was ruled out wrongly in one made picture, and one opening was lost.

In the real pictures the dragged item fitted its slot in 11 of 11, and else only slots with the same picture: two scrolls, two Titans, two Steel Missels.

## The picture in the description

It is twice as large, so its colours are cleaner than the slot's. It is first blurred as a slot is (`as_sent`), then compared over the item's own pixels: the mean difference in brightness, and how far the mean of each channel is off.

**Measured again after the review,** over the 101 pictures that come with LeafPeek and 81 that the owner's LeafPeek learned and that are in plain sight. Those under a cooldown are left out: such a slot is unknown anyway.

| The same item, at most | Brightness | Mean of blue, green, red |
|---|---|---|
| Lined up, Windows | 1.84 | 4.3, 0.5, 3.0 |
| Lined up, Mac | 1.24 | 4.1, 1.1, 2.6 |
| A row off, Windows and Mac | 2.11 and 1.16 | 5.4, 1.1, 4.1 |
| A column off or both, Windows | 3.41 | 6.9, 1.1, 5.3 |
| A column off or both, Mac | 1.81 | 6.9, 1.3, 4.7 |

The first measuring had the 101 alone and gave 2.20 at most. The learned ones have finer patterns.

**Items that are not the same but near:**

| Pair | Brightness, at least | Mean of blue, green, red |
|---|---|---|
| Speed Potion and Sniper Potion | 1.7 | 28, 3.2, 0.5 |
| Speed Potion and Warrior Potion | 2.9 | 38, 3.6, 16 |
| Silver Ingot and Bronze Ingot | 2.5 | 1.3, 0.9, 6.8 |

Every other pair is over 3 in brightness, but for two pictures of one and the same item. So brightness alone cannot tell the first pair apart. The limits 2.4 in brightness, and 10, 3 and 6 in the channels, tell all of them apart.

In real drags the same item had at most 1.08 in brightness. The largest difference of one pixel does not tell items apart.

## Two faults found on the way

1. **The place of the item in the description.** The panel's place is the leftmost column and the highest row of all dots (`reader/src/descriptions/mod.rs:275`). Where one of two boxes side by side has a line naming the maker, they begin 24 rows apart. Then the item's picture is cut 24 rows too high. Seen with a Black Justice Cape beside the worn cape. It goes wrong only when the hovered item's box has the maker's line and the worn one's has not. **LeafPeek's own capture has the same fault,** by the code; no recording of it shows such a pair.
2. **The column is told by equal neighbours.** That does not work in a browser, whose neighbours are only nearly equal. The sum of squared differences does.

## The whole rule

With the limits of the review: brightness and channels, and at the picture's edge two pictures in a row with the description.

**Real pictures:** 22 openings. With the times given for the trial, and each description shown twice since the real ones came only every 2 seconds, the item is known in 7, never a wrong one.

- Titan, Black Justice Cape, Eagle Crow and Stolen Fence: the first picture after the window has a row more, with that name.
- Steel Missel and Emerald Earrings (+1): that row is there in the last picture before the next opening.
- Stolen Fence once more, before the other: no row came. The player cancelled, and dragged it again.

With each description shown once, none is known: every description there is at the edge.

**Made pictures,** right, none and wrong:

| Set | At every picture, of 6 | At every second, of 12 |
|---|---|---|
| Lined up, Windows and Mac | 6, 0, 0 | 6, 6, 0 |
| A row off, Windows | 5, 1, 0 | 4, 8, 0 |
| A column off, Windows | 5, 1, 0 | 5, 7, 0 |
| Both off, Windows and Mac | 5, 1, 0 | 5, 7, 0 |

Without the rule for the edge it is 10 of 12 lined up at every second picture. With LeafPeek's own capture it is 6 and 11.

**At uneven times,** lined up as Windows sends them, 1,200 made openings for each line. A picture is as new as the recording has it, 4 a second:

| Pictures a second | Each early or late by up to | Known | Without the rule for the edge |
|---|---|---|---|
| 2 | 0 s | 52 % | 85 % |
| 2 | 0.05 s | 51 % | 82 % |
| 2 | 0.1 s | 20 % | 37 % |
| 2 | 0.2 s | 4 % | 8 % |
| 3 | 0.1 s | 74 % | 90 % |
| 4 | 0.05 s | 96 % | 98 % |
| 4 | 0.1 s | 93 % | 97 % |

None was wrong. How evenly the pictures of a real share come is not known.

Leaving out single pictures or whole stretches, as the tests of LeafPeek's own capture do, was not tried here. The one opening that is lost off the blocks is the first of `to-sell-equipment`; why was not looked into.

## Measured again with the finished readers

**Made pictures,** in each of the eight ways the same: 6 of 6 openings at every picture and 7 of 12 at every second, none wrong. Off the blocks one opening was lost in the trial; it was not looked into which of the changes since then brought it back. With any one picture missed 431 of 436 give the same openings; with 32,713 stretches missed and in 9,000 runs with pictures missed at random none was wrong.

| Pictures a second | Each early or late by up to | Known |
|---|---|---|
| 2 | 0 s | 58 % |
| 2 | 0.1 s | 21 % |
| 3 | 0.1 s | 80 % |
| 4 | 0.05 s | 98 % |
| 4 | 0.1 s | 94 % |

Each line has 1,200 made openings.

**The window** is found in 49 of 546 stored pictures, its box told in 49.

**Real pictures:** 7 of 22 openings known, the same as above, none wrong. With the closed hand looked for over the shop and the inventory alone it was 6: in the picture before the window opened, the hand with the Black Justice Cape was left of the shop.

**Two learned pictures of one item:** `fbcadebcb29adda5` has the same pixels as the shipped Black Kitty, before another ground of the slot.

## After the review: an own slot that is nearly possible

A slot with 1 to 4 pixels outside what is possible is not known, and not ruled out. Each of the 101 shipped items was dragged before four grounds and at two places, 808 drags in each of the eight ways:

- **Own slot ruled out:** none, in any way. Before, 4 of 808 off the blocks in both directions, and an Orihalcon Ingot was then taken for a Silver Ingot. A limit of 3 pixels gives none either.
- **Not known:** 32 in each way, always the same four items, which have too few pixels to compare. Off the blocks in both directions 4 more as Windows sends them and 12 more as a Mac does.
- **The owner's recordings and the 22 real openings:** every number is as before.

## On Windows

That the window is found in real pictures from Chrome is shown there too: in 14 of the pictures kept on that PC, all rightly. That its item is named from a browser rests there on recordings of LeafPeek's own capture, sent as a browser would.

## The hand while the window is open

The recordings, in LeafPeek's own capture and in the eight ways of a browser, and the real pictures from Chrome on Windows.

| | Own capture | As a browser sends them | Real, from Chrome |
|---|---|---|---|
| Pictures with the window open | 205 | 1,640 | 49 |
| The window lies over slots of the inventory | 7 | 56 | 0 |
| A closed hand really drawn | 0 | 0 | 0 |
| A closed hand told at 2c6bf7e25 and at 979c5a0c0 | 0 | 204 | 5 |
| A closed hand told now | 0 | 0 | 0 |
| Openings whose lines were lost at 2c6bf7e25 | 0 | 0 | 0 |
| At 979c5a0c0 | 0 | 4, one in each way of Chrome on Windows | 0 |
| Now | 0 | 0 | 0 |

- **On the window the game draws a pointing hand,** and a leaning one while the player drags the window by its title. The closed one is for items.
- **What was told for a closed one** was a few pixels of the window's lines beside the pointing hand. At 979c5a0c0 it lay over a slot under the window in one picture, and the lines were gone for the rest of that opening.
- **A closed hand laid on the window** all over it, in 7 pictures of the recordings and some 470 times in each, with the 101 shipped items in the slots by turns: in LeafPeek's own capture no slot fits in any. From a browser a slot fits in 29 of 3,220, for four items of few colours, and such a picture would still end the lines. In none of the real pictures was such a hand there.

## The book of the Market Analyzer

`rust/books/market-played.jsonl.gz` is written anew, since each message with a dragged item has the two new fields. Its 268 old runs differ by nothing else. This shows it, and only reads:

```
python3 docs/work/2026-12-29-the-browser-reads-the-window-to-sell-and-tells-its-item-so-that-the-prices-stand-beside-it-there-too/resources/played-book.py 6bf85247a HEAD
```

On 31 December 2026 it said: 268 runs before, none gone, 241 exactly the same, none different by more than the two fields, and three new ones.

## Time

A whole real picture of the own shop, on the Mac, in half of the pictures: 9 ms before, 26 ms with both windows' readers. Nearly all of it is the search for the hand:

| Where | Half of the pictures | 95 of 100 |
|---|---|---|
| The whole picture | 17.5 ms | 29.6 ms |
| The rectangle round shop and inventory | 9.3 ms | 11.6 ms |
| The inventory alone | 2.1 ms | 2.7 ms |

That was the first trial, in a program.

**In a web page** (criterion 11), with the finished reader built for the web, in Chromium without a window on the owner's Mac, and all that the Market Analyzer needs. Two rounds of each, in milliseconds. The computer was busy with other work: its load was 13 at the start and 8 at the end. That can only have made it slower.

| | Half of the pictures | 95 of 100 |
|---|---|---|
| Own shop, 164 pictures, without the two readers | 13.1 and 12.5 | 19.4 and 17.9 |
| Own shop, with them | 24.4 and 22.6 (at most 30 wanted) | 29.9 and 28.8 (at most 70 wanted) |
| Other shops, 329 pictures, without them | 10.3 and 10.1 | 12.4 and 12.2 |
| Other shops, with them | 10.1 and 10.0 (at most 1 more wanted) | 12.2 and 12.1 |

The dragged item takes 10 of them with the closed hand looked for in the whole picture, and 6 with the rectangle round the shop and the inventory.

**The three versions in turns on each picture,** every fourth picture, at a load of 36. So the limits say nothing here, and only the differences count:

| | Half of the pictures | 95 of 100 | More than without, in half and in 95 of 100 |
|---|---|---|---|
| Own shop, 39 pictures, without the two readers | 18.9 | 24.6 | |
| Own shop, the closed hand looked for in the rectangle | 28.7 | 33.9 | 10.2 and 12.5 |
| Own shop, in the whole picture | 32.8 | 39.1 | 15.7 and 18.3 |
| Other shops, 80 pictures, each of the three | 13.6 to 13.7 | 16.5 to 16.6 | 0.1 and 0.4 |

## Not measured

- A real drag at 4 pictures a second from a browser.
- The window, or a player's shop at all, from Chrome on a Mac.
- Throwing stars.
- Whether the item outlives its window in play. It follows from the code (spec).
