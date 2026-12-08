# Debugger: each of its overlays shown or hidden by a setting

Requested by the project owner on 2026-12-08, in chat, after using the overlay. Part of the epic
2026-12-08-overlay-clean-up-a-settings-window-configuration-for-the-core-and-each-plugin-and-each-plugin-s-own-overlay.

## What and why

The Debugger keeps what is for checking LeafPeek's reading: the outlines around items in the inventory and shops with
their readout, and the other analyses. Each gets its own setting: inventory analysis overlay visible, shop analysis
overlay visible, gain (ephemeral) message overlay visible, and the others it draws. What belongs to a plugin's purpose
(deals, market values, session progress) moves to that plugin's own overlay, shown with the Debugger off.
