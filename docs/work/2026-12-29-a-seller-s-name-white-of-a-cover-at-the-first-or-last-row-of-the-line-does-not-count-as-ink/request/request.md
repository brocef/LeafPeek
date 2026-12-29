# A seller's name: white of a cover at the first or last row of the line does not count as ink

A seller's weapon can hang over the name with pixels as white as the letters. `NameBox::of` (`rust/reader/src/name_box.rs`) and `centred` (`rust/reader/src/player_shop.rs`) look at the 11 rows of the line alone, and leave white out only where a covered pixel is inside them. Where the cover's other colours lie just above or below the line, its white counts as a letter's ink.

**What can happen.** In the window Character Info the name can read with one letter changed (in the Windows letters n to h, and v to y, need only 2 such pixels), and it is taken where the shop cannot see that letter. In 105 made pairs one gave a name that nobody has. In the shop itself it mostly leads to no name.

**What should change.** The rows just above and below the line are looked at too, and white in the first or last row that touches something other than ground there is unknown. The ground's colours in those rows have to be measured on Windows first, for the shop and for Character Info.

**Small thing beside it:** `rust/reader/src/character_info.rs` searches the whole picture for the window twice, in `locate` and in `read`, whenever the window is there. Keeping the first answer in `Context`, as `ShopPlaces` does for the shop, saves one search.

## Origin

The code review of "a seller's name that the game cuts at both ends is taken from the window Character Info", 29 December 2026. The shop's own line had the gap before that change.

## References

- `rust/reader/tests/made/mod.rs`: made shops and windows with covers, for the tests.
