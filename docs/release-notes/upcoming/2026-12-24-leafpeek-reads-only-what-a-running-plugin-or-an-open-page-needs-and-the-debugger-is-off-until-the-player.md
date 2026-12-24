## Changed

- The Debugger is off until you turn it on, since most players do not need it: with Run on its page of the web page, or Start in the overlay's Settings window. What
  LeafPeek reads, and what it cannot read and why, stands on the Overview without it.
- If you have used LeafPeek before, the Debugger is turned off for you once, also on the web site. Turn it on again if you want it, and it stays on.
- `leafpeek run` says at its start which plugins run and which are turned off.
- LeafPeek reads your inventory, shops, item descriptions and the gain messages only while a plugin that is on needs them. "What is read" on the Overview says which are not read. The status bar and the minimap are always read. With the Progression
  Tracker and the Market Analyzer on, as at first, everything is read as before.
- With the Market Analyzer turned off, turning the pages of a player's shop no longer tells the Progression Tracker that you are there.

## For plugin authors

- New line `reads` in `plugin.yaml`: the panels of the game whose values your plugin takes, such as `reads: [inventory, shop]`, or `all`, or `[]`. An event that you ask for brings its panels by itself. See "What your plugin reads" in `docs/plugins.md`.
- A plugin without the line gets everything, as before. The log and the Overview then say that everything is read because of it.
- An area in `state.areas` can have the reason `not_needed`: the panel is open, and no plugin that is on needs what stands in it.
- `Host(..., reads=[...])` says which panels your own program takes values from; without it everything is read, as before. The view has two new entries, `not_needed` and `silent`.
