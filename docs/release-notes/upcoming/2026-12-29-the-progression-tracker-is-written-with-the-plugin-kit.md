## Progression Tracker

- The Progression Tracker is now shut in like a plugin from somebody else, apart from the rest of LeafPeek. It looks and counts as before, and your settings and sessions stay, also one that is not finished.
- If the browser ends the part in which plugins run, the Tracker starts again by itself. The session is then paused, and `Resume` goes on with it. Up to its last 10 seconds are missing, or more when the card said before that it could not be saved.
- When the list of finished sessions reaches 1 MB, the Tracker goes on in a new one and keeps the old one beside it (docs/bundled-plugins.md, "Progression Tracker").
- When a session was saved and only its copy could not be removed, the card says just that. Until now it said that the session could not be saved.

## For developers

- In `leafpeek run` and `leafpeek host-process` the Progression Tracker needs Node 24. Without it the Tracker is off and its page says so.
- If you have LeafPeek's reader on a page of your own, give out its new file `own-progression_tracker.js` too.

- If your program clicks a plugin's button, wait until the plugin has drawn it: a click that comes before is lost (docs/displays.md, "A display can send").

## For plugin authors

- With the kit, an error of `leafpeek.files` now has a `reason`, one word such as "no room" or "too large", so that your plugin can tell its player in its own words why something was not saved (docs/plugins.md, "Files").
- With the kit, a folder or a link that lies in the place of one of your plugin's files is now refused. Until now `read` said that there was no such file, `remove` did nothing, and a link was written over.
- With the kit, `awayAfter` of a `Presence` can be read and set at any time, for a plugin in which the player chooses after how long they are away. A silence that lasts already goes on (docs/plugins.md, "Whether the player is there").
- For tests of a plugin with files there is `playBookInTurn`, which plays an answer book and looks at the files too (docs/plugins.md, "Trying it without the game").
