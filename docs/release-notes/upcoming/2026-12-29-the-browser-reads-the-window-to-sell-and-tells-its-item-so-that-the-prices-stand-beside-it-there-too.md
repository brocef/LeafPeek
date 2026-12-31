## New

- **The prices beside the window "To sell" also come when you share the game from a browser,** with the game's interface at double size. The Market Analyzer must see your drag: at 4 pictures a second it knows the item nearly every time, at 2 about every second time or less. Hold the mouse on the item for a moment before you drag it. Where LeafPeek is not certain which item it is, nothing stands there.
  It was tried with stored pictures from Chrome on Windows. From Chrome on a Mac no real picture of the window was seen yet.

## Fixed

- When you cancelled "To sell" and dragged the next item at once, the prices of the first one could stand beside the second one's window. They go now as soon as you pick something up.

## For plugin authors

- `state.values["to_sell"]` and `state.values["dragged_item"]` are now read from a browser's screen sharing too, with the interface at double size and not beside another player's shop.
- `dragged_item` has two new entries: `near`, `True` where its pictures are only near the game's colours, and `at_description`, whether the mouse is where the open description puts it, from a browser (docs/plugins.md).
