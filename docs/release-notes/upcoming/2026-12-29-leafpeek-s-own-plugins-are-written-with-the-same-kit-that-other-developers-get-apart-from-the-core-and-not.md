## Changed

- Progression Tracker: while you do nothing for minutes but turn the pages of one player's shop, the session now waits as if you were away, also with the Market Analyzer on. Until now it did so only with the Market Analyzer off. Opening or closing a window, or holding the mouse on an item, still counts as a sign of you.

## For plugin authors

- A plugin now gets only what it names under `reads` in its `plugin.yaml`, beside the status bar, the minimap, the world and the channel. Until now it also got whatever another plugin had LeafPeek read. If yours takes a value of a panel that it does not name, add that panel. The places of open windows (`areas`) still come to every plugin, and one without the line `reads` still gets everything (docs/plugins.md, "What your plugin reads").
