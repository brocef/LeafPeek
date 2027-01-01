## For plugin authors

- With the kit, an error of `leafpeek.files` now has a `reason`, one word such as "no room" or "too large", so that your plugin can tell its player in its own words why something was not saved (docs/plugins.md, "Files").
- With the kit, a folder or a link that lies in the place of one of your plugin's files is now refused. Until now `read` said that there was no such file, `remove` did nothing, and a link was written over.
- With the kit, `awayAfter` of a `Presence` can be read and set at any time, for a plugin in which the player chooses after how long they are away. A silence that lasts already goes on (docs/plugins.md, "Whether the player is there").
- For tests of a plugin with files there is `playBookInTurn`, which plays an answer book and looks at the files too (docs/plugins.md, "Trying it without the game").
