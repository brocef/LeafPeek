# The scroll bar of player shops, alone

Pieces for the tests of the bar in version 0.3 (`tests/shop_bar.py` at the tag `last-python`; work item `2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it`).
Each was looked at before it was added. They show the bar, or an item description's box, and nothing else: no player's name, seller, title or chat.

- **`own.png`:** the bar in 25 pictures of the recording `four-page-shop-2026-12-25`, side by side, each 25 pixels wide and 239 high: the window's columns 204 to 228 and rows 154 to 392. They are the game's own pixels.
- **`browser.png`:** the same part of 27 pictures that Chrome on Windows sent at double size (`browser-check` of 2026-12-19), halved as LeafPeek does. The first 14 are not read, the next 12 are, among them the weakest. Over the last lies the game's window "To sell".
- **`box-N.png`:** the box over the list in picture N of the recording, cut off at the window's column 229, left of the chat. The fourth value says what a pixel is: 0 the picture behind, 1 the box's ground, 2 the light panel behind the item's
  picture, 255 this solid colour. Where something shows through, the colour is left out.
- **`pieces.json`:** for each piece its picture, the thumb's true place (null where it cannot be told), and whether it is read; for each box how far it lay right of and below the bar's corner.

The true places of the recording come from its rows: each of its four pages shows others.
