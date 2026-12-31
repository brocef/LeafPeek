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

It is twice as large, so its colours are cleaner than the slot's. It is first blurred as a slot is (`as_sent`), then compared by the mean difference in brightness over the item's own pixels.

| | Same item, at most | Nearest other item |
|---|---|---|
| The 101 pictures that come with LeafPeek, lined up | 1.30 | 2.5 |
| The same, a row off | 1.48 | 2.9 |
| The same, a column off, or both | 2.20 | 3.1 |
| Real drags | 1.08 | |
| Made drags | 1.78 | |

The largest difference of one pixel does not tell them apart: up to 15.5 for the same item, from 12.1 for another.

## Two faults found on the way

1. **The place of the item in the description.** The panel's place is the leftmost column and the highest row of all dots (`reader/src/descriptions/mod.rs:275`). Where one of two boxes side by side has a line naming the maker, they begin 24 rows apart. Then the item's picture is cut 24 rows too high. Seen with a Black Justice Cape beside the worn cape. **LeafPeek's own capture has the same fault,** by the code; no recording of it shows such a pair.
2. **The column is told by equal neighbours.** That does not work in a browser, whose neighbours are only nearly equal. The sum of squared differences does.

## The whole rule

Real pictures, with the times given for the trial: 22 openings, the item known in 7, never a wrong one.

- Titan, Black Justice Cape, Eagle Crow and Stolen Fence: the first picture after the window has a row more, with that name.
- Steel Missel and Emerald Earrings (+1): that row is there in the last picture before the next opening.
- Stolen Fence once more, before the other: no row came. The player cancelled, and dragged it again.
- In the others the picture of the description or that of the drag is missing, two slots look the same and no picture has the hand on the slot, or the tab was changed in the very picture with the description.

Made pictures:

| Set | At every picture: right, none, wrong of 6 | At every second: of 12 |
|---|---|---|
| Lined up, Windows and Mac | 6, 0, 0 | 10, 2, 0 |
| A row off, both | 5, 1, 0 | 8, 4, 0 |
| A column off, both | 5, 1, 0 | 9, 3, 0 |
| Both off, both | 5, 1, 0 | 9, 3, 0 |

With LeafPeek's own capture it is 6 and 11. Leaving out single pictures or whole stretches, as the tests of LeafPeek's own capture do, was not tried here. The one opening that is lost off the blocks is the first of `to-sell-equipment`; why was not looked into.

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
