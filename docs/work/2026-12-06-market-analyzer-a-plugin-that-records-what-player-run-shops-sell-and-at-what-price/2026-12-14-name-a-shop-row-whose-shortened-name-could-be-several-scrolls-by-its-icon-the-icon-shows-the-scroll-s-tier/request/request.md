# Name a shop row whose shortened name could be several scrolls by its icon

A player shop's row shortens a long name with "...". When the shortened name could be several items, the shop reader
(`leafpeek/builtin/player_shop.py`, `_row`, through `items.shown_anywhere`) drops the row, so the Market Analyzer never
records it. Scrolls are hit the most: "Overall Armor DEX Scroll:..." could be any of four tiers (Lesser, Intermediate,
Greater, Chaos). In 1,400 listings the Market Analyzer has no Overall Armor STR, DEX or LUK scroll and no Earring Crit.
Damage Scroll at all, although the owner has seen them in shops. Checked on 2026-12-14: in a picture of a shop selling an
Overall Armor DEX Scroll: Greater, that row read as None and the three shorter scroll rows above it read.

The owner's idea (chat, 2026-12-14): the row's icon tells them apart. A scroll's icon shows its tier, not which scroll it
is. In that picture the two Chaos scrolls (Cape DEX and Dagger Attack) have the same dark-grey icon, Lesser is light grey
and Greater is gold. So a few tier icons should be enough, not one per scroll. They can be learned the way the bold letters
are, from pictures that name themselves: a row whose whole name reads, tier included ("Cape DEX Scroll: Chaos"), shows
which icon goes with that tier. A shortened row is then named when exactly one of its candidates has a tier whose icon the
row shows.

On Windows the description box gave no name for this scroll either, because "O", "v", "A", "X" and "G" are not among the
learned bold letters yet. The icon answers it without hovering.

Assumption, for spec to check against pictures: every scroll of one tier has the same icon, and the four tiers' icons
differ. Equipment scrolls are left out of `pictures.json` because their icons are shared (docs/items.md), which fits.

## Origin

The owner, 2026-12-14, looking at an "Overall Armor DEX Scroll:..." row in a player shop while pricing a scrolled Blue
Avenger. The Market Analyzer had no overall stat scroll prices.

## References

- leafpeek/builtin/player_shop.py `_row` and leafpeek/tables/items.py `shown_anywhere`: where the row is dropped.
- leafpeek/tables/pictures.json and docs/items.md: the item icon table, and why equipment scrolls are not in it.
- leafpeek/builtin/slots.py: the icon's fingerprint.
- The NPC shop (leafpeek/builtin/shop.py) and the inventory may shorten names the same way; spec should check.
