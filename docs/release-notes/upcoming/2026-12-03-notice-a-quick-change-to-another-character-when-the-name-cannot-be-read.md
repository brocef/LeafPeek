## Fixed

- If your character's name has a capital I or a small L, LeafPeek now notices when you change to or from that character, however fast
  you do it. Before, changing within 10 seconds to a character with the same or a higher level could mix the new character's level, EXP, HP
  and MP into the old one's session.
- For such a character, one misread of the level no longer stops every value for 30 seconds, and neither does a longer time
  without the status bar in view, such as a window over it.

## Changed

- The game draws a capital I and a small L the same way. So two characters of yours whose names differ only in those letters now count as
  one character. If the second has a lower level, LeafPeek goes on showing the first one's level and EXP, as old values, until you restart LeafPeek
  or the game.

## For plugin authors

- A new stint now starts when `character_name_folded` changes, not `character_name`. A plugin that keeps something for each character should go by
  the folded name. `stint_ended` still carries only `character_name`, which is `None` for a name with a capital I or a small L.
- An extension that reads the character's name itself must give `character_name_folded` too. With only `character_name`, its name is
  shown but no change of character is noticed by it.
