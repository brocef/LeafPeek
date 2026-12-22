## For plugin authors

- The overlay now draws the tone of a `stat`, a `progress` and a table's row, as the web page already did. Before, it drew them as if
  they had no tone. The figure, the bar with its label, or the row's cells take the tone's colour, with its mark (✓ ✕ ! ?) where it has
  one. A value with a tone of its own keeps it (docs/plugins.md, "UI parts").
