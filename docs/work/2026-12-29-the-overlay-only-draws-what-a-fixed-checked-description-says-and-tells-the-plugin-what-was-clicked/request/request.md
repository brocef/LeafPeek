# The overlay only draws what a fixed, checked description says, and tells the plugin what was clicked

Decided by the owner on 29 December 2026.

- **Plugins write no code for the overlay.** They describe what is to be seen, with the elements that the overlay offers, much as in a markup language.
- **Nothing a plugin sends can run on the player's computer.** It is restricted to the tools that the overlay makes available.
- **The overlay does two things:** it draws those elements, and it tells the plugin when one of the interactive ones is used.

## How it is today

- Plugins already send descriptions as JSON: parts (such as stats, tables and buttons) and shapes on the game (outlines, labels, lines), and get a click back with the element's id. They cannot send colours of their own for parts, addresses, files or scripts (docs/plugins.md, "UI parts").
- **The gap:** the strict check of a drawing (`types::ui::check`) runs in the core, for a player in the browser. The overlay itself checks little of what arrives: the message's size, the picture's size and scale, and the number of plugins (`rust/server/src/page_link.rs`, `fits`). So it relies on the page being honest.
- **Special access:** only shapes of LeafPeek's own plugins may say what they follow (`Count::own`). This has to go, or be there for every plugin.

## What the spec has to settle

- One written description of the elements, their fields and their limits, with a version number, from which the kit's types and both checks are made or tested.
- The overlay checks every message by itself, refuses what is not in that description, and has limits of its own for amount and size.
- What the overlay may do besides drawing: today a few fixed buttons of its own can open LeafPeek's issues page or, in a local run, a settings file. None of it may be reachable by what a plugin sends.
- A plugin whose drawing pretends to be another plugin or LeafPeek itself: how the player can tell whose it is.
- Tests that send the overlay broken and hostile messages.

## Origin

The owner's message in chat, 29 December 2026.

## References

- `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer` — the overlay as a program of its own
- `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not` — the kit, whose drawing part this describes
- `docs/displays.md`, "The view and the messages" and "The overlay for a page in your browser"
