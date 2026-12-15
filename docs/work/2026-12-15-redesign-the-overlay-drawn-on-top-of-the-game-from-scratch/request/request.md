# Redesign the overlay drawn on top of the game from scratch

Requested by the project owner on 2026-12-15, in chat with the orchestrator; written by a planning agent from that
request and the orchestrator's brief. The owner was not asked directly at this stage; assumptions are marked.

## What and why

The overlay (the toolbar, the settings window, and what each plugin draws over the game) looks bad and has usability
problems. Redesign it completely.

The owner wants the overlay and the web pages to look like **one product**. So this item and its sibling, "Redesign
LeafPeek's web pages from scratch" (`2026-12-15-redesign-leafpeek-s-web-pages-from-scratch`), are planned together on one
shared visual foundation: colours, type, spacing, corner shapes and the meaning of states such as good, bad, warning and
unknown.

## Product changes

- Every overlay part gets a new look and layout: toolbar, settings window, plugin panels, notices, and the drawings
  plugins place on the game.
- The current usability problems are listed first (from the code, `docs/plugins.md` and the owner's notes in earlier
  items) and each is fixed or knowingly kept.
- The shapes plugins send may change; plugins get a clear path from the old shapes to the new ones.
- Mockups come first: the owner approves them before anything is built.

## Out of scope

- The web pages themselves (the sibling item), except the shared foundation both use.
- What the readers read, and what any plugin computes. Only how it is shown changes.
- Connecting the overlay to a server (the plugin-architecture item under the server epic).

## Constraints

- Design section 2's rules hold: the overlay draws only and sends nothing to the game.
- It never takes the keyboard from the game.
- It must not cover what the readers need to see: the status bar, the minimap's title, the gain messages, shop rows and
  the other areas readers use.
- Mac and Windows; the game in a window and in borderless full screen; the player's text size setting.
- Plugins already written keep working, or get a stated way to move.
- Assumption: no deadline; the overlay can ship before the web redesign.

## References

- `docs/design.md` sections 2 and 12.8: the overlay's rules and what it is.
- `docs/plugins.md`: what players see today and what plugins send.
- `leafpeek/overlay.py`, `leafpeek/host/screen.py`, `leafpeek/host/settings_window.py`: today's shapes, toolbar, panels
  and settings window.
- `leafpeek/platform/mac/overlay.py`, `leafpeek/platform/win/drawing.py`: how each system draws them.
- `leafpeek/plugins/` and `leafpeek/devtools/development/`: the plugins that draw today.
- `2026-12-08-overlay-clean-up-…` and its children: the owner's earlier notes on the overlay ("too much of the overlay
  under the debugger") and the settings window's history.
- The 2026-12-08 plugin-architecture item under the server epic: "plugin UI as data", which the panels must fit.
- Owner's notes beyond those: asked (through the orchestrator); none provided.
