# Spec

## What was found

- **Inventory:** the fault is there. On made-up pictures a box larger than the slot, whose upper left corner lies just after a digit, leaves the digits before it and
  the count reads short: exact, and as a browser sends them. A box that begins higher covers the part of the picture that names the item, so nothing is read.
- **Shops:** a cover that wide also hides the row's text, which begins just right of the picture, and the row is not read. On exact pictures, short counts came only
  from covers up to 32 pixels wide (player's shop; none at 36) and up to 40 (NPC shop; none at 60). A description is at least 230 wide.
- **Stored pictures** (7,665 recorded, 546 from a browser): none of the 46,425 counts given was the beginning of a longer count of the same item at the
  same place. The cover does occur: in 36 slots something, mostly a description, hid the place after the digits. LeafPeek named none of those items, so it gave
  no count. In at least 2 of them it would have been wrong: 10 for 100.
- **Sales:** in another player's shop one wrong picture is enough, when it is the only one of its visit that reads the row: a stock of 12 read as 1 is stored
  as 11 sold. With a right picture in the same visit nothing is stored. In the player's own shop two pictures in a row must agree, which a cover that rests
  there would give. As no description or window can make a shop's count short, no such sale could come from this fault.

## The rule

The place itself cannot tell, since an item's picture may have any colour there. The slot's frame can. A cover larger than the slot that hides the next digit
and not the last one read also hides the frame below that place and right of it, and leaves the frame below the last digit. So the count is not
read when none of the first shows and some of the second does (`slots.cut_short`). The line round the chosen slot counts as the frame. Pixels under the
hand say nothing.

It holds for the reader and for the counts that the learner reads (`slots.count_in`). The shops stay as they are; a test holds what protects them.

## What stays

A cover smaller than the slot that is not the hand, such as an item's picture while it is dragged, can still hide a digit. In the last column, whose right side is
outside the reader's area, a box whose corner lies just below the digits leaves a right count unread.

No capability or term changes: a covered count was always to be left unread.
