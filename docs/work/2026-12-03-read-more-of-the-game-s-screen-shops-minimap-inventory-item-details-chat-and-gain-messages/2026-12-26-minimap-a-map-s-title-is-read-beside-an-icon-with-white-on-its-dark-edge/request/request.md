# Minimap: a map's title is read beside an icon with white on its dark edge

## What and why

The open minimap in Hidden Street, The Dimlit Path (stage 4 of Forgotten Hollow's party quest) gives no map, though its title is in
plain view and the minimized bar's name reads. This map's icon, a wreath, has white pixels on its dark right edge. The Windows
session found it in the pictures of the party quest of 2026-12-26.

## Product changes

The open minimap names this map, from LeafPeek's own capture and from a browser.

## Out of scope

Titles whose letters are not learned yet.

## Constraints

- No title that reads today may change.
- A wrong map is worse than none: a cover, the pointer or another window over a title's beginning still gives no map.

## References

- `tests/fixtures/windows/party-quest/minimap-title-174125.png`: the title that does not read, at double size
- `docs/design.md`, sections 7 and 9: how the title is read
- 2026-12-13-party-quester-a-plugin-that-shows-every-party-member-s-count-of-a-party-quest-s-items: needs the quest's maps
- 2026-12-24-windows-learn-the-rest-of-the-minimap-title-letters-and-read-the-minimized-bar-where-the-colon-stands: left this map out
