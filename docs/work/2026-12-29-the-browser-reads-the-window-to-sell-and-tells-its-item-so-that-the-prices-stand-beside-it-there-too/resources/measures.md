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

## Time

A whole real picture of the own shop, on the Mac, in half of the pictures: 9 ms before, 26 ms with both windows' readers. Nearly all of it is the search for the hand:

| Where | Half of the pictures | 95 of 100 |
|---|---|---|
| The whole picture | 17.5 ms | 29.6 ms |
| The rectangle round shop and inventory | 9.3 ms | 11.6 ms |
| The inventory alone | 2.1 ms | 2.7 ms |

In WebAssembly it was not measured.

## Not measured

- A real drag at 4 pictures a second from a browser.
- The window, or a player's shop at all, from Chrome on a Mac.
- Throwing stars.
- Whether the item outlives its window in play. It follows from the code (spec).
