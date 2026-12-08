# Overlay clean-up: a settings window, configuration for the core and each plugin, and each plugin's own overlay

Requested by the project owner on 2026-12-08, in chat, after using the overlay.

## What the owner said

"We have too much of the overlay under the debugger. In particular, I think we need to tease apart what falls under the
purview of the debugger and what belongs to the respective plugin." The outlines around items in the inventory and in
shops, with the readout of what they are, belong to the Debugger. Each plugin should have its own overlay, shown when the
Debugger is off.

### The Market Analyzer's user stories (as the owner gave them)

- Passively collect what the user sees in other users' shops to build the dataset.
- Visually alert the user to good and bad deals when they see them.
- Tell the user the market value of items in their inventory when setting up their own shop.

Its overlay, with the Debugger off:
- Beside each item in a shop, the percent difference to the observed market price, coloured by value: progressively
  greener below market value, progressively redder above, black at 0%.
- With the inventory open while setting up their own shop, the market value of the inventory item under the mouse.

### The Progression Tracker

Nothing on the overlay beyond the movable session panel it already has.

### A settings window

Condense the overlay: one "settings" button opens a movable panel that looks somewhat like a window on a desktop, with
the core's settings:
- a scrollable list of the running plugins; choosing one offers: Configure (opens its configuration file, made
  automatically when the core started), Start/Stop (really start or stop it), Show/Hide (hide only its overlay), Open
  logs (its logs on disk, when running locally), Report issue (the browser at the LeafPeek GitHub repository's issues);
- text size; the screen capture button with its delay; view screenshots (the folder of manual captures); open the core's
  logs; Shut Down.
When the overlay is connected to a remote core (not running locally), the buttons for files go to the matching place in
the web interface the overlay is connected to.

### Configuration

Per-plugin configuration, a file (JSON or YAML) made automatically. On a hosted server, saved per user; locally, written to
disk. The owner's first list, "and probably a lot more that you should add yourself":
- Core: data folder (screenshots and so on); screenshot cache size, the number kept before the oldest are deleted (1000).
- Debugger: inventory analysis overlay visible; shop analysis overlay visible; ephemeral (gain) message overlay visible;
  and so on.
- Progression Tracker: its overlay visible.
- Market Analyzer: good/bad deal overlay visible; good deal threshold (-10, that is 10% under market value); bad deal
  threshold (10); lookback period, the days of prices used for the market price (7); market value overlay visible.

## Parts

Configuration first; the settings window needs it and the logs; the overlays need configuration. The hosted parts follow
the plugin architecture item (2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-08-plugin-architecture-one-contract-beside-the-core-or-in-the-server-s-sandbox-plugin-ui-as-data-and-the), which decided that the overlay connects to a hosted core and that the Next.js web
interface is the only web UI. The older item 2026-12-03-plugins-make-automatic-recordings-a-setting-and-use-one-name-for-apps-and-plugins (automatic recordings as a setting) becomes a core setting here.
