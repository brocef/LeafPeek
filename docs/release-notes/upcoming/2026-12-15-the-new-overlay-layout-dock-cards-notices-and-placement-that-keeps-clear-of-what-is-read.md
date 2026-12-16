## Changed

- What LeafPeek draws on the game has a new layout. At the top, beside the minimap, is a small bar with LeafPeek's leaf (drag
  it to move the bar), a chip for each plugin, and Settings and Hide. Each plugin's panel is now a card down the left side:
  click its title to fold it, drag its title to move it, and "N more" shows the rest of a long card. Folded cards stay
  folded the next time LeafPeek starts.
- Problems and messages are now separate lines under that bar, each with its colour and mark, the most serious first. When
  there are more than three, "N more in Settings" opens the settings window.
- The bar, the cards and the messages keep clear of what LeafPeek reads on the game: the shops, the inventory, the
  messages about what you gained, the status bar at the bottom and the minimap. A card with no free place is folded to its
  title until there is room again; click its title to open it anyway. Where nothing is free even so, or where you dragged
  a card over one of them, the card is drawn faint until the mouse is over it, so the game still shows through. An item's
  description fades the cards it covers instead of pushing them around.
- A delayed Capture now counts down as a quiet chip in the bar.
- Every button is as wide as its text, measured the way your computer draws it, so text is no longer cut or crowded.
- The settings window and LeafPeek's own buttons use LeafPeek's new colours.

## For plugin authors

- `plugin.yaml` may give a `short_title` of up to 16 letters, the plugin's name on its chip in the bar. Without one, the chip
  shows the title, shortened to fit.
- The overlay now draws every UI part in the plugin's card, with each tone's colour and mark: tables show their first 8
  rows, a chart shows a line pointing to the web page, and choice chips and boxes to type in are left to the web page.
- An outline's or line's `thickness` of 2 is now drawn twice as thick, and a `remembered` outline is dashed.
- Together, the cards on the game show at most 30 plugin buttons; past that, a button is drawn as plain text in its place.
