## Fixed

- When the game moves an item's description to the side because the description of the item you are wearing does not fit beside it, the Market Analyzer no longer says what the hovered item
  would cost to make. LeafPeek then cannot tell which row of the shop the mouse is on, and the price could have been another row's.

## For plugin authors

- `at_edge` of the hovered item in `descriptions` and `equipment_numbers` is now also `True` when the worn item's box beside it reaches near the picture's right or bottom edge, because the game
  moves both boxes then.
