## For plugin authors

- A shape can now say what it belongs to, with `follows`: a row of a player's shop, or the description of the item under the mouse. LeafPeek then moves it with each picture and hides it when its row is gone. Until now only LeafPeek's own plugins could do this (docs/plugins.md, "UI parts").
- The name of a plugin's folder must be 1 to 40 of the letters `a` to `z`, digits, `_` and `-`, such as `kill-counter`. A plugin whose folder has another name, such as `My Plugin`, is no longer started, and LeafPeek's log says why. Rename the folder, and with it its file in `settings/plugins/` and its folder in `plugin-data/`, to keep its settings and what it stored.
- A plugin's `title` must have 1 to 40 letters. With another one the plugin is not started, and the log says why.
- A label's `size` must be at least 4. The overlay draws a label at most 40 times the scale of the game's interface high.
- Rows without a `type` in `panel` now count among the 1,500 panel entries, each with its pieces, as rows with a `type` do. A drawing with more of them is refused.
