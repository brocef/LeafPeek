# Plugins to learn from

Each file is a whole plugin in plain JavaScript, with no build step. [docs/plugins.md](../../docs/plugins.md#with-the-kit), "With the kit", explains how they are written.

| File | What it shows |
|---|---|
| `kill-counter.js` | the smallest plugin that does something: it counts an event and shows a number |
| `price-watch.js` | outlines on the game, a value that is asked whether it is `visible`, and a button beside each row of a table |
| `shopping-list.js` | a file that the plugin keeps, a function that is `async` and reads it first, a text that the player types, and a name looked up among the game's items |
| `boss-log.js` | a database, asked with SQL: how it is opened, how its tables get a version, and how old records become one number |

To see one on your own computer, load it in a browser as a player does (["Trying it in a browser"](../../docs/plugins.md#trying-it-in-a-browser)), or copy it into `~/LeafPeekData/plugins` and start `leafpeek run` (["Trying it with LeafPeek"](../../docs/plugins.md#trying-it-with-leafpeek)).

`tests/node/example-plugins.test.mjs` runs each of them.
