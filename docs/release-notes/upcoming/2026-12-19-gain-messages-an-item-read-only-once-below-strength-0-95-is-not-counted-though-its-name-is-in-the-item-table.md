## Fixed

- More of the items you pick up are counted. Before, LeafPeek left out an item whose message it could read only once, for example because
  the message faded or something bright moved behind it. In our recordings that was about one item in six.
- An item is no longer taken for another one when the beginning of its name is hard to see over a bright place, such as a Blue Snail Shell
  counted as a Snail Shell.

## For plugin authors

- `item_gained` now comes with the first picture in which the item's name is read. Before, it often came one picture later.
- `item_not_in_table` now always needs the same name in two pictures.
