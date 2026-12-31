## New

- The overlay now shows which plugins did not come with LeafPeek: the small word "file" stands before their title on the card, on the dock and in the settings window, which also says "Loaded from a file". They have no button "Report issue", since LeafPeek cannot help with them.
- No other plugin can call itself LeafPeek, or by the title of a plugin that comes with it.
- An overlay of version 0.4 cannot mark such plugins, so a page does not send them to it. The plugin's page then says that you need the new overlay.

## For plugin authors

- A shape can now say what it belongs to, with `follows`: a row of a player's shop, or the description of the item under the mouse. LeafPeek then moves it with each picture and hides it when its row is gone. Until now only LeafPeek's own plugins could do this (docs/plugins.md, "UI parts").
- The name of a plugin's folder must be 1 to 40 of the letters `a` to `z`, digits, `_` and `-`, such as `kill-counter`. A plugin whose folder has another name, such as `My Plugin`, is no longer started, and LeafPeek's log says why. Rename the folder, and with it its file in `settings/plugins/` and its folder in `plugin-data/`, to keep its settings and what it stored.
- A plugin's `title` must have 1 to 40 letters. With another one the plugin is not started, and the log says why.
- A label's `size` must be at least 4. The overlay draws a label at most 40 times the scale of the game's interface high.
- Rows without a `type` in `panel` now count among the 1,500 panel entries, each with its pieces, as rows with a `type` do. A drawing with more of them is refused.
- A plugin's `title` must have a letter that can be seen, and no line break or hidden sign, such as one that turns the writing direction. It may not be LeafPeek's name or the title of a plugin that comes with LeafPeek. Otherwise the plugin is not started, and the log says why. A `short_title` or a group's description like that is left out.
- The view says where each plugin comes from, in `from`: `leafpeek` or `file` (docs/displays.md).
