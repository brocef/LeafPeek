# LeafPeek's own plugins are written with the same kit that other developers get, apart from the core and not in Rust

Decided by the owner on 29 December 2026, so that other developers have clean examples when they may write plugins themselves.

- **Apart from the core:** the plugins that come with LeafPeek use only the kit (the API or SDK) that this project offers to everybody.
- **Not in Rust.** The language is still to be confirmed by the owner; TypeScript is proposed.
- **Interchangeable:** a plugin that somebody writes on their own computer can be loaded into the official site, and can take the place of one of LeafPeek's own.

The core and its readers stay in Rust.

## How it is today

- The four plugins are Rust packages compiled into the same program as the core (`rust/market`, `rust/tracker`, `rust/quester`, `rust/debugger`, about 25,600 lines with their tests and comments; `rust/market` alone 19,200).
- All of them talk with the core through the plugin messages, which any language can speak. So the border exists, but it is not kept clean: `every_picture` is only for LeafPeek's own plugins, and the Market Analyzer uses the reader's, the helpers' and the look's packages directly, and SQLite.
- In the browser only these four can run. A panic in one ends the whole reader there.

## What the spec has to settle

- **Shutting a loaded plugin in.** On the official site it must not reach the player's sign-in, the page, other plugins' data, the pictures or the internet, unless the player allows it. A plain worker of the site is not enough, since it can use the site's address and storage.
- **What the kit offers:** values and events, drawing, settings, storage that is large enough for the Market Analyzer, tables of items and maps, and prices of NPCs. Whatever one of our own plugins needs must be in the kit for everybody, or not be used.
- **A test** that fails when one of our plugins uses anything but the kit.
- **The same data:** what players have kept in 0.4.0 must open in the new plugins.
- **The same answers:** the answer books made for the move to Rust are to compare the new plugins with the old ones.
- **Speed:** measured with the first plugin, before the others are moved.
- **Order:** Party Quester first (the smallest), then the Progression Tracker, the Debugger, and the Market Analyzer last.
- **How local development runs the same plugins.**

## Origin

The owner's message in chat, 29 December 2026, after the decision that players run LeafPeek only in the browser.

## References

- `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer` — decides where plugins run
- `2026-12-27-write-leafpeek-s-core-in-rust-in-place-of-python` — this changes its part about plugins
- `docs/plugins.md`, "In another language" — the messages between the core and a plugin

## Added 2026-12-29

From the owner, the same day:

- **No special access:** none of the plugins that this project develops has any, except perhaps the Debugger and the Development plugin. So the Progression Tracker, the Market Analyzer and Party Quester have none.
- **Plain JavaScript has to do:** the owner asked whether a developer could write a plugin in it. The kit must therefore work from plain JavaScript, without a build step, whatever language our own plugins are written in. One of the examples is in plain JavaScript.
- **TypeScript** is the language of our own plugins and of the kit (confirmed by the owner). Other developers may use plain JavaScript.
- **Drawing on the game** goes only through the overlay's fixed description, which has a work item of its own.
