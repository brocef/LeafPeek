# In a browser's pictures, counts beside Processed Cloth and White Dye are not read

In simulated browser copies, `slots.count` leaves counts beside two items unread, because the items' own colours are near those of the pointer's hand. No hand is over them.

- **Processed Cloth** (`d581e990149320f3`): 10 to 99 except 11, and counts of three digits with two or three "1"s. 116 of the counts from 1 to 999 are lost. `hand_hides` refuses them.
- **White Dye** (`3104ce3008e56865`): 10 to 19, and 21, 31 and so on to 91, 18 counts. `_beside_hand` refuses them.

In the game's own colours all of these are read, and no count was read wrong. Measured on 2026-12-19 over the owner's learned pictures, in simulated browser copies only
(`tests/browser_like.py`). Neither item is in a recording, and neither picture is shipped.

## Needed first

A lossless picture of the inventory's Etc tab from Chrome's screen sharing, with either item in plain view: Processed Cloth with 12 or more, or White Dye with 10 to 19. If the
counts are read in Chrome's own colours, close the item.

The colour checks must not become looser for other items: beside a clean slot, they alone already read 92 of 142,884 placed hands short.

## Origin

The work on 2026-12-13-a-count-of-100-or-more-beside-torn-ledger-pages-is-never-read, whose own cause turned out to be another one.

## References

- That item's `spec/spec.md`, part 3: how every shipped and learned picture was tried.
