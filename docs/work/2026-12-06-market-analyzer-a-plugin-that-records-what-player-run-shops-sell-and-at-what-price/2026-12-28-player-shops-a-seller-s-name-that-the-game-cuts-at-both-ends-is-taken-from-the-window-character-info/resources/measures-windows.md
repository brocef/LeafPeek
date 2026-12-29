# The window Character Info, measured on Windows

By the Windows session on 28 December 2026, from recordings that stay on that computer. All in the interface's own pixels from that window's upper left corner, unless it says otherwise. Three cases: **A,** the name is cut in the shop (`shop-seller-name-20261228`); **B,** the seller's weapon lies over the name (`shop-seller-name-covered-20261228`); **C,** an older recording of another seller (`shop-now-162220`, 3 pictures).

1. **Both windows** show side by side. Neither covers the other in A, B and C.
2. **Size:** 316 x 179. Its place beside the shop is not fixed: 4, 4 and 19 empty columns between them; in A and B 11 rows higher than the shop, in C 16 rows lower.
3. It covers no part of the shop in any of them.
4. **The shop's box** (85 columns): in A ink in columns 0 to 83 and no other pixels. In B ink from 22 to 66 or 68, and 236 other pixels in columns 47 to 75, which move with the weapon. `centred` answers nothing for A and B.
5. **The name's line:** rows 130 to 140. The grey box inside its white rim is columns 12 to 117 (106 wide), and the name is centred in that box, not in the window: it begins at 12 + (106 - advance) // 2, true for A, B and C.
6. **Colours:** the ink is pure white (255). The ground is a grey gradient from about 136 in the first row to 112 in the last, equal in all three channels, mostly with two greys one step apart in a row.
7. **Letters:** the Windows set, read by the Python reader: A 12 letters, advance 91, in every picture; C 12 letters, advance 87, in the first. The reader in Rust is not tried yet.
8. **Drawn as the shop draws it,** centred in 85 columns from floor((85 - advance) / 2), which may be below 0: no pixel differs from the shop's box, for A (from -3) and C (from -1).
9. **Round the line:** above it the box's rim, then the character's feet and shadow; below it a rim and the panel's edge. The character's weapon can lie over the name (B). No guild's sign or medal at the name in these three.

**B, letters that are whole,** counted from the left, of 6: in the shop 1, 2 and 3; in Character Info 3, 4, 5 and 6. One is whole in both. Together they give the whole width, 43. The name was known when this was checked, so it shows that the parts fit, not that a reader finds them. The weapon has pure white pixels too, 16 to 25 in each box, which look like ink outside the letters.

**The button SELLER INFO** stands at the same place in every other player's shop that was looked at, and never in the player's own, where SOLD ITEMS stands. No picture is known of another player's shop with nothing left.

**Not known:** whether Character Info stays open when the shop is closed or another one is opened; how the button looks under the mouse; the window on a Mac and from a browser.

REQUEST PARTY is grey in C and green in A and B, so it does not serve to find the window. Title, rim, edges and the left rim of the name's box are the same to the pixel in A and C. The cuts are in `tests/fixtures/character-info/`, at the interface's size.

## The button on the Mac

Added on 28 December 2026, from recordings on the Mac: SELLER INFO stands at column 142, row 60, 80 x 18, from the corner that the shop's reader counts from (the coin is at 110, 132 from it). A first note said 145 and 63, which is from the window's outer corner. In 489 pictures of other players' shops no pixel differs from the cut. In the player's own shop 590 of 1,440 differ.

## The coin and the frame, on the Mac

Added on 28 December 2026. **The coin,** by `coin_hidden.py`, over 8,200 pictures of which 2,311 show it, in 18 recordings:

- In 9 more pictures the coin is missing right after a shop. All 9 are of the player's own shop.
- In 2 of them, one after the other, the lower arrow still stood in its place: the window "To sell" lay over the coin.
- In the other 7 no mark stood there. The game's Options lay over the coin, both arrows and the button, or the game was changing its size.
- Every picture with the coin has a second mark in its place.

**The frame of Character Info,** each cut of `tests/fixtures/character-info/` looked for in 600 pictures spread over all recordings, none of which has that window: the title, the four corners, the left and the right edge in none; the top edge in 97, the bottom edge in 21.

## The window after a click, on Windows

Added on 29 December 2026, from a recording of 2,160 pictures, one every 56 ms, 2560 x 1440. `review/round-1.md` says what it answers.

- **With another seller's window open:** the button is pressed for 2 pictures, the old window is gone for 3, then the new one stands there.
- **With none open:** pressed for 2 pictures, 2 without a window, then the window.
- **An old window beside another shop:** "not_enough" in 136 pictures of the one, "other" in 141 of the next.
- **The button's looks:** plain, brighter under the mouse, darker with a shaded top while pressed. Cuts of the last two are on the branch `seller-info-button-looks` (04bb97135). No code needs them, so they are not in `main`.
