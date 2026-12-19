## Fixed

- When something covers the whole status bar, or the game shows none (logging in, loading), LeafPeek no longer says your
  window size or UI Size setting is not supported. `leafpeek read` now says "no status bar found: it may be covered, or the game
  is not showing it".

## New

- When the game draws its interface at a size LeafPeek cannot read (UI Size Default in a window taller than 768 pixels, or
  stretched in full screen), the overlay says so after a few seconds and asks you to set UI Size to Ideal in the game's options
  (or to try it, where Ideal is untested at that size). The message goes away once the status bar is read again.

## For plugin authors

- A status bar value that is not read because nothing of the bar is found now has the reason `display_mode_unknown`.
  `unsupported_display_mode` is given only after the bar has been drawn at a size LeafPeek cannot read for 20 pictures in a
  row; before this change it was given for any picture without the bar.
- New event `problem_ended`, with the `text` of a `problem` that no longer holds. A plugin that asks only for `problem` sees
  no difference.
