# The overlay keeps its own settings, apart from LeafPeek's and the plugins'

## What and why

The owner, 2026-12-23: "For now, I would like the Overlay to only manage one set of peristed data: the Overlay settings itself." And: "when a user hides elements or plugins in the Overlay UI, those changes *only* affect the overlay and not the LeafPeek core settings or plugin settings. With that in mind, we can split the current plugin configuration into two sets of configs: the plugin config and the plugin overlay config."

Today the overlay's settings window changes the same settings as the web page: `shown` of each plugin, `text_size`, and the plugins' `show_...` settings are in the core's and plugins' files.

## Product changes

- **The overlay's own settings,** in its own file: "Show on game" for each plugin, the text size, the "Show ..." switches of the Debugger and the Market Analyzer, where cards stand and which are folded.
- **Changing them changes nothing else:** not the web page, not what a plugin works out, not another overlay.
- **The plugins' settings keep what changes their work,** such as the Market Analyzer's good and bad deal percent and its days of prices. They stay the same on the web page and the overlay.
- **What a player chose before is kept** at the first start with the new version.

## Out of scope

- The connection between the overlay and a page in the browser (`2026-12-22-the-overlay-beside-the-web-app-on-the`).
- Keeping settings with an account.
- The font set. It says which letters the game draws, so it stays a setting of reading. The owner agreed on 2026-12-23.

## The spec settles

- How a plugin names the groups of its drawings that an overlay can hide, so that the overlay hides them and the plugin need not know.
- The Debugger's `show_recent_events`, whose list also stands on the web page.
- Which side `capture_delay` belongs to.
- What `leafpeek overlay`, whose host is elsewhere, does the same way as `leafpeek run --overlay`.

## Origin

The architecture that the owner decided on 2026-12-23: the parent's comments of that day.

## References

- `leafpeek/host/settings.py`, `leafpeek/host/settings.yaml`, `leafpeek/host/screen.py`, `leafpeek/tools/overlay.py`, each plugin's `plugin.yaml`.
- `docs/design.md` 12.5 and 12.8, `docs/displays.md`, `docs/plugins.md`.
