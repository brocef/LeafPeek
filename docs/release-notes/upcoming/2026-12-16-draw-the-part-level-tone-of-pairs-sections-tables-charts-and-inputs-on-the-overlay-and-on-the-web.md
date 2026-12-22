## For plugin authors

- A tone on a whole `pairs`, `section`, `table`, `chart` or `input` is now drawn, on the overlay and on web pages. Before, it was taken
  and ignored. The part's title, first label or field gets the tone's mark (✓ ✕ ! ?) and its colour; `info` and `remembered`, which have
  no mark, show their name in small letters. A value with a tone of its own keeps it (docs/plugins.md, "UI parts").
- On web pages, the mark of a toned `progress` no longer touches its label.
