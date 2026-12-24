## Changed

- **The web page's Overview** shows at a glance what you play for. The cards of the Market Analyzer and the Progression Tracker stand first, then your character's values and "What is read", then the other plugins, and last those you turned off. When something in the game does not read, a short line beside the heading says so.
- **Market Analyzer:** its card on the Overview lists the rows of the open shop, each with its deal and its price for one. A deal is green or red there once it reaches the limit in your settings. A row that waits for your mouse says `hover`, and a covered row is violet.
- **Progression Tracker:** its card on the Overview has the session's buttons, the EXP and mesos you gained, and both per hour, for the last 10 minutes and for the whole session.

## For plugin authors

- `plugin.overview` gives the parts of your plugin's own card on the Overview, and such cards stand before the core's. A plugin without it has its card made from its panel, as before. See "The plugin's card on the Overview" in `docs/plugins.md`. Displays find the parts as `overview` in the view.
