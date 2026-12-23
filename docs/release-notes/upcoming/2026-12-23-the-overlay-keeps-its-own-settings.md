## New

- The overlay's Settings window has switches for parts of what a plugin draws. For the Market Analyzer you can hide the percents, the prices, your own last
  prices, or the marks for equipment to hover. For the Debugger you can hide each of the seven kinds of things it draws. The web page still shows everything.

## Changed

- What you choose about the overlay now belongs to the overlay alone: which plugins it shows, the text size, and the delay of Capture. It is kept in
  `overlay.json`, no longer in the settings files, and the web page no longer lists it. What you had chosen before is taken over at the first start.
- To hide a plugin on the game, use Show on game in the overlay's Settings window. The web page no longer has that switch.

## For plugin authors

- A plugin can put its drawings in groups that the player can hide on the overlay: `groups` in `plugin.yaml`, and `When` in the code (docs/plugins.md, "Groups
  of drawings"). Settings of your own named `show_...` go on working.
- The view that displays read no longer has a plugin's `shown`, nor the core's `text_size` and `capture_delay` settings. It has `groups`, `text_size` and
  `earlier` (docs/displays.md). A display of your own must follow `when` on shapes and parts of the panel, or it draws the Market Analyzer's labels on top of each other.
- An overlay tells the host its text size with a `text_size` message, and that it goes with the size `null`.
