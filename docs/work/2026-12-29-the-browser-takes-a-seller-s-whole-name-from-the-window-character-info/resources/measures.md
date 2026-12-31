# "Character Info" in a browser's pictures: what was measured

On 30 December 2026, on the owner's Mac, at commit cb5c018c2, with the readers changed in a scratch copy of `rust/`. Nothing of it is in the repository. The pictures and how the made ones were sent are described in `resources/measures.md` of the item on the window "To sell" (`2026-12-29-the-browser-reads-the-window-to-sell-and-tells-its-item-...`).

## Real pictures

545 from Chrome 158 and 159, 334 of them with another player's shop, all of these from Windows at 2560 x 1440. **None shows the window.** So how a browser really sends it is not known.

- The window is found in none of them, which is right.
- SELLER INFO, compared as a browser's picture, is seen in 332 of the 334, and in none of the 161 pictures of the own shop.
- The seller's line of the shop is read near already (`player_shop.rs:562`).

## Made pictures

The two captures of the task `seller-info-mac`, doubled and sent as Chrome on Windows and on a Mac would, at the four starts: 16 pictures.

| | Result |
|---|---|
| Window found, and the name right | 16 of 16 |
| The same with the shop's line covered from the left or the right by any width, 704 pictures: a wrong name | 0 |
| The right name, first and second capture, of 44 covers each | 29 and 18, in every way of sending |
| The same in LeafPeek's own capture | 30 and 18 |
| SELLER INFO seen, lined up or a row off | 8 of 8 |
| SELLER INFO seen, a column off or both off | 2 of 8 |

The rest of the 704 answered "not enough".

**What was asked of the name's line:** white where the brightness is 249 or more; ground where it is within 4 of the row's grey, and no channel more than 40 from it.

**The two pixels by which corners are looked for,** the frame's dark line and its white rim, are at most 24 and 18 off in a channel. Every real picture so far is lined up with the browser's blocks of colour.

**The same two pixels in real pictures,** at the corners of other windows that are drawn alike, in the 495 pictures of 19 December: 1,200 upper left, 705 upper right, 114 lower left and 112 lower right corners. The dark one is at most 17 off, the white one at most 6.

## Time, on the Mac

| | A picture with a shop |
|---|---|
| The title, searched near | 0.3 ms |
| Corners looked for by those two pixels, about 3,400 places | 0.3 ms |
| Corners compared at every place of the picture, as `near_windows` does today | 40 to 120 ms |

`near_windows` runs only for a picture that goes into a report. For every picture it is too slow.

In WebAssembly nothing was measured.
