## Fixed

- When something covers the whole status bar, or the game shows none (logging in, loading), `leafpeek read` no longer says that your
  window size or UI Size setting is not supported. It says "no status bar found: it may be covered, or the game is not showing it".

## New

- When the game draws its interface at a size LeafPeek cannot read (UI Size Default in a window taller than 768 pixels, or
  stretched in full screen), LeafPeek says so after 5 seconds. The overlay has the line "This UI Size does not read: try Ideal", and the
  web page, at the status bar: "LeafPeek cannot read the game at this UI Size. Try setting UI Size to Ideal in the game's options."
  It goes as soon as the status bar is read, covered or out of the picture.
  - It works with LeafPeek's own capture, and when a browser shares the game's window or a screen that the game fills.
  - It does not come where Default draws the interface at exactly double size (a window of 2732 × 1536, or 1280 × 720 in full screen on a screen of
    2560 × 1440), nor when a browser shares a whole screen on which the game is only a window.

## For plugin authors

- A status bar value that is not read because nothing of the bar is found now has the reason `display_mode_unknown`.
  `unsupported_display_mode` is given only once the bar has been drawn at a size LeafPeek cannot read in 20 pictures, with none
  between that shows a readable bar; before, it was given for any picture without the bar.
- `state.unread` has the part `bar` with the code `another_scale`, from the reader `level_badge`, while a picture shows such a bar.
- New event `problem_ended`, with the `text` of a `problem` that no longer holds. Both it and the `problem` about UI Size name the
  `panel`. A plugin that asks only for `problem` goes on as before.
