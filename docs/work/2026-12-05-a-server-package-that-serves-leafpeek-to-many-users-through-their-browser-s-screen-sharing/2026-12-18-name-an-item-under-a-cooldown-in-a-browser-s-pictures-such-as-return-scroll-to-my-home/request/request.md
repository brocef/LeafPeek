# Request

Found on 2026-12-18 in the code review of "The inventory read from a browser's pictures names the items the player has already taught
LeafPeek". Older than that change.

In LeafPeek's own capture, an item on cooldown is named although a dark band covers part of its slot (item 2026-12-08, "Name items on
cooldown ..."). In a browser's pictures the band is never found: `cooldown_top` (leafpeek/builtin/slots.py) always answers None there.
The item then often has no name. The reviewer put eight real pictures of "Return Scroll to My Home" on cooldown through the
tests' browser simulation, and five came out unnamed, in plain view.

## Wanted

- An item under a cooldown's band is named in a browser's pictures, with its count, or left unnamed when it is not certain.
- No wrong name.

## Product changes

- Changed: items on cooldown are named when the game is shared from a browser.

## References

- docs/work/2026-12-08-name-items-on-cooldown-whose-slot-a-dark-band-covers-such-as-return-scroll-to-my-home
