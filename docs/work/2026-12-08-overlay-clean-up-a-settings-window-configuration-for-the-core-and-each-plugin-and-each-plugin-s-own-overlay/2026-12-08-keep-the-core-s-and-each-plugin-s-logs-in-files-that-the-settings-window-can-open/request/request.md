# Keep the core's and each plugin's logs in files that the settings window can open

Requested by the project owner on 2026-12-08, in chat, after using the overlay. Part of the epic
2026-12-08-overlay-clean-up-a-settings-window-configuration-for-the-core-and-each-plugin-and-each-plugin-s-own-overlay.

## What and why

The settings window has "Open logs" for the core and for each plugin. Each needs its log written to a file in the data
folder (or wherever the configuration says), kept from growing without end. Remotely, the button goes to the web
interface's place for the logs instead.

## Constraints

- Logs must not carry other players' names or chat beyond what is needed; say what a log keeps.
