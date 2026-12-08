# A movable settings window on the overlay

Requested by the project owner on 2026-12-08, in chat, after using the overlay. Part of the epic
2026-12-08-overlay-clean-up-a-settings-window-configuration-for-the-core-and-each-plugin-and-each-plugin-s-own-overlay.

## What and why

Condense the overlay's buttons into one "settings" button that opens a movable panel looking somewhat like a desktop
window, holding:
- a scrollable list of the running plugins; choosing one gives Configure (opens its configuration file), Start/Stop
  (really starts or stops the plugin), Show/Hide (hides only its overlay), Open logs (its log files, when local), Report
  issue (opens the browser at https://github.com/brocef/LeafPeek/issues);
- text size; the screen capture button with its delay controls; View screenshots (opens the folder of manual captures);
  Open logs (the core's); Shut Down.
When the overlay is connected to a remote core, the buttons for files go to the matching place in the web interface it is
connected to.

## Constraints

- The overlay draws on top of the game but sends it nothing (design section 2).
- Depends on the configuration and the logs parts.
