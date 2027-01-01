# The README's pictures are made with LeafPeek's plugins that are files, so that all eight can be made anew

`cargo dev readme-pictures` starts LeafPeek's plugins inside its own program. Since 1 January 2027 the Debugger, Party Quester and the Progression Tracker are files in TypeScript, which run in a browser or in Node. So the command cannot start them, and six of the README's eight pictures show one of them: `overlay`, `overlay-unread`, `overlay-tracker`, `overlay-settings`, `overview` and `market-analyzer`.

Today the command makes `overlay-equipment` and `item-history` alone, and refuses to write over the other six (`STAY` in `rust/dev/src/making/readme/mod.rs`). They are still true. They get out of date as soon as the overlay or the page looks different.

What should change: the command starts these plugins too, for example through Node as `leafpeek run` does, and makes all eight again. Once the Market Analyzer is a file as well, it can make none of them without this.

## Origin

The review of deleting the two plugins in Rust (`2026-12-29-the-debugger-is-written-with-the-plugin-kit` and `2026-12-29-the-progression-tracker-is-written-with-the-plugin-kit`), 1 January 2027.

## References

- `docs/screenshots/README.md` — how the pictures are made, and that no name of a player may stand in them
- `rust/leafpeek/tests/with_node.rs` — how a plugin that is a file is started with Node
