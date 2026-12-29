# Player shops: a seller's name that the game cuts at both ends is taken from the window Character Info

A seller's name of 12 wide letters can be wider than its box in the shop's window. The game then centres it and cuts it at both ends, so a letter can be wholly out of sight. LeafPeek refuses such a name, which is right, but then the shop is not recorded.

The button SELLER INFO in the shop opens "Character Info", where the whole name stands uncut under the character's picture. LeafPeek could take the name from there, when its visible part, centred and cut at the box, gives the same ink as the name in the shop. For the player that is one click, and nothing is guessed.

## Another way

Without a click: record the shop under a mark for a cut name, made from the part in sight. Two sellers could then share one mark, and their shops would be mixed.

**The owner decides which way, or neither.** Asked on 28 December 2026 in the Windows session.

## Origin

The owner's report from the running game on Windows, version 0.4.0, 2560 x 1440, 28 December 2026.

## References

- `2026-12-26-player-shops-a-seller-s-name-that-fills-its-box-to-the-last-column-is-read-when-all-12-letters-are-whole`: its spec names a cut name as a non-goal.
- `2026-12-23-player-shops-a-seller-s-name-of-12-wide-letters-fills-its-box-and-is-never-read-so-that-shop-is-not-recorded`: the item before it.
- Recording `shop-seller-name-20261228`, 6 pictures, in the data folder of the Windows computer only, since it shows players' names.

## Added 2026-12-28

**The owner's decision,** in the Windows session: the way by Character Info, and LeafPeek tells the player about it. In their words: "tell the player in the overlay and/or web UI if the shop isn't reading due to failure to parse the shop owner name. If that happens, then the player can click the "Seller Info" button (as I did in the screenshot you just took) which opens a more readable window".

So this item has two parts, which belong together, since the advice helps only once the window is read:

1. **The advice.** Where a shop's seller does not read, the overlay and the page say so and say what to do: click SELLER INFO in the shop. Today they say only "Seller's name not read, so nothing is recorded" (the item `2026-12-24-market-analyzer-a-player-s-shop-whose-seller-cannot-be-read-still-shows-its-rows`, at qa). The advice goes once the name is known.
2. **The name from Character Info,** as described above.

For the spec to settle: whether the advice also comes where the name is only covered for a moment or by another window (then moving that window away is the better advice), and what is said when Character Info is open but shows another player.

What such a shop's prices are still good for without a name is an item of its own: `2026-12-28-market-analyzer-a-shop-whose-seller-cannot-be-read-still-gives-its-prices-to-the-market-values`.

### A second case, the same evening: the weapon covers the name

The owner showed a shop where the seller's own weapon, a large glowing one, hangs over the name. In "Character Info" it covers a part of the name too, so one of the two windows is not enough.

What the 6 pictures show (recording `shop-seller-name-covered-20261228`, on the Windows computer only):

- **The character faces the other way in the two windows.** So the weapon covers the end of the name in the shop, and its beginning in Character Info. Here the two together show every letter, and the letters in the middle can be seen in both.
- The weapon sways by about a pixel. Waiting for it to move away shows nothing more.

For the spec to settle: a name put together from the letters that are whole in each window. Both boxes centre the name, so its width in the one says where it must begin in the other, and the letters seen in both must be equal. Where a letter is whole in neither, or more than one name fits, the name stays unread. The advice to click SELLER INFO holds for this case as well; when it does not help, the player is told that too.
