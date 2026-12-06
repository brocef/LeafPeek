# Read the inventory and shops from a browser's screen sharing

## What and why

A player who shares the game window through Chrome, at double size, already gets every status bar value read
(`2026-12-05-read-double-size-interface-pictures-from-a-browser-s-screen-sharing`). The inventory and shops are not:
in the owner's run of 2026-12-05 at 21:11 (2560 × 1440, interface at double size), the inventory window was found and
its mesos read, but every slot counted as filled, empty ones included; an open shop was never found at all. Which item
sits in a slot was not tested, but it is decided by an exact match on the slot's pixels, which a browser's pictures
never give. The reason in every case is the same: these readers look for exact colours, and a browser's video changes
colours slightly.

The server package (the epic) is for players who share through a browser, and the Progression Tracker counts mesos and
items, so without this those players get only half of what the Mac app gives.

## Product changes

With the game's interface at double size, shared through Chrome:

- The inventory: its tab, its mesos, which slots are empty, which item is in each filled slot, and each slot's count are
  read as they are from the Mac's own capture.
- An open NPC shop is found, and its rows (item, price), its tabs, its mesos and its buy-back state are read as they are
  from the Mac's own capture.
- `leafpeek browser-check` shows enough of the inventory and the shop to tell whether this works, including which items
  were recognised.
- Reading the Mac's own capture does not change.

## Out of scope

- The interface at normal size in a browser: its one-pixel text suffers from the browser sharing colour between
  neighbouring pixels, as the status bar's name and job do. A separate item.
- Item descriptions under the mouse, gain messages and other windows.
- Browsers other than Chrome, and Windows.
- Learning new items from a browser's pictures, unless that falls out of recognising known ones.

## Constraints

- The rules in CLAUDE.md: only pictures of the screen; whole frames stay out of the repository.
- An item must never be named wrongly; when unsure, it is left unnamed, as a covered slot is today.
- Testing needs the owner at the Mac with the game open, an inventory with some empty slots, and an open shop.

## References

- The QA findings comment on this item (2026-12-06T02:12:30Z): what failed, and where the pictures are.
- The epic's `spec/browser-capture-findings.md`: what Chrome's pictures are like (NV12, BT.709 limited range, colour
  per 2 × 2 block).
- The double-size and normal-size status bar items: how near colours were handled there.
- Asked the owner for other material; none provided.

## Added 2026-12-06

A correction found by the spec review: the Progression Tracker counts mesos and items from gain messages, not from the
inventory or shops, so this change does not feed it. Today the inventory and shop readings are used by the Debugger,
`examples/inventory.py` and `examples/shop.py`, and they are what a browser player's plugins would see. The owner chose
to name items in a browser by their nearest stored picture, accepting that an unstored near twin of a stored item can
be named as it there.
