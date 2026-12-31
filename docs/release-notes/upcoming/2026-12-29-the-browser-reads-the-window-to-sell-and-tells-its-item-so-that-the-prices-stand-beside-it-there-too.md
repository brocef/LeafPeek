## New

- **The prices beside the window "To sell" also come when you share the game from a browser,** with the game's interface at double size. The Market Analyzer must see your drag: with 4 pictures a second or more it can know the item, with 2 often not. Hold the mouse on the item for a moment before you drag it. Where LeafPeek is not certain which item it is, nothing stands there.
  No drag was followed in play yet. In stored pictures from Chrome on Windows, which came only every 2 seconds, it knew the item 7 of the 22 times that the window opened, and never took it for another. In LeafPeek's own recordings from a Mac, made to look as Chrome sends them, it knew all 6 at 4 pictures a second and 7 of 12 at 2. From Chrome on a Mac no real picture of the window was seen yet.

## Fixed

- When you cancelled "To sell" and dragged the next item at once, the prices of the first one could stand beside the second one's window. They go now as soon as you pick something up.

## For plugin authors

- `state.values["to_sell"]` and `state.values["dragged_item"]` are now read from a browser's screen sharing too, with the interface at double size and not beside another player's shop.
- `dragged_item` has two new entries: `near`, `True` where its pictures are only near the game's colours, and `at_description`, whether the mouse is where the open description puts it, from a browser (docs/plugins.md).
