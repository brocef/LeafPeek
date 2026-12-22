## New

- LeafPeek can show an item's icon beside its name in tables. It downloads an icon from osmsdataexplorer.com when it is first shown and keeps it. That site
  can see your internet address and which icons were asked for, and nothing else. To stop this, turn off `item_icons` under Settings; tables then show
  names alone. The icons are the game's artwork, © Nexon.

## For plugin authors

- A table's cell can say which of the game's items it is about: `Cell("Red Potion", item="Red Potion")`, by the item's ID or its exact name.
  A name that several items with different icons share shows no icon; send the ID when you know it.
- For a display of your own: the view has `icons`, the message `icons` asks for the ones that are missing, and `leafpeek run`'s page gives them at
  `/item-icons/<ID>-<version>.png` (docs/displays.md, "Items' icons").
