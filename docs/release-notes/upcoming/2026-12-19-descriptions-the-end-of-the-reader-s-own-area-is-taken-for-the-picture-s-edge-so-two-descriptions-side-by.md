## Fixed

- The Market Analyzer could leave out what a hovered item would cost to make when the item you are wearing was described beside it and the scenery right next to that second description was dark blue like the
  description itself. LeafPeek then took the descriptions for ones the game had moved away from the mouse. It now does so only near the real edge of the picture.

## For plugin authors

- `at_edge` in `descriptions` and `equipment_numbers` is measured to the picture's own edge, and both always say the same of a description.
