# Descriptions: find a description whose dot the mouse pointer covers (the game moves the box up near the screen's bottom edge)

The descriptions reader finds a description box by the blue dot before the item's name (`_dot()` in
leafpeek/builtin/descriptions.py). The game normally opens the box below and to the right of the pointer, clear of it. When
the item is low on the screen (here the last row of a player shop), the game moves the box up so that it fits, and the box's
top-left corner then lies under the pointer: the hand covers the dot and the name's first letter, and `descriptions` is
`not_open`, as if no description were shown.

LeafPeek should find such a box by something the pointer does not cover (its frame's other corners or edges, or the name
line's remaining letters), and then read what it can; a name whose first letter is covered stays unread, never read short.

## Origin

An owner's report from the Report menu on Windows, 2026-12-13: report-item-20261213-184541, kept as a recording with the
category `inventory`. A player shop's last row, Iron Truncheon (an equipment description: name, requirements, jobs, type,
attack speed, weapon attack, remaining enhancements); the hand covers the dot and the "I" of "Iron".

## References

- leafpeek/builtin/descriptions.py, `_dot()` and the places it is used (lines about 200-230).
- leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-learn-the-bold-description-letters-from-windows-pictures: on
  Windows the bold name is not read yet in any case, so a test of this item there needs those letters first (or a Mac
  picture of the same case).
