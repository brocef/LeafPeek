# Never count an item whose name is not in the game's item table

## What and why

The owner reported (2026-12-07): "I leveled up, and now I see two weird items in the progression tracker item count
list: '1 x ur' and '1 x a'". LeafPeek's record of names it has seen (`~/LeafPeekData/items/seen.json`) shows both
came from item gain messages, at 09:58:57 ("ur") and 10:08:26 ("a"), not from the level-up at about 10:15.
Neither is an item. They look like the ends of real names ("Pie Flour", "Lupin's Banana", both gained in that
session) whose beginnings were not read. No picture was saved at those moments, so the cause is not confirmed.

## Product changes

- An item message whose name is not in the game's item table (whole, or shortened with "...") is not counted,
  so plugins such as the Progression Tracker no longer list made-up items.
- When that happens, `leafpeek run` saves a debug picture, so the next case can be looked at.

## Out of scope

- Reading the whole name when its beginning is lost (needs pictures of a case first).
- Removing "ur" and "a" from the owner's current session: the tracker's own data.

## Constraints

- The item table is complete (the owner's rule: tables come whole from a bulk source), so a name outside it is a
  misreading.
- A real item gained while its name is misread is not counted: one item too few is better than an item that
  does not exist.

## References

- `leafpeek/helpers/gains.py`: tells each item message; looks names up with `identify`.
- `leafpeek/tables/items.py`: `known` and `identify`.
- `leafpeek/host/diagnostics.py`: already saves a picture for shortened names seen for the first time.
- `leafpeek.work/2026-12-06-accept-only-the-game-s-item-categories-in-item-gain-messages`: a name looked up under
  a category that does not exist is not in the table either, so this change covers that item's case.

## Added (2026-12-07)

The owner: "If we read some ephemeral text (where drops are shown) and it's an unknown item or message, just capture
a screenshot of that area and save it for later analysis." So the debug picture for these cases is of the message
area alone, not the whole game, and it is also saved for a fresh message line that cannot be read at all (at most
once a minute, since busy backgrounds make about one item line in ten unreadable).
