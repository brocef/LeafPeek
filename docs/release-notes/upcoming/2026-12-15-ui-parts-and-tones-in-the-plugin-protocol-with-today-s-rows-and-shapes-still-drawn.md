## Changed

- The panels and drawings on the game, and the page that shows plugins in a browser, use LeafPeek's new colours: green,
  red, amber and the rest now mean the same thing in every plugin, and panels are no longer yellow by default.
- When LeafPeek cannot use what a plugin asked it to draw, the plugin's line on the overlay and on the web page says why
  and which version of LeafPeek is running, and the plugin's last good drawing stays on screen. Before, the drawing was
  dropped with only a line in the log.

## For plugin authors

- A plugin's panel can now be built from UI parts: rows, label and value pairs, big figures, progress bars, notices,
  tables (with details under a row, and pages the plugin serves), sections, charts, choice chips and a box to type in.
  Each names a tone (good, bad, warning, unknown, remembered, info, neutral) instead of a colour. `docs/plugins.md`
  ("UI parts") lists every field and limit.
- On the game, `Outline` and `Label` take a tone, `Line` takes one too, and a label can be a filled chip.
- A plugin hears what a player typed in its box (`input`) and which page of a table they asked for (`page`), and learns
  the version of LeafPeek running it when it starts.
- Plugins written for earlier versions keep working unchanged: rows, `Box` and `Text` are still taken and drawn as
  before, apart from colour.
- Until LeafPeek's new overlay and web app arrive, the overlay and the web page draw rows and shapes only: any other part
  shows as the line "Needs a newer LeafPeek", and the symbols beside tones are not drawn yet.
- The limits on one drawing changed: up to 1,500 panel entries and 20,000 letters (a letter is one Unicode code point),
  with 2,000 shapes as before. Rows from before UI parts are counted as before, by their pieces together with the shapes,
  so a drawing that was taken before is still taken, with two exceptions. Ids now count as letters too, and a `Button`
  without an `id` sends its text again as its id, so its text counts twice: a drawing near 20,000 letters that has
  buttons may now be refused. And a row with no pieces now counts as one, where before it counted as nothing.
- A `time` must be in the years 1 to 9999. A plugin's `data` shares the 1 MB of its message with the drawing.
