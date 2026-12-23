# Descriptions: name an item when the pointer hides part of its first letter

## What and why
When an item low on the screen is hovered, the game moves its description up, and the tip of the pointer's hand can lie on the first letter of the name. The description is then found, but the name is refused whole, so the item is unreadable.

Two of the owner's five captures on Windows on 2026-12-22 have the hand on the name's start:
- **Bazlud** (`win-item-descriptions-5`): the hand's black outline hides two pixels of the "B". With only those two put back, the right item is read. The box's lower edge over the status bar has no part in it. All of this was tried on changed copies of the picture.
- **Yellow Umbrella** (`win-item-descriptions-3`): the dot and the "Y" are both covered. Finding such a box is the item "Descriptions: find a description whose dot the mouse pointer covers".

How often players meet it was not counted.

## Product changes
An item is named also when the pointer hides a part of its name's first letters, if what is in sight fits one item only.

## An idea, not tried
Treat pixels under the pointer as unknown, and take a name only if exactly one name in the item table fits all that is in sight. If two fit (such as names that differ in the first letter alone), it stays unread, as today.

## Constraints
- Never a wrong or shortened name: that matters more than reading more of them.
- Both the exact pictures and a browser's.
- It starts after the faster reader is merged, since both change `leafpeek/builtin/descriptions.py`. It must not cost time when nothing is covered.
- The two pictures are in the data folder on the owner's Windows PC and stay there; only cut names of items may be committed.

## References
- `leafpeek.work/2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers-the-game-moves-the-box-up-near-the-screen`
- `leafpeek/builtin/descriptions.py`, `leafpeek/builtin/pointer.py`
