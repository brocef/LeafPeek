## Fixed

- **A plugin whose folder cannot be opened no longer stops LeafPeek.** With Python 3.13, a plugin folder with the wrong
  permissions kept LeafPeek from starting, and a `web` folder with the wrong permissions stopped every plugin's panel from
  being shown. Now only that plugin is left out, or shown without its own page, and the log says why.
