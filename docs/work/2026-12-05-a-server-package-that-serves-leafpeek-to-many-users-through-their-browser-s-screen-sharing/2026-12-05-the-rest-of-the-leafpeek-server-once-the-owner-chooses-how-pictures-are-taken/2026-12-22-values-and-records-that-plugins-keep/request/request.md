# Values and records that plugins keep through LeafPeek

## What and why
Child 8 designed one way for a plugin to keep data, which means the same on the computer, in the browser and with an account. This part builds it. A plugin then no longer
needs to know where it runs, and a player's own plugin (child 19) gets a place for its data that it cannot leave.

## Product changes
Plugin authors get named values and records, beside the folder that they have today. Players see nothing new.

## In
- The interface in the plugin library, with the folder on the computer and IndexedDB behind it, and the account for the settings that child 11 keeps there.
- The limits, among them 10 MB for a player's own plugin.
- One set of tests that runs against every place.

## Out of scope
Moving the shipped plugins from their files and SQLite: an item of its own for each, if it is worth it. Data of plugins in the site's database.

## What must hold
No criterion of the parent's is its own. Its own spec brings them, from the design of child 8. The criteria 11 to 15 go on holding, with such data among the rest: they are saved,
put into the file, brought back and deleted with everything else.

## Its own spec settles
- Whether child 11's settings move behind this interface, or stay as they are.
- What changes in the number of the data's format, and the conversion if there is one.
- What a plugin sees that uses the interface with an older LeafPeek.

## Constraints
- The interface is the one decided in `docs/design.md`. If building shows it to be wrong, the design changes first.
- No plugin reads another's data. No SQL in the interface.
- Test data are made up; no player's name and no picture of the game goes into the repository.
- Documents: `docs/plugins.md`, `docs/design.md`, an example for plugin authors, a release note under "For plugin authors".

## References
- `../2026-12-22-one-way-for-plugins-to-keep-data/`: the design (child 8) and the owner's words.
- The parent's spec, `../spec/spec.md`, section 9.
