# Windows descriptions: read an item whose description starts with the maker's line above its name

Some equipment carries the name of the player who made it: the description box starts with a line above the item's name,
"<name>'s" in orange. The description reader does not expect that line.

The owner's report `report-item-20261221-153829` of 2026-12-21 (Windows, `leafpeek run` from main e8fd7675, hovering the
first row of another player's shop) shows it on "Black Red-Lined Shoes" (1072108), a clean item, not improved:
- equipment_numbers read the stats (DEX +2, Weapon Def. +22, Evasion +4, Jump +2, enhancements 4, all added 0);
- the name is null, at place [0,0,224,222], and `descriptions` is "unreadable".
The Windows session's guess: the maker's line on top of the name stops the name and description readers.

What it asks: find the name below a maker's line, and read the description as usual, on Windows and (when seen) on the
Mac. The maker's line is another player's name: it is never read, kept or shown, and any crop for the tests has it
blurred (design 14.5).

## Origin

The owner's report of 2026-12-21, relayed by the Windows session, which keeps it in the PC's data folder and cuts a crop
with the maker's name blurred.

## References

- docs/recordings.md, "Reports"; design 14.5 (other players' names).
