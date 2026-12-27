# Player shops: a seller's name that fills its box to the last column is read when all 12 letters are whole

A shop whose seller has a very wide name is not recorded, and nothing of it is remembered, though the whole name can be read. The owner met one on 26 December 2026 (Windows, 2560 x 1440): "The market shop I'm looking at now is not loading correctly." Its title, all six rows, the prices, the scroll bar and the map read; the seller alone does not.

## What was found

- The name has 12 letters, the most that a character's name can have. Its ink is exactly as wide as the box, 85 columns, from the first to the last. Its advance is 87, so by the game's centring it begins at column -1, and its first ink at 0.
- Drawn with LeafPeek's own Windows font at that place, it differs from the picture in **no pixel**. `shop_texts` gives exactly one text.
- `_only` refuses it all the same, because there is ink in the box's last column (`ink[:, -1].any()`). The item of 23 December on names of 12 wide letters let the first two columns and the last but one be used, for a name of advance 84. This one is three wider.

## What to settle

The rule is there because a last letter that touches the edge could go on past it. With 12 letters and the centring right, that can only be a wider letter whose cut form looks like a whole one. In the Windows font, among letters and digits, a cut wider letter can look like a whole c, l, n, r or v, and like no other. So a name that ends in any other letter is whole. The same has to be looked at for the Mac's font, for the first letter, and for a browser's pictures, which have their own reading of the box.

A name wider than the box, of which part of a letter really is cut off, stays unread.

## Origin

The owner's report in the Windows session, 26 December 2026.

## References

- `2026-12-23-player-shops-a-seller-s-name-of-12-wide-letters-fills-its-box-and-is-never-read-so-that-shop-is-not-recorded` (completed): the rule as it is.
- `2026-12-24-market-analyzer-a-player-s-shop-whose-seller-cannot-be-read-still-shows-its-rows`: what is shown of such a shop meanwhile.
- The picture: `recordings/shop-now-162220` in the data folder of the Windows computer (three whole frames, which stay there). A test can draw a made-up name of the same width with the font.
