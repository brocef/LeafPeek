## Changed

- Progression Tracker: if you only turn the pages of one player's shop for two minutes, your session now says that you seem to be away and leaves that time out, until it goes on by itself at your next sign, such as the mouse on another item or a window that you open or close. Until now this was so only with the Market Analyzer and the Debugger off.
- Where LeafPeek's folder cannot be locked, as on some network drives, the Market Analyzer and the Progression Tracker now stay off and say why: LeafPeek cannot see there whether another LeafPeek uses the folder too, and two could spoil their records. A new start tries again, and on a disk where it works they run as before. Your settings for them stay.

- When the Market Analyzer's records are full in your browser, they alone get nothing new. Your settings, your sessions and everything else are still saved, and a line on every page says what is full. Until now nothing at all was saved any more once there was too much. The records stop at 180 MB, and all the rest goes on up to 220 MB. Records that are larger already open as before.

## For plugin authors

- A plugin can be one file in JavaScript, without a build step. For now `leafpeek run` starts it with Node 24, and only a LeafPeek that you built in a copy of its repository; in the browser such a file does not run yet (docs/plugins.md, "With the kit").
- A plugin now gets only what it names under `reads` in its `plugin.yaml`, beside the status bar, the minimap, the world and the channel. Until now it also got whatever another plugin had LeafPeek read. If yours takes a value of a panel that it does not name, add that panel. The places of open windows (`areas`) still come to every plugin, and one without the line `reads` still gets everything (docs/plugins.md, "What your plugin reads").
- Any plugin may now ask for every picture, with `every_picture: true` in its manifest. Until now only LeafPeek's own could. It matters in local development alone: in the browser each picture is a look already (docs/plugins.md, "Every picture").
- With the kit, the function that you give to `data` now gets the state that is drawn, as those of `draw`, `webPanel` and `overview` do. A function that takes nothing works as before (docs/plugins.md, "What the kit has").
- With the kit, a plugin can keep files of its own: `leafpeek.files` writes, reads, moves, lists and removes them, up to 5 MB together, and less where the player's browser has no more room for LeafPeek. The plugin's function may now be `async`, so that it can read them before it draws. For tests there is `playInTurn`, which waits for such a plugin (docs/plugins.md, "Files").
