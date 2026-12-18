## New

- The page's Overview now starts with a "Status bar" card: your character's name, job, level, EXP, HP and MP, as LeafPeek
  reads them, whichever plugins are on. A value that LeafPeek cannot read right now, for example because the mouse covers
  it, turns violet and says how old it is ("last known 12 s ago"). One it has not read yet says "Not read".
- The game draws a capital I and a small L the same. A name with one of them is shown with every I as l, and the card says so.
- A computer you let in with `--network` sees these values too, your character's name included.

## For plugin authors

- For anyone who writes a display: the view now holds the status bar's values (`values`), each with its age in seconds, or
  `null` when it was accepted from the newest picture.
- For programs that use the `leafpeek` package: `engine.state.picture_time` is the time of the newest picture, or `None` when
  none arrives. A value whose `read_at` is at or after it is current. Read it before `engine.state.snapshot()`.
