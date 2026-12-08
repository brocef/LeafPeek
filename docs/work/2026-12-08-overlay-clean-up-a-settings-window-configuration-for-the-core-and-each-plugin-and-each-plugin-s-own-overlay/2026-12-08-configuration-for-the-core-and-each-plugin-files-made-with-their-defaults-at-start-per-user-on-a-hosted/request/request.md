# Configuration for the core and each plugin

Requested by the project owner on 2026-12-08, in chat, after using the overlay. Part of the epic
2026-12-08-overlay-clean-up-a-settings-window-configuration-for-the-core-and-each-plugin-and-each-plugin-s-own-overlay.

## What and why

The core and every plugin get settings: each declares its settings with a type, a default and a short description; at
start the core writes any missing file with the defaults; the core and plugins read their settings, and notice changes
made while running. Locally the files are on disk; on a hosted server they are kept per user (with the server package and
the plugin architecture, 2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-08-plugin-architecture-one-contract-beside-the-core-or-in-the-server-s-sandbox-plugin-ui-as-data-and-the). The "Configure" button of the settings window opens a plugin's file locally, or the
matching page of the web interface remotely.

Owner's first settings, to extend: core data folder, screenshot cache size (1000); Debugger overlays visible (inventory,
shops, gain messages, ...); Progression Tracker overlay visible; Market Analyzer deal overlay visible, good deal threshold
(-10), bad deal threshold (10), lookback days (7), market value overlay visible. Add the ones that are plainly needed,
among them automatic recordings on or off (2026-12-03-plugins-make-automatic-recordings-a-setting-and-use-one-name-for-apps-and-plugins: they show other players' names and chat).

## Decisions and assumptions

- Format: the owner asked "JSON (or maybe YAML?)". Assumption, to confirm in the spec: YAML, since plugins' manifests are
  already YAML and a hand-edited file can carry a comment explaining each setting. The owner may overrule.
- A broken or hand-mangled file must not stop LeafPeek: it says what is wrong and uses the defaults for what it cannot read.
