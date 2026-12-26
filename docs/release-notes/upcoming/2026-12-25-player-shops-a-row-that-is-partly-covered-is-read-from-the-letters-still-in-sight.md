## Changed

- A row of a player's shop is now also read while the mouse or an item's description covers the end of the word "mesos" in its price. Until now the whole word had to be in sight.

## For plugin authors

- The value `player_shop` has a new list, `price_end_covered`: `True` for a row that was read although something lies over the end of its price. `covered` means what it did before.
